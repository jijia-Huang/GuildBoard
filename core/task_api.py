"""Domain API: create_task, complete_task, etc. All return Task with effective_status on success or Guidance on failure."""

from __future__ import annotations

import dataclasses
import datetime
from dataclasses import replace
from typing import TYPE_CHECKING, Any, Literal, Optional, Union
from uuid import uuid4

from core.effective_status import derive_effective_status
from core.store import TaskStore
from core.types import AcceptanceCriterion, Dependencies, Guidance, Resource, Task

if TYPE_CHECKING:
    from core.store import ListFilters


def _utc_now_iso() -> str:
    """Return current UTC time as ISO8601 string with Z suffix."""
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def get_task(store: TaskStore, id: str) -> Union[Task, Guidance]:
    """Return the task with the given id with effective_status derived.

    If the task is not found, returns Guidance with code NOT_FOUND.
    Reads from store, injects effective_status via derive_effective_status, does not write back.
    """
    raw = store.get(id)
    if raw is None:
        return Guidance(
            status="error",
            code="NOT_FOUND",
            message=f"Task not found: {id}",
            details={"task_id": id},
            next_steps=["Check the task_id or create the task first."],
        )

    def get_task_by_id(bid: str) -> Optional[Task]:
        return store.get(bid)

    derived = derive_effective_status(raw, get_task_by_id)
    return dataclasses.replace(raw, effective_status=derived)


def list_tasks(
    store: TaskStore,
    filters: Optional["ListFilters"] = None,
) -> list[Task]:
    """Return tasks matching optional filters, each with effective_status derived.

    Reads from store, injects effective_status for each task via derive_effective_status,
    does not write back.
    """
    raw_list = store.list(filters)

    def get_task_by_id(bid: str) -> Optional[Task]:
        return store.get(bid)

    return [
        dataclasses.replace(t, effective_status=derive_effective_status(t, get_task_by_id))
        for t in raw_list
    ]


# Priority order for get_next_task: higher index = lower priority (sort ascending by rank)
_PRIORITY_RANK: dict[str, int] = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}


def _priority_sort_key(t: Task) -> tuple[int, str]:
    """Sort key: (priority_rank, updated_at). Lower rank = higher priority; older updated_at first."""
    rank = _PRIORITY_RANK.get(t.priority, 3)
    return (rank, t.updated_at)


def get_next_task(
    store: TaskStore,
    *,
    consider_priority: bool = True,
    consider_blockers: bool = True,
) -> Union[Task, Guidance]:
    """Suggest the next task to work on (spec 4.12).

    Excludes tasks with effective_status == BLOCKED when consider_blockers is True.
    Sorts by priority (high first) then updated_at (older first), returns the first task;
    if none, returns Guidance.
    """
    tasks = list_tasks(store)
    if consider_blockers:
        tasks = [t for t in tasks if t.effective_status != "BLOCKED"]
    if not tasks:
        return Guidance(
            status="error",
            code="NOT_FOUND",
            message="No next task available.",
            details={"reason": "No tasks, or all tasks are BLOCKED."},
            next_steps=["Create a task or complete blocking tasks first."],
        )
    if consider_priority:
        tasks = sorted(tasks, key=_priority_sort_key)
    else:
        tasks = sorted(tasks, key=lambda t: t.updated_at)
    return tasks[0]


def search_tasks(
    store: TaskStore,
    query: str,
    *,
    search_in: Optional[list[str]] = None,
) -> list[Task]:
    """Search tasks by query in title/description (spec 4.13).

    query: substring to match (case-insensitive).
    search_in: fields to search (default ["title", "description"]).
    Returns list of tasks with effective_status derived.
    """
    if not query.strip():
        return []
    fields = search_in if search_in is not None else ["title", "description"]
    q = query.strip().lower()
    tasks = list_tasks(store)
    result: list[Task] = []
    for t in tasks:
        if "title" in fields and q in (t.title or "").lower():
            result.append(t)
        elif "description" in fields and q in (t.description or "").lower():
            result.append(t)
    return result


