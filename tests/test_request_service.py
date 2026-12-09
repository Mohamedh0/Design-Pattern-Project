"""Tests for RequestService, history recording, persistence, categories, and reports."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from campus_service.database.connection import DatabaseManager
from campus_service.models.service_request import Priority
from campus_service.models.user import User
from campus_service.patterns.adapter import NotificationProvider
from campus_service.patterns.observer import NotificationObserver, RequestEventSubject
from campus_service.patterns.state import InvalidStateTransitionError
from campus_service.repositories.category_repository import CategoryRepository
from campus_service.repositories.request_repository import RequestRepository
from campus_service.repositories.user_repository import UserRepository
from campus_service.services.category_service import CategoryService
from campus_service.services.notification_service import NotificationService
from campus_service.services.report_service import ReportService
from campus_service.services.request_service import RequestService
from campus_service.utils.validators import ValidationError


class InMemoryNotificationProvider(NotificationProvider):
    """Silent test double for NotificationProvider."""

    def __init__(self) -> None:
        self.sent: list[dict[str, str]] = []

    def send(self, recipient: str, subject: str, message: str) -> bool:
        self.sent.append({"recipient": recipient, "subject": subject, "message": message})
        return True


class TestRequestService(unittest.TestCase):
    """End-to-end tests using an isolated temporary SQLite database."""

    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self._temp_dir.name) / "test_campus.db"
        self.db_manager = DatabaseManager(db_path=self.db_path)
        self.db_manager.initialize_database()
        self.db_manager.seed_default_data()

        self.user_repo = UserRepository(self.db_manager)
        self.category_repo = CategoryRepository(self.db_manager)
        self.request_repo = RequestRepository(self.db_manager)

        self.provider = InMemoryNotificationProvider()
        self.notification_service = NotificationService(self.provider, self.user_repo)
        self.event_subject = RequestEventSubject()
        self.event_subject.subscribe(NotificationObserver(self.notification_service))

        self.category_service = CategoryService(self.category_repo)
        self.request_service = RequestService(
            request_repository=self.request_repo,
            category_repository=self.category_repo,
            user_repository=self.user_repo,
            event_subject=self.event_subject,
        )
        self.report_service = ReportService(self.request_repo)

        self.student = self._require_user("alice_student")
        self.staff = self._require_user("bob_staff")
        self.other_staff = self._require_user("sara_staff")
        self.admin = self._require_user("admin_user")

    def tearDown(self) -> None:
        self._temp_dir.cleanup()

    def _require_user(self, username: str) -> User:
        user = self.user_repo.get_by_username(username)
        assert user is not None
        return user

    def test_create_request_successfully(self) -> None:
        categories = self.category_service.list_categories(active_only=True)
        created = self.request_service.create_request(
            actor=self.student,
            category_id=categories[0].id,  # type: ignore[arg-type]
            description="Projector in Room 204 is flickering.",
            priority="High",
            attachment_ref="room204_photo.jpg",
        )

        self.assertIsNotNone(created.id)
        self.assertEqual(created.status, "Submitted")
        self.assertEqual(created.priority, Priority.HIGH)
        self.assertEqual(created.created_by, self.student.id)
        self.assertEqual(created.attachment_ref, "room204_photo.jpg")
        self.assertEqual(len(self.provider.sent), 1)
        self.assertIn(f"#{created.id}", self.provider.sent[0]["subject"])

    def test_assign_request_and_complete_lifecycle_with_history(self) -> None:
        categories = self.category_service.list_categories(active_only=True)
        req = self.request_service.create_request(
            actor=self.student,
            category_id=categories[1].id,  # type: ignore[arg-type]
            description="Wi-Fi drops repeatedly in Science Lab B.",
            priority="Urgent",
        )

        assigned = self.request_service.assign_request(
            actor=self.admin,
            request_id=req.id,  # type: ignore[arg-type]
            staff_id=self.staff.id,  # type: ignore[arg-type]
            note="Assigned to network technician.",
        )
        self.assertEqual(assigned.status, "Assigned")
        self.assertEqual(assigned.assigned_to, self.staff.id)

        in_progress = self.request_service.start_request(
            actor=self.staff,
            request_id=req.id,  # type: ignore[arg-type]
            note="Inspecting access point.",
        )
        self.assertEqual(in_progress.status, "In Progress")

        resolved = self.request_service.resolve_request(
            actor=self.staff,
            request_id=req.id,  # type: ignore[arg-type]
            note="Replaced faulty router cable.",
        )
        self.assertEqual(resolved.status, "Resolved")

        closed = self.request_service.close_request(
            actor=self.staff,
            request_id=req.id,  # type: ignore[arg-type]
            note="Verified stable connection.",
        )
        self.assertEqual(closed.status, "Closed")

        history = self.request_service.get_request_history(req.id)  # type: ignore[arg-type]
        self.assertEqual(len(history), 5)
        self.assertEqual(
            [(h.old_status, h.new_status) for h in history],
            [
                (None, "Submitted"),
                ("Submitted", "Assigned"),
                ("Assigned", "In Progress"),
                ("In Progress", "Resolved"),
                ("Resolved", "Closed"),
            ],
        )
        self.assertEqual(len(self.provider.sent), 5)

    def test_database_persistence_across_new_repository_instances(self) -> None:
        categories = self.category_service.list_categories(active_only=True)
        created = self.request_service.create_request(
            actor=self.student,
            category_id=categories[0].id,  # type: ignore[arg-type]
            description="Broken whiteboard marker tray in Room 101.",
            priority="Low",
        )

        # Open a brand-new DatabaseManager and RequestRepository against the same SQLite file.
        fresh_db = DatabaseManager(db_path=self.db_path)
        fresh_repo = RequestRepository(fresh_db)
        reloaded = fresh_repo.get_by_id(created.id)  # type: ignore[arg-type]

        self.assertIsNotNone(reloaded)
        assert reloaded is not None
        self.assertEqual(reloaded.description, "Broken whiteboard marker tray in Room 101.")
        self.assertEqual(reloaded.status, "Submitted")
        self.assertEqual(len(fresh_repo.get_history(created.id)), 1)  # type: ignore[arg-type]

    def test_permissions_and_invalid_workflow_actions(self) -> None:
        categories = self.category_service.list_categories(active_only=True)
        req = self.request_service.create_request(
            actor=self.student,
            category_id=categories[0].id,  # type: ignore[arg-type]
            description="Air conditioner making loud noise in Hall C.",
            priority="Medium",
        )

        # Student cannot assign requests.
        with self.assertRaises(PermissionError):
            self.request_service.assign_request(
                self.student, req.id, self.staff.id  # type: ignore[arg-type]
            )

        # Cannot assign to a non-staff user.
        with self.assertRaises(ValidationError):
            self.request_service.assign_request(
                self.admin, req.id, self.student.id  # type: ignore[arg-type]
            )

        self.request_service.assign_request(
            self.admin, req.id, self.staff.id  # type: ignore[arg-type]
        )

        # Unassigned staff member cannot start another staff member's request.
        with self.assertRaises(PermissionError):
            self.request_service.start_request(self.other_staff, req.id)  # type: ignore[arg-type]

        # Assigned staff cannot resolve before starting progress.
        with self.assertRaises(InvalidStateTransitionError):
            self.request_service.resolve_request(self.staff, req.id)  # type: ignore[arg-type]

    def test_category_management_and_report_generation(self) -> None:
        new_cat = self.category_service.create_category(
            actor=self.admin,
            name="Parking Permits",
            description="Campus parking passes and gate access.",
        )
        self.assertIsNotNone(new_cat.id)

        categories = self.category_service.list_categories(active_only=True)
        req1 = self.request_service.create_request(
            actor=self.student,
            category_id=categories[0].id,  # type: ignore[arg-type]
            description="Replace flickering ceiling bulb in Room 302.",
            priority="Low",
        )
        req2 = self.request_service.create_request(
            actor=self.student,
            category_id=new_cat.id,  # type: ignore[arg-type]
            description="Request temporary student parking permit.",
            priority="Medium",
        )
        self.request_service.assign_request(
            self.admin, req1.id, self.staff.id  # type: ignore[arg-type]
        )

        report = self.report_service.generate_summary_report(self.admin)
        self.assertEqual(report["total_requests"], 2)
        self.assertEqual(report["by_status"]["Submitted"], 1)
        self.assertEqual(report["by_status"]["Assigned"], 1)
        self.assertEqual(report["by_status"]["Closed"], 0)
        self.assertEqual(report["by_category"]["Parking Permits"], 1)
        self.assertEqual(report["by_category"][categories[0].name], 1)

        formatted = self.report_service.format_report(report)
        self.assertIn("Total Requests: 2", formatted)
        self.assertIn("Parking Permits", formatted)

        # Non-admin cannot generate reports.
        with self.assertRaises(PermissionError):
            self.report_service.generate_summary_report(self.student)
        self.assertIsNotNone(req2.id)


if __name__ == "__main__":
    unittest.main()
