"""Guardrail policy in one place: who gets which tools, what needs approval, and the per-request limits."""

BOOKING, KITCHEN, ORCHESTRATOR = "booking", "kitchen", "orchestrator"

# Tool allow-list per specialist. A specialist never sees tools outside its set.
ALLOWED_TOOLS = {
    BOOKING: {"get_my_booking", "request_stay_change"},
    KITCHEN: {"get_kitchen_info", "place_order"},
}

# Tools that must pause for the guest's approve/reject.
APPROVAL_REQUIRED = {"request_stay_change", "place_order"}

# Tools that may only use item names written in the specialist's instruction.
NAMED_ITEMS_ONLY = {"place_order"}

# Specialists exposed to the orchestrator as tools.
SPECIALIST_TOOLS = {"ask_booking_specialist": BOOKING, "ask_kitchen_specialist": KITCHEN}

# Per-request caps for each agent: model calls, and runs per tool (specialists count as tools).
LIMITS = {
    ORCHESTRATOR: {"model_calls": 6, "tool_calls": {"ask_booking_specialist": 2, "ask_kitchen_specialist": 2}},
    BOOKING: {"model_calls": 4, "tool_calls": {"get_my_booking": 2, "request_stay_change": 1}},
    KITCHEN: {"model_calls": 4, "tool_calls": {"get_kitchen_info": 2, "place_order": 1}},
}

# How many earlier exchanges the orchestrator remembers.
HISTORY_TURNS = 3

# Guest context comes from the app. The model never sees or sets these.
CONTEXT_KEYS = ("guest_id", "room")
HIDDEN_ARGS = CONTEXT_KEYS + ("dry_run",)

APPROVE_WORDS = {"approve", "approved", "yes", "y", "ok", "confirm"}
REJECT_WORDS = {"reject", "rejected", "no", "n", "cancel"}
