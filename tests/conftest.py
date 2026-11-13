"""Shared test setup. Tests use a throwaway SQLite file, never the team's Supabase database.

Run from the project folder with:  python -m pytest -v
"""
import os
import sys
import tempfile

import pytest

# Must be set before app.py is imported: db.py reads SUPABASE_URL when the app starts
_db_file = os.path.join(tempfile.mkdtemp(), "test.sqlite")
os.environ["SUPABASE_URL"] = "sqlite:///" + _db_file
os.environ.setdefault("SECRET_KEY", "test-secret")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app as flask_app  # noqa: E402
import auth  # noqa: E402
import users  # noqa: E402
from db import db  # noqa: E402

CUSTOMER = ("Sam Customer", "customer@crazyteez.ca", "customer123")
OTHER = ("Alex Other", "alex@example.com", "alexpass123")
STAFF = ("staff1", "staff1@crazyteez.ca", "staff1234")


@pytest.fixture
def app(tmp_path, monkeypatch):
    flask_app.config.update(TESTING=True)
    monkeypatch.setattr(auth, "LOG_FILE", str(tmp_path / "admin_changes.log"))
    with flask_app.app_context():
        db.drop_all()
        db.create_all()
        users.create_user(*CUSTOMER)
        users.create_user(*OTHER)
        users.create_user(*STAFF, role="admin")
    yield flask_app
    with flask_app.app_context():
        db.session.remove()


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, email, password, follow=True):
    return client.post("/login", data={"email": email, "password": password},
                       follow_redirects=follow)
