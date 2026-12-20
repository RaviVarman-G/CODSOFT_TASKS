"""Task model. Every task belongs to exactly one user."""
from datetime import date, datetime, timezone

from extensions import db

STATUSES = ["pending", "completed"]
PRIORITIES = ["low", "medium", "high"]


def _now():
    return datetime.now(timezone.utc)


class Task(db.Model):
    __tablename__ = "tasks"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    title = db.Column(db.String(150), nullable=False, index=True)
    description = db.Column(db.String(1000))
    status = db.Column(db.String(20), nullable=False, default="pending", index=True)
    priority = db.Column(db.String(10), nullable=False, default="medium")
    category = db.Column(db.String(50), index=True)
    due_date = db.Column(db.Date)
    completed_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=_now, onupdate=_now, nullable=False)

    owner = db.relationship("User", back_populates="tasks")

    # The database itself rejects invalid values, not just the API layer.
    __table_args__ = (
        db.CheckConstraint("status IN ('pending', 'completed')", name="ck_task_status"),
        db.CheckConstraint("priority IN ('low', 'medium', 'high')", name="ck_task_priority"),
    )

    @property
    def is_overdue(self):
        return (self.status == "pending" and self.due_date is not None
                and self.due_date < date.today())

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "status": self.status,
            "priority": self.priority,
            "category": self.category,
            "due_date": self.due_date.isoformat() if self.due_date else None,
            "is_overdue": self.is_overdue,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }
