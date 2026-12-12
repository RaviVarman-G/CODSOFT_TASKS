"""Relational models: Student 1--* Enrollment *--1 Course."""
from datetime import datetime, timezone

from extensions import db


def _now():
    return datetime.now(timezone.utc)


class Student(db.Model):
    __tablename__ = "students"

    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(120), nullable=False, unique=True, index=True)
    date_of_birth = db.Column(db.Date)
    department = db.Column(db.String(80), index=True)
    created_at = db.Column(db.DateTime, default=_now, nullable=False)

    enrollments = db.relationship(
        "Enrollment", back_populates="student", cascade="all, delete-orphan"
    )

    def to_dict(self):
        return {
            "id": self.id,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "email": self.email,
            "date_of_birth": self.date_of_birth.isoformat() if self.date_of_birth else None,
            "department": self.department,
            "created_at": self.created_at.isoformat(),
        }


class Course(db.Model):
    __tablename__ = "courses"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), nullable=False, unique=True, index=True)
    title = db.Column(db.String(120), nullable=False)
    description = db.Column(db.String(1000))
    credits = db.Column(db.Integer, nullable=False)
    instructor = db.Column(db.String(80))
    created_at = db.Column(db.DateTime, default=_now, nullable=False)

    enrollments = db.relationship(
        "Enrollment", back_populates="course", cascade="all, delete-orphan"
    )

    __table_args__ = (db.CheckConstraint("credits BETWEEN 1 AND 10", name="ck_credits"),)

    def to_dict(self):
        return {
            "id": self.id,
            "code": self.code,
            "title": self.title,
            "description": self.description,
            "credits": self.credits,
            "instructor": self.instructor,
            "created_at": self.created_at.isoformat(),
        }


class Enrollment(db.Model):
    __tablename__ = "enrollments"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    course_id = db.Column(db.Integer, db.ForeignKey("courses.id"), nullable=False, index=True)
    status = db.Column(db.String(20), nullable=False, default="enrolled")
    grade = db.Column(db.String(1))
    enrolled_on = db.Column(db.DateTime, default=_now, nullable=False)

    student = db.relationship("Student", back_populates="enrollments")
    course = db.relationship("Course", back_populates="enrollments")

    # A student can enroll in a given course only once.
    __table_args__ = (db.UniqueConstraint("student_id", "course_id", name="uq_student_course"),)

    def to_dict(self):
        return {
            "id": self.id,
            "student_id": self.student_id,
            "course_id": self.course_id,
            "student_name": f"{self.student.first_name} {self.student.last_name}",
            "course_code": self.course.code,
            "status": self.status,
            "grade": self.grade,
            "enrolled_on": self.enrolled_on.isoformat(),
        }
