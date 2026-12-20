"""Task routes: thin layer that hands requests to the task controller."""
from flask import Blueprint, g, request

from auth import login_required
from controllers import task_controller
from helpers import get_json, respond

bp = Blueprint("tasks", __name__, url_prefix="/api/tasks")


@bp.get("")
@login_required
def list_tasks():
    return respond(task_controller.list_tasks(g.current_user, request.args))


@bp.post("")
@login_required
def create_task():
    return respond(task_controller.create_task(g.current_user, get_json()))


@bp.get("/<int:task_id>")
@login_required
def get_task(task_id):
    return respond(task_controller.get_task(g.current_user, task_id))


@bp.route("/<int:task_id>", methods=["PUT", "PATCH"])
@login_required
def update_task(task_id):
    partial = request.method == "PATCH"
    return respond(task_controller.update_task(g.current_user, task_id, get_json(), partial))


@bp.patch("/<int:task_id>/complete")
@login_required
def complete_task(task_id):
    return respond(task_controller.set_status(g.current_user, task_id, "completed"))


@bp.patch("/<int:task_id>/pending")
@login_required
def reopen_task(task_id):
    return respond(task_controller.set_status(g.current_user, task_id, "pending"))


@bp.delete("/<int:task_id>")
@login_required
def delete_task(task_id):
    return respond(task_controller.delete_task(g.current_user, task_id))
