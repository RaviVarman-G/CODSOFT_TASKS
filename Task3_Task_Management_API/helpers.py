"""Small helpers shared by routes and controllers."""
from flask import jsonify, request

from errors import APIError


def get_json():
    data = request.get_json(silent=True)
    if data is None:
        raise APIError(400, "Request body must be valid JSON.")
    return data


def respond(result):
    """Turn a controller's (body, status) into a Flask response."""
    body, status = result
    if body is None:
        return "", status
    return jsonify(body), status


def int_arg(args, name, default, minimum, maximum=None):
    raw = args.get(name)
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


def paginate(query, args):
    """?page=1&per_page=10 (max 100). Returns {"data": [...], "meta": {...}}."""
    page = int_arg(args, "page", 1, 1)
    per_page = int_arg(args, "per_page", 10, 1, 100)
    result = query.paginate(page=page, per_page=per_page, error_out=False)
    return {
        "data": [item.to_dict() for item in result.items],
        "meta": {"page": result.page, "per_page": result.per_page,
                 "total": result.total, "pages": result.pages},
    }
