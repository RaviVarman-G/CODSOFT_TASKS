"""Course endpoints."""
from flask import Blueprint, jsonify, request
from sqlalchemy import or_

from errors import APIError
from extensions import db
from helpers import apply_sorting, get_json, get_or_404, int_filter, paginate
from models import Course, Enrollment
from validators import COURSE_RULES, validate_payload

bp = Blueprint("courses", __name__, url_prefix="/api/courses")
SORTABLE = ("id", "code", "title", "credits", "instructor", "created_at")


def _ensure_unique_code(code, exclude_id=None):
    existing = Course.query.filter_by(code=code).first()
    if existing and existing.id != exclude_id:
        raise APIError(409, "A course with this code already exists.")


@bp.get("")
def list_courses():
    """Search (?q=), filter (?credits=, ?instructor=), sort, paginate."""
    query = Course.query
    if q := request.args.get("q", "").strip():
        like = f"%{q}%"
        query = query.filter(or_(Course.code.ilike(like), Course.title.ilike(like)))
    if (credits := int_filter("credits")) is not None:
        query = query.filter(Course.credits == credits)
    if instructor := request.args.get("instructor", "").strip():
        query = query.filter(Course.instructor.ilike(f"%{instructor}%"))
    query = apply_sorting(query, Course, SORTABLE, default="id")
    return paginate(query)


@bp.post("")
def create_course():
    data = validate_payload(get_json(), COURSE_RULES)
    _ensure_unique_code(data["code"])
    course = Course(**data)
    db.session.add(course)
    db.session.commit()
    return jsonify(course.to_dict()), 201


@bp.get("/<int:course_id>")
def get_course(course_id):
    return jsonify(get_or_404(Course, course_id, "Course").to_dict())


@bp.route("/<int:course_id>", methods=["PUT", "PATCH"])
def update_course(course_id):
    course = get_or_404(Course, course_id, "Course")
    data = validate_payload(get_json(), COURSE_RULES, partial=request.method == "PATCH")
    if "code" in data:
        _ensure_unique_code(data["code"], exclude_id=course_id)
    for key, value in data.items():
        setattr(course, key, value)
    db.session.commit()
    return jsonify(course.to_dict())


@bp.delete("/<int:course_id>")
def delete_course(course_id):
    course = get_or_404(Course, course_id, "Course")
    db.session.delete(course)  # cascades to its enrollments
    db.session.commit()
    return "", 204


@bp.get("/<int:course_id>/enrollments")
def course_enrollments(course_id):
    get_or_404(Course, course_id, "Course")
    query = Enrollment.query.filter_by(course_id=course_id).order_by(Enrollment.id)
    return paginate(query)
