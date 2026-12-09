"""Interactive command-line menu for the Smart Campus Service System."""

from __future__ import annotations

from typing import Optional

from campus_service.models.service_request import Priority, ServiceRequest
from campus_service.models.user import User, UserRole
from campus_service.patterns.state import InvalidStateTransitionError
from campus_service.repositories.user_repository import UserRepository
from campus_service.services.category_service import CategoryService
from campus_service.services.report_service import ReportService
from campus_service.services.request_service import RequestService
from campus_service.utils.validators import ValidationError


class CampusServiceCLI:
    """Menu-driven CLI supporting Student, Staff, and Administrator workflows."""

    def __init__(
        self,
        user_repository: UserRepository,
        category_service: CategoryService,
        request_service: RequestService,
        report_service: ReportService,
    ) -> None:
        self._user_repo = user_repository
        self._category_service = category_service
        self._request_service = request_service
        self._report_service = report_service
        self._current_user: Optional[User] = None

    def run(self) -> None:
        """Start the main CLI loop."""
        print("\n==============================================")
        print("      SMART CAMPUS SERVICE SYSTEM (CLI)       ")
        print("==============================================")

        try:
            while True:
                if self._current_user is None:
                    if not self._select_user():
                        print("\nGoodbye!")
                        return
                else:
                    if not self._show_role_menu(self._current_user):
                        print("\nGoodbye!")
                        return
        except (KeyboardInterrupt, EOFError):
            print("\n\nSession ended. Goodbye!")

    def _select_user(self) -> bool:
        """Display demo users so the operator can log in as a role."""
        users = self._user_repo.list_all()
        if not users:
            print("\nNo users found in database.")
            return False

        print("\n--- Demo Login (Select a User) ---")
        for idx, user in enumerate(users, start=1):
            print(f"  {idx}. {user.full_name:<18} | Role: {user.role.value.upper():<7} | @{user.username}")
        print("  0. Exit")

        choice = input("\nSelect user number: ").strip()
        if choice == "0":
            return False

        try:
            index = int(choice) - 1
            if 0 <= index < len(users):
                self._current_user = users[index]
                print(
                    f"\nLogged in as {self._current_user.full_name} "
                    f"({self._current_user.role.value.upper()})."
                )
                return True
            print("Invalid selection. Please choose a listed number.")
        except ValueError:
            print("Please enter a valid number.")
        return True

    def _show_role_menu(self, user: User) -> bool:
        if user.role == UserRole.STUDENT:
            return self._student_menu(user)
        if user.role == UserRole.STAFF:
            return self._staff_menu(user)
        return self._admin_menu(user)

    def _student_menu(self, user: User) -> bool:
        print(f"\n--- Student Menu ({user.full_name}) ---")
        print("  1. Create a new service request")
        print("  2. View my service requests")
        print("  3. View request details & status history")
        print("  4. Switch user")
        print("  0. Exit")

        choice = input("\nChoose an option: ").strip()
        if choice == "1":
            self._handle_create_request(user)
        elif choice == "2":
            self._handle_list_requests(user)
        elif choice == "3":
            self._handle_view_request_details(user)
        elif choice == "4":
            self._current_user = None
        elif choice == "0":
            return False
        else:
            print("Invalid option. Please try again.")
        return True

    def _staff_menu(self, user: User) -> bool:
        print(f"\n--- Staff Menu ({user.full_name}) ---")
        print("  1. View my assigned requests")
        print("  2. Accept & start working on a request (Assigned -> In Progress)")
        print("  3. Mark a request as resolved (In Progress -> Resolved)")
        print("  4. Close a resolved request (Resolved -> Closed)")
        print("  5. View request details & status history")
        print("  6. Switch user")
        print("  0. Exit")

        choice = input("\nChoose an option: ").strip()
        if choice == "1":
            self._handle_list_requests(user)
        elif choice == "2":
            self._handle_start_request(user)
        elif choice == "3":
            self._handle_resolve_request(user)
        elif choice == "4":
            self._handle_close_request(user)
        elif choice == "5":
            self._handle_view_request_details(user)
        elif choice == "6":
            self._current_user = None
        elif choice == "0":
            return False
        else:
            print("Invalid option. Please try again.")
        return True

    def _admin_menu(self, user: User) -> bool:
        print(f"\n--- Administrator Menu ({user.full_name}) ---")
        print("  1. View all service requests")
        print("  2. Assign a submitted request to staff (Submitted -> Assigned)")
        print("  3. Close a resolved request (Resolved -> Closed)")
        print("  4. View request details & status history")
        print("  5. Manage service categories")
        print("  6. Generate summary report")
        print("  7. Switch user")
        print("  0. Exit")

        choice = input("\nChoose an option: ").strip()
        if choice == "1":
            self._handle_list_requests(user)
        elif choice == "2":
            self._handle_assign_request(user)
        elif choice == "3":
            self._handle_close_request(user)
        elif choice == "4":
            self._handle_view_request_details(user)
        elif choice == "5":
            self._handle_manage_categories(user)
        elif choice == "6":
            self._handle_generate_report(user)
        elif choice == "7":
            self._current_user = None
        elif choice == "0":
            return False
        else:
            print("Invalid option. Please try again.")
        return True

    def _handle_create_request(self, user: User) -> None:
        categories = self._category_service.list_categories(active_only=True)
        if not categories:
            print("\nNo active service categories are available.")
            return

        print("\nAvailable Service Categories:")
        for cat in categories:
            print(f"  [{cat.id}] {cat.name} - {cat.description}")

        category_id = input("\nEnter category ID: ").strip()
        description = input("Enter request description (min 5 chars): ").strip()
        priorities = ", ".join(p.value for p in Priority)
        priority = input(f"Enter priority ({priorities}) [Medium]: ").strip() or "Medium"
        attachment = input("Optional attachment reference (press Enter to skip): ").strip()

        try:
            created = self._request_service.create_request(
                actor=user,
                category_id=category_id,
                description=description,
                priority=priority,
                attachment_ref=attachment or None,
            )
            print(f"\nSuccess: Service request #{created.id} created (Status: {created.status}).")
        except (ValidationError, PermissionError, ValueError) as exc:
            print(f"\nError: {exc}")

    def _handle_list_requests(self, user: User) -> None:
        requests = self._request_service.list_requests_for_user(user)
        if not requests:
            print("\nNo service requests found.")
            return

        categories = {c.id: c.name for c in self._category_service.list_categories()}
        users = {u.id: u.full_name for u in self._user_repo.list_all()}

        print("\nID  | Status      | Priority | Category                 | Assigned To       | Description")
        print("-" * 98)
        for req in requests:
            cat_name = categories.get(req.category_id, f"Category #{req.category_id}")
            assignee = users.get(req.assigned_to, "Unassigned") if req.assigned_to else "Unassigned"
            short_desc = req.description if len(req.description) <= 30 else req.description[:27] + "..."
            print(
                f"{req.id:<3} | {req.status:<11} | {req.priority.value:<8} | "
                f"{cat_name:<24} | {assignee:<17} | {short_desc}"
            )

    def _handle_view_request_details(self, user: User) -> None:
        request_id = input("\nEnter request ID: ").strip()
        try:
            req = self._request_service.get_request(request_id)
            if user.role == UserRole.STUDENT and req.created_by != user.id:
                print("\nError: Students can only view details of their own requests.")
                return
            if user.role == UserRole.STAFF and req.assigned_to != user.id:
                print("\nError: Staff members can only view details of requests assigned to them.")
                return
            self._print_request_details(req)
        except (ValidationError, PermissionError, ValueError) as exc:
            print(f"\nError: {exc}")

    def _print_request_details(self, req: ServiceRequest) -> None:
        category = self._category_service.get_category(req.category_id)
        creator = self._user_repo.get_by_id(req.created_by)
        assignee = self._user_repo.get_by_id(req.assigned_to) if req.assigned_to else None
        users = {u.id: u.full_name for u in self._user_repo.list_all()}

        print(f"\n=== Request #{req.id} Details ===")
        print(f"Category     : {category.name}")
        print(f"Description  : {req.description}")
        print(f"Priority     : {req.priority.value}")
        print(f"Status       : {req.status}")
        print(f"Next Allowed : {', '.join(req.allowed_transitions()) or 'None (Terminal State)'}")
        print(f"Created By   : {creator.full_name if creator else req.created_by}")
        print(f"Assigned To  : {assignee.full_name if assignee else 'Unassigned'}")
        print(f"Attachment   : {req.attachment_ref or 'None'}")
        print(f"Created At   : {req.created_at}")
        print(f"Updated At   : {req.updated_at}")

        history = self._request_service.get_request_history(req.id)  # type: ignore[arg-type]
        print("\nStatus History:")
        for entry in history:
            actor_name = users.get(entry.changed_by, f"User #{entry.changed_by}")
            transition = (
                f"{entry.old_status} -> {entry.new_status}"
                if entry.old_status
                else entry.new_status
            )
            print(f"  - [{entry.changed_at}] {transition} by {actor_name} | {entry.note}")

    def _handle_assign_request(self, user: User) -> None:
        self._handle_list_requests(user)
        staff_members = self._user_repo.list_by_role(UserRole.STAFF)
        if not staff_members:
            print("\nNo staff members available for assignment.")
            return

        print("\nAvailable Staff Members:")
        for staff in staff_members:
            print(f"  [{staff.id}] {staff.full_name} ({staff.email})")

        request_id = input("\nEnter request ID to assign: ").strip()
        staff_id = input("Enter staff member ID: ").strip()
        note = input("Optional assignment note: ").strip()

        try:
            updated = self._request_service.assign_request(
                actor=user,
                request_id=request_id,
                staff_id=staff_id,
                note=note,
            )
            print(f"\nSuccess: Request #{updated.id} is now '{updated.status}'.")
        except (ValidationError, InvalidStateTransitionError, PermissionError, ValueError) as exc:
            print(f"\nError: {exc}")

    def _handle_start_request(self, user: User) -> None:
        self._handle_list_requests(user)
        request_id = input("\nEnter request ID to start working on: ").strip()
        note = input("Optional work note: ").strip()

        try:
            updated = self._request_service.start_request(
                actor=user,
                request_id=request_id,
                note=note,
            )
            print(f"\nSuccess: Request #{updated.id} is now '{updated.status}'.")
        except (ValidationError, InvalidStateTransitionError, PermissionError, ValueError) as exc:
            print(f"\nError: {exc}")

    def _handle_resolve_request(self, user: User) -> None:
        self._handle_list_requests(user)
        request_id = input("\nEnter request ID to resolve: ").strip()
        note = input("Resolution summary note: ").strip()

        try:
            updated = self._request_service.resolve_request(
                actor=user,
                request_id=request_id,
                note=note,
            )
            print(f"\nSuccess: Request #{updated.id} is now '{updated.status}'.")
        except (ValidationError, InvalidStateTransitionError, PermissionError, ValueError) as exc:
            print(f"\nError: {exc}")

    def _handle_close_request(self, user: User) -> None:
        self._handle_list_requests(user)
        request_id = input("\nEnter request ID to close: ").strip()
        note = input("Closing note: ").strip()

        try:
            updated = self._request_service.close_request(
                actor=user,
                request_id=request_id,
                note=note,
            )
            print(f"\nSuccess: Request #{updated.id} is now '{updated.status}'.")
        except (ValidationError, InvalidStateTransitionError, PermissionError, ValueError) as exc:
            print(f"\nError: {exc}")

    def _handle_manage_categories(self, user: User) -> None:
        while True:
            categories = self._category_service.list_categories(active_only=False)
            print("\n--- Service Categories ---")
            for cat in categories:
                status_label = "Active" if cat.is_active else "Inactive"
                print(f"  [{cat.id}] {cat.name} ({status_label}) - {cat.description}")

            print("\n  1. Add new category")
            print("  2. Edit category")
            print("  3. Toggle category active/inactive")
            print("  0. Back")

            choice = input("\nChoose an option: ").strip()
            if choice == "1":
                name = input("Category name: ").strip()
                desc = input("Category description: ").strip()
                try:
                    created = self._category_service.create_category(user, name, desc)
                    print(f"\nSuccess: Category '{created.name}' created with ID #{created.id}.")
                except (ValidationError, PermissionError, ValueError) as exc:
                    print(f"\nError: {exc}")
            elif choice == "2":
                cat_id = input("Category ID to edit: ").strip()
                name = input("New category name: ").strip()
                desc = input("New description: ").strip()
                try:
                    updated = self._category_service.update_category(user, cat_id, name, desc)
                    print(f"\nSuccess: Category #{updated.id} updated to '{updated.name}'.")
                except (ValidationError, PermissionError, ValueError) as exc:
                    print(f"\nError: {exc}")
            elif choice == "3":
                cat_id = input("Category ID to toggle: ").strip()
                try:
                    cat = self._category_service.get_category(cat_id)
                    updated = self._category_service.set_category_active(
                        user, cat_id, not cat.is_active
                    )
                    state_text = "active" if updated.is_active else "inactive"
                    print(f"\nSuccess: Category '{updated.name}' is now {state_text}.")
                except (ValidationError, PermissionError, ValueError) as exc:
                    print(f"\nError: {exc}")
            elif choice == "0":
                return
            else:
                print("Invalid option. Please try again.")

    def _handle_generate_report(self, user: User) -> None:
        try:
            report = self._report_service.generate_summary_report(user)
            print("\n" + self._report_service.format_report(report))
        except (PermissionError, ValueError) as exc:
            print(f"\nError: {exc}")
