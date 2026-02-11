"""
Core result → MCP tool response conversion (W2).

Converts Core return types (Task, Guidance, list[Task]) to MCP protocol format:
- Success: Task or list of Tasks → JSON-serializable dict(s) per spec §3.
- Failure: Guidance → structured error/guidance dict per spec §5.
"""

from __future__ import annotations

from typing import Any, Union

from core.dag import ValidateDagResult
from core.types import Guidance, Task


def task_to_mcp_json(task: Task) -> dict[str, Any]:
    """Convert a Task to MCP tool response JSON (spec §3)."""
    return {
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "status": task.status,
        "effective_status": task.effective_status,
        "priority": task.priority,
        "created_at": task.created_at,
        "updated_at": task.updated_at,
        "started_at": task.started_at,
        "completed_at": task.completed_at,
        "resources": [
            {
                "type": r.type,
                "uri": r.uri,
                "description": r.description,
            }
            for r in task.resources
        ],
        "dependencies": {
            "blocked_by": list(task.dependencies.blocked_by),
            "blocking": list(task.dependencies.blocking),
        },
        "acceptance_criteria": [
            {
                "description": ac.description,
                "checked": ac.checked,
                "checked_at": ac.checked_at,
            }
            for ac in task.acceptance_criteria
        ],
    }


def tasks_to_mcp_json(tasks: list[Task]) -> list[dict[str, Any]]:
    """Convert a list of Tasks to MCP tool response JSON (spec §3)."""
    return [task_to_mcp_json(t) for t in tasks]


def guidance_to_mcp_json(guidance: Guidance) -> dict[str, Any]:
    """Convert Guidance to MCP error/guidance JSON (spec §5)."""
    out: dict[str, Any] = {
        "status": guidance.status,
        "code": guidance.code,
        "message": guidance.message,
    }
    if guidance.details is not None:
        out["details"] = guidance.details
    if guidance.next_steps is not None:
        out["next_steps"] = guidance.next_steps
    return out


CoreResult = Union[Task, Guidance, list[Task]]


def core_result_to_mcp(
    value: CoreResult,
) -> tuple[bool, dict[str, Any] | list[dict[str, Any]]]:
    """
    Convert a Core API return value to MCP payload.

    Returns (is_success, payload):
    - (True, task_dict) for a single Task
    - (True, list of task_dict) for list[Task]
    - (False, guidance_dict) for Guidance

    Caller uses is_success to decide whether to return content as result or as error.
    """
    if isinstance(value, Guidance):
        return False, guidance_to_mcp_json(value)
    if isinstance(value, Task):
        return True, task_to_mcp_json(value)
    if isinstance(value, list):
        return True, tasks_to_mcp_json(value)
    raise TypeError(f"Unexpected Core result type: {type(value)}")


def validate_dag_result_to_mcp(
    result: ValidateDagResult,
) -> tuple[bool, dict[str, Any]]:
    """
    Convert ValidateDagResult to MCP payload (spec §4.10).

    Returns (is_success, payload):
    - (True, {"ok": True}) when no cycle
    - (False, guidance-shaped dict) when cycle detected (code DAG_CYCLE_DETECTED)
    """
    if result.ok:
        return True, {"ok": True}
    return False, {
        "status": "error",
        "code": "DAG_CYCLE_DETECTED",
        "message": "A cycle was detected in the dependency graph.",
        "details": {"cycle_path": list(result.cycle_path)},
        "next_steps": [
            "Remove an existing dependency in the cycle path to break the cycle.",
        ],
    }
