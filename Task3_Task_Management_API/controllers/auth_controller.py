"""Business logic for registration and login. Returns (body, status_code)."""
from werkzeug.security import check_password_hash, generate_password_hash

from auth import create_token
from errors import APIError
from extensions import db
from models import User
from validators import LOGIN_RULES, REGISTER_RULES, validate_payload


def register(data):
    data = validate_payload(data, REGISTER_RULES)
    if User.query.filter_by(email=data["email"]).first():
        raise APIError(409, "An account with this email already exists.")
    user = User(name=data["name"], email=data["email"],
                password_hash=generate_password_hash(data["password"]))
    db.session.add(user)
    db.session.commit()
    return {"user": user.to_dict(), "token": create_token(user)}, 201


def login(data):
    data = validate_payload(data, LOGIN_RULES)
    user = User.query.filter_by(email=data["email"]).first()
    # Same message for unknown email and wrong password (don't reveal which).
    if user is None or not check_password_hash(user.password_hash, data["password"]):
        raise APIError(401, "Invalid email or password.")
    return {"user": user.to_dict(), "token": create_token(user)}, 200
