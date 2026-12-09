"""Domain models for the Smart Campus Service System."""

from campus_service.models.request_history import RequestHistory
from campus_service.models.service_category import ServiceCategory
from campus_service.models.service_request import Priority, ServiceRequest
from campus_service.models.user import User, UserRole

__all__ = [
    "Priority",
    "RequestHistory",
    "ServiceCategory",
    "ServiceRequest",
    "User",
    "UserRole",
]
