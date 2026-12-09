"""Summary report generation service for administrators."""

from __future__ import annotations

from typing import Any

from campus_service.models.user import User, UserRole
from campus_service.repositories.request_repository import RequestRepository
from campus_service.utils.validators import validate_role


ALL_STATUSES = ("Submitted", "Assigned", "In Progress", "Resolved", "Closed")


class ReportService:
    """Generates summary statistics about campus service requests."""

    def __init__(self, request_repository: RequestRepository) -> None:
        self._request_repo = request_repository

    def generate_summary_report(self, actor: User) -> dict[str, Any]:
        """Return total requests, counts by status, and counts by category (Admin only)."""
        validate_role(actor, (UserRole.ADMIN,), "generate summary reports")

        total = self._request_repo.count_total()
        raw_by_status = self._request_repo.count_by_status()
        by_status = {status: raw_by_status.get(status, 0) for status in ALL_STATUSES}
        by_category = self._request_repo.count_by_category()

        return {
            "total_requests": total,
            "by_status": by_status,
            "by_category": by_category,
        }

    @staticmethod
    def format_report(report: dict[str, Any]) -> str:
        """Format a summary report dictionary as a clean text block for the CLI."""
        lines = [
            "=== Smart Campus Service Summary Report ===",
            f"Total Requests: {report['total_requests']}",
            "",
            "Requests by Status:",
        ]
        for status, count in report["by_status"].items():
            lines.append(f"  - {status:<12}: {count}")

        lines.append("")
        lines.append("Requests by Category:")
        if report["by_category"]:
            for category_name, count in report["by_category"].items():
                lines.append(f"  - {category_name:<24}: {count}")
        else:
            lines.append("  (No categories found)")

        return "\n".join(lines)
