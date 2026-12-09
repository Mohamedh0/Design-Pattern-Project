"""Notification service decoupled from concrete providers via the Adapter Pattern."""

from __future__ import annotations

from typing import Optional

from campus_service.patterns.adapter import NotificationProvider
from campus_service.patterns.observer import RequestEvent
from campus_service.repositories.user_repository import UserRepository


class NotificationService:
    """Formats and dispatches user notifications using a NotificationProvider interface."""

    def __init__(
        self,
        provider: NotificationProvider,
        user_repository: Optional[UserRepository] = None,
    ) -> None:
        self._provider = provider
        self._user_repository = user_repository

    @property
    def provider(self) -> NotificationProvider:
        """Return the active NotificationProvider implementation."""
        return self._provider

    def set_provider(self, provider: NotificationProvider) -> None:
        """Swap the notification provider at runtime without changing workflow code."""
        self._provider = provider

    def _resolve_recipient(self, recipient_id: Optional[int]) -> str:
        if recipient_id is None:
            return "Campus User"
        if self._user_repository is not None:
            user = self._user_repository.get_by_id(recipient_id)
            if user is not None:
                return f"{user.full_name} <{user.email}>"
        return f"User #{recipient_id}"

    def send_request_notification(self, event: RequestEvent) -> bool:
        """Build a readable notification from a RequestEvent and send it via the adapter."""
        recipient = self._resolve_recipient(event.recipient_id)

        if event.event_type == "REQUEST_CREATED":
            subject = f"Request #{event.request_id} Created ({event.status})"
            message = (
                f"Service request #{event.request_id} has been submitted with status "
                f"'{event.status}'."
            )
        else:
            transition = (
                f"'{event.previous_status}' -> '{event.status}'"
                if event.previous_status
                else f"'{event.status}'"
            )
            subject = f"Request #{event.request_id} Status Updated ({event.status})"
            message = (
                f"Service request #{event.request_id} changed status: {transition}."
            )

        if event.details:
            message = f"{message} Details: {event.details}"

        return self._provider.send(recipient=recipient, subject=subject, message=message)
