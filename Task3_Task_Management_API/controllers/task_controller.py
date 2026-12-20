"""Business logic for tasks. Every function works on one user's tasks only
and returns (body, status_code); routes just translate HTTP to/from this."""
from datetime import date, datetime, timezone

from sqlalchemy import and_, case, not_, or_

from errors import APIError
from extensions import db
from helpers import paginate
from models import Task
from models.task import PRIORITIES, STATUSES
from validators import TASK_RULES, parse_date, validate_payload

SORTABLE = ("id", "title", "due_date", "priority", "status", "created_at")
PUT_DEFAULTS = {"description": None, "status": "pending", "priority": "medium",
                "category": None, "due_date": None}


def _own_task(user, task_id):
    task = Task.query.filter_by(id=task_id, user_id=user.id).first()
    if task is None:  # 404 (not 403) so other users' IDs aren't revealed
        raise APIError(404, f"Task with id {task_id} not found.")
    return task


def _apply_status(task, new_status):
    """Set status and keep completed_at in step with it."""
    if new_status != task.status:
        task.status = new_status
        task.completed_at = datetime.now(timezone.utc) if new_status == "completed" else None


def _check_choice(name, value, options):
    if value not in options:
        raise APIError(400, f"Invalid {name}. Allowed: {', '.join(options)}.")


def _date_arg(args, name):
    raw = args.get(name)
    if raw is None:
        return None
    try:
        return parse_date(raw)
    except ValueError:
        raise APIError(400, f"Query parameter '{name}' must be a date in YYYY-MM-DD format.")


def _apply_sorting(query, args):
    sort = args.get("sort", "created_at")
    order = args.get("order", "desc" if "sort" not in args else "asc").lower()
    if sort not in SORTABLE:
        raise APIError(400, f"Cannot sort by '{sort}'. Allowed: {', '.join(SORTABLE)}.")
    if order not in ("asc", "desc"):
        raise APIError(400, "Query parameter 'order' must be 'asc' or 'desc'.")

    if sort == "priority":  # rank, not alphabetical: low < medium < high
        column = case((Task.priority == "high", 3), (Task.priority == "medium", 2), else_=1)
    else:
        column = getattr(Task, sort)
    ordering = column.desc() if order == "desc" else column.asc()
    if sort == "due_date":  # tasks without a due date always come last
        return query.order_by(Task.due_date.is_(None), ordering, Task.id)
    return query.order_by(ordering, Task.id)


def list_tasks(user, args):
    """Search (?q=), filter (?status= ?priority= ?category= ?due_before= ?due_after= ?overdue=),
    sort and paginate."""
    query = Task.query.filter_by(user_id=user.id)

    if q := args.get("q", "").strip():
        like = f"%{q}%"
        query = query.filter(or_(Task.title.ilike(like), Task.description.ilike(like)))
    if status := args.get("status"):
        _check_choice("status", status, STATUSES)
        query = query.filter(Task.status == status)
    if priority := args.get("priority"):
        _check_choice("priority", priority, PRIORITIES)
        query = query.filter(Task.priority == priority)
    if category := args.get("category", "").strip():
        query = query.filter(Task.category.ilike(category))
    if (before := _date_arg(args, "due_before")) is not None:
        query = query.filter(Task.due_date <= before)
    if (after := _date_arg(args, "due_after")) is not None:
        query = query.filter(Task.due_date >= after)
    if (overdue := args.get("overdue")) is not None:
        if overdue.lower() not in ("true", "false"):
            raise APIError(400, "Query parameter 'overdue' must be true or false.")
        is_overdue = and_(Task.status == "pending", Task.due_date.isnot(None),
                          Task.due_date < date.today())
        query = query.filter(is_overdue if overdue.lower() == "true" else not_(is_overdue))

    return paginate(_apply_sorting(query, args), args), 200


def create_task(user, data):
    cleaned = validate_payload(data, TASK_RULES)
    status = cleaned.pop("status", "pending")
    task = Task(user_id=user.id, **cleaned)
    _apply_status(task, status)
    db.session.add(task)
    db.session.commit()
    return task.to_dict(), 201


def get_task(user, task_id):
    return _own_task(user, task_id).to_dict(), 200


def update_task(user, task_id, data, partial):
    """PUT (partial=False) replaces the task; PATCH (partial=True) changes only sent fields."""
    task = _own_task(user, task_id)
    cleaned = validate_payload(data, TASK_RULES, partial=partial)
    values = cleaned if partial else {**PUT_DEFAULTS, **cleaned}
    new_status = values.pop("status", None)
    for key, value in values.items():
        setattr(task, key, value)
    if new_status:
        _apply_status(task, new_status)
    db.session.commit()
    return task.to_dict(), 200


def set_status(user, task_id, status):
    """Mark a task completed or pending."""
    task = _own_task(user, task_id)
    _apply_status(task, status)
    db.session.commit()
    return task.to_dict(), 200


def delete_task(user, task_id):
    db.session.delete(_own_task(user, task_id))
    db.session.commit()
    return None, 204
