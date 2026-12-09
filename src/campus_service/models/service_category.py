"""Service category domain model."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class ServiceCategory:
    """Represents a category of campus service requests."""

    id: Optional[int]
    name: str
    description: str = ""
    is_active: bool = True
    created_at: str = ""
