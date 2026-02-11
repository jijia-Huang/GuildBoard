"""TaskStore abstraction and InMemory implementation. Store does not compute effective_status."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any, Optional, Protocol, TypedDict

from core.types import (
    AcceptanceCriterion,
    Dependencies,
    Resource,
    Status,
    Task,
)


class ListFilters(TypedDict, total=False):
    """Optional filters for list(). InMemory supports status."""

    status: Status


class TaskStore(Protocol):
    """Storage abstraction: get, list, create, update, delete by task id. No effective_status derivation."""

    def get(self, id: str) -> Optional[Task]:
        """Return the task with the given id, or None if not found."""
        ...

    def list(self, filters: Optional[ListFilters] = None) -> list[Task]:
        """Return tasks matching optional filters. No effective_status computation."""
        ...

    def create(self, task: Task) -> Task:
        """Persist task and return it. Caller must set id, created_at, updated_at, status, etc."""
        ...

    def update(self, task: Task) -> Task:
        """Update existing task by id; must exist. Returns updated task."""
        ...

    def delete(self, id: str) -> None:
        """Remove task by id. Idempotent if task already absent."""
        ...


class InMemoryTaskStore:
    """In-memory TaskStore for tests and default use. Does not compute effective_status."""

    def __init__(self) -> None:
        self._tasks: dict[str, Task] = {}

    def get(self, id: str) -> Optional[Task]:
        task = self._tasks.get(id)
        return copy.deepcopy(task) if task is not None else None

    def list(self, filters: Optional[ListFilters] = None) -> list[Task]:
        tasks = list(self._tasks.values())
        if filters:
            status_filter: Optional[Status] = filters.get("status")
            if status_filter is not None:
                tasks = [t for t in tasks if t.status == status_filter]
        return [copy.deepcopy(t) for t in tasks]

    def create(self, task: Task) -> Task:
        stored = copy.deepcopy(task)
        self._tasks[stored.id] = stored
        return copy.deepcopy(stored)

    def update(self, task: Task) -> Task:
        if task.id not in self._tasks:
            raise KeyError(f"Task not found: {task.id}")
        stored = copy.deepcopy(task)
        self._tasks[task.id] = stored
        return copy.deepcopy(stored)

    def delete(self, id: str) -> None:
        self._tasks.pop(id, None)


# --- Persistence helpers: Task <-> dict (effective_status not persisted per spec) ---


def _task_to_persist_dict(task: Task) -> dict[str, Any]:
    """Serialize Task to a dict for JSON. effective_status is not persisted (derived on read)."""
    return {
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "status": task.status,
        "priority": task.priority,
        "created_at": task.created_at,
        "updated_at": task.updated_at,
        "started_at": task.started_at,
        "completed_at": task.completed_at,
        "resources": [
            {"type": r.type, "uri": r.uri, "description": r.description}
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


def _task_from_persist_dict(d: dict[str, Any]) -> Task:
    """Deserialize dict from JSON to Task. effective_status set to status (Core derives on read)."""
    status: Status = d["status"]
    resources = tuple(
        Resource(
            type=r["type"],
            uri=r["uri"],
            description=r.get("description"),
        )
        for r in d.get("resources") or []
    )
    dep = d.get("dependencies") or {}
    dependencies = Dependencies(
        blocked_by=tuple(dep.get("blocked_by") or []),
        blocking=tuple(dep.get("blocking") or []),
    )
    acceptance_criteria = tuple(
        AcceptanceCriterion(
            description=ac["description"],
            checked=ac["checked"],
            checked_at=ac.get("checked_at"),
        )
        for ac in d.get("acceptance_criteria") or []
    )
    return Task(
        id=d["id"],
        title=d["title"],
        description=d["description"],
        status=status,
        effective_status=status,  # placeholder; Core overwrites when returning
        priority=d["priority"],
        created_at=d["created_at"],
        updated_at=d["updated_at"],
        started_at=d.get("started_at"),
        completed_at=d.get("completed_at"),
        resources=resources,
        dependencies=dependencies,
        acceptance_criteria=acceptance_criteria,
    )


class JsonFileTaskStore:
    """Persistent TaskStore backed by a single JSON file. create/update/delete write to disk; get/list read from disk.
    effective_status is not persisted; when loading it is set to status (Core derives on read).
    Single-process use; full file read/write on each mutation."""

    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)

    def _load(self) -> dict[str, Task]:
        """Load all tasks from file. Returns empty dict if file missing or empty."""
        if not self._path.exists():
            return {}
        raw = self._path.read_text(encoding="utf-8")
        if not raw.strip():
            return {}
        data = json.loads(raw)
        tasks_list = data.get("tasks")
        if tasks_list is None:
            return {}
        result: dict[str, Task] = {}
        for t in tasks_list:
            task = _task_from_persist_dict(t)
            result[task.id] = task
        return result

    def _save(self, tasks: dict[str, Task]) -> None:
        """Write all tasks to file."""
        payload = [_task_to_persist_dict(t) for t in tasks.values()]
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(
            json.dumps({"tasks": payload}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def get(self, id: str) -> Optional[Task]:
        tasks = self._load()
        task = tasks.get(id)
        return copy.deepcopy(task) if task is not None else None

    def list(self, filters: Optional[ListFilters] = None) -> list[Task]:
        tasks = list(self._load().values())
        if filters:
            status_filter: Optional[Status] = filters.get("status")
            if status_filter is not None:
                tasks = [t for t in tasks if t.status == status_filter]
        return [copy.deepcopy(t) for t in tasks]

    def create(self, task: Task) -> Task:
        tasks = self._load()
        stored = copy.deepcopy(task)
        tasks[stored.id] = stored
        self._save(tasks)
        return copy.deepcopy(stored)

    def update(self, task: Task) -> Task:
        tasks = self._load()
        if task.id not in tasks:
            raise KeyError(f"Task not found: {task.id}")
        stored = copy.deepcopy(task)
        tasks[task.id] = stored
        self._save(tasks)
        return copy.deepcopy(stored)

    def delete(self, id: str) -> None:
        tasks = self._load()
        tasks.pop(id, None)
        self._save(tasks)
