"""Application entry point for the Smart Campus Service System."""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure the src/ directory is importable when running `python main.py` from project root.
PROJECT_ROOT = Path(__file__).resolve().parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from campus_service.cli.menu import CampusServiceCLI
from campus_service.database.connection import DEFAULT_DB_PATH, DatabaseManager
from campus_service.patterns.adapter import ConsoleNotificationAdapter
from campus_service.patterns.observer import NotificationObserver, RequestEventSubject
from campus_service.repositories.category_repository import CategoryRepository
from campus_service.repositories.request_repository import RequestRepository
from campus_service.repositories.user_repository import UserRepository
from campus_service.services.category_service import CategoryService
from campus_service.services.notification_service import NotificationService
from campus_service.services.report_service import ReportService
from campus_service.services.request_service import RequestService


def build_application(db_path: Path = DEFAULT_DB_PATH) -> CampusServiceCLI:
    """Compose database, repositories, design patterns, services, and CLI."""
    db_manager = DatabaseManager(db_path=db_path)
    db_manager.initialize_database()
    db_manager.seed_default_data()

    user_repo = UserRepository(db_manager)
    category_repo = CategoryRepository(db_manager)
    request_repo = RequestRepository(db_manager)

    # Adapter Pattern: swap ConsoleNotificationAdapter for any NotificationProvider.
    notification_provider = ConsoleNotificationAdapter()
    notification_service = NotificationService(
        provider=notification_provider,
        user_repository=user_repo,
    )

    # Observer Pattern: subscribe NotificationObserver to RequestEventSubject.
    event_subject = RequestEventSubject()
    notification_observer = NotificationObserver(notification_service)
    event_subject.subscribe(notification_observer)

    category_service = CategoryService(category_repo)
    request_service = RequestService(
        request_repository=request_repo,
        category_repository=category_repo,
        user_repository=user_repo,
        event_subject=event_subject,
    )
    report_service = ReportService(request_repo)

    return CampusServiceCLI(
        user_repository=user_repo,
        category_service=category_service,
        request_service=request_service,
        report_service=report_service,
    )


def main() -> None:
    """Launch the Smart Campus Service System CLI."""
    cli = build_application()
    cli.run()


if __name__ == "__main__":
    main()
