"""State Pattern (Behavioral) for managing the service request lifecycle.

Valid lifecycle transitions:
    Submitted -> Assigned -> In Progress -> Resolved -> Closed

Each concrete state object encapsulates the transitions allowed in that state
and rejects all invalid transitions with an InvalidStateTransitionError.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from campus_service.models.service_request import ServiceRequest


class InvalidStateTransitionError(ValueError):
    """Raised when an operation is not permitted in the request's current state."""


class RequestState(ABC):
    """Abstract base state defining lifecycle operations for a ServiceRequest."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable status name persisted in the database."""

    def assign(self, request: ServiceRequest, staff_id: int) -> None:
        """Transition request to Assigned state."""
        raise InvalidStateTransitionError(
            f"Cannot assign request #{request.id}: current state is '{self.name}'. "
            "Only 'Submitted' requests can be assigned."
        )

    def start_progress(self, request: ServiceRequest) -> None:
        """Transition request to In Progress state."""
        raise InvalidStateTransitionError(
            f"Cannot start work on request #{request.id}: current state is '{self.name}'. "
            "Only 'Assigned' requests can move to 'In Progress'."
        )

    def resolve(self, request: ServiceRequest) -> None:
        """Transition request to Resolved state."""
        raise InvalidStateTransitionError(
            f"Cannot resolve request #{request.id}: current state is '{self.name}'. "
            "Only 'In Progress' requests can be resolved."
        )

    def close(self, request: ServiceRequest) -> None:
        """Transition request to Closed state."""
        raise InvalidStateTransitionError(
            f"Cannot close request #{request.id}: current state is '{self.name}'. "
            "Only 'Resolved' requests can be closed."
        )

    def allowed_transitions(self) -> list[str]:
        """Return valid next status names from this state."""
        return []


class SubmittedState(RequestState):
    """Initial state when a student or user submits a new request."""

    @property
    def name(self) -> str:
        return "Submitted"

    def assign(self, request: ServiceRequest, staff_id: int) -> None:
        if staff_id <= 0:
            raise ValueError("A valid staff member ID is required to assign a request.")
        request.assigned_to = staff_id
        request.set_state(AssignedState())

    def allowed_transitions(self) -> list[str]:
        return ["Assigned"]


class AssignedState(RequestState):
    """State after an administrator assigns the request to a staff member."""

    @property
    def name(self) -> str:
        return "Assigned"

    def start_progress(self, request: ServiceRequest) -> None:
        request.set_state(InProgressState())

    def allowed_transitions(self) -> list[str]:
        return ["In Progress"]


class InProgressState(RequestState):
    """State while the assigned staff member is actively working on the request."""

    @property
    def name(self) -> str:
        return "In Progress"

    def resolve(self, request: ServiceRequest) -> None:
        request.set_state(ResolvedState())

    def allowed_transitions(self) -> list[str]:
        return ["Resolved"]


class ResolvedState(RequestState):
    """State after the work is completed and ready to be formally closed."""

    @property
    def name(self) -> str:
        return "Resolved"

    def close(self, request: ServiceRequest) -> None:
        request.set_state(ClosedState())

    def allowed_transitions(self) -> list[str]:
        return ["Closed"]


class ClosedState(RequestState):
    """Terminal state; no further transitions are permitted."""

    @property
    def name(self) -> str:
        return "Closed"

    def allowed_transitions(self) -> list[str]:
        return []


_STATE_REGISTRY: dict[str, type[RequestState]] = {
    "Submitted": SubmittedState,
    "Assigned": AssignedState,
    "In Progress": InProgressState,
    "Resolved": ResolvedState,
    "Closed": ClosedState,
}


def state_from_name(status_name: str) -> RequestState:
    """Instantiate the concrete RequestState corresponding to a persisted status name."""
    state_cls = _STATE_REGISTRY.get(status_name)
    if state_cls is None:
        valid = ", ".join(_STATE_REGISTRY.keys())
        raise ValueError(f"Unknown request status '{status_name}'. Valid statuses: {valid}.")
    return state_cls()
