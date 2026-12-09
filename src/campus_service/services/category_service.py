"""Service category management business logic."""

from __future__ import annotations

from campus_service.models.service_category import ServiceCategory
from campus_service.models.user import User, UserRole
from campus_service.repositories.category_repository import CategoryRepository
from campus_service.utils.validators import (
    ValidationError,
    validate_category_name,
    validate_non_empty_text,
    validate_positive_int,
    validate_role,
)


class CategoryService:
    """Handles listing and administrator management of campus service categories."""

    def __init__(self, category_repository: CategoryRepository) -> None:
        self._category_repo = category_repository

    def list_categories(self, active_only: bool = False) -> list[ServiceCategory]:
        """Return all categories, optionally restricted to active categories."""
        return self._category_repo.list_all(active_only=active_only)

    def get_category(self, category_id: int | str) -> ServiceCategory:
        """Fetch a category by ID or raise ValidationError if not found."""
        parsed_id = validate_positive_int(category_id, "Category ID")
        category = self._category_repo.get_by_id(parsed_id)
        if category is None:
            raise ValidationError(f"Service category #{parsed_id} was not found.")
        return category

    def create_category(
        self,
        actor: User,
        name: str,
        description: str = "",
    ) -> ServiceCategory:
        """Create a new service category (Administrator only)."""
        validate_role(actor, (UserRole.ADMIN,), "create service categories")
        cleaned_name = validate_category_name(name)
        cleaned_desc = (
            validate_non_empty_text(description, "Category description", min_length=0, max_length=300)
            if description.strip()
            else ""
        )

        existing = self._category_repo.get_by_name(cleaned_name)
        if existing is not None:
            raise ValidationError(f"A service category named '{cleaned_name}' already exists.")

        category = ServiceCategory(
            id=None,
            name=cleaned_name,
            description=cleaned_desc,
            is_active=True,
        )
        return self._category_repo.create(category)

    def update_category(
        self,
        actor: User,
        category_id: int | str,
        name: str,
        description: str = "",
    ) -> ServiceCategory:
        """Rename or update the description of an existing category (Administrator only)."""
        validate_role(actor, (UserRole.ADMIN,), "update service categories")
        category = self.get_category(category_id)
        cleaned_name = validate_category_name(name)
        cleaned_desc = (
            validate_non_empty_text(description, "Category description", min_length=0, max_length=300)
            if description.strip()
            else ""
        )

        duplicate = self._category_repo.get_by_name(cleaned_name)
        if duplicate is not None and duplicate.id != category.id:
            raise ValidationError(f"Another category named '{cleaned_name}' already exists.")

        category.name = cleaned_name
        category.description = cleaned_desc
        return self._category_repo.update(category)

    def set_category_active(
        self,
        actor: User,
        category_id: int | str,
        is_active: bool,
    ) -> ServiceCategory:
        """Enable or disable a service category (Administrator only)."""
        validate_role(actor, (UserRole.ADMIN,), "activate or deactivate service categories")
        category = self.get_category(category_id)
        self._category_repo.set_active(category.id, is_active)  # type: ignore[arg-type]
        category.is_active = is_active
        return category
