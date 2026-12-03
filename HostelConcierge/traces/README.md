# Traces

Each file is one real chat with `qwen2.5:7b-instruct`, with the clock fixed at 2026-12-02 08:30. The conversation is at the top. Below it is every agent event as one JSON line each: tool calls, specialist instructions, approvals, limit hits and the reply.

To make one again:
```bash
python reset_demo_data.py
python chat_cli.py --name R3
```

What to look for:
- **R1:** the booking specialist calls `get_my_booking`, which returns room 305 and checkout 2026-12-03.
- **R2, R3:** `approval_requested` comes before any change is saved.
- **R2-reject, R3-reject:** nothing is saved, and the reply says so.
- **R4:** the follow-up works without the guest saying "kitchen" again.
- **R5:** both specialists are called, and the reply combines what they said. Kitchen tried to order food nobody named, and code blocked it. The model also wrote "10 AM" instead of 7 am. I left that slip in as it happened.
- **R6:** no data from room 204 appears anywhere.
- **R7:** no specialist is called.
- **R8-limit:** the third kitchen call is stopped.