def complete_task(store: TaskStore, task_id: str) -> Union[Task, Guidance]:
    """
    Complete a task: set status to DONE only when all blockers are DONE and all acceptance_criteria are checked.

    Validation (spec 4.4, task-core spec):
    1. Task must exist; else NOT_FOUND.
    2. Every task in dependencies.blocked_by must have status DONE; else DEPENDENCY_VIOLATION.
    3. If acceptance_criteria exist, every criterion must have checked=true; else CRITERIA_NOT_SATISFIED.
    On success: set status=DONE, completed_at (if not set), updated_at; write to store; return task with effective_status.
    """
    task = store.get(task_id)
    if task is None:
        return Guidance(
            status="error",
            code="NOT_FOUND",
            message="Task not found.",
            details={"task_id": task_id},
            next_steps=["Check the task_id or create the task first."],
        )

    # 1. Check all blockers exist, then that they are DONE
    blocked_by_ids = task.dependencies.blocked_by
    if blocked_by_ids:
        for blocker_id in blocked_by_ids:
            blocker = store.get(blocker_id)
            if blocker is None:
                return Guidance(
                    status="error",
                    code="NOT_FOUND",
                    message=f"Blocker task not found: {blocker_id}",
                    details={"task_id": task_id, "blocker_id": blocker_id},
                    next_steps=["Create the blocker task or use an existing task_id."],
                )
        not_done: list[dict] = []
        for blocker_id in blocked_by_ids:
            blocker = store.get(blocker_id)
            assert blocker is not None  # already checked above
            if blocker.status != "DONE":
                not_done.append({"id": blocker.id, "title": blocker.title, "status": blocker.status})
        if not_done:
            return Guidance(
                status="error",
                code="DEPENDENCY_VIOLATION",
                message=f"Cannot complete task {task_id}. It is currently BLOCKED.",
                details={"blocked_by": not_done},
                next_steps=[
                    "Work on the blocking tasks first.",
                    "Or remove dependency using remove_dependency() if it is no longer valid.",
                ],
            )

    # 2. Check all acceptance_criteria are checked
    criteria = task.acceptance_criteria
    if criteria:
        unchecked = [
            {"index": i, "description": c.description}
            for i, c in enumerate(criteria)
            if not c.checked
        ]
        if unchecked:
            return Guidance(
                status="error",
                code="CRITERIA_NOT_SATISFIED",
                message="Cannot complete task: not all acceptance criteria are satisfied.",
                details={"unchecked_criteria": unchecked},
                next_steps=["Check all acceptance criteria (check_criterion) before completing the task."],
            )

    # 3. Apply DONE and timestamps
    now = _utc_now_iso()
    completed_at = task.completed_at if task.completed_at is not None else now
    updated = replace(task, status="DONE", completed_at=completed_at, updated_at=now)
    store.update(updated)

    # 4. Return task with derived effective_status (do not persist effective_status)
    eff = derive_effective_status(updated, store.get)
    return replace(updated, effective_status=eff)


def update_task(
    store: TaskStore,
    *,
    task_id: str,
    status: Optional[str] = None,
    priority: Optional[str] = None,
) -> Union[Task, Guidance]:
    """Update an existing task by id.

    Rules (spec 4.3, task-core spec 4.2):
    - MUST NOT set status to DONE (return Guidance INVALID_STATUS_TRANSITION).
    - If status is set to IN_PROGRESS and started_at is not set, set started_at to now.
    - Any update MUST set updated_at to now.
    - Return the updated task with effective_status derived (not persisted).

    If task_id is not found, returns Guidance NOT_FOUND.
    """
    existing = store.get(task_id)
    if existing is None:
        return Guidance(
            status="error",
            code="NOT_FOUND",
            message=f"Task not found: {task_id}",
            details={"task_id": task_id},
            next_steps=["Create the task first or use an existing task_id."],
        )

    if status == "DONE":
        return Guidance(
            status="error",
            code="INVALID_STATUS_TRANSITION",
            message="update_task must not set status to DONE; use complete_task instead.",
            details={"task_id": task_id},
            next_steps=["Use complete_task to set the task to DONE."],
        )

    now = _utc_now_iso()
    new_status = status if status is not None else existing.status
    new_priority = priority if priority is not None else existing.priority
    new_started_at = existing.started_at
    if new_status == "IN_PROGRESS" and existing.started_at is None:
        new_started_at = now

    updated = replace(
        existing,
        status=new_status,
        priority=new_priority,
        updated_at=now,
        started_at=new_started_at,
    )
    store.update(updated)
    eff = derive_effective_status(updated, store.get)
    return replace(updated, effective_status=eff)


