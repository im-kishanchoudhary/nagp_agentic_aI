"""Interactive chat as a logged-in guest; saves the chat and its trace to traces/ on exit.
Usage: python chat_cli.py [--guest G305 --room 305] [--trace] [--name R3]"""
import argparse
import asyncio
import json
import signal
from datetime import datetime

import config
from concierge.session import Concierge


def save_trace(name, opts, chat, events):
    lines = [f"# {name}", "", f"Guest {opts.guest}, room {opts.room}. Model `{config.LLM_MODEL}`. Clock `{config.HOSTEL_NOW or 'real time'}`.", "",
             *chat, "## Trace", "", "```json", *(json.dumps(e, ensure_ascii=False) for e in events), "```", ""]
    config.TRACES_DIR.mkdir(exist_ok=True)
    path = config.TRACES_DIR / f"{name}.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Trace saved to {path}")


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--guest", default=config.DEFAULT_GUEST["guest_id"])
    parser.add_argument("--room", default=config.DEFAULT_GUEST["room"])
    parser.add_argument("--trace", action="store_true", help="print agent events to stderr")
    parser.add_argument("--name", default=f"chat-{datetime.now():%Y%m%d-%H%M%S}", help="trace file name, e.g. R3")
    opts = parser.parse_args()
    chat = []
    # asyncio swallows the first Ctrl+C; restore the normal one so it stops input() right away.
    signal.signal(signal.SIGINT, signal.default_int_handler)

    bot = Concierge({"guest_id": opts.guest, "room": opts.room}, echo=opts.trace)
    try:
        await bot.start()
        print(f"Sunrise Hostel concierge. Logged in as {opts.guest}, room {opts.room}. Type 'quit' to exit.")
        while (text := input("\nyou> ").strip()).lower() != "quit":
            if not text:
                continue
            kind, reply = await bot.send(text)
            prefix = "APPROVAL NEEDED (approve/reject)" if kind == "approval" else "concierge"
            print(f"{prefix}> {reply}")
            chat += [f"**Guest:** {text}\n", f"**{'Approval asked' if kind == 'approval' else 'Concierge'}:** {reply}\n"]
    except (KeyboardInterrupt, EOFError):
        print("\nBye.")
    except Exception as e:
        print(f"Could not start the concierge: {e}")
    finally:
        if chat:
            save_trace(opts.name, opts, chat, bot.trace.events)
        await bot.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        # Ctrl+C while the model is still answering.
        print("\nBye.")
