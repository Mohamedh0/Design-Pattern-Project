"""Core service request workflow integrating State and Observer patterns."""

from __future__ import annotations

from typing import Optional

from campus_service.models.request_history import RequestHistory
from campus_service.models.service_request import Priority, ServiceRequest
from campus_service.models.user import User, UserRole
from campus_service.patterns.observer import RequestEvent, Subject
from campus_service.repositories.category_repository import CategoryRepository
from campus_service.repositories.request_repository import RequestRepository
from campus_service.repositories.user_repository import UserRepository
from campus_service.utils.validators import (
    ValidationError,
    validate_attachment_ref,
    validate_non_empty_text,
    validate_positive_int,
    validate_priority,
    validate_role,
)


class RequestService:
    """Coordinates request creation, State Pattern transitions, history, and Observer events."""

    def __init__(
        self,
        request_repository: RequestRepository,
        category_repository: CategoryRepository,
        user_repository: UserRepository,
        event_subject: Subject,
    ) -> None:
        self._request_repo = request_repository
        self._category_repo = category_repository
        self._user_repo = user_repository
        self._event_subject = event_subject

    @property
    def event_subject(self) -> Subject:
        """Return the Subject used to publish request lifecycle events."""
        return self._event_subject

    def create_request(
        self,
        actor: User,
        category_id: int | str,
        description: str,
        priority: str | Priority,
        attachment_ref: Optional[str] = None,
    ) -> ServiceRequest:
        """Create a new campus service request in the Submitted state."""
        validate_role(
            actor,
            (UserRole.STUDENT, UserRole.STAFF, UserRole.ADMIN),
            "create a service request",
        )
        if actor.id is None:
            raise ValidationError("Actor must be a persisted user with a valid ID.")

        parsed_category_id = validate_positive_int(category_id, "Category ID")
        category = self._category_repo.get_by_id(parsed_category_id)
        if category is None:
            raise ValidationError(f"Service category #{parsed_category_id} does not exist.")
        if not category.is_active:
            raise ValidationError(
                f"Service category '{category.name}' is currently inactive."
            )

        cleaned_description = validate_non_empty_text(
            description, "Description", min_length=5, max_length=500
        )
        validated_priority = validate_priority(priority)
        cleaned_attachment = validate_attachment_ref(attachment_ref)

        request = ServiceRequest(
            id=None,
            category_id=parsed_category_id,
            description=cleaned_description,
            priority=validated_priority,
            created_by=actor.id,
            status="Submitted",
            attachment_ref=cleaned_attachment,
        )
        saved_request = self._request_repo.create(request)

        self._request_repo.add_history(
            RequestHistory(
                id=None,
                request_id=saved_request.id,  # type: ignore[arg-type]
                old_status=None,
                new_status=saved_request.status,
                changed_by=actor.id,
                note=f"Request submitted under '{category.name}' (Priority: {validated_priority.value}).",
            )
        )

        self._event_subject.notify(
            RequestEvent(
                event_type="REQUEST_CREATED",
                request_id=saved_request.id,  # type: ignore[arg-type]
                status=saved_request.status,
                previous_status=None,
                recipient_id=saved_request.created_by,
                actor_id=actor.id,
                details=f"Category: {category.name} | Priority: {validated_priority.value}",
            )
        )
        return saved_request

    def assign_request(
        self,
        actor: User,
        request_id: int | str,
        staff_id: int | str,
        note: str = "",
    ) -> ServiceRequest:
        """Assign a Submitted request to a staff member (Administrator only)."""
        validate_role(actor, (UserRole.ADMIN,), "assign service requests")
        if actor.id is None:
            raise ValidationError("Actor must be a persisted user with a valid ID.")

        request = self.get_request(request_id)
        parsed_staff_id = validate_positive_int(staff_id, "Staff ID")
        staff_member = self._user_repo.get_by_id(parsed_staff_id)
        if staff_member is None:
            raise ValidationError(f"Staff member #{parsed_staff_id} does not exist.")
        if staff_member.role != UserRole.STAFF:
            raise ValidationError(
                f"User '{staff_member.full_name}' is not a staff member and cannot be assigned requests."
            )

        previous_status = request.status
        # State Pattern: delegates validation and transition to the active RequestState.
        request.assign(parsed_staff_id)
        updated_request = self._request_repo.update(request)

        history_note = note.strip() or f"Assigned to {staff_member.full_name}."
        self._record_and_notify_transition(
            request=updated_request,
            previous_status=previous_status,
            actor_id=actor.id,
            note=history_note,
        )
        return updated_request

    def start_request(
        self,
        actor: User,
        request_id: int | str,
        note: str = "",
    ) -> ServiceRequest:
        """Accept an Assigned request and move it to In Progress (Assigned Staff only)."""
        validate_role(actor, (UserRole.STAFF,), "start work on service requests")
        if actor.id is None:
            raise ValidationError("Actor must be a persisted user with a valid ID.")

        request = self.get_request(request_id)
        self._ensure_assigned_staff(actor, request, "start work on")

        previous_status = request.status
        request.start_progress()
        updated_request = self._request_repo.update(request)

        history_note = note.strip() or f"Work started by {actor.full_name}."
        self._record_and_notify_transition(
            request=updated_request,
            previous_status=previous_status,
            actor_id=actor.id,
            note=history_note,
        )
        return updated_request

    def resolve_request(
        self,
        actor: User,
        request_id: int | str,
        note: str = "",
    ) -> ServiceRequest:
        """Mark an In Progress request as Resolved (Assigned Staff only)."""
        validate_role(actor, (UserRole.STAFF,), "resolve service requests")
        if actor.id is None:
            raise ValidationError("Actor must be a persisted user with a valid ID.")

        request = self.get_request(request_id)
        self._ensure_assigned_staff(actor, request, "resolve")

        previous_status = request.status
        request.resolve()
        updated_request = self._request_repo.update(request)

        history_note = note.strip() or f"Resolved by {actor.full_name}."
        self._record_and_notify_transition(
            request=updated_request,
            previous_status=previous_status,
            actor_id=actor.id,
            note=history_note,
        )
        return updated_request

    def close_request(
        self,
        actor: User,
        request_id: int | str,
        note: str = "",
    ) -> ServiceRequest:
        """Close a Resolved request (Assigned Staff or Administrator)."""
        validate_role(actor, (UserRole.STAFF, UserRole.ADMIN), "close service requests")
        if actor.id is None:
            raise ValidationError("Actor must be a persisted user with a valid ID.")

        request = self.get_request(request_id)
        if actor.role == UserRole.STAFF:
            self._ensure_assigned_staff(actor, request, "close")

        previous_status = request.status
        request.close()
        updated_request = self._request_repo.update(request)

        history_note = note.strip() or f"Closed by {actor.full_name}."
        self._record_and_notify_transition(
            request=updated_request,
            previous_status=previous_status,
            actor_id=actor.id,
            note=history_note,
        )
        return updated_request

    def get_request(self, request_id: int | str) -> ServiceRequest:
        """Retrieve a request by ID or raise ValidationError if it does not exist."""
        parsed_id = validate_positive_int(request_id, "Request ID")
        request = self._request_repo.get_by_id(parsed_id)
        if request is None:
            raise ValidationError(f"Service request #{parsed_id} was not found.")
        return request

    def list_requests_for_user(self, actor: User) -> list[ServiceRequest]:
        """Return requests visible to the given user according to their role."""
        if actor.id is None:
            raise ValidationError("Actor must be a persisted user with a valid ID.")
        if actor.role == UserRole.ADMIN:
            return self._request_repo.list_all()
        if actor.role == UserRole.STAFF:
            return self._request_repo.list_by_assignee(actor.id)
        return self._request_repo.list_by_creator(actor.id)

    def get_request_history(self, request_id: int | str) -> list[RequestHistory]:
        """Return the chronological status history for an existing request."""
        request = self.get_request(request_id)
        return self._request_repo.get_history(request.id)  # type: ignore[arg-type]

    @staticmethod
    def _ensure_assigned_staff(actor: User, request: ServiceRequest, action: str) -> None:
        if request.assigned_to != actor.id:
            raise PermissionError(
                f"Access denied: request #{request.id} is not assigned to '{actor.full_name}', "
                f"so they cannot {action} it."
            )

    def _record_and_notify_transition(
        self,
        request: ServiceRequest,
        previous_status: str,
        actor_id: int,
        note: str,
    ) -> None:
        self._request_repo.add_history(
            RequestHistory(
                id=None,
                request_id=request.id,  # type: ignore[arg-type]
                old_status=previous_status,
                new_status=request.status,
                changed_by=actor_id,
                note=note,
            )
        )
        self._event_subject.notify(
            RequestEvent(
                event_type="STATUS_CHANGED",
                request_id=request.id,  # type: ignore[arg-type]
                status=request.status,
                previous_status=previous_status,
                recipient_id=request.created_by,
                actor_id=actor_id,
                details=note,
            )
        )
