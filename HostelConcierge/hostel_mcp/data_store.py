"""Reads and writes the mock JSON data, and gives the hostel clock."""
import json
from datetime import datetime

import config

GUESTS, MENU, HOURS, ORDERS = "guests.json", "menu.json", "kitchen_hours.json", "orders.json"


def load(name):
    return json.loads((config.DATA_DIR / name).read_text(encoding="utf-8"))


def save(name, data):
    (config.DATA_DIR / name).write_text(json.dumps(data, indent=2), encoding="utf-8")


def now():
    return datetime.fromisoformat(config.HOSTEL_NOW) if config.HOSTEL_NOW else datetime.now()


def fail(error):
    return {"ok": False, "error": error}


def find_guest(guests, guest_id, room):
    """Returns (guest, None) or (None, error). Second line of defence on the room."""
    guest = next((g for g in guests if g["id"] == guest_id), None)
    if guest is None:
        return None, fail("Booking not found for this guest.")
    if guest["room"] != str(room):
        return None, fail(f"Blocked: room {room} is not booked under this guest.")
    return guest, None
