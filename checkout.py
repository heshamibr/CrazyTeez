"""CO-01 Safe Checkout: talking to Stripe. The pages that use this are in routes/checkout.py.

How a payment works (Stripe test mode: fake card 4242 4242 4242 4242, no real money):
  1. A logged-in customer presses Checkout on the cart page.
  2. start_payment() asks Stripe to make a payment page for exactly what is in the cart,
     and the customer is sent there. They type their card and shipping address on
     Stripe's own page, so card details never reach our server.
  3. Stripe sends them back to /checkout/success (paid) or /checkout/cancel (gave up).
  4. On /checkout/success, save_paid_order() asks Stripe whether that payment really was
     paid by this customer, and only then saves the order and lowers the stock.
     Cancelling saves nothing and lowers nothing.

Needs STRIPE_SECRET_KEY in .env (Stripe dashboard > Developers > API keys, the sk_test_ one).
"""
import os
from decimal import Decimal

import stripe
from flask import current_app
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

import cart
from db import db
from models import OrderItems, Orders, ProductStock

CURRENCY = "cad"
SHIP_TO_COUNTRIES = ["CA"]  # the store only ships in Canada
COUNTRY_NAMES = {"CA": "Canada"}


def _connect():
    key = os.getenv("STRIPE_SECRET_KEY")
    if not key:
        raise RuntimeError("STRIPE_SECRET_KEY is missing from .env")
    stripe.api_key = key


def start_payment(user, success_url, cancel_url):
    """Makes a Stripe payment page for the cart.

    Returns (link to Stripe's page, []) when it worked,
    or (None, [messages for the shopper]) when it didn't.
    """
    # Prices and stock are read fresh from the database here (see cart.get_cart).
    lines, _subtotal, notices = cart.get_cart()
    if notices:
        # Something sold out or went down since it was added: let them see the new cart first.
        return None, notices + ["Please check your cart and press Checkout again."]
    if not lines:
        return None, ["Your cart is empty."]

    line_items = []
    for line in lines:
        line_items.append({
            "quantity": line["quantity"],
            "price_data": {
                "currency": CURRENCY,
                "unit_amount": int(line["unit_price"] * 100),  # Stripe counts in cents
                "product_data": {
                    "name": f'{line["name"]} ({line["colour"]}, {line["size"]})',
                    # Kept with the payment so the order can be saved from what was paid for
                    "metadata": {
                        "product_id": str(line["product_id"]),
                        "colour": line["colour"],
                        "size": line["size"],
                    },
                },
            },
        })

    try:
        _connect()
        payment_page = stripe.checkout.Session.create(
            mode="payment",
            allowed_payment_method_types=["card"],  # card only: no Klarna, WeChat Pay, ... on Stripe's page
            wallet_options={"link": {"display": "never"}},  # and no "Link" (Stripe's saved-card login)
            line_items=line_items,
            customer_email=user.email,
            client_reference_id=str(user.id),  # who is paying, checked again when they come back
            shipping_address_collection={"allowed_countries": SHIP_TO_COUNTRIES},
            success_url=success_url + "?session_id={CHECKOUT_SESSION_ID}",  # Stripe fills in the ID
            cancel_url=cancel_url,
        )
    except (stripe.StripeError, RuntimeError) as error:
        current_app.logger.error("Checkout could not start: %s", error)  # shows in the server window
        return None, ["Sorry, the payment page could not be opened. Please try again."]

    return payment_page.url, []


def save_paid_order(user, session_id):
    """Saves the order for a finished Stripe payment and lowers the stock.

    session_id is Stripe's ID for the payment (cs_test_...), which Stripe puts in the link
    back to /checkout/success.
    Returns (the order, None) when it worked, or (None, message for the shopper) when it didn't.
    Safe to call twice for the same payment (e.g. the Thanks page is refreshed): the second
    time it returns the order saved the first time, and nothing is saved or lowered again.
    """
    if not session_id.startswith("cs_"):
        return None, "That payment link isn't valid, so no order was made."

    # Already saved? (refresh, or the back button)
    order = db.session.scalar(select(Orders).where(Orders.stripe_session_id == session_id))
    if order is not None:
        if order.user_id != user.id:
            return None, "That order belongs to a different account."
        return order, None

    # Never trust the link alone: ask Stripe what really happened with this payment.
    try:
        _connect()
        payment = stripe.checkout.Session.retrieve(session_id)
        paid_items = list(payment.list_line_items(limit=100, expand=["data.price.product"]).auto_paging_iter())
    except stripe.InvalidRequestError:
        return None, "That payment link isn't valid, so no order was made."  # Stripe has no such payment
    except (stripe.StripeError, RuntimeError) as error:
        current_app.logger.error("Could not check payment %s: %s", session_id, error)
        return None, "We couldn't check your payment with Stripe. Please refresh this page in a moment."

    if payment.payment_status != "paid":
        return None, "This payment hasn't gone through, so no order was made."
    if payment.client_reference_id != str(user.id):
        return None, "That payment was made from a different account."

    address = payment.collected_information.shipping_details.address
    order = Orders(
        user_id=user.id,
        status="Confirmed",
        total=Decimal(payment.amount_total) / 100,  # what Stripe actually charged, in dollars
        shipping_address=", ".join(part for part in (address.line1, address.line2) if part),
        shipping_city=f"{address.city}, {address.state}" if address.state else address.city,  # e.g. "Waterloo, ON"
        shipping_postal_code=address.postal_code,
        shipping_country=COUNTRY_NAMES.get(address.country, address.country),
        stripe_session_id=session_id,
    )
    db.session.add(order)

    # The items come from what Stripe says was paid for, not from the cart.
    # no_autoflush: nothing is written until the commit below, so a duplicate is caught there.
    with db.session.no_autoflush:
        for paid in paid_items:
            info = paid.price.product.metadata  # product_id, colour, size (set in start_payment)
            product_id, colour, size = int(info["product_id"]), info["colour"], info["size"]
            order.order_items.append(OrderItems(
                product_id=product_id, colour=colour, size=size,
                quantity=paid.quantity,
                unit_price=Decimal(paid.price.unit_amount) / 100,
            ))

            # ADM-03: stock drops when an order is paid. FOR UPDATE locks the row until the
            # save finishes, so two customers paying at the same moment can't both use the same stock.
            stock = db.session.scalar(
                select(ProductStock)
                .where(ProductStock.product_id == product_id,
                       ProductStock.colour == colour,
                       ProductStock.size == size)
                .with_for_update()
            )
            if stock is None or stock.quantity < paid.quantity:
                current_app.logger.warning(
                    "Order for payment %s sold more of product %s (%s, %s) than was in stock",
                    session_id, product_id, colour, size)
            if stock is not None:
                stock.quantity = max(stock.quantity - paid.quantity, 0)

    try:
        db.session.commit()
    except IntegrityError:
        # The same payment was saved by another request a split second earlier
        # (the unique rule on orders.stripe_session_id stopped a second copy).
        db.session.rollback()
        order = db.session.scalar(select(Orders).where(Orders.stripe_session_id == session_id))
        if order is None or order.user_id != user.id:
            raise
    return order, None
