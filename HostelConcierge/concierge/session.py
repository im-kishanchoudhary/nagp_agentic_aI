"""One guest session: starts the MCP clients, runs a turn, and pauses it for approval."""
import asyncio
import os
import sys
from contextlib import AsyncExitStack

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

import config
from concierge.approval_gate import ApprovalGate
from concierge.llm_client import LLM
from concierge.orchestrator_agent import Orchestrator
from concierge.policy import ALLOWED_TOOLS, APPROVE_WORDS, BOOKING, KITCHEN, ORCHESTRATOR, REJECT_WORDS
from concierge.specialist_agent import Specialist
from concierge.trace_recorder import Trace


class Concierge:
    """send() returns ("reply", text) or ("approval", preview)."""

    def __init__(self, context=None, llms=None, echo=False):
        self.context = dict(context or config.DEFAULT_GUEST)
        self.llms = llms or {name: LLM() for name in (ORCHESTRATOR, BOOKING, KITCHEN)}
        self.trace = Trace(echo)
        self.gate = ApprovalGate(self.trace)
        self.stack = AsyncExitStack()
        self.turn = self.pending = None

    async def start(self):
        env = {**os.environ, "DATA_DIR": str(config.DATA_DIR), "HOSTEL_NOW": config.HOSTEL_NOW}
        server = StdioServerParameters(command=sys.executable, args=["-m", config.MCP_SERVER_MODULE], env=env, cwd=str(config.ROOT))
        self.specialists = {}
        # Each specialist is its own MCP client and filters the server's tools to its allow-list.
        for name in ALLOWED_TOOLS:
            read, write = await self.stack.enter_async_context(stdio_client(server))
            session = await self.stack.enter_async_context(ClientSession(read, write))
            await session.initialize()
            tools = (await session.list_tools()).tools
            self.specialists[name] = Specialist(name, self.llms[name], session, tools, self.context, self.gate, self.trace)
        self.orchestrator = Orchestrator(self.llms[ORCHESTRATOR], self.specialists, self.trace)
        return self

    async def close(self):
        await self.stack.aclose()

    async def send(self, text):
        if self.pending:
            word = text.strip().lower()
            if word not in APPROVE_WORDS | REJECT_WORDS:
                return "approval", f"Please answer approve or reject first.\n{self.pending[0]}"
            self.pending[1].set_result(word in APPROVE_WORDS)
            self.pending = None
        else:
            self.turn = asyncio.create_task(self.orchestrator.handle(text))
        # Whichever comes first: the turn finishing, or a specialist asking for approval.
        waiting = asyncio.create_task(self.gate.requests.get())
        done, _ = await asyncio.wait({self.turn, waiting}, return_when=asyncio.FIRST_COMPLETED)
        if waiting in done:
            self.pending = waiting.result()
            return "approval", self.pending[0]
        waiting.cancel()
        return "reply", self.turn.result()
