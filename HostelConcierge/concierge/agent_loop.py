"""The shared model -> tools -> model loop used by every agent."""
import json


def as_openai_tool(name, description, schema):
    return {"type": "function", "function": {"name": name, "description": description, "parameters": schema}}


async def run_loop(llm, system, messages, tools, execute, budget, trace):
    """Keeps going until the model answers in plain text. The budget stops it if it runs too long."""
    while True:
        budget.use_model()
        msg = await llm.complete(system, messages, tools)
        messages.append(msg)
        calls = msg.get("tool_calls") or []
        if not calls:
            return msg.get("content") or ""
        for call in calls:
            name = call["function"]["name"]
            try:
                args = json.loads(call["function"].get("arguments") or "{}")
            except json.JSONDecodeError:
                args = {}
            trace.add(budget.agent, "tool_call", tool=name, args=args)
            budget.use_tool(name)
            result = await execute(name, args)
            trace.add(budget.agent, "tool_result", tool=name, result=result)
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": result})
