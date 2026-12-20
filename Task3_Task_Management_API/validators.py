"""Input validation.

Each rule returns a cleaned value or raises ValueError with a readable message.
`validate_payload` applies a dict of rules to a request body and raises one
422 error listing every problem.
"""
import re
from datetime import date, datetime

from errors import APIError
from models.task import PRIORITIES, STATUSES

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


# ---- rule factories -------------------------------------------------------
def string(min_len=1, max_len=100):
    def rule(value):
        if not isinstance(value, str):
            raise ValueError("Must be a string.")
        value = value.strip()
        if not min_len <= len(value) <= max_len:
            raise ValueError(f"Length must be between {min_len} and {max_len}.")
        return value
    return rule


def email():
    def rule(value):
        value = string(max_len=120)(value).lower()
        if not EMAIL_RE.match(value):
            raise ValueError("Must be a valid email address.")
        return value
    return rule


def password():
    def rule(value):
        if not isinstance(value, str):
            raise ValueError("Must be a string.")
        if not 8 <= len(value) <= 128:
            raise ValueError("Length must be between 8 and 128.")
        if not (re.search(r"[A-Za-z]", value) and re.search(r"\d", value)):
            raise ValueError("Must contain at least one letter and one digit.")
        return value
    return rule


def any_text():
    def rule(value):
        if not isinstance(value, str) or not value:
            raise ValueError("This field is required.")
        return value
    return rule


def iso_date():
    def rule(value):
        return parse_date(value)
    return rule


def choice(options):
    def rule(value):
        if value not in options:
            raise ValueError(f"Must be one of: {', '.join(options)}.")
        return value
    return rule


def optional(inner):
    """Field may be omitted, null or blank; blank becomes None."""
    def rule(value):
        if value is None or (isinstance(value, str) and not value.strip()):
            return None
        return inner(value)
    return rule


def parse_date(value):
    """Parse 'YYYY-MM-DD' into a date or raise ValueError."""
    if not isinstance(value, str):
        raise ValueError("Must be a date string (YYYY-MM-DD).")
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        raise ValueError("Must be a valid date in YYYY-MM-DD format.")


# ---- schemas --------------------------------------------------------------
TASK_RULES = {
    "title": {"required": True, "rule": string(max_len=150)},
    "description": {"rule": optional(string(max_len=1000))},
    "status": {"rule": choice(STATUSES)},
    "priority": {"rule": choice(PRIORITIES)},
    "category": {"rule": optional(string(max_len=50))},
    "due_date": {"rule": optional(iso_date())},
}

REGISTER_RULES = {
    "name": {"required": True, "rule": string(max_len=100)},
    "email": {"required": True, "rule": email()},
    "password": {"required": True, "rule": password()},
}

LOGIN_RULES = {
    "email": {"required": True, "rule": email()},
    "password": {"required": True, "rule": any_text()},
}


# ---- engine ---------------------------------------------------------------
def validate_payload(data, rules, partial=False):
    """Return cleaned data or raise APIError(422). `partial=True` (PATCH)
    skips the required-field check."""
    if not isinstance(data, dict):
        raise APIError(400, "Request body must be a JSON object.")

    cleaned, errors = {}, {}
    for key in data:
        if key not in rules:
            errors[key] = "Unknown field."
    for field, spec in rules.items():
        if field not in data:
            if spec.get("required") and not partial:
                errors[field] = "This field is required."
            continue
        try:
            cleaned[field] = spec["rule"](data[field])
        except ValueError as exc:
            errors[field] = str(exc)

    if errors:
        raise APIError(422, "Validation failed.", errors)
    if partial and not cleaned:
        raise APIError(400, "No updatable fields supplied.")
    return cleaned
