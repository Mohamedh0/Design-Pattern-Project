"""SQLite repository for user records."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from typing import Optional

from campus_service.database.connection import DatabaseManager
from campus_service.models.user import User, UserRole


class UserRepository:
    """Provides parameterized SQLite data access for users."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self._db = db_manager

    @staticmethod
    def _row_to_user(row: sqlite3.Row) -> User:
        return User(
            id=int(row["id"]),
            username=str(row["username"]),
            full_name=str(row["full_name"]),
            email=str(row["email"]),
            role=UserRole(str(row["role"])),
            created_at=str(row["created_at"]),
        )

    def create(self, user: User) -> User:
        """Insert a new user and return the persisted instance."""
        created_at = user.created_at or datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._db.get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO users (username, full_name, email, role, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (user.username, user.full_name, user.email, user.role.value, created_at),
            )
            user.id = int(cursor.lastrowid)
            user.created_at = created_at
        return user

    def get_by_id(self, user_id: int) -> Optional[User]:
        """Fetch a user by primary key."""
        with self._db.get_connection() as conn:
            row = conn.execute(
                "SELECT id, username, full_name, email, role, created_at FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
        return self._row_to_user(row) if row else None

    def get_by_username(self, username: str) -> Optional[User]:
        """Fetch a user by unique username."""
        with self._db.get_connection() as conn:
            row = conn.execute(
                "SELECT id, username, full_name, email, role, created_at FROM users WHERE username = ?",
                (username,),
            ).fetchone()
        return self._row_to_user(row) if row else None

    def list_all(self) -> list[User]:
        """Return all users ordered by role and full name."""
        with self._db.get_connection() as conn:
            rows = conn.execute(
                "SELECT id, username, full_name, email, role, created_at FROM users ORDER BY id ASC"
            ).fetchall()
        return [self._row_to_user(row) for row in rows]

    def list_by_role(self, role: UserRole) -> list[User]:
        """Return all users matching a specific role."""
        with self._db.get_connection() as conn:
            rows = conn.execute(
                """
                SELECT id, username, full_name, email, role, created_at
                FROM users
                WHERE role = ?
                ORDER BY full_name ASC
                """,
                (role.value,),
            ).fetchall()
        return [self._row_to_user(row) for row in rows]
