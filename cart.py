"""UI-04 Shopping Cart: the cart's rules. The pages that use these are in routes/cart.py.

The cart lives in the visitor's session (the signed cookie), so it works for guests too and
needs no database table. It is a list with one entry per product + colour + size:
    [{"product_id": 1, "colour": "Black", "size": "M", "quantity": 2}, ...]

Rules:
  - You can only add a colour and size that exists and still has stock.
  - At most MAX_PER_ITEM of one item, and never more than are left in stock.
  - Adding the same product, colour and size again adds to the same line.
  - Prices and stock are always read fresh from the database, never kept in the cart.
    If staff change stock after something was added, the cart fixes itself the next time
    it is opened (see get_cart).
  - Taking stock off the shelf is NOT done here. That happens at checkout (next sprint).
"""
from decimal import Decimal

from flask import session

import products

MAX_PER_ITEM = 10  # same number as max="10" on the quantity box on the product page
CENTS = Decimal("0.01")


def _items():
    """The cart as stored in the session (a copy, so changing it doesn't change the session)."""
    return [dict(item) for item in session.get("cart", [])]


def _save(items):
    session["cart"] = items  # a fresh list each time, so Flask notices the session changed


def count():
    """How many things are in the cart in total. Shown next to "Cart" in the header."""
    return sum(item.get("quantity", 0) for item in session.get("cart", []))


def available(product, colour, size):
    """How many of this colour and size can be bought right now (0 = sold out or doesn't exist)."""
    left = product["stock"].get(colour, {}).get(size, 0)
    return min(left, MAX_PER_ITEM)


def _find(items, product_id, colour, size):
    for item in items:
        if (item["product_id"], item["colour"], item["size"]) == (product_id, colour, size):
            return item
    return None


def add_item(product_id, colour, size, quantity):
    """Adds to the cart. Returns (worked, message to show the shopper)."""
    if not size:
        return False, "Please choose a size."
    product = products.get_product(product_id) if product_id is not None else None
    if product is None:
        return False, "Sorry, that product is no longer available."
    if size not in product["stock"].get(colour, {}):
        return False, "Sorry, that colour and size isn't available."
    limit = available(product, colour, size)
    if limit == 0:
        return False, f"Sorry, {colour} in size {size} is sold out."
    if quantity is None or quantity < 1:
        return False, "Please enter a quantity of 1 or more."

    items = _items()
    line = _find(items, product_id, colour, size)
    already = line["quantity"] if line else 0
    new_total = min(already + quantity, limit)
    if new_total <= already:
        return False, f"You already have the most you can buy of this item ({limit})."

    if line:
        line["quantity"] = new_total
    else:
        items.append({"product_id": product_id, "colour": colour, "size": size,
                      "quantity": new_total})
    _save(items)

    if already + quantity > limit:
        return True, f"The most you can buy of this item is {limit}, so your cart now has {limit}."
    return True, f'Added "{product["name"]}" ({colour}, {size}) to your cart.'


def update_item(product_id, colour, size, quantity):
    """Changes how many of one line are in the cart. 0 or less removes it.
    Returns (worked, message to show the shopper)."""
    items = _items()
    line = _find(items, product_id, colour, size)
    if line is None:
        return False, "That item isn't in your cart."
    if quantity is None:
        return False, "Please enter a quantity."
    if quantity < 1:
        return remove_item(product_id, colour, size)

    product = products.get_product(product_id)
    limit = available(product, colour, size) if product else 0
    if limit == 0:
        return remove_item(product_id, colour, size, message="That item is no longer available, so it was removed.")
    line["quantity"] = min(quantity, limit)
    _save(items)
    if quantity > limit:
        return True, f"The most you can buy of this item is {limit}, so the quantity was set to {limit}."
    return True, "Cart updated."


def remove_item(product_id, colour, size, message="Item removed from your cart."):
    """Takes one line out of the cart."""
    items = _items()
    kept = [i for i in items if (i["product_id"], i["colour"], i["size"]) != (product_id, colour, size)]
    if len(kept) == len(items):
        return False, "That item isn't in your cart."
    _save(kept)
    return True, message


def get_cart():
    """Everything the cart page needs. Returns (lines, subtotal, notices).

    lines:   one dict per item: product_id, name, colour, size, quantity, unit_price,
             line_total (Decimal), image ({"url", "alt"} or None), max_quantity
    notices: messages about anything that changed since it was added (sold out, less stock)

    Prices and stock come from the database each time. Lines that can't be bought any more
    are dropped and quantities are lowered to what is left, so the shopper never sees (or later
    pays for) something that isn't there.
    """
    lines, notices, kept = [], [], []
    product_cache = {}

    for item in _items():
        pid, colour, size, quantity = item["product_id"], item["colour"], item["size"], item["quantity"]
        if pid not in product_cache:
            product_cache[pid] = products.get_product(pid)
        product = product_cache[pid]

        if product is None:
            notices.append("An item in your cart is no longer sold, so it was removed.")
            continue
        limit = available(product, colour, size)
        label = f'"{product["name"]}" ({colour}, {size})'
        if limit == 0:
            notices.append(f"{label} is no longer available, so it was removed from your cart.")
            continue
        if quantity > limit:
            notices.append(f"Only {limit} of {label} left, so the quantity was lowered to {limit}.")
            quantity = limit

        kept.append({"product_id": pid, "colour": colour, "size": size, "quantity": quantity})
        unit_price = Decimal(str(product["price"])).quantize(CENTS)
        lines.append({
            "product_id": pid,
            "name": product["name"],
            "colour": colour,
            "size": size,
            "quantity": quantity,
            "unit_price": unit_price,
            "line_total": unit_price * quantity,
            "image": product["images"][0] if product["images"] else None,
            "max_quantity": limit,
        })

    if kept != [{k: i[k] for k in ("product_id", "colour", "size", "quantity")} for i in _items()]:
        _save(kept)  # something changed, so store the corrected cart

    subtotal = sum((line["line_total"] for line in lines), Decimal("0.00"))
    return lines, subtotal, notices