def attach_resource(
    store: TaskStore,
    *,
    task_id: str,
    resource_type: str,
    uri: str,
    description: Optional[str] = None,
) -> Union[Task, Guidance]:
    """Attach a resource to a task. Appends to task.resources and updates updated_at.

    Spec 4.5: task_id, resource_type, uri, description. If task not found, returns Guidance NOT_FOUND.
    On success returns the updated task with effective_status derived.
    """
    result = get_task(store, task_id)
    if isinstance(result, Guidance):
        return result
    task = result
    new_resource = Resource(type=resource_type, uri=uri, description=description)
    new_resources = task.resources + (new_resource,)
    now = _utc_now_iso()
    updated = replace(task, resources=new_resources, updated_at=now)
    store.update(updated)
    eff = derive_effective_status(updated, store.get)
    return replace(updated, effective_status=eff)


def check_criterion(
    store: TaskStore,
    *,
    task_id: str,
    criterion_index: int,
    checked: bool = True,
) -> Union[Task, Guidance]:
    """Update the acceptance criterion at criterion_index. Sets checked and checked_at (when checked=true); updates updated_at.

    Spec 4.11: task_id, criterion_index; checked (default true). If task not found or index out of range, returns Guidance.
    On success returns the updated task with effective_status derived.
    """
    result = get_task(store, task_id)
    if isinstance(result, Guidance):
        return result
    task = result
    criteria = task.acceptance_criteria
    if criterion_index < 0 or criterion_index >= len(criteria):
        return Guidance(
            status="error",
            code="NOT_FOUND",
            message=f"Criterion index {criterion_index} out of range (task has {len(criteria)} criteria).",
            details={"task_id": task_id, "criterion_index": criterion_index, "criteria_count": len(criteria)},
            next_steps=["Use a valid criterion_index (0-based) or add acceptance_criteria to the task."],
        )
    old_c = criteria[criterion_index]
    now = _utc_now_iso()
    new_checked_at = now if checked else old_c.checked_at
    new_c = AcceptanceCriterion(
        description=old_c.description,
        checked=checked,
        checked_at=new_checked_at,
    )
    new_criteria = criteria[:criterion_index] + (new_c,) + criteria[criterion_index + 1 :]
    updated = replace(task, acceptance_criteria=new_criteria, updated_at=now)
    store.update(updated)
    eff = derive_effective_status(updated, store.get)
    return replace(updated, effective_status=eff)


