"""Tests for persistent TaskStore (W10 / tasks 6.1, 6.2): JSON file store and restart behavior."""

from pathlib import Path
import tempfile

import pytest

from core.store import JsonFileTaskStore, ListFilters
from core.types import Dependencies, Task


def _task(
    id: str,
    title: str = "",
    status: str = "TODO",
    blocked_by: tuple[str, ...] = (),
) -> Task:
    return Task(
        id=id,
        title=title or id,
        description="",
        status=status,
        effective_status=status,
        priority="",
        created_at="2020-01-01T00:00:00Z",
        updated_at="2020-01-01T00:00:00Z",
        dependencies=Dependencies(blocked_by=blocked_by, blocking=()),
    )


def test_json_file_store_create_get_list(tmp_path: Path) -> None:
    """6.1: create/update/delete write to disk; get/list read from disk."""
    path = tmp_path / "tasks.json"
    store = JsonFileTaskStore(path)

    assert store.get("x") is None
    assert store.list() == []

    t1 = _task("t1", "First")
    created = store.create(t1)
    assert created.id == "t1"
    assert path.exists()

    got = store.get("t1")
    assert got is not None
    assert got.id == "t1"
    assert got.title == "First"
    assert got.status == "TODO"

    listed = store.list()
    assert len(listed) == 1
    assert listed[0].id == "t1"


def test_json_file_store_update_delete(tmp_path: Path) -> None:
    """6.1: update and delete persist to file."""
    path = tmp_path / "tasks.json"
    store = JsonFileTaskStore(path)

    store.create(_task("a", "A"))
    t = store.get("a")
    assert t is not None and t.title == "A"

    t_updated = Task(
        id="a",
        title="A updated",
        description="",
        status="IN_PROGRESS",
        effective_status="IN_PROGRESS",
        priority="",
        created_at=t.created_at,
        updated_at="2020-01-02T00:00:00Z",
        dependencies=Dependencies(blocked_by=(), blocking=()),
    )
    store.update(t_updated)

    store2 = JsonFileTaskStore(path)
    got = store2.get("a")
    assert got is not None
    assert got.title == "A updated"
    assert got.status == "IN_PROGRESS"

    store2.delete("a")
    assert store2.get("a") is None
    store3 = JsonFileTaskStore(path)
    assert store3.get("a") is None
    assert store3.list() == []


def test_json_file_store_list_filters(tmp_path: Path) -> None:
    """6.1: list with status filter reads from disk."""
    path = tmp_path / "tasks.json"
    store = JsonFileTaskStore(path)
    store.create(_task("t1", status="TODO"))
    store.create(_task("t2", status="IN_PROGRESS"))
    store.create(_task("t3", status="DONE"))

    store2 = JsonFileTaskStore(path)
    todo_list = store2.list(ListFilters(status="TODO"))
    assert len(todo_list) == 1
    assert todo_list[0].id == "t1"
    done_list = store2.list(ListFilters(status="DONE"))
    assert len(done_list) == 1
    assert done_list[0].id == "t3"


def test_json_file_store_restart_effective_status_and_dag(tmp_path: Path) -> None:
    """6.2: After 'restart' (new store, same path), tasks load; effective_status and DAG can be recomputed by Core."""
    path = tmp_path / "tasks.json"
    store = JsonFileTaskStore(path)

    # Simulate tasks: a (DONE), b (blocked by a, IN_PROGRESS)
    store.create(_task("a", "A", status="DONE"))
    store.create(_task("b", "B", status="IN_PROGRESS", blocked_by=("a",)))

    # "Restart": new store instance, same file
    store_after = JsonFileTaskStore(path)
    all_tasks = store_after.list()
    assert len(all_tasks) == 2
    ids = {t.id for t in all_tasks}
    assert ids == {"a", "b"}

    a = store_after.get("a")
    b = store_after.get("b")
    assert a is not None and a.status == "DONE"
    assert b is not None and b.status == "IN_PROGRESS" and b.dependencies.blocked_by == ("a",)

    # effective_status is set to status when loaded from file (Core will derive on get_task/list_tasks)
    assert a.effective_status == "DONE"
    assert b.effective_status == "IN_PROGRESS"
