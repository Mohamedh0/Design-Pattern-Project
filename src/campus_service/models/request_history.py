"""Request history domain model."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class RequestHistory:
    """Audit record for a service request creation or status transition."""

    id: Optional[int]
    request_id: int
    old_status: Optional[str]
    new_status: str
    changed_by: int
    note: str = ""
    changed_at: str = ""
