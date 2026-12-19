"""Contact endpoints. Every query is scoped to the logged-in user, so one
user can never see or change another user's contacts."""
import re

from flask import Blueprint, g, jsonify, request
from sqlalchemy import or_

from auth import login_required
from errors import APIError
from extensions import db
from helpers import apply_sorting, get_json, paginate
from models import Contact
from validators import CONTACT_RULES, CONTACT_TYPES, validate_payload

bp = Blueprint("contacts", __name__, url_prefix="/api/contacts")
SORTABLE = ("id", "name", "email", "company", "created_at")


def _own_contact_or_404(contact_id):
    contact = Contact.query.filter_by(id=contact_id, user_id=g.current_user.id).first()
    if contact is None:  # 404 (not 403) so other users' IDs aren't revealed
        raise APIError(404, f"Contact with id {contact_id} not found.")
    return contact


def _require_email_or_phone(email, phone):
    if not email and not phone:
        raise APIError(422, "Validation failed.",
                       {"email": "Provide at least an email or a phone number.",
                        "phone": "Provide at least an email or a phone number."})


def _ensure_no_duplicates(email, phone, exclude_id=None):
    """Reject a contact whose email or phone already exists for this user."""
    for field, value, label in (("email", email, "email address"),
                                ("phone", phone, "phone number")):
        if not value:
            continue
        query = Contact.query.filter_by(user_id=g.current_user.id, **{field: value})
        if exclude_id is not None:
            query = query.filter(Contact.id != exclude_id)
        existing = query.first()
        if existing:
            raise APIError(409, f"A contact with this {label} already exists.",
                           {"existing_contact_id": existing.id})


@bp.get("")
@login_required
def list_contacts():
    """Search (?q= name/email/phone), filter (?company=, ?contact_type=), sort, paginate."""
    query = Contact.query.filter_by(user_id=g.current_user.id)

    if q := request.args.get("q", "").strip():
        conditions = [Contact.name.ilike(f"%{q}%"), Contact.email.ilike(f"%{q}%")]
        digits = re.sub(r"[\s\-().]", "", q)  # '98765 43210' still finds '9876543210'
        if digits:
            conditions.append(Contact.phone.ilike(f"%{digits}%"))
        query = query.filter(or_(*conditions))

    if company := request.args.get("company", "").strip():
        query = query.filter(Contact.company.ilike(f"%{company}%"))
    if contact_type := request.args.get("contact_type"):
        if contact_type not in CONTACT_TYPES:
            raise APIError(400, f"Invalid contact_type. Allowed: {', '.join(CONTACT_TYPES)}.")
        query = query.filter(Contact.contact_type == contact_type)

    query = apply_sorting(query, Contact, SORTABLE, default="name")
    return paginate(query)


@bp.post("")
@login_required
def create_contact():
    data = validate_payload(get_json(), CONTACT_RULES)
    _require_email_or_phone(data.get("email"), data.get("phone"))
    _ensure_no_duplicates(data.get("email"), data.get("phone"))
    contact = Contact(user_id=g.current_user.id, **data)
    db.session.add(contact)
    db.session.commit()
    return jsonify(contact.to_dict()), 201


@bp.get("/<int:contact_id>")
@login_required
def get_contact(contact_id):
    return jsonify(_own_contact_or_404(contact_id).to_dict())


@bp.route("/<int:contact_id>", methods=["PUT", "PATCH"])
@login_required
def update_contact(contact_id):
    """PUT = full replace (omitted optional fields are cleared); PATCH = partial."""
    contact = _own_contact_or_404(contact_id)
    partial = request.method == "PATCH"
    data = validate_payload(get_json(), CONTACT_RULES, partial=partial)

    if partial:
        changes = data
    else:
        changes = {field: None for field in CONTACT_RULES}
        changes["contact_type"] = "personal"
        changes.update(data)

    email = changes.get("email", contact.email)
    phone = changes.get("phone", contact.phone)
    _require_email_or_phone(email, phone)
    _ensure_no_duplicates(email, phone, exclude_id=contact.id)

    for key, value in changes.items():
        setattr(contact, key, value)
    db.session.commit()
    return jsonify(contact.to_dict())


@bp.delete("/<int:contact_id>")
@login_required
def delete_contact(contact_id):
    db.session.delete(_own_contact_or_404(contact_id))
    db.session.commit()
    return "", 204
