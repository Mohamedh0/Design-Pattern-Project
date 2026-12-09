"""SQLite repository for service requests and request history."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from typing import Optional

from campus_service.database.connection import DatabaseManager
from campus_service.models.request_history import RequestHistory
from campus_service.models.service_request import Priority, ServiceRequest


class RequestRepository:
    """Provides parameterized SQLite data access for requests, history, and aggregations."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self._db = db_manager

    @staticmethod
    def _row_to_request(row: sqlite3.Row) -> ServiceRequest:
        return ServiceRequest(
            id=int(row["id"]),
            category_id=int(row["category_id"]),
            description=str(row["description"]),
            priority=Priority(str(row["priority"])),
            status=str(row["status"]),
            created_by=int(row["created_by"]),
            assigned_to=int(row["assigned_to"]) if row["assigned_to"] is not None else None,
            attachment_ref=str(row["attachment_ref"]) if row["attachment_ref"] is not None else None,
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
        )

    @staticmethod
    def _row_to_history(row: sqlite3.Row) -> RequestHistory:
        return RequestHistory(
            id=int(row["id"]),
            request_id=int(row["request_id"]),
            old_status=str(row["old_status"]) if row["old_status"] is not None else None,
            new_status=str(row["new_status"]),
            changed_by=int(row["changed_by"]),
            note=str(row["note"]),
            changed_at=str(row["changed_at"]),
        )

    def create(self, request: ServiceRequest) -> ServiceRequest:
        """Insert a new service request and populate its generated ID."""
        with self._db.get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO service_requests (
                    category_id, description, priority, status,
                    created_by, assigned_to, attachment_ref, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    request.category_id,
                    request.description,
                    request.priority.value,
                    request.status,
                    request.created_by,
                    request.assigned_to,
                    request.attachment_ref,
                    request.created_at,
                    request.updated_at,
                ),
            )
            request.id = int(cursor.lastrowid)
        return request

    def update(self, request: ServiceRequest) -> ServiceRequest:
        """Persist changes to an existing service request."""
        if request.id is None:
            raise ValueError("Cannot update a service request without an ID.")
        with self._db.get_connection() as conn:
            conn.execute(
                """
                UPDATE service_requests
                SET category_id = ?,
                    description = ?,
                    priority = ?,
                    status = ?,
                    assigned_to = ?,
                    attachment_ref = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    request.category_id,
                    request.description,
                    request.priority.value,
                    request.status,
                    request.assigned_to,
                    request.attachment_ref,
                    request.updated_at,
                    request.id,
                ),
            )
        return request

    def get_by_id(self, request_id: int) -> Optional[ServiceRequest]:
        """Fetch a single service request by ID."""
        with self._db.get_connection() as conn:
            row = conn.execute(
                """
                SELECT id, category_id, description, priority, status,
                       created_by, assigned_to, attachment_ref, created_at, updated_at
                FROM service_requests
                WHERE id = ?
                """,
                (request_id,),
            ).fetchone()
        return self._row_to_request(row) if row else None

    def list_all(self) -> list[ServiceRequest]:
        """Return all service requests ordered newest-first."""
        with self._db.get_connection() as conn:
            rows = conn.execute(
                """
                SELECT id, category_id, description, priority, status,
                       created_by, assigned_to, attachment_ref, created_at, updated_at
                FROM service_requests
                ORDER BY id DESC
                """
            ).fetchall()
        return [self._row_to_request(row) for row in rows]

    def list_by_creator(self, user_id: int) -> list[ServiceRequest]:
        """Return all requests created by a specific user."""
        with self._db.get_connection() as conn:
            rows = conn.execute(
                """
                SELECT id, category_id, description, priority, status,
                       created_by, assigned_to, attachment_ref, created_at, updated_at
                FROM service_requests
                WHERE created_by = ?
                ORDER BY id DESC
                """,
                (user_id,),
            ).fetchall()
        return [self._row_to_request(row) for row in rows]

    def list_by_assignee(self, staff_id: int) -> list[ServiceRequest]:
        """Return all requests assigned to a specific staff member."""
        with self._db.get_connection() as conn:
            rows = conn.execute(
                """
                SELECT id, category_id, description, priority, status,
                       created_by, assigned_to, attachment_ref, created_at, updated_at
                FROM service_requests
                WHERE assigned_to = ?
                ORDER BY id DESC
                """,
                (staff_id,),
            ).fetchall()
        return [self._row_to_request(row) for row in rows]

    def add_history(self, entry: RequestHistory) -> RequestHistory:
        """Record a status change entry in the request_history table."""
        changed_at = entry.changed_at or datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._db.get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO request_history (
                    request_id, old_status, new_status, changed_by, note, changed_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    entry.request_id,
                    entry.old_status,
                    entry.new_status,
                    entry.changed_by,
                    entry.note,
                    changed_at,
                ),
            )
            entry.id = int(cursor.lastrowid)
            entry.changed_at = changed_at
        return entry

    def get_history(self, request_id: int) -> list[RequestHistory]:
        """Retrieve the chronological status history for a request."""
        with self._db.get_connection() as conn:
            rows = conn.execute(
                """
                SELECT id, request_id, old_status, new_status, changed_by, note, changed_at
                FROM request_history
                WHERE request_id = ?
                ORDER BY id ASC
                """,
                (request_id,),
            ).fetchall()
        return [self._row_to_history(row) for row in rows]

    def count_total(self) -> int:
        """Count total number of service requests."""
        with self._db.get_connection() as conn:
            row = conn.execute("SELECT COUNT(*) AS total FROM service_requests").fetchone()
        return int(row["total"]) if row else 0

    def count_by_status(self) -> dict[str, int]:
        """Count service requests grouped by current status."""
        with self._db.get_connection() as conn:
            rows = conn.execute(
                """
                SELECT status, COUNT(*) AS count
                FROM service_requests
                GROUP BY status
                ORDER BY status ASC
                """
            ).fetchall()
        return {str(row["status"]): int(row["count"]) for row in rows}

    def count_by_category(self) -> dict[str, int]:
        """Count service requests grouped by category name."""
        with self._db.get_connection() as conn:
            rows = conn.execute(
                """
                SELECT c.name AS category_name, COUNT(r.id) AS count
                FROM service_categories c
                LEFT JOIN service_requests r ON r.category_id = c.id
                GROUP BY c.id, c.name
                ORDER BY c.name ASC
                """
            ).fetchall()
        return {str(row["category_name"]): int(row["count"]) for row in rows}
