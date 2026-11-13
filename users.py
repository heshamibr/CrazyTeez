"""User accounts (ADM-06). Two roles: "customer" and "admin".

Passwords are stored hashed, never as plain text (NFR-1).
Until the users table is in the database, these sample accounts are used:
    staff1@crazyteez.ca    / staff123      (admin)
    customer@crazyteez.ca  / customer123   (customer)
"""
from datetime import datetime, timedelta, timezone

from werkzeug.security import check_password_hash, generate_password_hash
from db import db 
from models import User
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

SAMPLE_USERS = [
    {
        "name": "staff1",
        "email": "staff1@crazyteez.ca",
        "role": "admin",
        "password_hash": "scrypt:32768:8:1$pRlEi1z3SzPpPlPn$40d09f08d2178702a90791023beb0ea38c6ab76abe3145c895ad62b9bf2d47074623b1f511b02d506fb93d12302f64baef38d1cd40394f0c0d1f5ce310cff537",
    },
    {
        "name": "Sam",
        "email": "customer@crazyteez.ca",
        "role": "customer",
        "password_hash": "scrypt:32768:8:1$2dBkY93O8VbtZP9F$6a207fd3690567d45d0e8df2c89224b1ff515c8880250e2b0bec7a44964cc58a1278e448aa19354460aa0b7fd65c33fdde2d281da0de1f9fd3c4d5be6eaf92d7",
    },
]


# UI-07 Log In / Log Out: after 5 wrong passwords in a row, the account is locked for 15 minutes.
MAX_FAILED_LOGINS = 5
LOCKOUT_MINUTES = 15

WRONG_DETAILS = "Wrong email or password."  # same message for a wrong email or a wrong password
LOCKED = "Too many wrong passwords. For your security, this account is locked for {minutes} minutes."


def _now():
    return datetime.now(timezone.utc)


def _minutes_left(user):
    """Minutes until the lock ends (rounded up), or 0 if the account isn't locked."""
    locked_until = user.locked_until
    if locked_until is None:
        return 0
    if locked_until.tzinfo is None:  # some databases hand times back without a time zone
        locked_until = locked_until.replace(tzinfo=timezone.utc)
    seconds = (locked_until - _now()).total_seconds()
    return max(0, -(-int(seconds) // 60))


def try_login(email, password):
    """Checks a login attempt (UI-07). Returns (user, None) if it worked, or (None, error message).

    - Wrong email or wrong password: one general message, so nobody can tell which emails have accounts.
    - 5 wrong passwords in a row: the account is locked for 15 minutes, even for the right password.
    - A successful login resets the count.
    """
    email = (email or "").strip().lower()
    if not email or not password:
        return None, "Please enter your email and password."

    user = db.session.scalar(select(User).where(User.email == email))
    if user is None:
        return None, WRONG_DETAILS

    minutes = _minutes_left(user)
    if minutes:
        return None, LOCKED.format(minutes=minutes)

    if user.check_password(password):
        user.failed_logins = 0
        user.locked_until = None
        db.session.commit()
        return user, None

    user.failed_logins = (user.failed_logins or 0) + 1
    if user.failed_logins >= MAX_FAILED_LOGINS:
        user.failed_logins = 0
        user.locked_until = _now() + timedelta(minutes=LOCKOUT_MINUTES)
        db.session.commit()
        return None, LOCKED.format(minutes=LOCKOUT_MINUTES)
    db.session.commit()
    return None, WRONG_DETAILS


def check_login(email, password):
    """The user with this email and password, or None if either is wrong (also None while locked)."""
    user, _error = try_login(email, password)
    return user

def check_user(user_id):
    """The user with this id, or None."""
    if user_id is None:
        return None
    return db.session.get(User, user_id)

def create_user(name:str, email:str, password: str, role: str = "customer"):
    email = email.strip().lower()
    if not name or not email or not password:
        raise ValueError("email and password are required")

    if len(password) < 8:
        raise ValueError("password must be at least 8 characters")

    existing_user = db.session.scalar(select(User).where(User.email == email))
    if existing_user:
        raise ValueError("An account with this email already exists")

    passwordhash = generate_password_hash(
        password,
        method="scrypt"
    )
    user = User(name=name, email=email, password_hash=passwordhash, role=role)
    try:
        db.session.add(user)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        raise
