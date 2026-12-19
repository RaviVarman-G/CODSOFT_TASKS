"""Enrollment endpoints (link table between students and courses)."""
from flask import Blueprint, jsonify, request

from errors import APIError
from extensions import db
from helpers import apply_sorting, get_json, get_or_404, int_filter, paginate
from models import Course, Enrollment, Student
from validators import (ENROLLMENT_CREATE_RULES, ENROLLMENT_STATUSES,
                        ENROLLMENT_UPDATE_RULES, validate_payload)

bp = Blueprint("enrollments", __name__, url_prefix="/api/enrollments")
SORTABLE = ("id", "enrolled_on", "status", "grade", "student_id", "course_id")


@bp.get("")
def list_enrollments():
    """Filter by ?student_id=, ?course_id=, ?status=; sort; paginate."""
    query = Enrollment.query
    if (student_id := int_filter("student_id")) is not None:
        query = query.filter(Enrollment.student_id == student_id)
    if (course_id := int_filter("course_id")) is not None:
        query = query.filter(Enrollment.course_id == course_id)
    if status := request.args.get("status"):
        if status not in ENROLLMENT_STATUSES:
            raise APIError(400, f"Invalid status. Allowed: {', '.join(ENROLLMENT_STATUSES)}.")
        query = query.filter(Enrollment.status == status)
    query = apply_sorting(query, Enrollment, SORTABLE, default="id")
    return paginate(query)


@bp.post("")
def create_enrollment():
    data = validate_payload(get_json(), ENROLLMENT_CREATE_RULES)
    get_or_404(Student, data["student_id"], "Student")
    get_or_404(Course, data["course_id"], "Course")
    if Enrollment.query.filter_by(student_id=data["student_id"],
                                  course_id=data["course_id"]).first():
        raise APIError(409, "Student is already enrolled in this course.")
    enrollment = Enrollment(**data)
    db.session.add(enrollment)
    db.session.commit()
    return jsonify(enrollment.to_dict()), 201


@bp.get("/<int:enrollment_id>")
def get_enrollment(enrollment_id):
    return jsonify(get_or_404(Enrollment, enrollment_id, "Enrollment").to_dict())


@bp.route("/<int:enrollment_id>", methods=["PUT", "PATCH"])
def update_enrollment(enrollment_id):
    """Only status and grade can change; to move a student, delete and re-enroll."""
    enrollment = get_or_404(Enrollment, enrollment_id, "Enrollment")
    data = validate_payload(get_json(), ENROLLMENT_UPDATE_RULES, partial=True)
    for key, value in data.items():
        setattr(enrollment, key, value)
    db.session.commit()
    return jsonify(enrollment.to_dict())


@bp.delete("/<int:enrollment_id>")
def delete_enrollment(enrollment_id):
    enrollment = get_or_404(Enrollment, enrollment_id, "Enrollment")
    db.session.delete(enrollment)
    db.session.commit()
    return "", 204
