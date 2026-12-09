"""SQLite database connection management and initialization."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


DEFAULT_DB_PATH = Path(__file__).resolve().parents[3] / "data" / "campus_service.db"
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


class DatabaseManager:
    """Manages SQLite connections, schema initialization, and demo data seeding."""

    def __init__(self, db_path: str | Path = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)

    @contextmanager
    def get_connection(self) -> Iterator[sqlite3.Connection]:
        """Yield a configured SQLite connection, committing/rolling back and closing it."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def initialize_database(self) -> None:
        """Create database tables if they do not already exist."""
        schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
        with self.get_connection() as conn:
            conn.executescript(schema_sql)

    def seed_default_data(self) -> None:
        """Insert default demo users and service categories on first run."""
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")

        default_users = [
            ("alice_student", "Alice Johnson", "alice.johnson@campus.edu", "student", now),
            ("omar_student", "Omar Hassan", "omar.hassan@campus.edu", "student", now),
            ("bob_staff", "Bob Smith", "bob.smith@campus.edu", "staff", now),
            ("sara_staff", "Sara Lee", "sara.lee@campus.edu", "staff", now),
            ("admin_user", "Dr. Nadia Admin", "admin@campus.edu", "admin", now),
        ]

        default_categories = [
            (
                "Classroom Maintenance",
                "Repairs for desks, lighting, projectors, and HVAC in classrooms.",
                1,
                now,
            ),
            (
                "IT Support",
                "Wi-Fi issues, lab computer troubleshooting, and campus account support.",
                1,
                now,
            ),
            (
                "Equipment Borrowing",
                "Short-term loans of cameras, microphones, adapters, and lab kits.",
                1,
                now,
            ),
            (
                "Facility Reservations",
                "Booking study rooms, auditoriums, and sports or event spaces.",
                1,
                now,
            ),
        ]

        with self.get_connection() as conn:
            conn.executemany(
                """
                INSERT OR IGNORE INTO users (username, full_name, email, role, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                default_users,
            )
            conn.executemany(
                """
                INSERT OR IGNORE INTO service_categories (name, description, is_active, created_at)
                VALUES (?, ?, ?, ?)
                """,
                default_categories,
            )
