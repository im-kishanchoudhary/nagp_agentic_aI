"""Records every agent event so a run can be saved and inspected."""
import sys
from datetime import datetime


class Trace:
    def __init__(self, echo=False):
        self.events, self.echo = [], echo

    def add(self, agent, kind, **data):
        event = {"t": datetime.now().isoformat(timespec="seconds"), "agent": agent, "kind": kind, **data}
        self.events.append(event)
        if self.echo:
            print(f"  [{agent}] {kind}: {data}", file=sys.stderr)
