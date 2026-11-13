"""UI-07 Log In / Log Out (Areel), plus the ADM-06 change log. Run with:  python -m pytest -v

UI-07 acceptance criteria (G1-Product Backlog):
  1. Correct email and password logs in.
  2. Wrong details show one general error.
  3. Log out ends the session.
  Conversation: lock login for 15 minutes after 5 failed tries.
"""
from datetime import datetime, timedelta, timezone

from conftest import CUSTOMER, OTHER, STAFF, login
from db import db
from models import User
from sqlalchemy import select

_, EMAIL, PASSWORD = CUSTOMER
WRONG = b"Wrong email or password."
LOCKED = b"this account is locked for 15 minutes"


def get_user(app, email):
    with app.app_context():
        return db.session.scalar(select(User).where(User.email == email))


# ---- 1. Correct email and password logs in ----
def test_login_page_has_labelled_fields(client):
    r = client.get("/login")
    assert r.status_code == 200
    assert b'<label for="email">' in r.data and b'<label for="password">' in r.data


def test_correct_login_signs_customer_in(client):
    r = login(client, EMAIL, PASSWORD)
    assert b"Signed in: Sam Customer" in r.data
    assert client.get("/account").status_code == 200


def test_email_is_not_case_sensitive(client):
    assert b"Signed in: Sam Customer" in login(client, "  CUSTOMER@CrazyTeez.ca ", PASSWORD).data


def test_login_returns_to_page_customer_wanted(client):
    r = client.get("/account")
    assert r.status_code == 302 and "/login?next=/account" in r.headers["Location"]
    r = client.post("/login?next=/account", data={"email": EMAIL, "password": PASSWORD})
    assert r.headers["Location"].endswith("/account")


def test_login_never_redirects_to_another_site(client):
    r = client.post("/login?next=//evil.com", data={"email": EMAIL, "password": PASSWORD})
    assert "evil.com" not in r.headers["Location"]


def test_new_account_from_sign_up_can_log_in(client):
    # Works with Humza's UI-05 Account Creation
    client.post("/register", data={"name": "New Person", "email": "new@example.com",
                                   "password": "newpass123", "confirm_password": "newpass123"})
    assert b"Signed in: New Person" in login(client, "new@example.com", "newpass123").data


def test_account_page_shows_the_logged_in_customer(client):
    # Bug fix: My Account used to show the first account in the database to everyone
    login(client, OTHER[1], OTHER[2])
    page = client.get("/account").data
    assert b"alex@example.com" in page and b"customer@crazyteez.ca" not in page


# ---- 2. Wrong details show one general error ----
def test_wrong_password_shows_general_error(client):
    r = login(client, EMAIL, "wrong-password")
    assert WRONG in r.data
    assert client.get("/account").status_code == 302  # not logged in


def test_unknown_email_shows_the_same_error(client):
    assert WRONG in login(client, "nobody@example.com", PASSWORD).data


def test_empty_fields_show_an_error(client):
    assert b"Please enter your email and password." in login(client, "", "").data


# ---- 3. Log out ends the session ----
def test_logout_ends_session(client):
    login(client, EMAIL, PASSWORD)
    r = client.post("/logout", follow_redirects=True)
    assert b"You have been logged out." in r.data
    assert b"Signed in:" not in r.data
    assert client.get("/account").status_code == 302


def test_session_ends_after_30_minutes_without_activity(app, client):
    assert app.permanent_session_lifetime == timedelta(minutes=30)
    r = login(client, EMAIL, PASSWORD, follow=False)
    cookie = r.headers["Set-Cookie"]
    assert "Expires=" in cookie  # the login cookie expires, it isn't kept forever


# ---- Lockout: 15 minutes after 5 wrong passwords ----
def test_four_wrong_passwords_do_not_lock(client):
    for _ in range(4):
        assert WRONG in login(client, EMAIL, "wrong").data
    assert b"Signed in: Sam Customer" in login(client, EMAIL, PASSWORD).data


def test_fifth_wrong_password_locks_account(client):
    for _ in range(4):
        login(client, EMAIL, "wrong")
    assert LOCKED in login(client, EMAIL, "wrong").data


def test_locked_account_refuses_the_right_password(client):
    for _ in range(5):
        login(client, EMAIL, "wrong")
    r = login(client, EMAIL, PASSWORD)
    assert b"is locked for 15 minutes" in r.data
    assert client.get("/account").status_code == 302


def test_lock_only_affects_that_account(client):
    for _ in range(5):
        login(client, EMAIL, "wrong")
    assert b"Signed in: Alex Other" in login(client, OTHER[1], OTHER[2]).data


def test_account_unlocks_after_15_minutes(app, client):
    for _ in range(5):
        login(client, EMAIL, "wrong")
    with app.app_context():  # pretend the 15 minutes have passed
        user = db.session.scalar(select(User).where(User.email == EMAIL))
        user.locked_until = datetime.now(timezone.utc) - timedelta(seconds=1)
        db.session.commit()
    assert b"Signed in: Sam Customer" in login(client, EMAIL, PASSWORD).data


def test_successful_login_resets_wrong_password_count(app, client):
    for _ in range(4):
        login(client, EMAIL, "wrong")
    login(client, EMAIL, PASSWORD)
    client.post("/logout")
    assert get_user(app, EMAIL).failed_logins == 0
    for _ in range(4):
        assert WRONG in login(client, EMAIL, "wrong").data  # count started over, so no lock


def test_password_is_stored_hashed(app):
    user = get_user(app, EMAIL)
    assert user.password_hash != PASSWORD and user.password_hash.startswith("scrypt:")


# ---- ADM-06: staff logins and admin changes are logged with who made them ----
def test_staff_login_goes_to_dashboard(client):
    assert b"Admin Dashboard" in login(client, STAFF[1], STAFF[2]).data


def test_customer_is_blocked_from_admin_pages(client):
    login(client, EMAIL, PASSWORD)
    assert client.get("/admin").status_code == 403


def test_dashboard_shows_admin_changes_with_who_made_them(client):
    login(client, STAFF[1], STAFF[2])
    client.post("/logout")
    page = login(client, STAFF[1], STAFF[2]).data
    assert b"Recent Admin Changes" in page
    assert b"staff1@crazyteez.ca" in page
    assert b"Logged out" in page and b"Logged in" in page
