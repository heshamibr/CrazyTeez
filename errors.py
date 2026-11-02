from flask import jsonify
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError, IntegrityError, OperationalError
from db import db

def register_error_handlers(app):
    @app.errorhandler(ValidationError)
    def handle_validation_error(e):
        return jsonify(
            error="Validation failed",
            details=e.errors(include_url=False, include_context=False, include_input=False),
        ), 422

    @app.errorhandler(IntegrityError)
    def handle_integrity_error(e):
        db.session.rollback()
        return jsonify(error="Conflict", message="Duplicate or invalid data"), 409
