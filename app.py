from flask import Flask, render_template
from errors import register_error_handlers
from routes.main import bp as main_bp
from routes.admin import bp as admin_bp

import db
import models

app = Flask(__name__)
db.init_db(app)
register_error_handlers(app)

app.register_blueprint(main_bp)
app.register_blueprint(admin_bp)

@app.route("/")
def home():
    return render_template("index.html", db_status=db.status())


if __name__ == "__main__":
    app.run(debug=True, port=5001)
