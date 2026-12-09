# Smart Campus Service System

A command-line university course project written in Python 3.12+ (standard library + SQLite) demonstrating three classic software design patterns in a working campus service request workflow.

## Features

- **Role-based CLI workflows**:
  - **Student**: Create service requests, view own requests, and track status history.
  - **Staff**: View assigned requests, accept and start work, resolve, and close requests.
  - **Administrator**: Assign submitted requests to staff, close resolved requests, manage service categories, and generate summary reports.
- **SQLite persistence**: Automatically creates `data/campus_service.db` with demo users and default categories on first run, using parameterized SQL queries.
- **Audit trail**: Records every creation and status transition in `request_history`.
- **Automated testing**: Complete `unittest` suite using isolated temporary SQLite databases.

## Design Patterns Implemented

1. **Observer Pattern (Behavioral)** — `src/campus_service/patterns/observer.py`
   - `Subject` / `RequestEventSubject` manage subscriptions and broadcast `RequestEvent` objects.
   - `Observer` / `NotificationObserver` listen for `REQUEST_CREATED` and `STATUS_CHANGED` events published by `RequestService` and forward them to `NotificationService`.
2. **State Pattern (Behavioral)** — `src/campus_service/patterns/state.py` & `src/campus_service/models/service_request.py`
   - `ServiceRequest` delegates lifecycle transitions (`assign`, `start_progress`, `resolve`, `close`) to concrete `RequestState` objects: `SubmittedState`, `AssignedState`, `InProgressState`, `ResolvedState`, and `ClosedState`.
   - Enforces `Submitted -> Assigned -> In Progress -> Resolved -> Closed` and rejects invalid transitions with `InvalidStateTransitionError`.
3. **Adapter Pattern (Structural)** — `src/campus_service/patterns/adapter.py` & `src/campus_service/services/notification_service.py`
   - `NotificationService` depends only on the `NotificationProvider` interface.
   - `ConsoleNotificationAdapter` adapts `ConsoleNotifier` (`display_message`) to `NotificationProvider.send(...)`, allowing any other provider (e.g., email/SMS) to be swapped in without modifying the request workflow.

## Setup & Running with `uv`

All project metadata and dependencies are managed in `pyproject.toml` (the application runtime uses the Python 3.10+ / 3.12 standard library and SQLite, and `ruff` is included as a dev/CI linter).

### 1. Create the Virtual Environment

From the project root:

```bash
# Create a .venv virtual environment using Python 3.12
uv venv --python 3.12
```

Activate the virtual environment if you want to run commands directly inside it:

- **Windows (PowerShell):**
  ```powershell
  .venv\Scripts\Activate.ps1
  ```
- **Windows (Command Prompt):**
  ```cmd
  .venv\Scripts\activate.bat
  ```
- **macOS / Linux:**
  ```bash
  source .venv/bin/activate
  ```

### 2. Sync Dependencies from `pyproject.toml`

```bash
uv sync
```

*(Note: `uv sync` automatically creates `.venv` if it does not already exist.)*

### 3. Run the Application

```bash
uv run python main.py
```

On the first run, the application automatically initializes `data/campus_service.db` and seeds the demo accounts and default service categories.

### 4. Run Automated Tests & Linting

```bash
# Run the full unittest suite (uses isolated temporary SQLite databases)
uv run python -m unittest discover -s tests -v

# Run the Ruff linter
uv run ruff check src tests main.py
```

## Continuous Integration (GitHub Actions)

The workflow at `.github/workflows/ci.yml` runs automatically on every push and pull request to `main`/`master`. It installs `uv`, sets up Python 3.12, runs `uv sync`, lints with `ruff`, and runs the full `unittest` test suite.

## Demo Accounts (Auto-seeded on First Run)

| Role | Username | Full Name |
| --- | --- | --- |
| Student | `alice_student` | Alice Johnson |
| Student | `omar_student` | Omar Hassan |
| Staff | `bob_staff` | Bob Smith |
| Staff | `sara_staff` | Sara Lee |
| Administrator | `admin_user` | Dr. Nadia Admin |
