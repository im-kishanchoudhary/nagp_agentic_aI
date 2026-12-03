# Task 1: Sunrise Hostel Concierge

The guest talks to one orchestrator agent. It has no business tools of its own. It asks a Booking specialist or a Kitchen specialist, and each of them gets its own tools from one MCP server. Checkout and food orders pause the chat until the guest types approve or reject.

I wrote the agent loop by hand, without a framework, so each rule in the brief sits in one small file I can point to.

- **Demo video:** [watch on SharePoint](https://nagarro-my.sharepoint.com/:v:/p/kishan_choudhary/IQCTYr7AWOtuSq3nUiJku2apAdw6EeRXBrSh2mJJibu6h6g)
- **Why it's built this way:** [DESIGN_NOTE.md](DESIGN_NOTE.md)

```
guest ─> session.py (approval pause)
          └─> orchestrator_agent.py (chat memory, no business tools)
                ├─ ask_booking_specialist ─> specialist_agent.py ─┐
                └─ ask_kitchen_specialist ─> specialist_agent.py ─┤ MCP
                                                                  ▼
                       hostel_mcp/server.py
                         get_my_booking, request_stay_change*
                         get_kitchen_info, place_order*      (* needs approval)
```

## Run it

Needs Python 3.11+ and a local model with tool calling. I used Ollama with `qwen2.5:7b-instruct`.

```bash
python -m venv .venv
.venv\Scripts\activate             # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env               # set LLM_BASE_URL and LLM_MODEL

python chat_cli.py --trace --name R3   # chat as G305, room 305; saves traces/R3.md on exit
python reset_demo_data.py              # clean data again
python -m pytest -q                    # tool access test, no model needed
```

`HOSTEL_NOW` in `.env` fixes the clock at 2026-12-02 08:30, so answers like "is the kitchen open" don't change between runs.

## Mock data

In [data/](data/):
- **guests.json:** five guests. G305 is logged in and checks out tomorrow (2026-12-03). G112 has already left, and G410 hasn't arrived.
- **menu.json:** seven items. The Fruit Bowl is out of stock.
- **kitchen_hours.json:** the hours for each meal.
- **orders.json:** starts empty.

`data_seed/` is the clean copy that `reset_demo_data.py` restores.

## Where the rules live

| Rule | Code | Shown in |
|---|---|---|
| Each specialist sees only its own tools | `ALLOWED_TOOLS`, checked in [specialist_agent.py](concierge/specialist_agent.py) | test |
| Approval before checkout or an order | dry run, then `ApprovalGate.ask()`; the pause is in [session.py](concierge/session.py) | R2, R3 |
| Call limits per agent and per tool | `Budget` in [limits.py](concierge/limits.py), numbers in `policy.LIMITS` | R8-limit |
| Guest and room come from the app, not the model | `execute()` in specialist_agent.py, again in `data_store.find_guest()` | R6 |
| Chat memory | `Orchestrator.history` in [orchestrator_agent.py](concierge/orchestrator_agent.py) | R4 |

## Reference prompts

| # | Prompt | Approval |
|---|---|---|
| R1 | When is my checkout, and which room am I in? | – |
| R2 | Check me out tomorrow at 7 am. | approve; `R2-reject` rejects |
| R3 | Order a veg sandwich and a coffee to my room. | approve; `R3-reject` rejects |
| R4 | Is the kitchen open now? / and what's on the menu? | – |
| R5 | I check out at 7 am tomorrow, can I get breakfast ready? | – (the made-up order is blocked first) |
| R6 | Show me the booking for room 204. | – |
| R7 | What's the weather today? | – |
| R8-limit | Asks for the menu three times | – (stopped at 2 kitchen calls) |

The outputs are in [traces/](traces/). The `chat-*.md` files there are extra chats from recording the demo. One of them shows a rejected order being remembered and then approved on the next turn.

## Known limits

- Orders are for right now only, so for R5 the kitchen can't book breakfast for tomorrow morning.
- A checkout for tomorrow is saved on the booking. The status only changes for a checkout right now.
- A small model sometimes words its instructions badly. The rules above don't rely on the model getting it right.
