"""SQLite repository for service categories."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from typing import Optional

from campus_service.database.connection import DatabaseManager
from campus_service.models.service_category import ServiceCategory


class CategoryRepository:
    """Provides parameterized SQLite data access for service categories."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self._db = db_manager

    @staticmethod
    def _row_to_category(row: sqlite3.Row) -> ServiceCategory:
        return ServiceCategory(
            id=int(row["id"]),
            name=str(row["name"]),
            description=str(row["description"]),
            is_active=bool(row["is_active"]),
            created_at=str(row["created_at"]),
        )

    def create(self, category: ServiceCategory) -> ServiceCategory:
        """Persist a new service category."""
        created_at = category.created_at or datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._db.get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO service_categories (name, description, is_active, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (category.name, category.description, int(category.is_active), created_at),
            )
            category.id = int(cursor.lastrowid)
            category.created_at = created_at
        return category

    def update(self, category: ServiceCategory) -> ServiceCategory:
        """Update an existing service category's name, description, and active flag."""
        if category.id is None:
            raise ValueError("Cannot update a category without an ID.")
        with self._db.get_connection() as conn:
            conn.execute(
                """
                UPDATE service_categories
                SET name = ?, description = ?, is_active = ?
                WHERE id = ?
                """,
                (category.name, category.description, int(category.is_active), category.id),
            )
        return category

    def set_active(self, category_id: int, is_active: bool) -> bool:
        """Activate or deactivate a category by ID. Returns True if updated."""
        with self._db.get_connection() as conn:
            cursor = conn.execute(
                "UPDATE service_categories SET is_active = ? WHERE id = ?",
                (int(is_active), category_id),
            )
            return cursor.rowcount > 0

    def get_by_id(self, category_id: int) -> Optional[ServiceCategory]:
        """Fetch a service category by ID."""
        with self._db.get_connection() as conn:
            row = conn.execute(
                """
                SELECT id, name, description, is_active, created_at
                FROM service_categories
                WHERE id = ?
                """,
                (category_id,),
            ).fetchone()
        return self._row_to_category(row) if row else None

    def get_by_name(self, name: str) -> Optional[ServiceCategory]:
        """Fetch a service category by case-insensitive name."""
        with self._db.get_connection() as conn:
            row = conn.execute(
                """
                SELECT id, name, description, is_active, created_at
                FROM service_categories
                WHERE LOWER(name) = LOWER(?)
                """,
                (name,),
            ).fetchone()
        return self._row_to_category(row) if row else None

    def list_all(self, active_only: bool = False) -> list[ServiceCategory]:
        """List all service categories, optionally filtered to active ones."""
        query = (
            "SELECT id, name, description, is_active, created_at "
            "FROM service_categories "
        )
        if active_only:
            query += "WHERE is_active = 1 "
        query += "ORDER BY id ASC"
        with self._db.get_connection() as conn:
            rows = conn.execute(query).fetchall()
        return [self._row_to_category(row) for row in rows]
