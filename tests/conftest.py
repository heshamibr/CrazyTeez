import os
import sys
import tempfile

import pytest

_db_file = os.path.join(tempfile.mkdtemp(), "test.sqlite")
os.environ["SUPABASE_URL"] = "sqlite:///" + _db_file
os.environ.setdefault("SECRET_KEY", "test-secret")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app as flask_app
import auth
import users
from db import db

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
