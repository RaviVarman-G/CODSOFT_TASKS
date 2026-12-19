"""Uniform error handling: every error returns the same JSON shape.

    {"error": {"code": 404, "message": "...", "details": {...}}}
"""
from flask import jsonify
from sqlalchemy.exc import IntegrityError
from werkzeug.exceptions import HTTPException

from extensions import db


class APIError(Exception):
    def __init__(self, status_code, message, details=None):
        super().__init__(message)
        self.status_code = status_code
        self.message = message
        self.details = details


def _response(status_code, message, details=None):
    body = {"error": {"code": status_code, "message": message}}
    if details:
        body["error"]["details"] = details
    return jsonify(body), status_code


def register_error_handlers(app):
    @app.errorhandler(APIError)
    def handle_api_error(err):
        return _response(err.status_code, err.message, err.details)

    @app.errorhandler(IntegrityError)
    def handle_integrity_error(_err):
        db.session.rollback()
        return _response(409, "Operation conflicts with existing data.")

    @app.errorhandler(HTTPException)
    def handle_http_error(err):
        return _response(err.code, err.description)

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        app.logger.exception(err)
        db.session.rollback()
        return _response(500, "Internal server error.")
