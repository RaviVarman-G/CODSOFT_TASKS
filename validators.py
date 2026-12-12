"""Input validation.

Each rule is a small function that returns a cleaned value or raises
ValueError with a human-readable message. `validate_payload` applies a
dict of rules to a request body and raises a 422 APIError listing every
problem at once.
"""
import re
from datetime import date, datetime

from errors import APIError

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
NAME_RE = re.compile(r"^[A-Za-z][A-Za-z .'-]*$")


# ---- rule factories -------------------------------------------------------
def string(min_len=1, max_len=100, pattern=None, pattern_msg="Invalid format.",
          upper=False):
    def rule(value):
        if not isinstance(value, str):
            raise ValueError("Must be a string.")
        value = value.strip()
        if not min_len <= len(value) <= max_len:
            raise ValueError(f"Length must be between {min_len} and {max_len}.")
        if pattern and not pattern.match(value):
            raise ValueError(pattern_msg)
        return value.upper() if upper else value
    return rule


def email():
    def rule(value):
        value = string(max_len=120)(value).lower()
        if not EMAIL_RE.match(value):
            raise ValueError("Must be a valid email address.")
        return value
    return rule


def integer(min_value=None, max_value=None):
    def rule(value):
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("Must be an integer.")
        if min_value is not None and value < min_value:
            raise ValueError(f"Must be >= {min_value}.")
        if max_value is not None and value > max_value:
            raise ValueError(f"Must be <= {max_value}.")
        return value
    return rule


def past_date():
    def rule(value):
        if not isinstance(value, str):
            raise ValueError("Must be a date string (YYYY-MM-DD).")
        try:
            parsed = datetime.strptime(value, "%Y-%m-%d").date()
        except ValueError:
            raise ValueError("Must be a valid date in YYYY-MM-DD format.")
        if parsed >= date.today():
            raise ValueError("Must be a date in the past.")
        return parsed
    return rule


def choice(options):
    def rule(value):
        if value not in options:
            raise ValueError(f"Must be one of: {', '.join(map(str, options))}.")
        return value
    return rule


def nullable(inner):
    """Allow null in addition to whatever `inner` accepts."""
    def rule(value):
        return None if value is None else inner(value)
    return rule


# ---- schemas --------------------------------------------------------------
STUDENT_RULES = {
    "first_name": {"required": True, "rule": string(max_len=50, pattern=NAME_RE,
                                                     pattern_msg="Letters only.")},
    "last_name": {"required": True, "rule": string(max_len=50, pattern=NAME_RE,
                                                    pattern_msg="Letters only.")},
    "email": {"required": True, "rule": email()},
    "date_of_birth": {"rule": nullable(past_date())},
    "department": {"rule": nullable(string(max_len=80))},
}

COURSE_RULES = {
    "code": {"required": True, "rule": string(min_len=2, max_len=20, upper=True,
                                               pattern=re.compile(r"^[A-Za-z0-9-]+$"),
                                               pattern_msg="Letters, digits and '-' only.")},
    "title": {"required": True, "rule": string(max_len=120)},
    "description": {"rule": nullable(string(min_len=0, max_len=1000))},
    "credits": {"required": True, "rule": integer(1, 10)},
    "instructor": {"rule": nullable(string(max_len=80))},
}

ENROLLMENT_STATUSES = ["enrolled", "completed", "dropped"]
GRADES = ["A", "B", "C", "D", "E", "F"]

ENROLLMENT_CREATE_RULES = {
    "student_id": {"required": True, "rule": integer(1)},
    "course_id": {"required": True, "rule": integer(1)},
    "status": {"rule": choice(ENROLLMENT_STATUSES)},
    "grade": {"rule": nullable(choice(GRADES))},
}

ENROLLMENT_UPDATE_RULES = {
    "status": {"rule": choice(ENROLLMENT_STATUSES)},
    "grade": {"rule": nullable(choice(GRADES))},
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
