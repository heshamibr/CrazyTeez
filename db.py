import os
from dotenv import load_dotenv
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from sqlalchemy import text

load_dotenv()

db = SQLAlchemy()
migrate = Migrate()


def init_db(app):
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ["SUPABASE_URL"]
    db.init_app(app)
    migrate.init_app(app, db)


def status():
    try:
        db.session.execute(text("select 1"))
        return {"ok": True, "message": "Connected to Supabase"}
    except Exception:
        return {"ok": False, "message": "Database connection failed"}