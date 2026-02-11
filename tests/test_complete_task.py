"""Tests for complete_task (spec 4.4, task-core complete_task validation)."""

import pytest

from core import InMemoryTaskStore, complete_task
from core.types import (
    AcceptanceCriterion,
    Dependencies,
    Guidance,
    Task,
)


def _task(
    id: str,
    status: str = "TODO",
    blocked_by: tuple[str, ...] = (),
    acceptance_criteria: tuple[AcceptanceCriterion, ...] = (),
    completed_at: str | None = None,
) -> Task:
    return Task(
        id=id,
        title=f"Task {id}",
        description="",
        status=status,
        effective_status=status,
        priority="HIGH",
        created_at="2023-10-27T10:00:00Z",
        updated_at="2023-10-27T10:00:00Z",
        dependencies=Dependencies(blocked_by=blocked_by, blocking=()),
        acceptance_criteria=acceptance_criteria,
        completed_at=completed_at,
    )


def test_complete_task_not_found() -> None:
    """When task_id does not exist, return Guidance NOT_FOUND."""
    store = InMemoryTaskStore()
    result = complete_task(store, "missing")
    assert isinstance(result, Guidance)
    assert result.code == "NOT_FOUND"
    assert result.details is not None and result.details.get("task_id") == "missing"


def test_complete_task_missing_blocker_returns_not_found() -> None:
    """When a blocker_id in blocked_by does not exist, return Guidance NOT_FOUND."""
    store = InMemoryTaskStore()
    task = _task("task", status="IN_PROGRESS", blocked_by=("nonexistent-blocker",))
    store.create(task)

    result = complete_task(store, "task")

    assert isinstance(result, Guidance)
    assert result.code == "NOT_FOUND"
    assert result.details is not None
    assert result.details.get("blocker_id") == "nonexistent-blocker"
    t = store.get("task")
    assert t is not None and t.status != "DONE"


def test_complete_blocked_task_returns_dependency_violation() -> None:
    """When complete is invoked for a task that has at least one blocker not DONE, return DEPENDENCY_VIOLATION."""
    store = InMemoryTaskStore()
    blocker = _task("blocker", status="IN_PROGRESS")
    store.create(blocker)
    task = _task("task", status="IN_PROGRESS", blocked_by=("blocker",))
    store.create(task)

    result = complete_task(store, "task")

    assert isinstance(result, Guidance)
    assert result.code == "DEPENDENCY_VIOLATION"
    assert "blocked_by" in (result.details or {})
    t = store.get("task")
    assert t is not None and t.status != "DONE"


def test_complete_with_unchecked_criteria_returns_guidance() -> None:
    """When complete is invoked with acceptance_criteria with any checked false, return CRITERIA_NOT_SATISFIED."""
    store = InMemoryTaskStore()
    task = _task(
        "task",
        status="IN_PROGRESS",
        acceptance_criteria=(
            AcceptanceCriterion(description="Done A", checked=True, checked_at=None),
            AcceptanceCriterion(description="Done B", checked=False, checked_at=None),
        ),
    )
    store.create(task)

    result = complete_task(store, "task")

    assert isinstance(result, Guidance)
    assert result.code == "CRITERIA_NOT_SATISFIED"
    assert "unchecked_criteria" in (result.details or {})
    t = store.get("task")
    assert t is not None and t.status != "DONE"


def test_complete_when_valid_sets_done_and_timestamps() -> None:
    """When all blockers are DONE and all criteria checked, set status DONE, completed_at, updated_at."""
    store = InMemoryTaskStore()
    blocker = _task("blocker", status="DONE", completed_at="2023-10-27T09:00:00Z")
    store.create(blocker)
    task = _task(
        "task",
        status="IN_PROGRESS",
        blocked_by=("blocker",),
        acceptance_criteria=(
            AcceptanceCriterion(description="Done", checked=True, checked_at=None),
        ),
    )
    store.create(task)

    result = complete_task(store, "task")

    assert isinstance(result, Task)
    assert result.status == "DONE"
    assert result.effective_status == "DONE"
    assert result.completed_at is not None
    assert result.updated_at is not None
    t = store.get("task")
    assert t is not None
    assert t.status == "DONE"
    assert t.completed_at is not None
    assert t.updated_at == result.updated_at


def test_complete_task_no_criteria_succeeds() -> None:
    """When there are no acceptance_criteria, only blockers must be DONE."""
    store = InMemoryTaskStore()
    task = _task("task", status="IN_PROGRESS")
    store.create(task)

    result = complete_task(store, "task")

    assert isinstance(result, Task)
    assert result.status == "DONE"
    assert store.get("task") is not None and store.get("task").status == "DONE"
