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
from db import db
from models import User

LOG_FILE = "admin_changes.log"


def current_user():
    user_id = session.get("user_id")
    if user_id is None:
        return None
    user = db.session.get(User, user_id)
    if user is None:
        session.clear()
        return None
    return user


def staff_required(view):
    """Only lets admins open the page. Everyone else is sent to log in or blocked."""
    @wraps(view)
    def check(*args, **kwargs):
        user = current_user()
        if user is None:
            return redirect(url_for("login", next=request.path))  # not logged in
        if user.role != "admin":
            abort(403)  # logged in, but not staff
        return view(*args, **kwargs)
    return check


def log_change(description):
    """Adds a line to admin_changes.log with the time and who made the change."""
    user = current_user()
    who = user.email if user else "unknown"
    with open(LOG_FILE, "a", encoding="utf-8") as log:
        log.write(f"{datetime.now():%Y-%m-%d %H:%M}  {who}  {description}\n")


def recent_changes(limit=10):
    """The newest admin changes first, for the dashboard (ADM-06).

    Each one is {"when": "2026-11-13 18:40", "who": "staff1@crazyteez.ca", "what": "Logged in"}.
    """
    try:
        with open(LOG_FILE, encoding="utf-8") as log:
            lines = [line.rstrip("\n") for line in log if line.strip()]
    except FileNotFoundError:
        return []
    changes = []
    for line in reversed(lines[-limit:]):
        parts = line.split("  ", 2)  # log_change separates the three parts with two spaces
        if len(parts) == 3:
            changes.append({"when": parts[0], "who": parts[1], "what": parts[2]})
    return changes
