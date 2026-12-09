"""Tests for input validation helpers and invalid request rejection."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from campus_service.database.connection import DatabaseManager
from campus_service.models.service_request import Priority
from campus_service.patterns.observer import RequestEventSubject
from campus_service.repositories.category_repository import CategoryRepository
from campus_service.repositories.request_repository import RequestRepository
from campus_service.repositories.user_repository import UserRepository
from campus_service.services.category_service import CategoryService
from campus_service.services.request_service import RequestService
from campus_service.utils.validators import (
    ValidationError,
    validate_attachment_ref,
    validate_category_name,
    validate_non_empty_text,
    validate_positive_int,
    validate_priority,
)


class TestValidation(unittest.TestCase):
    """Verify validators and RequestService reject malformed or invalid input."""

    def test_validate_non_empty_text(self) -> None:
        self.assertEqual(validate_non_empty_text("  Hello  ", "Field"), "Hello")
        with self.assertRaises(ValidationError):
            validate_non_empty_text("   ", "Field", min_length=1)
        with self.assertRaises(ValidationError):
            validate_non_empty_text("abc", "Description", min_length=5)

    def test_validate_priority(self) -> None:
        self.assertEqual(validate_priority("high"), Priority.HIGH)
        self.assertEqual(validate_priority("URGENT"), Priority.URGENT)
        self.assertEqual(validate_priority(Priority.LOW), Priority.LOW)
        with self.assertRaises(ValidationError):
            validate_priority("Critical")
        with self.assertRaises(ValidationError):
            validate_priority("")

    def test_validate_positive_int(self) -> None:
        self.assertEqual(validate_positive_int("12", "Request ID"), 12)
        with self.assertRaises(ValidationError):
            validate_positive_int("0", "Request ID")
        with self.assertRaises(ValidationError):
            validate_positive_int("-5", "Request ID")
        with self.assertRaises(ValidationError):
            validate_positive_int("abc", "Request ID")

    def test_validate_attachment_ref(self) -> None:
        self.assertIsNone(validate_attachment_ref(None))
        self.assertIsNone(validate_attachment_ref("   "))
        self.assertEqual(validate_attachment_ref("docs/ticket_1.pdf"), "docs/ticket_1.pdf")
        with self.assertRaises(ValidationError):
            validate_attachment_ref("bad;rm -rf /")

    def test_validate_category_name(self) -> None:
        self.assertEqual(validate_category_name("  Library Support  "), "Library Support")
        with self.assertRaises(ValidationError):
            validate_category_name("A")

    def test_request_service_rejects_invalid_inputs(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            db_manager = DatabaseManager(Path(temp_dir) / "validation_test.db")
            db_manager.initialize_database()
            db_manager.seed_default_data()

            user_repo = UserRepository(db_manager)
            category_repo = CategoryRepository(db_manager)
            request_repo = RequestRepository(db_manager)
            category_service = CategoryService(category_repo)
            request_service = RequestService(
                request_repo, category_repo, user_repo, RequestEventSubject()
            )

            student = user_repo.get_by_username("alice_student")
            admin = user_repo.get_by_username("admin_user")
            assert student and admin
            categories = category_repo.list_all(active_only=True)

            # Description too short.
            with self.assertRaises(ValidationError):
                request_service.create_request(
                    actor=student,
                    category_id=categories[0].id,  # type: ignore[arg-type]
                    description="Fix",
                    priority="Low",
                )

            # Invalid priority.
            with self.assertRaises(ValidationError):
                request_service.create_request(
                    actor=student,
                    category_id=categories[0].id,  # type: ignore[arg-type]
                    description="Projector bulb needs replacement.",
                    priority="SuperHigh",
                )

            # Non-existent category.
            with self.assertRaises(ValidationError):
                request_service.create_request(
                    actor=student,
                    category_id=9999,
                    description="Projector bulb needs replacement.",
                    priority="Medium",
                )

            # Inactive category cannot accept new requests.
            category_service.set_category_active(admin, categories[0].id, False)  # type: ignore[arg-type]
            with self.assertRaises(ValidationError):
                request_service.create_request(
                    actor=student,
                    category_id=categories[0].id,  # type: ignore[arg-type]
                    description="Projector bulb needs replacement.",
                    priority="Medium",
                )


if __name__ == "__main__":
    unittest.main()
