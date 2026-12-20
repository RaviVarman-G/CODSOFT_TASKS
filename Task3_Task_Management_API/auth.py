"""Token authentication.

Login returns a signed, expiring token. Protected routes require the header
    Authorization: Bearer <token>
and are wrapped with @login_required, which loads the user into g.current_user.
"""
from functools import wraps

from flask import current_app, g, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from errors import APIError
from extensions import db
from models import User


def _serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="auth-token")


def create_token(user):
    return _serializer().dumps({"uid": user.id})


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        scheme, _, token = request.headers.get("Authorization", "").partition(" ")
        if scheme.lower() != "bearer" or not token:
            raise APIError(401, "Missing or malformed Authorization header. "
                                "Use: Authorization: Bearer <token>.")
        try:
            data = _serializer().loads(token, max_age=current_app.config["TOKEN_MAX_AGE"])
        except SignatureExpired:
            raise APIError(401, "Token has expired. Please log in again.")
        except BadSignature:
            raise APIError(401, "Invalid token.")
        user = db.session.get(User, data.get("uid"))
        if user is None:
            raise APIError(401, "Invalid token.")
        g.current_user = user
        return view(*args, **kwargs)
    return wrapper
