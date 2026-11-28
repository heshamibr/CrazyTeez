"""CO-01 Safe Checkout: the checkout pages. The Stripe part is in checkout.py (top folder).

    POST /checkout           Checkout button on the cart page: sends the customer to Stripe
    GET  /checkout/success   Stripe sends them here after paying
    GET  /checkout/cancel    Stripe sends them here if they go back without paying

Only logged-in customers can check out (every order belongs to an account).
"""
from flask import Blueprint, flash, redirect, render_template, request, session, url_for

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
    user = auth.current_user()
    if user is None:
        # Logged out while paying (e.g. idle too long): log in, then come straight back here
        return redirect(url_for("login", next=request.full_path))

    order, problem = checkout.save_paid_order(user, request.args.get("session_id", ""))
    if order is None:
        flash(problem, "error")
        return redirect(url_for("cart.view_cart"))

    session["cart"] = []  # bought, so the cart is emptied
    return render_template("order_confirmation.html", order=order)


@bp.get("/checkout/cancel")
def cancel():
    flash("Payment cancelled. Nothing was charged and your cart is unchanged.", "error")
    return redirect(url_for("cart.view_cart"))
