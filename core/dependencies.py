"""add_dependency / remove_dependency and validate_dag (store-integrated). Uses validate_dag_from_tasks for cycle detection."""

from __future__ import annotations

from typing import Union

from core.dag import ValidateDagResult, validate_dag_from_tasks
from core.effective_status import derive_effective_status
from core.store import TaskStore
from core.types import Dependencies, Guidance, Task


def _task_with_effective_status(store: TaskStore, task: Task) -> Task:
    """Return a copy of task with effective_status derived from store."""
    eff = derive_effective_status(task, store.get)
    return Task(
        id=task.id,
        title=task.title,
        description=task.description,
        status=task.status,
        effective_status=eff,
        priority=task.priority,
        created_at=task.created_at,
        updated_at=task.updated_at,
        started_at=task.started_at,
        completed_at=task.completed_at,
        resources=task.resources,
        dependencies=task.dependencies,
        acceptance_criteria=task.acceptance_criteria,
    )


def _simulated_tasks_with_new_edge(
    all_tasks: list[Task], task_id: str, blocker_id: str
) -> list[Task]:
    """Build a list of tasks as if we added (task_id blocked_by blocker_id). Used for DAG check."""
    result: list[Task] = []
    for t in all_tasks:
        if t.id == task_id:
            if blocker_id not in t.dependencies.blocked_by:
                result.append(
                    Task(
                        id=t.id,
                        title=t.title,
                        description=t.description,
                        status=t.status,
                        effective_status=t.effective_status,
                        priority=t.priority,
                        created_at=t.created_at,
                        updated_at=t.updated_at,
                        started_at=t.started_at,
                        completed_at=t.completed_at,
                        resources=t.resources,
                        dependencies=Dependencies(
                            blocked_by=(*t.dependencies.blocked_by, blocker_id),
                            blocking=t.dependencies.blocking,
                        ),
                        acceptance_criteria=t.acceptance_criteria,
                    )
                )
            else:
                result.append(t)
        elif t.id == blocker_id:
            if task_id not in t.dependencies.blocking:
                result.append(
                    Task(
                        id=t.id,
                        title=t.title,
                        description=t.description,
                        status=t.status,
                        effective_status=t.effective_status,
                        priority=t.priority,
                        created_at=t.created_at,
                        updated_at=t.updated_at,
                        started_at=t.started_at,
                        completed_at=t.completed_at,
                        resources=t.resources,
                        dependencies=Dependencies(
                            blocked_by=t.dependencies.blocked_by,
                            blocking=(*t.dependencies.blocking, task_id),
                        ),
                        acceptance_criteria=t.acceptance_criteria,
                    )
                )
            else:
                result.append(t)
        else:
            result.append(t)
    return result


