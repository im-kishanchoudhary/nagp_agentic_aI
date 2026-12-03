"""Human approval: the specialist waits here until the guest says approve or reject."""
import asyncio


class ApprovalGate:
    def __init__(self, trace):
        self.requests, self.trace = asyncio.Queue(), trace

    async def ask(self, agent, preview):
        decision = asyncio.get_running_loop().create_future()
        self.trace.add(agent, "approval_requested", preview=preview)
        await self.requests.put((preview, decision))
        return await decision
