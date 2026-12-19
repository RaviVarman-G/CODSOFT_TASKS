"""Register / login endpoints."""
from flask import Blueprint, g, jsonify
from werkzeug.security import check_password_hash, generate_password_hash

from auth import create_token, login_required
from errors import APIError
from extensions import db
from helpers import get_json
from models import User
from validators import LOGIN_RULES, REGISTER_RULES, validate_payload

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@bp.post("/register")
def register():
    data = validate_payload(get_json(), REGISTER_RULES)
    if User.query.filter_by(email=data["email"]).first():
        raise APIError(409, "An account with this email already exists.")
    user = User(name=data["name"], email=data["email"],
                password_hash=generate_password_hash(data["password"]))
    db.session.add(user)
    db.session.commit()
    return jsonify({"user": user.to_dict(), "token": create_token(user)}), 201


@bp.post("/login")
def login():
    data = validate_payload(get_json(), LOGIN_RULES)
    user = User.query.filter_by(email=data["email"]).first()
    # Same message for unknown email and wrong password (don't reveal which).
    if user is None or not check_password_hash(user.password_hash, data["password"]):
        raise APIError(401, "Invalid email or password.")
    return jsonify({"user": user.to_dict(), "token": create_token(user)})


@bp.get("/me")
@login_required
def me():
    return jsonify(g.current_user.to_dict())
