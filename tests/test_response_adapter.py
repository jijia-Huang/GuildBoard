"""Tests for server.response_adapter (Core → MCP JSON conversion)."""

import pytest

from core.dag import ValidateDagResult
from core.types import Dependencies, Guidance, Resource, Task
from server.response_adapter import (
    core_result_to_mcp,
    guidance_to_mcp_json,
    task_to_mcp_json,
    tasks_to_mcp_json,
    validate_dag_result_to_mcp,
)


def _minimal_task() -> Task:
    return Task(
        id="task-001",
        title="Fix login",
        description="Fix the bug.",
        status="TODO",
        effective_status="TODO",
        priority="HIGH",
        created_at="2023-10-27T10:00:00Z",
        updated_at="2023-10-27T10:00:00Z",
    )


def test_task_to_mcp_json_minimal() -> None:
    t = _minimal_task()
    out = task_to_mcp_json(t)
    assert out["id"] == "task-001"
    assert out["title"] == "Fix login"
    assert out["status"] == "TODO"
    assert out["effective_status"] == "TODO"
    assert out["resources"] == []
    assert out["dependencies"] == {"blocked_by": [], "blocking": []}
    assert out["acceptance_criteria"] == []
    assert out["started_at"] is None
    assert out["completed_at"] is None


def test_task_to_mcp_json_with_optionals() -> None:
    t = Task(
        id="task-002",
        title="Add tests",
        description="Unit tests.",
        status="IN_PROGRESS",
        effective_status="IN_PROGRESS",
        priority="MEDIUM",
        created_at="2023-10-27T10:00:00Z",
        updated_at="2023-10-27T11:00:00Z",
        started_at="2023-10-27T10:30:00Z",
        completed_at=None,
        resources=(Resource(type="file", uri="src/auth.py", description="Auth module"),),
        dependencies=Dependencies(blocked_by=("task-001",), blocking=("task-003",)),
        acceptance_criteria=(),
    )
    out = task_to_mcp_json(t)
    assert out["started_at"] == "2023-10-27T10:30:00Z"
    assert len(out["resources"]) == 1
    assert out["resources"][0]["type"] == "file"
    assert out["resources"][0]["uri"] == "src/auth.py"
    assert out["dependencies"]["blocked_by"] == ["task-001"]
    assert out["dependencies"]["blocking"] == ["task-003"]


def test_tasks_to_mcp_json() -> None:
    tasks = [_minimal_task()]
    out = tasks_to_mcp_json(tasks)
    assert len(out) == 1
    assert out[0]["id"] == "task-001"


def test_guidance_to_mcp_json_full() -> None:
    g = Guidance(
        status="error",
        code="DEPENDENCY_VIOLATION",
        message="Cannot complete.",
        details={"blocked_by": [{"id": "task-000", "status": "IN_PROGRESS"}]},
        next_steps=["Work on task-000 first."],
    )
    out = guidance_to_mcp_json(g)
    assert out["status"] == "error"
    assert out["code"] == "DEPENDENCY_VIOLATION"
    assert out["message"] == "Cannot complete."
    assert "blocked_by" in out["details"]
    assert out["next_steps"] == ["Work on task-000 first."]


def test_guidance_to_mcp_json_minimal() -> None:
    g = Guidance(status="error", code="NOT_FOUND", message="Task not found.")
    out = guidance_to_mcp_json(g)
    assert out["status"] == "error"
    assert out["code"] == "NOT_FOUND"
    assert "details" not in out
    assert "next_steps" not in out


def test_core_result_to_mcp_task() -> None:
    t = _minimal_task()
    ok, payload = core_result_to_mcp(t)
    assert ok is True
    assert isinstance(payload, dict)
    assert payload["id"] == "task-001"


def test_core_result_to_mcp_guidance() -> None:
    g = Guidance(status="error", code="NOT_FOUND", message="Missing.")
    ok, payload = core_result_to_mcp(g)
    assert ok is False
    assert isinstance(payload, dict)
    assert payload["code"] == "NOT_FOUND"


def test_core_result_to_mcp_list_tasks() -> None:
    tasks = [_minimal_task()]
    ok, payload = core_result_to_mcp(tasks)
    assert ok is True
    assert isinstance(payload, list)
    assert len(payload) == 1
    assert payload[0]["id"] == "task-001"


def test_core_result_to_mcp_invalid_type() -> None:
    with pytest.raises(TypeError, match="Unexpected Core result type"):
        core_result_to_mcp("not a task")  # type: ignore[arg-type]


def test_validate_dag_result_to_mcp_ok() -> None:
    result = ValidateDagResult(ok=True)
    ok, payload = validate_dag_result_to_mcp(result)
    assert ok is True
    assert payload == {"ok": True}


def test_validate_dag_result_to_mcp_cycle() -> None:
    result = ValidateDagResult(ok=False, cycle_path=("a", "b", "c", "a"))
    ok, payload = validate_dag_result_to_mcp(result)
    assert ok is False
    assert payload["status"] == "error"
    assert payload["code"] == "DAG_CYCLE_DETECTED"
    assert payload["details"]["cycle_path"] == ["a", "b", "c", "a"]
