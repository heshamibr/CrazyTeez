"""CO-01 Safe Checkout: talking to Stripe. The pages that use this are in routes/checkout.py.

How a payment works (Stripe test mode: fake card 4242 4242 4242 4242, no real money):
  1. A logged-in customer presses Checkout on the cart page.
  2. start_payment() asks Stripe to make a payment page for exactly what is in the cart,
     and the customer is sent there. They type their card and shipping address on
     Stripe's own page, so card details never reach our server.
  3. Stripe sends them back to /checkout/success (paid) or /checkout/cancel (gave up).

Needs STRIPE_SECRET_KEY in .env (Stripe dashboard > Developers > API keys, the sk_test_ one).
"""
import os

import stripe
from flask import current_app

import cart

CURRENCY = "cad"
SHIP_TO_COUNTRIES = ["CA"]  # the store only ships in Canada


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
