"""UI-04 Shopping Cart: the cart pages. The rules are in cart.py (top folder).

    GET  /cart          the cart page
    POST /cart/add      "Add to Cart" on the product page
    POST /cart/update   change one line's quantity
    POST /cart/remove   take one line out

Nobody has to be logged in to use the cart.
"""
from flask import Blueprint, flash, redirect, render_template, request, url_for

import cart

bp = Blueprint("cart", __name__)


def _whole_number(text):
    """"3" -> 3. Anything that isn't a whole number -> None."""
    try:
        return int(text)
    except (TypeError, ValueError):
        return None


def _line_from_form():
    """The product, colour and size a cart button was pressed for."""
    return (_whole_number(request.form.get("product_id")),
            request.form.get("colour", ""),
            request.form.get("size", ""))


@bp.get("/cart")
def view_cart():
    lines, subtotal, notices = cart.get_cart()
    return render_template("cart.html", lines=lines, subtotal=subtotal, notices=notices)


@bp.post("/cart/add")
def add():
    product_id, colour, size = _line_from_form()
    worked, message = cart.add_item(product_id, colour, size, _whole_number(request.form.get("quantity")))
    flash(message, "success" if worked else "error")
    if worked:
        return redirect(url_for("cart.view_cart"))
    # Didn't work (no size picked, sold out, ...): back to the product page to try again
    if product_id is None:
        return redirect(url_for("browse"))
    return redirect(url_for("product_details", product_id=product_id, colour=colour or None))


@bp.post("/cart/update")
def update():
    product_id, colour, size = _line_from_form()
    worked, message = cart.update_item(product_id, colour, size, _whole_number(request.form.get("quantity")))
    flash(message, "success" if worked else "error")
    return redirect(url_for("cart.view_cart"))


@bp.post("/cart/remove")
def remove():
    product_id, colour, size = _line_from_form()
    worked, message = cart.remove_item(product_id, colour, size)
    flash(message, "success" if worked else "error")
    return redirect(url_for("cart.view_cart"))
