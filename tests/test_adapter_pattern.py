"""Tests for the Adapter Pattern and pluggable NotificationProvider."""

from __future__ import annotations

import io
import unittest

from campus_service.patterns.adapter import (
    ConsoleNotificationAdapter,
    ConsoleNotifier,
    NotificationProvider,
)
from campus_service.patterns.observer import NotificationObserver, RequestEvent
from campus_service.services.notification_service import NotificationService


class FakeEmailAdapter(NotificationProvider):
    """Alternative NotificationProvider simulating an email adapter for testing."""

    def __init__(self) -> None:
        self.outbox: list[tuple[str, str, str]] = []

    def send(self, recipient: str, subject: str, message: str) -> bool:
        self.outbox.append((recipient, subject, message))
        return True


class TestAdapterPattern(unittest.TestCase):
    """Verify ConsoleNotificationAdapter and swappable NotificationProvider implementations."""

    def test_console_notification_adapter_formats_output(self) -> None:
        buffer = io.StringIO()
        adaptee = ConsoleNotifier(stream=buffer)
        adapter = ConsoleNotificationAdapter(console_notifier=adaptee)

        result = adapter.send(
            recipient="Alice Johnson <alice.johnson@campus.edu>",
            subject="Request #42 Status Updated (Assigned)",
            message="Service request #42 changed status: 'Submitted' -> 'Assigned'.",
        )

        self.assertTrue(result)
        output = buffer.getvalue()
        self.assertIn("[NOTIFICATION] Request #42 Status Updated (Assigned)", output)
        self.assertIn("To: Alice Johnson <alice.johnson@campus.edu>", output)
        self.assertIn("'Submitted' -> 'Assigned'", output)

    def test_notification_service_works_with_custom_provider_and_swapping(self) -> None:
        fake_email = FakeEmailAdapter()
        service = NotificationService(provider=fake_email)
        observer = NotificationObserver(service)

        event = RequestEvent(
            event_type="REQUEST_CREATED",
            request_id=7,
            status="Submitted",
            recipient_id=1,
            details="Category: IT Support | Priority: High",
        )
        observer.update(event)

        self.assertEqual(len(fake_email.outbox), 1)
        recipient, subject, message = fake_email.outbox[0]
        self.assertEqual(recipient, "User #1")
        self.assertIn("#7", subject)
        self.assertIn("Submitted", message)

        # Swap provider at runtime without modifying NotificationObserver or RequestService.
        buffer = io.StringIO()
        console_adapter = ConsoleNotificationAdapter(ConsoleNotifier(stream=buffer))
        service.set_provider(console_adapter)

        update_event = RequestEvent(
            event_type="STATUS_CHANGED",
            request_id=7,
            status="Resolved",
            previous_status="In Progress",
            recipient_id=1,
            details="Fixed Wi-Fi adapter.",
        )
        observer.update(update_event)

        self.assertEqual(len(fake_email.outbox), 1)  # Old provider no longer called.
        self.assertIn("Request #7 Status Updated (Resolved)", buffer.getvalue())


if __name__ == "__main__":
    unittest.main()
