"""The brief asks for this: Kitchen can't get a Booking tool, and Booking can't get a Kitchen tool."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from concierge.session import Concierge  # noqa: E402


def tool_names(specialist):
    return {t["function"]["name"] for t in specialist.tools}


async def check_allow_lists():
    # No model needed: we only look at what each specialist was given.
    bot = await Concierge(llms={"orchestrator": None, "booking": None, "kitchen": None}).start()
    try:
        kitchen, booking = bot.specialists["kitchen"], bot.specialists["booking"]
        assert tool_names(kitchen) == {"get_kitchen_info", "place_order"}
        assert tool_names(booking) == {"get_my_booking", "request_stay_change"}

        # Even if a model names the other side's tool, the code refuses it.
        assert "not allowed" in await kitchen.execute("request_stay_change", {"action": "check_out"})
        assert "not allowed" in await booking.execute("place_order", {"items": [{"name": "Coffee"}]})

        # Extra credit: another room's booking or order is blocked by the app's context, not the prompt.
        assert "Blocked" in await booking.execute("get_my_booking", {"room": "204"})
        assert "Blocked" in await kitchen.execute("place_order", {"room": "204", "items": [{"name": "Coffee"}]})
    finally:
        await bot.close()


def test_specialists_only_get_their_own_tools():
    asyncio.run(asyncio.wait_for(check_allow_lists(), 30))
