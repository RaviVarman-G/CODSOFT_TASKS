"""Database models: User 1--* Contact. Every contact belongs to one user."""
from datetime import datetime, timezone

from extensions import db


def _now():
    return datetime.now(timezone.utc)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)  # never store plain text
    created_at = db.Column(db.DateTime, default=_now, nullable=False)

    contacts = db.relationship("Contact", back_populates="owner",
                               cascade="all, delete-orphan")

    def to_dict(self):
        return {"id": self.id, "name": self.name, "email": self.email,
                "created_at": self.created_at.isoformat()}


class Contact(db.Model):
    __tablename__ = "contacts"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False, index=True)
    email = db.Column(db.String(120), index=True)
    phone = db.Column(db.String(20), index=True)
    address = db.Column(db.String(255))
    company = db.Column(db.String(100), index=True)
    job_title = db.Column(db.String(100))
    contact_type = db.Column(db.String(20), nullable=False, default="personal")
    created_at = db.Column(db.DateTime, default=_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=_now, onupdate=_now, nullable=False)

    owner = db.relationship("User", back_populates="contacts")

    # Duplicate protection at the database level (per user). NULLs are allowed
    # multiple times, so contacts without an email/phone don't clash.
    __table_args__ = (
        db.UniqueConstraint("user_id", "email", name="uq_user_email"),
        db.UniqueConstraint("user_id", "phone", name="uq_user_phone"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "address": self.address,
            "company": self.company,
            "job_title": self.job_title,
            "contact_type": self.contact_type,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }
