from flask import Blueprint, render_template

import db

bp = Blueprint("main", __name__)


@bp.route("/")
def home():
    return render_template("index.html", db_status=db.status())