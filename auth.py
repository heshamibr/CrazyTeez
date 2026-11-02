"""ADM-06 Staff Login & Permission: who is logged in, and keeping non-staff out of admin pages.

Protect an admin page by putting @staff_required under its @app.route:
    @app.route("/admin/products")
    @staff_required
    def admin_products():
        ...

Log an admin change (ADM-01, ADM-03) with who made it:
    log_change("Changed price of product 5 to $24.99")
"""
from datetime import datetime
from functools import wraps

from flask import abort, redirect, request, session, url_for

LOG_FILE = "admin_changes.log"


def current_user():
    """{"name", "email", "role"} of whoever is logged in, or None."""
    return session.get("user")


def staff_required(view):
    """Only lets admins open the page. Everyone else is sent to log in or blocked."""
    @wraps(view)
    def check(*args, **kwargs):
        user = current_user()
        if user is None:
            return redirect(url_for("login", next=request.path))  # not logged in
        if user["role"] != "admin":
            abort(403)  # logged in, but not staff
        return view(*args, **kwargs)
    return check


def log_change(description):
    """Adds a line to admin_changes.log with the time and who made the change."""
    user = current_user()
    who = user["email"] if user else "unknown"
    with open(LOG_FILE, "a") as log:
        log.write(f"{datetime.now():%Y-%m-%d %H:%M}  {who}  {description}\n")
