"""The orchestrator: talks to the guest, keeps the history, and calls specialists as tools."""
from concierge.agent_loop import as_openai_tool, run_loop
from concierge.limits import Budget, LimitExceeded
from concierge.policy import HISTORY_TURNS, ORCHESTRATOR, SPECIALIST_TOOLS
from concierge.prompts import ORCHESTRATOR_PROMPT, SPECIALIST_TOOL_DESCRIPTIONS

DELEGATE_SCHEMA = {
    "type": "object",
    "properties": {"instruction": {"type": "string", "description": "Complete, self-contained instruction for the specialist."}},
    "required": ["instruction"],
}


class Orchestrator:
    def __init__(self, llm, specialists, trace):
        self.llm, self.specialists, self.trace = llm, specialists, trace
        self.history = []  # short-term memory; specialists never see it
        # No business tools: its only tools are the two specialists.
        self.tools = [as_openai_tool(name, desc, DELEGATE_SCHEMA) for name, desc in SPECIALIST_TOOL_DESCRIPTIONS.items()]

    async def handle(self, text):
        self.trace.add(ORCHESTRATOR, "guest", text=text)
        # Memory goes in as plain text in one message; a small model copies old chat turns instead of calling tools.
        recent = "\n".join(f"- Guest said: {g}\n  Concierge replied: {r}" for g, r in self.history[-HISTORY_TURNS:])
        turn = [{"role": "user", "content": f"Earlier in this chat (context only):\n{recent}\n\nThe guest's new message: {text}" if recent else text}]
        try:
            reply = await run_loop(self.llm, ORCHESTRATOR_PROMPT, turn, self.tools, self.delegate, Budget(ORCHESTRATOR), self.trace)
        except LimitExceeded as e:
            self.trace.add(ORCHESTRATOR, "limit", message=str(e))
            reply = f"Sorry, I had to stop this request: {e}"
        except Exception as e:
            # Model or server errors (e.g. Ollama down) end this turn, not the chat; kept out of memory.
            self.trace.add(ORCHESTRATOR, "error", message=str(e))
            return f"Sorry, something went wrong, please try again. ({type(e).__name__}: {e})"
        self.history.append((text, reply))
        self.trace.add(ORCHESTRATOR, "reply", text=reply)
        return reply

    async def delegate(self, name, args):
        """Delegation happens here: a specialist is called like any other tool."""
        specialist = self.specialists.get(SPECIALIST_TOOLS.get(name))
        if specialist is None:
            return f"Unknown tool '{name}'."
        return await specialist.handle(args.get("instruction", ""))
