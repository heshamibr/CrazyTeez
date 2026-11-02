"""User accounts (ADM-06). Two roles: "customer" and "admin".

Passwords are stored hashed, never as plain text (NFR-1).
Until the users table is in the database, these sample accounts are used:
    staff1@crazyteez.ca    / staff123      (admin)
    customer@crazyteez.ca  / customer123   (customer)
"""
from werkzeug.security import check_password_hash
from db import db 
from models import User
from sqlalchemy import select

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


def check_login(email, password):
    """The user with this email and password, or None if either is wrong."""
    email = email.strip().lower()
    user = db.session.scalar(select(User).where(User.email == email))
    if user and user.check_password(password):
        return user
    return None
