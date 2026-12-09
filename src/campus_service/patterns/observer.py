"""Observer Pattern (Behavioral) for service request event notifications.

Interaction:
- Subject defines subscribe/unsubscribe/notify.
- RequestEventSubject maintains a list of subscribed Observer instances and
  broadcasts RequestEvent objects whenever RequestService creates or updates a request.
- Observer defines update(event).
- NotificationObserver is a concrete observer that delegates incoming events
  to NotificationService so notification delivery stays decoupled from RequestService.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from campus_service.services.notification_service import NotificationService


@dataclass(frozen=True)
class RequestEvent:
    """Event payload published whenever a service request is created or updated."""

    event_type: str
    request_id: int
    status: str
    previous_status: Optional[str] = None
    recipient_id: Optional[int] = None
    actor_id: Optional[int] = None
    details: str = ""
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")
    )


class Observer(ABC):
    """Observer interface implemented by subscribers interested in request events."""

    @abstractmethod
    def update(self, event: RequestEvent) -> None:
        """Handle an event published by a Subject."""


class Subject(ABC):
    """Subject interface for managing observers and publishing request events."""

    @abstractmethod
    def subscribe(self, observer: Observer) -> None:
        """Register an observer to receive future events."""

    @abstractmethod
    def unsubscribe(self, observer: Observer) -> None:
        """Remove an observer so it no longer receives events."""

    @abstractmethod
    def notify(self, event: RequestEvent) -> None:
        """Notify all subscribed observers about a request event."""


class RequestEventSubject(Subject):
    """Concrete Subject that manages subscribers for service request lifecycle events."""

    def __init__(self) -> None:
        self._observers: list[Observer] = []

    @property
    def observers(self) -> list[Observer]:
        """Return a shallow copy of currently subscribed observers."""
        return list(self._observers)

    def subscribe(self, observer: Observer) -> None:
        """Subscribe an observer if it is not already registered."""
        if observer not in self._observers:
            self._observers.append(observer)

    def unsubscribe(self, observer: Observer) -> None:
        """Unsubscribe an observer if it is currently registered."""
        if observer in self._observers:
            self._observers.remove(observer)

    def notify(self, event: RequestEvent) -> None:
        """Broadcast an event to all currently subscribed observers."""
        for observer in list(self._observers):
            observer.update(event)


class NotificationObserver(Observer):
    """Concrete Observer that forwards request events to NotificationService."""

    def __init__(self, notification_service: NotificationService) -> None:
        self._notification_service = notification_service

    def update(self, event: RequestEvent) -> None:
        """Receive a RequestEvent and dispatch a user notification."""
        self._notification_service.send_request_notification(event)
