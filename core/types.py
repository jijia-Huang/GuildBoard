"""Task model, status enums, and Guidance type. All field names use snake_case per spec."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal, Optional

# --- Status enums (spec 2.1, 2.2) ---

Status = Literal["TODO", "IN_PROGRESS", "REVIEW", "DONE"]

EffectiveStatus = Literal["TODO", "IN_PROGRESS", "BLOCKED", "REVIEW", "DONE"]

# --- Guidance / error codes (spec 5.1, 5.2) ---

GuidanceCode = Literal[
    "DEPENDENCY_VIOLATION",
    "INVALID_STATUS_TRANSITION",
    "CRITERIA_NOT_SATISFIED",
    "DAG_CYCLE_DETECTED",
    "NOT_FOUND",
]


@dataclass(frozen=True)
class Guidance:
    """Structured error/guidance object. status, code, message are required; details and next_steps optional."""

    status: Literal["error"]
    code: GuidanceCode
    message: str
    details: Optional[dict[str, Any]] = None
    next_steps: Optional[list[str]] = None


# --- Task sub-structures (spec 3) ---


@dataclass(frozen=True)
class Resource:
    """Resource attached to a task. type, uri, description per spec 3.2."""

    type: str  # file | directory | url | git_commit | error_log | test_report | documentation | text
    uri: str
    description: Optional[str] = None


@dataclass(frozen=True)
class Dependencies:
    """blocked_by: task ids that must be DONE before this task; blocking: task ids that depend on this task."""

    blocked_by: tuple[str, ...]
    blocking: tuple[str, ...]


@dataclass(frozen=True)
class AcceptanceCriterion:
    """Single acceptance criterion. complete_task requires all checked=true when present."""

    description: str
    checked: bool
    checked_at: Optional[str] = None  # ISO8601 when checked becomes true


# --- Task (spec 3) ---
# effective_status is output-only: derived by Core, MUST NOT be persisted as writable.


@dataclass
class Task:
    """Task object. All fields snake_case. effective_status is derived on read, not stored."""

    id: str
    title: str
    description: str
    status: Status
    effective_status: EffectiveStatus  # output-only, set by Core when returning
    priority: str
    created_at: str  # ISO8601
    updated_at: str  # ISO8601
    started_at: Optional[str] = None  # ISO8601, set when first entering IN_PROGRESS
    completed_at: Optional[str] = None  # ISO8601, set when first DONE
    resources: tuple[Resource, ...] = ()
    dependencies: Dependencies = Dependencies(blocked_by=(), blocking=())
    acceptance_criteria: tuple[AcceptanceCriterion, ...] = ()
