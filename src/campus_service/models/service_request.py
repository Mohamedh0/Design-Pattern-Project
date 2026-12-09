"""Service request domain model (Context for the State Pattern)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from campus_service.patterns.state import RequestState, state_from_name


class Priority(str, Enum):
    """Priority levels for campus service requests."""

    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    URGENT = "Urgent"


@dataclass
class ServiceRequest:
    """Represents a campus service request whose lifecycle is controlled by a RequestState."""

    id: Optional[int]
    category_id: int
    description: str
    priority: Priority
    created_by: int
    status: str = "Submitted"
    assigned_to: Optional[int] = None
    attachment_ref: Optional[str] = None
    created_at: str = ""
    updated_at: str = ""
    _state: RequestState = field(init=False, repr=False)

    def __post_init__(self) -> None:
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        if not self.created_at:
            self.created_at = now
        if not self.updated_at:
            self.updated_at = self.created_at
        self._state = state_from_name(self.status)
        self.status = self._state.name

    @property
    def state(self) -> RequestState:
        """Return the current RequestState object controlling this request."""
        return self._state

    def set_state(self, new_state: RequestState) -> None:
        """Update the active state object, status label, and modification timestamp."""
        self._state = new_state
        self.status = new_state.name
        self.updated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")

    def assign(self, staff_id: int) -> None:
        """Delegate assignment transition to the current state object."""
        self._state.assign(self, staff_id)

    def start_progress(self) -> None:
        """Delegate start-work transition to the current state object."""
        self._state.start_progress(self)

    def resolve(self) -> None:
        """Delegate resolution transition to the current state object."""
        self._state.resolve(self)

    def close(self) -> None:
        """Delegate closing transition to the current state object."""
        self._state.close(self)

    def allowed_transitions(self) -> list[str]:
        """Return the valid next status names from the current state."""
        return self._state.allowed_transitions()