def add_dependency(
    store: TaskStore, task_id: str, blocker_id: str
) -> Union[Task, Guidance]:
    """
    Add blocker_id to task_id's blocked_by. Runs DAG cycle check; if cycle, returns Guidance and does not write.
    Returns NOT_FOUND if task or blocker does not exist.
    """
    task = store.get(task_id)
    blocker = store.get(blocker_id)
    if task is None:
        return Guidance(
            status="error",
            code="NOT_FOUND",
            message=f"Task not found: {task_id}",
            details={"task_id": task_id},
        )
    if blocker is None:
        return Guidance(
            status="error",
            code="NOT_FOUND",
            message=f"Blocker task not found: {blocker_id}",
            details={"blocker_id": blocker_id},
        )
    if blocker_id in task.dependencies.blocked_by:
        # Idempotent: already present, return current task with effective_status
        return _task_with_effective_status(store, task)

    all_tasks = store.list()
    simulated = _simulated_tasks_with_new_edge(all_tasks, task_id, blocker_id)
    result = validate_dag_from_tasks(simulated)
    if not result.ok:
        return Guidance(
            status="error",
            code="DAG_CYCLE_DETECTED",
            message="Adding this dependency would create a cycle in the dependency graph.",
            details={"cycle_path": list(result.cycle_path)},
            next_steps=[
                "Remove an existing dependency in the cycle path to break the cycle.",
                "Or avoid adding this dependency.",
            ],
        )

    updated_task = Task(
        id=task.id,
        title=task.title,
        description=task.description,
        status=task.status,
        effective_status=task.effective_status,
        priority=task.priority,
        created_at=task.created_at,
        updated_at=task.updated_at,
        started_at=task.started_at,
        completed_at=task.completed_at,
        resources=task.resources,
        dependencies=Dependencies(
            blocked_by=(*task.dependencies.blocked_by, blocker_id),
            blocking=task.dependencies.blocking,
        ),
        acceptance_criteria=task.acceptance_criteria,
    )
    updated_blocker = Task(
        id=blocker.id,
        title=blocker.title,
        description=blocker.description,
        status=blocker.status,
        effective_status=blocker.effective_status,
        priority=blocker.priority,
        created_at=blocker.created_at,
        updated_at=blocker.updated_at,
        started_at=blocker.started_at,
        completed_at=blocker.completed_at,
        resources=blocker.resources,
        dependencies=Dependencies(
            blocked_by=blocker.dependencies.blocked_by,
            blocking=(*blocker.dependencies.blocking, task_id),
        ),
        acceptance_criteria=blocker.acceptance_criteria,
    )
    store.update(updated_task)
    store.update(updated_blocker)
    return _task_with_effective_status(store, updated_task)


def remove_dependency(
    store: TaskStore, task_id: str, blocker_id: str
) -> Union[Task, Guidance]:
    """
    Remove blocker_id from task_id's blocked_by. Also updates blocker's blocking if blocker exists.
    Returns NOT_FOUND if task does not exist.
    """
    task = store.get(task_id)
    if task is None:
        return Guidance(
            status="error",
            code="NOT_FOUND",
            message=f"Task not found: {task_id}",
            details={"task_id": task_id},
        )
    if blocker_id not in task.dependencies.blocked_by:
        # Idempotent: not present, return current task with effective_status
        return _task_with_effective_status(store, task)

    new_blocked_by = tuple(b for b in task.dependencies.blocked_by if b != blocker_id)
    updated_task = Task(
        id=task.id,
        title=task.title,
        description=task.description,
        status=task.status,
        effective_status=task.effective_status,
        priority=task.priority,
        created_at=task.created_at,
        updated_at=task.updated_at,
        started_at=task.started_at,
        completed_at=task.completed_at,
        resources=task.resources,
        dependencies=Dependencies(
            blocked_by=new_blocked_by,
            blocking=task.dependencies.blocking,
        ),
        acceptance_criteria=task.acceptance_criteria,
    )
    store.update(updated_task)

    blocker = store.get(blocker_id)
    if blocker is not None and task_id in blocker.dependencies.blocking:
        new_blocking = tuple(b for b in blocker.dependencies.blocking if b != task_id)
        updated_blocker = Task(
            id=blocker.id,
            title=blocker.title,
            description=blocker.description,
            status=blocker.status,
            effective_status=blocker.effective_status,
            priority=blocker.priority,
            created_at=blocker.created_at,
            updated_at=blocker.updated_at,
            started_at=blocker.started_at,
            completed_at=blocker.completed_at,
            resources=blocker.resources,
            dependencies=Dependencies(
                blocked_by=blocker.dependencies.blocked_by,
                blocking=new_blocking,
            ),
            acceptance_criteria=blocker.acceptance_criteria,
        )
        store.update(updated_blocker)

    return _task_with_effective_status(store, updated_task)


def validate_dag(store: TaskStore) -> ValidateDagResult:
    """Load all tasks from store and run cycle detection. Returns result (ok + optional cycle_path)."""
    tasks = store.list()
    return validate_dag_from_tasks(tasks)
