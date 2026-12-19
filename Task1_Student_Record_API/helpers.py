"""Shared request helpers: JSON parsing, sorting, pagination."""
from flask import jsonify, request

from errors import APIError
from extensions import db


def get_json():
    data = request.get_json(silent=True)
    if data is None:
        raise APIError(400, "Request body must be valid JSON.")
    return data


def get_or_404(model, obj_id, label):
    obj = db.session.get(model, obj_id)
    if obj is None:
        raise APIError(404, f"{label} with id {obj_id} not found.")
    return obj


def _int_arg(name, default, minimum, maximum=None):
    raw = request.args.get(name)
    if raw is None:
        return default
    try:
        value = int(raw)
    except ValueError:
        raise APIError(400, f"Query parameter '{name}' must be an integer.")
    if value < minimum or (maximum is not None and value > maximum):
        limit = f"between {minimum} and {maximum}" if maximum else f">= {minimum}"
        raise APIError(400, f"Query parameter '{name}' must be {limit}.")
    return value


def int_filter(name):
    """Read an optional integer filter from the query string."""
    return _int_arg(name, None, 1)


def apply_sorting(query, model, allowed, default):
    """?sort=<field>&order=asc|desc (id is the stable tiebreaker)."""
    sort = request.args.get("sort", default)
    order = request.args.get("order", "asc").lower()
    if sort not in allowed:
        raise APIError(400, f"Cannot sort by '{sort}'. Allowed: {', '.join(allowed)}.")
    if order not in ("asc", "desc"):
        raise APIError(400, "Query parameter 'order' must be 'asc' or 'desc'.")
    column = getattr(model, sort)
    return query.order_by(column.desc() if order == "desc" else column.asc(), model.id)


def paginate(query):
    """?page=1&per_page=10 (max 100). Returns {"data": [...], "meta": {...}}."""
    page = _int_arg("page", 1, 1)
    per_page = _int_arg("per_page", 10, 1, 100)
    result = query.paginate(page=page, per_page=per_page, error_out=False)
    return jsonify({
        "data": [item.to_dict() for item in result.items],
        "meta": {
            "page": result.page,
            "per_page": result.per_page,
            "total": result.total,
            "pages": result.pages,
        },
    })
