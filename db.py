"""Shared database connection. Everyone imports this instead of writing their own.

The connection string goes in a file called .env (never commit .env, it has the password):
    DATABASE_URL=postgresql://user:password@host:5432/dbname

Always pass values with %s. Never paste them into the SQL string yourself:
    db.query_all("SELECT * FROM products WHERE price < %s", (30,))       # good
    db.query_all(f"SELECT * FROM products WHERE price < {max_price}")    # NO (SQL injection)
"""
import os

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

load_dotenv()  # reads .env
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()


def get_connection():
    # dict_row: each row comes back as a dict, e.g. {"id": 1, "name": "Spiral Tee"}
    # prepare_threshold=None: keeps Supabase's connection pooler happy
    return psycopg.connect(DATABASE_URL, row_factory=dict_row, prepare_threshold=None)


def query_all(sql, params=()):
    """Run a SELECT and get back a list of rows."""
    with get_connection() as conn:
        return conn.execute(sql, params).fetchall()


def query_one(sql, params=()):
    """Run a SELECT and get back the first row, or None if there isn't one."""
    with get_connection() as conn:
        return conn.execute(sql, params).fetchone()


def execute(sql, params=()):
    """Run an INSERT, UPDATE or DELETE. Saves automatically."""
    with get_connection() as conn:
        conn.execute(sql, params)


def status():
    """'not set', 'connected', or the error message. Shown on the home page."""
    if not DATABASE_URL:
        return "not set"
    try:
        query_one("SELECT 1")
        return "connected"
    except Exception as error:
        return f"error: {error}"
