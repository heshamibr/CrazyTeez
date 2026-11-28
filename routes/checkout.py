"""CO-01 Safe Checkout: the checkout pages. The Stripe part is in checkout.py (top folder).

    POST /checkout           Checkout button on the cart page: sends the customer to Stripe
    GET  /checkout/success   Stripe sends them here after paying
    GET  /checkout/cancel    Stripe sends them here if they go back without paying

Only logged-in customers can check out (every order belongs to an account).
"""
from flask import Blueprint, flash, redirect, url_for

import auth
import checkout

bp = Blueprint("checkout", __name__)


@bp.post("/checkout")
def start():
    user = auth.current_user()
    if user is None:
        # Log in first, then come back to the cart (the cart is kept when logging in)
        return redirect(url_for("login", next=url_for("cart.view_cart")))

    link, problems = checkout.start_payment(
        user,
        success_url=url_for("checkout.success", _external=True),
        cancel_url=url_for("checkout.cancel", _external=True),
    )
    if link is None:
        for problem in problems:
            flash(problem, "error")
        return redirect(url_for("cart.view_cart"))
    return redirect(link, code=303)


@bp.get("/checkout/success")
def success():
    # Next step: check with Stripe that it was paid, save the order, lower stock, empty the cart.
    flash("Payment received. Saving the order is not built yet.", "success")
    return redirect(url_for("cart.view_cart"))


@bp.get("/checkout/cancel")
def cancel():
    flash("Payment cancelled. Nothing was charged and your cart is unchanged.", "error")
    return redirect(url_for("cart.view_cart"))
