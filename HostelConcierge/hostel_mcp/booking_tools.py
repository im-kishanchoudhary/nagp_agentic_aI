"""Booking tools and their business rules: show the booking, check in, check out."""
from hostel_mcp.data_store import GUESTS, fail, find_guest, load, now, save


def get_my_booking(guest_id: str, room: str) -> dict:
    """Show the logged-in guest's room, check-in and checkout dates, and booking status."""
    guest, err = find_guest(load(GUESTS), guest_id, room)
    return err or {"ok": True, "booking": guest, "today": now().date().isoformat()}


def request_stay_change(guest_id: str, room: str, action: str, when: str = "", dry_run: bool = False) -> dict:
    """Check the guest in or out. action is 'check_in' or 'check_out'. when is optional, e.g. 'tomorrow 07:00'; empty means now."""
    guests = load(GUESTS)
    guest, err = find_guest(guests, guest_id, room)
    if err:
        return err
    today = now().date().isoformat()
    if action == "check_in":
        if guest["status"] != "booked":
            return fail(f"Cannot check in: booking status is '{guest['status']}'.")
        if today < guest["check_in"]:
            return fail(f"Cannot check in before the booked date {guest['check_in']}.")
    elif action == "check_out":
        if guest["status"] == "checked-out":
            return fail("Cannot check out: the guest has already checked out.")
        if guest["status"] != "checked-in":
            return fail("Cannot check out: the guest has not checked in yet.")
    else:
        return fail("action must be 'check_in' or 'check_out'.")

    label = action.replace("_", "-")
    summary = f"{label} for {guest['name']}, room {guest['room']}, {when or 'now'} (booked checkout {guest['check_out']})"
    if dry_run:
        return {"ok": True, "preview": f"Proposed: {summary}."}
    if when and when.lower() != "now":
        guest["scheduled"] = {"action": action, "when": when}
    else:
        guest["status"] = "checked-in" if action == "check_in" else "checked-out"
    save(GUESTS, guests)
    return {"ok": True, "confirmed": f"Done: {summary}.", "booking": guest}
