"""Auth routes: thin layer that hands requests to the auth controller."""
from flask import Blueprint, g, jsonify

from auth import login_required
from controllers import auth_controller
from helpers import get_json, respond

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@bp.post("/register")
def register():
    return respond(auth_controller.register(get_json()))


@bp.post("/login")
def login():
    return respond(auth_controller.login(get_json()))


@bp.get("/me")
@login_required
def me():
    return jsonify(g.current_user.to_dict())
