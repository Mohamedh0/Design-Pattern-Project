"""Design pattern implementations: Observer, State, and Adapter."""

from campus_service.patterns.adapter import (
    ConsoleNotificationAdapter,
    ConsoleNotifier,
    NotificationProvider,
)
from campus_service.patterns.observer import (
    NotificationObserver,
    Observer,
    RequestEvent,
    RequestEventSubject,
    Subject,
)
from campus_service.patterns.state import (
    AssignedState,
    ClosedState,
    InProgressState,
    InvalidStateTransitionError,
    RequestState,
    ResolvedState,
    SubmittedState,
    state_from_name,
)

__all__ = [
    "AssignedState",
    "ClosedState",
    "ConsoleNotificationAdapter",
    "ConsoleNotifier",
    "InProgressState",
    "InvalidStateTransitionError",
    "NotificationObserver",
    "NotificationProvider",
    "Observer",
    "RequestEvent",
    "RequestEventSubject",
    "RequestState",
    "ResolvedState",
    "Subject",
    "SubmittedState",
    "state_from_name",
]