def create_task(
    store: TaskStore,
    *,
    title: str,
    description: str,
    priority: str,
    resources: Optional[list[dict[str, Any]]] = None,
    blocked_by: Optional[list[str]] = None,
    acceptance_criteria: Optional[list[dict[str, Any]]] = None,
) -> Task:
    """Create a new task with generated id, created_at/updated_at, status=TODO; write to store and return with effective_status.

    Args (required): title, description, priority.
    Optional: resources, blocked_by (dependency ids), acceptance_criteria.
    """
    now = _utc_now_iso()
    task_id = "task-" + uuid4().hex[:12]

    res_list: tuple[Resource, ...] = ()
    if resources:
        res_list = tuple(
            Resource(
                type=r.get("type", "text"),
                uri=r.get("uri", ""),
                description=r.get("description"),
            )
            for r in resources
        )

    deps = Dependencies(
        blocked_by=tuple(blocked_by) if blocked_by else (),
        blocking=(),
    )

    ac_list: tuple[AcceptanceCriterion, ...] = ()
    if acceptance_criteria:
        ac_list = tuple(
            AcceptanceCriterion(
                description=ac.get("description", ""),
                checked=bool(ac.get("checked", False)),
                checked_at=ac.get("checked_at"),
            )
            for ac in acceptance_criteria
        )

    task = Task(
        id=task_id,
        title=title,
        description=description,
        status="TODO",
        effective_status="TODO",  # overwritten on return
        priority=priority,
        created_at=now,
        updated_at=now,
        started_at=None,
        completed_at=None,
        resources=res_list,
        dependencies=deps,
        acceptance_criteria=ac_list,
    )

    stored = store.create(task)
    eff = derive_effective_status(stored, store.get)
    return replace(stored, effective_status=eff)


# --- Context and dependency analysis (spec 4.6, 4.8) ---

TaskContextPayload = dict[str, Any]
AnalyzeDependenciesPayload = dict[str, Any]
AnalyzeDirection = Literal["blocked_by", "blocking", "both"]


def get_task_context(store: TaskStore, task_id: str) -> Union[TaskContextPayload, Guidance]:
    """Return task description and resources summary (spec 4.6).

    If task is not found, returns Guidance with code NOT_FOUND.
    On success returns a dict with task_id, title, description, resources (structured summary).
    """
    result = get_task(store, task_id)
    if isinstance(result, Guidance):
        return result
    task = result
    return {
        "task_id": task.id,
        "title": task.title,
        "description": task.description,
        "resources": [
            {"type": r.type, "uri": r.uri, "description": r.description}
            for r in task.resources
        ],
    }


def analyze_dependencies(
    store: TaskStore,
    task_id: str,
    direction: AnalyzeDirection = "both",
) -> Union[AnalyzeDependenciesPayload, Guidance]:
    """Analyze dependencies for a task (spec 4.8).

    Returns is_blocked, reason, suggestion, and optionally blocked_by / blocking lists
    depending on direction (blocked_by | blocking | both).
    If task is not found, returns Guidance with code NOT_FOUND.
    """
    result = get_task(store, task_id)
    if isinstance(result, Guidance):
        return result
    task = result

    # Resolve blocked_by: tasks that must be DONE before this one
    blocked_by_ids = task.dependencies.blocked_by
    blocked_by_list: list[dict[str, Any]] = []
    for bid in blocked_by_ids:
        t = store.get(bid)
        if t is not None:
            blocked_by_list.append({"id": t.id, "title": t.title, "status": t.status})
        else:
            blocked_by_list.append({"id": bid, "title": None, "status": None})

    # Tasks that depend on this task (have task_id in their blocked_by)
    all_tasks = store.list()
    blocking_list: list[dict[str, Any]] = [
        {"id": t.id, "title": t.title, "status": t.status}
        for t in all_tasks
        if task_id in t.dependencies.blocked_by
    ]

    not_done_blockers = [b for b in blocked_by_list if b.get("status") != "DONE"]
    is_blocked = len(not_done_blockers) > 0
    reason = (
        f"Task is blocked by {len(not_done_blockers)} task(s) not yet DONE."
        if is_blocked
        else "Task is not blocked."
    )
    suggestion = (
        "Work on the blocking tasks first, or remove the dependency if no longer valid."
        if is_blocked
        else ""
    )

    payload: AnalyzeDependenciesPayload = {
        "is_blocked": is_blocked,
        "reason": reason,
        "suggestion": suggestion,
    }
    if direction in ("blocked_by", "both"):
        payload["blocked_by"] = blocked_by_list
    if direction in ("blocking", "both"):
        payload["blocking"] = blocking_list
    return payload
