"""Sanity checks for core types (Task, Status, EffectiveStatus, Guidance)."""

import pytest

from core.types import (
    AcceptanceCriterion,
    Dependencies,
    EffectiveStatus,
    Guidance,
    Resource,
    Status,
    Task,
)


def test_task_has_required_fields() -> None:
    """Task has id, title, description, status, effective_status, priority, created_at, updated_at."""
    t = Task(
        id="task-001",
        title="Fix login",
        description="Fix the bug.",
        status="TODO",
        effective_status="TODO",
        priority="HIGH",
        created_at="2023-10-27T10:00:00Z",
        updated_at="2023-10-27T10:00:00Z",
    )
    assert t.id == "task-001"
    assert t.title == "Fix login"
    assert t.status == "TODO"
    assert t.effective_status == "TODO"
    assert t.started_at is None
    assert t.completed_at is None
    assert t.resources == ()
    assert t.dependencies.blocked_by == ()
    assert t.acceptance_criteria == ()


def test_guidance_structure() -> None:
    """Guidance has status, code, message; details and next_steps optional."""
    g = Guidance(
        status="error",
        code="NOT_FOUND",
        message="Task not found.",
        details={"task_id": "x"},
        next_steps=["Create the task first."],
    )
    assert g.code == "NOT_FOUND"
    assert g.details is not None
    assert len(g.next_steps) == 1


def test_status_and_effective_status_values() -> None:
    """Status is TODO|IN_PROGRESS|REVIEW|DONE; EffectiveStatus adds BLOCKED."""
    # Type-check only: valid Status and EffectiveStatus literals
    s: Status = "IN_PROGRESS"
    e: EffectiveStatus = "BLOCKED"
    assert s == "IN_PROGRESS"
    assert e == "BLOCKED"
