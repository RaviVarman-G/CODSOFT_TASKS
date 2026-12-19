"""Student endpoints."""
from flask import Blueprint, jsonify, request
from sqlalchemy import or_

from errors import APIError
from extensions import db
from helpers import apply_sorting, get_json, get_or_404, paginate
from models import Enrollment, Student
from validators import STUDENT_RULES, validate_payload

bp = Blueprint("students", __name__, url_prefix="/api/students")
SORTABLE = ("id", "first_name", "last_name", "email", "department", "created_at")


def _ensure_unique_email(email, exclude_id=None):
    existing = Student.query.filter_by(email=email).first()
    if existing and existing.id != exclude_id:
        raise APIError(409, "A student with this email already exists.")


@bp.get("")
def list_students():
    """Search (?q=), filter (?department=), sort, paginate."""
    query = Student.query
    if q := request.args.get("q", "").strip():
        like = f"%{q}%"
        query = query.filter(or_(Student.first_name.ilike(like),
                                 Student.last_name.ilike(like),
                                 Student.email.ilike(like)))
    if department := request.args.get("department", "").strip():
        query = query.filter(Student.department.ilike(department))
    query = apply_sorting(query, Student, SORTABLE, default="id")
    return paginate(query)


@bp.post("")
def create_student():
    data = validate_payload(get_json(), STUDENT_RULES)
    _ensure_unique_email(data["email"])
    student = Student(**data)
    db.session.add(student)
    db.session.commit()
    return jsonify(student.to_dict()), 201


@bp.get("/<int:student_id>")
def get_student(student_id):
    return jsonify(get_or_404(Student, student_id, "Student").to_dict())


@bp.route("/<int:student_id>", methods=["PUT", "PATCH"])
def update_student(student_id):
    """PUT = full replace (required fields enforced); PATCH = partial update."""
    student = get_or_404(Student, student_id, "Student")
    data = validate_payload(get_json(), STUDENT_RULES, partial=request.method == "PATCH")
    if "email" in data:
        _ensure_unique_email(data["email"], exclude_id=student_id)
    for key, value in data.items():
        setattr(student, key, value)
    db.session.commit()
    return jsonify(student.to_dict())


@bp.delete("/<int:student_id>")
def delete_student(student_id):
    student = get_or_404(Student, student_id, "Student")
    db.session.delete(student)  # cascades to their enrollments
    db.session.commit()
    return "", 204


@bp.get("/<int:student_id>/enrollments")
def student_enrollments(student_id):
    get_or_404(Student, student_id, "Student")
    query = Enrollment.query.filter_by(student_id=student_id).order_by(Enrollment.id)
    return paginate(query)
