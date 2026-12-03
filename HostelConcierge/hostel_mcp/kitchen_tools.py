"""Kitchen tools and their business rules: menu, opening hours, stock, room orders."""
import uuid

from pydantic import BaseModel

from hostel_mcp.data_store import GUESTS, HOURS, MENU, ORDERS, fail, find_guest, load, now, save

MAX_QTY_PER_ITEM = 5


class OrderItem(BaseModel):
    name: str
    qty: int = 1


def kitchen_status():
    time_now = now().strftime("%H:%M")
    hours = load(HOURS)
    meal = next((m for m, h in hours.items() if h["open"] <= time_now < h["close"]), None)
    upcoming = sorted((h["open"], m) for m, h in hours.items() if h["open"] > time_now)
    nxt = f"{upcoming[0][1]} at {upcoming[0][0]}" if upcoming else f"breakfast tomorrow at {hours['breakfast']['open']}"
    return {"time_now": time_now, "open_now": meal is not None, "current_meal": meal, "next_opening": None if meal else nxt, "hours": hours}


def get_kitchen_info() -> dict:
    """Show the menu with prices, allergens and stock, plus whether the kitchen is open right now and its hours."""
    menu = [{**m, "available": m["stock"] > 0} for m in load(MENU)]
    return {"ok": True, **kitchen_status(), "menu": menu}


def _find_dish(menu, wanted):
    # Models sometimes send snake_case names like "veg_sandwich"
    wanted = wanted.strip().lower().replace("_", " ")
    return next((m for m in menu if wanted in (m["id"].lower(), m["name"].lower())), None) \
        or next((m for m in menu if wanted in m["name"].lower()), None)


def place_order(guest_id: str, room: str, items: list[OrderItem], dry_run: bool = False) -> dict:
    """Place a food order delivered to the guest's room. items is a list of {name, qty}; name may be the menu name or id."""
    guest, err = find_guest(load(GUESTS), guest_id, room)
    if err:
        return err
    if guest["status"] != "checked-in":
        return fail("Orders are only for guests who are checked in.")
    status = kitchen_status()
    if not status["open_now"]:
        return fail(f"The kitchen is closed right now ({status['time_now']}). Next opening: {status['next_opening']}.")
    if not items:
        return fail("No items given. Ask the guest what to order.")

    menu = load(MENU)
    lines, total = [], 0
    for item in items:
        dish = _find_dish(menu, item.name)
        if dish is None:
            return fail(f"'{item.name}' is not on the menu.")
        if not 1 <= item.qty <= MAX_QTY_PER_ITEM:
            return fail(f"Quantity for {dish['name']} must be 1 to {MAX_QTY_PER_ITEM}.")
        if dish["stock"] < item.qty:
            return fail(f"{dish['name']} is out of stock (only {dish['stock']} left).")
        dish["stock"] -= item.qty
        total += dish["price"] * item.qty
        allergens = f" [allergens: {', '.join(dish['allergens'])}]" if dish["allergens"] else ""
        lines.append(f"{item.qty} x {dish['name']}{allergens}")

    summary = f"{'; '.join(lines)} to room {guest['room']}, total Rs {total}"
    if dry_run:
        return {"ok": True, "preview": f"Proposed order: {summary}."}
    order = {"order_id": f"ORD-{uuid.uuid4().hex[:6].upper()}", "guest_id": guest_id, "room": guest["room"],
             "items": lines, "total": total, "placed_at": now().isoformat(timespec="minutes")}
    orders = load(ORDERS)
    orders.append(order)
    save(ORDERS, orders)
    save(MENU, menu)
    return {"ok": True, "confirmed": f"Order {order['order_id']} placed: {summary}."}
