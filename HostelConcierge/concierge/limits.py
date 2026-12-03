"""Per-request budget: caps model calls and runs per tool for one agent."""
from collections import Counter

from concierge.policy import LIMITS


class LimitExceeded(Exception):
    pass


class Budget:
    def __init__(self, agent):
        self.agent, self.limits = agent, LIMITS[agent]
        self.model_calls, self.tool_calls = 0, Counter()

    def use_model(self):
        self.model_calls += 1
        if self.model_calls > self.limits["model_calls"]:
            raise LimitExceeded(f"{self.agent} agent stopped: it reached its limit of {self.limits['model_calls']} model calls for this request.")

    def use_tool(self, name):
        self.tool_calls[name] += 1
        # Unknown tools are blocked by the allow-list; the model-call cap stops endless retries.
        cap = self.limits["tool_calls"].get(name)
        if cap is not None and self.tool_calls[name] > cap:
            raise LimitExceeded(f"{self.agent} agent stopped: tool '{name}' reached its limit of {cap} calls for this request.")
