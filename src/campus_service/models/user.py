"""User model and role definitions."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class UserRole(str, Enum):
    """Supported user roles in the Smart Campus Service System."""

    STUDENT = "student"
    STAFF = "staff"
    ADMIN = "admin"


@dataclass
class User:
    """Represents a campus system user (student, staff, or administrator)."""

    id: Optional[int]
    username: str
    full_name: str
    email: str
    role: UserRole
    created_at: str = ""
