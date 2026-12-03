"""A specialist: an MCP client that only sees its own tools and cannot skip approval or change the guest."""
import json

from concierge.agent_loop import as_openai_tool, run_loop
from concierge.limits import Budget, LimitExceeded
from concierge.policy import ALLOWED_TOOLS, APPROVAL_REQUIRED, CONTEXT_KEYS, HIDDEN_ARGS, NAMED_ITEMS_ONLY
from concierge.prompts import SPECIALIST_PROMPTS


def _fail(error):
    return json.dumps({"ok": False, "error": error})


class Specialist:
    def __init__(self, name, llm, session, mcp_tools, context, gate, trace):
        self.name, self.llm, self.session = name, llm, session
        self.context, self.gate, self.trace = context, gate, trace
        # Allow-list, step 1: the model is only ever shown this specialist's tools.
        self.mcp_tools = {t.name: t for t in mcp_tools if t.name in ALLOWED_TOOLS[name]}
        self.tools = [as_openai_tool(t.name, t.description, self._public_schema(t.inputSchema)) for t in self.mcp_tools.values()]

    @staticmethod
    def _public_schema(schema):
        # Context and dry_run are filled by code, so the model never gets to set them.
        props = {k: v for k, v in schema.get("properties", {}).items() if k not in HIDDEN_ARGS}
        required = [k for k in schema.get("required", []) if k not in HIDDEN_ARGS]
        return {**schema, "properties": props, "required": required}

    async def handle(self, instruction):
        self.trace.add(self.name, "instruction", text=instruction)
        self.instruction = instruction
        system = SPECIALIST_PROMPTS[self.name].format(room=self.context["room"])
        try:
            return await run_loop(self.llm, system, [{"role": "user", "content": instruction}],
                                  self.tools, self.execute, Budget(self.name), self.trace)
        except LimitExceeded as e:
            self.trace.add(self.name, "limit", message=str(e))
            return str(e)

    async def execute(self, name, args):
        # Allow-list, step 2: a model can still name a tool it was never shown.
        if name not in self.mcp_tools:
            return _fail(f"Blocked: tool '{name}' is not allowed for the {self.name} specialist.")
        for key in CONTEXT_KEYS:
            if key in args and str(args[key]) != str(self.context[key]):
                return _fail(f"Blocked: you are logged in as room {self.context['room']}; {key} {args[key]} is not yours.")
        if name in NAMED_ITEMS_ONLY:
            # The model may not add food the guest never asked for.
            asked = self.instruction.lower()
            extra = [i["name"] for i in args.get("items", []) if str(i.get("name", "")).lower().replace("_", " ") not in asked]
            if extra:
                return _fail(f"Blocked: {', '.join(extra)} was not in the request. Ask the guest what to order.")
        params = self.mcp_tools[name].inputSchema.get("properties", {})
        args = {k: v for k, v in args.items() if k not in HIDDEN_ARGS}
        args.update({k: self.context[k] for k in CONTEXT_KEYS if k in params})

        if name in APPROVAL_REQUIRED:
            # Dry run first, so the guest never approves something that would fail anyway.
            preview = json.loads(await self._call(name, {**args, "dry_run": True}))
            if not preview.get("ok"):
                return json.dumps(preview)
            approved = await self.gate.ask(self.name, preview["preview"])
            self.trace.add(self.name, "approval_decision", approved=approved)
            if not approved:
                return _fail("The guest rejected this action. Nothing was done.")
        return await self._call(name, args)

    async def _call(self, name, args):
        result = await self.session.call_tool(name, args)
        return result.content[0].text if result.content else _fail("Empty tool result.")
