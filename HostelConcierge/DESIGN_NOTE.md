# Design note: Sunrise Hostel Concierge

## 1. Why an orchestrator and two specialists?

With four tools, one agent would have worked. I split it anyway, because each split gives me a line I can enforce in code instead of asking for it in a prompt.

- The Kitchen specialist doesn't have the checkout tool at all. With one agent, only the prompt would stop a food question from turning into a checkout.
- A small local model picks the right tool more often from two than from four.
- Only the orchestrator keeps the chat history. Specialists start fresh each time, so a guest can't slowly talk them out of their rules.

The cost is more model calls (R5 uses eight). Also, the orchestrator sometimes writes a vague instruction, but every instruction is in the trace, so I can see it. Delegation happens in `Orchestrator.delegate` ([orchestrator_agent.py](concierge/orchestrator_agent.py)). To the orchestrator, each specialist is just a tool with its own call limit.

## 2. How approval and tool access are enforced

A prompt is a request, not a rule. The model can skip a step, make up a tool name or be talked round. So the rules live in code, with the settings in `concierge/policy.py`:

- **Tool access:** `ALLOWED_TOOLS` filters the tool list before the model sees it, and every call is checked again.
- **Approval:** for tools in `APPROVAL_REQUIRED`, the server first does a dry run, so the guest never approves something that would fail. Then `ApprovalGate.ask()` pauses the turn until the guest types approve or reject.
- **Limits:** `LIMITS` caps model calls per agent and tool calls per tool. Going over stops the turn with a message.
- **Only what was asked:** `NAMED_ITEMS_ONLY` refuses food the guest didn't name.
- **Guest context:** the guest id and room come from the app and are hidden from the tool schemas. Any other value is blocked, and the MCP server checks the room again.

## 3. How I tested the hard cases

| Case | Check |
|---|---|
| Wrong tool | `tests/test_tool_allowlists.py`: each specialist has only its own two tools. I removed the filter once to see the test fail |
| Approval | R2, R3: preview first, other messages refused while paused, data changes only after approve |
| Reject | R2-reject, R3-reject: nothing saved |
| Limits | R8: the third kitchen call is stopped |
| Another room | R6, and the test asking both specialists about room 204 |
| Both specialists, memory | R5 uses both; R4's follow-up works |
| Closed, out of stock, checked out | clock set to 16:00, ordering the Fruit Bowl, logging in as G112 |

Running the real model found things I hadn't planned for:
- In a long chat it copied its own earlier replies and said "your order is on its way" without asking for approval. Now it gets the last 3 exchanges as plain text, and it delegates every time again.
- In R5, Kitchen tried to order food nobody asked for. That's why `NAMED_ITEMS_ONLY` exists.
- The booking specialist refused "confirm checkout time" because it read it as a checkout request. I narrowed that prompt rule to stay changes only.
