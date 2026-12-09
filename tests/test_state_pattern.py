"""Tests for the State Pattern implementation."""

from __future__ import annotations

import unittest

from campus_service.models.service_request import Priority, ServiceRequest
from campus_service.patterns.state import (
    AssignedState,
    ClosedState,
    InProgressState,
    InvalidStateTransitionError,
    ResolvedState,
    SubmittedState,
    state_from_name,
)


class TestStatePattern(unittest.TestCase):
    """Verify concrete state objects control valid and invalid transitions."""

    def _make_request(self, status: str = "Submitted") -> ServiceRequest:
        return ServiceRequest(
            id=101,
            category_id=1,
            description="Broken desk in Lecture Hall A.",
            priority=Priority.MEDIUM,
            created_by=1,
            status=status,
        )

    def test_valid_full_state_lifecycle(self) -> None:
        req = self._make_request()
        self.assertIsInstance(req.state, SubmittedState)
        self.assertEqual(req.allowed_transitions(), ["Assigned"])

        req.assign(staff_id=3)
        self.assertIsInstance(req.state, AssignedState)
        self.assertEqual(req.status, "Assigned")
        self.assertEqual(req.assigned_to, 3)

        req.start_progress()
        self.assertIsInstance(req.state, InProgressState)
        self.assertEqual(req.status, "In Progress")

        req.resolve()
        self.assertIsInstance(req.state, ResolvedState)
        self.assertEqual(req.status, "Resolved")

        req.close()
        self.assertIsInstance(req.state, ClosedState)
        self.assertEqual(req.status, "Closed")
        self.assertEqual(req.allowed_transitions(), [])

    def test_invalid_transitions_from_submitted(self) -> None:
        req = self._make_request("Submitted")
        with self.assertRaises(InvalidStateTransitionError):
            req.start_progress()
        with self.assertRaises(InvalidStateTransitionError):
            req.resolve()
        with self.assertRaises(InvalidStateTransitionError):
            req.close()

    def test_invalid_transitions_from_assigned(self) -> None:
        req = self._make_request("Assigned")
        with self.assertRaises(InvalidStateTransitionError):
            req.assign(staff_id=4)
        with self.assertRaises(InvalidStateTransitionError):
            req.resolve()
        with self.assertRaises(InvalidStateTransitionError):
            req.close()

    def test_invalid_transitions_from_in_progress(self) -> None:
        req = self._make_request("In Progress")
        with self.assertRaises(InvalidStateTransitionError):
            req.assign(staff_id=4)
        with self.assertRaises(InvalidStateTransitionError):
            req.start_progress()
        with self.assertRaises(InvalidStateTransitionError):
            req.close()

    def test_invalid_transitions_from_resolved(self) -> None:
        req = self._make_request("Resolved")
        with self.assertRaises(InvalidStateTransitionError):
            req.assign(staff_id=4)
        with self.assertRaises(InvalidStateTransitionError):
            req.start_progress()
        with self.assertRaises(InvalidStateTransitionError):
            req.resolve()

    def test_closed_is_terminal_state(self) -> None:
        req = self._make_request("Closed")
        with self.assertRaises(InvalidStateTransitionError):
            req.assign(staff_id=4)
        with self.assertRaises(InvalidStateTransitionError):
            req.start_progress()
        with self.assertRaises(InvalidStateTransitionError):
            req.resolve()
        with self.assertRaises(InvalidStateTransitionError):
            req.close()

    def test_unknown_state_name_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            state_from_name("Cancelled")


if __name__ == "__main__":
    unittest.main()
