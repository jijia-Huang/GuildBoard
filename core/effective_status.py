"""Pure function to derive effective_status from task status and blocked_by dependency states."""

from __future__ import annotations

from typing import Callable

from core.types import EffectiveStatus, Task


def derive_effective_status(
    task: Task,
    get_task_by_id: Callable[[str], Task | None],
) -> EffectiveStatus:
    """Derive effective_status for a task from its status and blocker states.

    Does not depend on Store; only on a callback that looks up a task by id.

    Rules (spec 2.3, design 3):
    1. If status == DONE → effective_status = DONE.
    2. Else if any task in dependencies.blocked_by is not DONE → effective_status = BLOCKED.
    3. Else effective_status = task.status.

    If a blocker id is not found (get_task_by_id returns None), the task is
    considered BLOCKED (blocker state unknown).
    """
    if task.status == "DONE":
        return "DONE"

    for blocker_id in task.dependencies.blocked_by:
        blocker = get_task_by_id(blocker_id)
        if blocker is None or blocker.status != "DONE":
            return "BLOCKED"

    return task.status  # TODO | IN_PROGRESS | REVIEW
