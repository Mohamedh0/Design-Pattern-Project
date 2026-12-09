"""Input validation helpers for the Smart Campus Service System."""

from __future__ import annotations

import re
from typing import Optional

from campus_service.models.service_request import Priority
from campus_service.models.user import User, UserRole


class ValidationError(ValueError):
    """Raised when user input fails validation rules."""


_ATTACHMENT_PATTERN = re.compile(r"^[\w./:\\ -]+$")


def validate_non_empty_text(
    value: str,
    field_name: str,
    min_length: int = 1,
    max_length: int = 500,
) -> str:
    """Validate that a string is non-empty and within length bounds."""
    if not isinstance(value, str):
        raise ValidationError(f"{field_name} must be a text value.")
    cleaned = value.strip()
    if len(cleaned) < min_length:
        raise ValidationError(
            f"{field_name} must be at least {min_length} character(s) long."
        )
    if len(cleaned) > max_length:
        raise ValidationError(
            f"{field_name} must not exceed {max_length} characters."
        )
    return cleaned


def validate_category_name(value: str) -> str:
    """Validate a service category name."""
    return validate_non_empty_text(value, "Category name", min_length=2, max_length=80)


def validate_priority(value: str | Priority) -> Priority:
    """Validate and normalize a priority value into a Priority enum."""
    if isinstance(value, Priority):
        return value
    if not isinstance(value, str) or not value.strip():
        allowed = ", ".join(p.value for p in Priority)
        raise ValidationError(f"Priority is required. Choose one of: {allowed}.")
    normalized = value.strip().lower()
    for priority in Priority:
        if priority.value.lower() == normalized:
            return priority
    allowed = ", ".join(p.value for p in Priority)
    raise ValidationError(f"Invalid priority '{value}'. Choose one of: {allowed}.")


def validate_positive_int(value: str | int, field_name: str) -> int:
    """Validate that a value can be parsed as a positive integer."""
    if isinstance(value, bool):
        raise ValidationError(f"{field_name} must be a positive integer.")
    try:
        parsed = int(str(value).strip())
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"{field_name} must be a positive integer.") from exc
    if parsed <= 0:
        raise ValidationError(f"{field_name} must be greater than zero.")
    return parsed


def validate_attachment_ref(value: Optional[str]) -> Optional[str]:
    """Validate an optional attachment reference (filename, path, or ticket ref)."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValidationError("Attachment reference must be a text value.")
    cleaned = value.strip()
    if not cleaned:
        return None
    if len(cleaned) > 200:
        raise ValidationError("Attachment reference must not exceed 200 characters.")
    if not _ATTACHMENT_PATTERN.match(cleaned):
        raise ValidationError(
            "Attachment reference contains unsupported characters."
        )
    return cleaned


def validate_role(
    actor: User,
    allowed_roles: tuple[UserRole, ...],
    action: str,
) -> None:
    """Ensure the acting user holds one of the allowed roles for an action."""
    if actor.role not in allowed_roles:
        allowed_text = ", ".join(role.value for role in allowed_roles)
        raise PermissionError(
            f"Access denied: '{actor.full_name}' ({actor.role.value}) cannot {action}. "
            f"Allowed role(s): {allowed_text}."
        )
