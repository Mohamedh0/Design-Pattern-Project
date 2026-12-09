"""Tests for the Observer Pattern implementation."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from campus_service.database.connection import DatabaseManager
from campus_service.patterns.observer import (
    Observer,
    RequestEvent,
    RequestEventSubject,
)
from campus_service.repositories.category_repository import CategoryRepository
from campus_service.repositories.request_repository import RequestRepository
from campus_service.repositories.user_repository import UserRepository
from campus_service.services.request_service import RequestService


class RecordingObserver(Observer):
    """Test observer that records every RequestEvent it receives."""

    def __init__(self) -> None:
        self.events: list[RequestEvent] = []

    def update(self, event: RequestEvent) -> None:
        self.events.append(event)


class TestObserverPattern(unittest.TestCase):
    """Verify Observer subscription, unsubscription, and RequestService event publishing."""

    def test_subscribe_notify_and_unsubscribe(self) -> None:
        subject = RequestEventSubject()
        obs1 = RecordingObserver()
        obs2 = RecordingObserver()

        subject.subscribe(obs1)
        subject.subscribe(obs1)  # Duplicate subscription should be ignored.
        subject.subscribe(obs2)
        self.assertEqual(len(subject.observers), 2)

        first_event = RequestEvent(
            event_type="REQUEST_CREATED",
            request_id=10,
            status="Submitted",
            recipient_id=1,
        )
        subject.notify(first_event)

        self.assertEqual(len(obs1.events), 1)
        self.assertEqual(len(obs2.events), 1)
        self.assertEqual(obs1.events[0].request_id, 10)

        subject.unsubscribe(obs1)
        second_event = RequestEvent(
            event_type="STATUS_CHANGED",
            request_id=10,
            status="Assigned",
            previous_status="Submitted",
            recipient_id=1,
        )
        subject.notify(second_event)

        self.assertEqual(len(obs1.events), 1)
        self.assertEqual(len(obs2.events), 2)
        self.assertEqual(obs2.events[1].status, "Assigned")

    def test_request_service_publishes_events_on_create_and_update(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            db_manager = DatabaseManager(Path(temp_dir) / "observer_test.db")
            db_manager.initialize_database()
            db_manager.seed_default_data()

            user_repo = UserRepository(db_manager)
            category_repo = CategoryRepository(db_manager)
            request_repo = RequestRepository(db_manager)
            subject = RequestEventSubject()
            observer = RecordingObserver()
            subject.subscribe(observer)

            service = RequestService(request_repo, category_repo, user_repo, subject)
            student = user_repo.get_by_username("alice_student")
            admin = user_repo.get_by_username("admin_user")
            staff = user_repo.get_by_username("bob_staff")
            assert student and admin and staff

            categories = category_repo.list_all(active_only=True)
            req = service.create_request(
                actor=student,
                category_id=categories[0].id,  # type: ignore[arg-type]
                description="Need HDMI cable for presentation in Room 105.",
                priority="High",
            )
            service.assign_request(admin, req.id, staff.id)  # type: ignore[arg-type]
            service.start_request(staff, req.id)  # type: ignore[arg-type]

            self.assertEqual(len(observer.events), 3)
            self.assertEqual(observer.events[0].event_type, "REQUEST_CREATED")
            self.assertEqual(observer.events[0].request_id, req.id)
            self.assertEqual(observer.events[0].status, "Submitted")

            self.assertEqual(observer.events[1].event_type, "STATUS_CHANGED")
            self.assertEqual(observer.events[1].previous_status, "Submitted")
            self.assertEqual(observer.events[1].status, "Assigned")

            self.assertEqual(observer.events[2].previous_status, "Assigned")
            self.assertEqual(observer.events[2].status, "In Progress")


if __name__ == "__main__":
    unittest.main()
