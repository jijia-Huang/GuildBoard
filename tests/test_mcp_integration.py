"""
T6 / W5: Integration and E2E tests for MCP server.

- Verifies all 8 tools are registered on the server.
- Verifies a single store is used through the full flow: list -> create -> list -> get
  -> update -> add_dependency -> validate_dag -> complete (blocker then task).
"""

from __future__ import annotations

import asyncio
import tempfile
from pathlib import Path

import pytest

from core import (
    JsonFileTaskStore,
    add_dependency,
    complete_task,
    create_task,
    get_task,
    remove_dependency,
    update_task,
    validate_dag,
)
from core.task_api import list_tasks
from core.types import Task


# Order follows registration in server/main.py (T4a/T4b/T5 add get_task_context, analyze_dependencies, analyze_blockers)
EXPECTED_TOOL_NAMES = [
    "create_task",
    "list_tasks",
    "get_task",
    "update_task",
    "complete_task",
    "add_dependency",
    "remove_dependency",
    "validate_dag",
    "get_task_context",
    "analyze_dependencies",
    "analyze_blockers",
]


def test_all_tools_registered() -> None:
    """All expected MCP tools must be registered on the server (single store used by each)."""
    from server.main import mcp

    async def _list() -> list[str]:
        tools = await mcp.list_tools()
        return [t.name for t in tools]

    names = asyncio.run(_list())
    assert sorted(names) == sorted(EXPECTED_TOOL_NAMES), (
        f"Expected {sorted(EXPECTED_TOOL_NAMES)}, got {sorted(names)}"
    )


def test_single_store_e2e_flow() -> None:
    """
    E2E flow with one JsonFileTaskStore: list -> create -> list -> get -> update
    -> add_dependency -> validate_dag -> complete_task(blocker) -> complete_task(task).

    Ensures the same store is used for all operations (as in the MCP server lifespan).
    """
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
        path = Path(f.name)
    try:
        store = JsonFileTaskStore(path)

        # 1. list_tasks (empty)
        tasks = list_tasks(store)
        assert tasks == []

        # 2. create_task x2 (blocker and main task)
        r1 = create_task(
            store,
            title="Blocking task",
            description="Must complete first",
            priority="HIGH",
        )
        assert isinstance(r1, Task)
        blocker_id = r1.id

        r2 = create_task(
            store,
            title="Main task",
            description="Depends on blocker",
            priority="MEDIUM",
        )
        assert isinstance(r2, Task)
        task_id = r2.id

        # 3. list_tasks (two tasks)
        tasks = list_tasks(store)
        assert len(tasks) == 2
        ids = {t.id for t in tasks}
        assert blocker_id in ids and task_id in ids

        # 4. get_task
        got = get_task(store, task_id)
        assert isinstance(got, Task)
        assert got.title == "Main task"

        # 5. update_task (e.g. move to IN_PROGRESS)
        upd = update_task(store, task_id=task_id, status="IN_PROGRESS")
        assert isinstance(upd, Task)
        assert upd.status == "IN_PROGRESS"

        # 6. add_dependency: task blocked by blocker
        dep = add_dependency(store, task_id, blocker_id)
        assert isinstance(dep, Task)
        assert blocker_id in dep.dependencies.blocked_by

        # 7. validate_dag (no cycle)
        dag = validate_dag(store)
        assert dag.ok is True

        # 8. complete_task(blocker) then complete_task(task)
        comp_blocker = complete_task(store, blocker_id)
        assert isinstance(comp_blocker, Task)
        assert comp_blocker.status == "DONE"

        comp_task = complete_task(store, task_id)
        assert isinstance(comp_task, Task)
        assert comp_task.status == "DONE"

        # 9. list_tasks with status filter
        done_list = list_tasks(store, filters={"status": "DONE"})
        assert len(done_list) == 2

        # 10. remove_dependency (idempotent after complete: still verify tool path)
        rem = remove_dependency(store, task_id, blocker_id)
        assert isinstance(rem, Task)
    finally:
        path.unlink(missing_ok=True)
