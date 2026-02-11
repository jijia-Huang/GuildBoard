"""DAG cycle detection. Pure logic: no Store, only task list and graph traversal."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.types import Task


@dataclass(frozen=True)
class ValidateDagResult:
    """Result of DAG validation. ok=True means no cycle; ok=False with cycle_path when cycle detected."""

    ok: bool
    cycle_path: tuple[str, ...] = ()  # task ids forming a cycle when ok is False


def validate_dag_from_tasks(tasks: list[Task]) -> ValidateDagResult:
    """
    Check for cycles in the dependency graph built from the given tasks.
    Does not read or write Store; only receives task list and runs cycle detection (DFS).

    Graph: for each task t and each b in t.dependencies.blocked_by, edge b -> t.id (b blocks t).
    Returns ok=False with cycle_path (list of task ids in one cycle) when a cycle exists.
    """
    # Build adjacency list: node -> list of successors (blocker_id -> [task_ids that depend on it])
    id_to_task = {t.id: t for t in tasks}
    adj: dict[str, list[str]] = {}
    all_ids: set[str] = set(id_to_task.keys())

    for t in tasks:
        all_ids.add(t.id)
        for b in t.dependencies.blocked_by:
            all_ids.add(b)
            if b not in adj:
                adj[b] = []
            adj[b].append(t.id)
    for n in all_ids:
        if n not in adj:
            adj[n] = []

    # DFS cycle detection: maintain path stack and visited set
    # When we hit a node already in the current path, we have a cycle
    path: list[str] = []
    path_index: dict[str, int] = {}  # node -> index in path (for quick lookup)
    visited: set[str] = set()

    def dfs(node: str) -> tuple[bool, list[str]]:
        """Returns (found_cycle, cycle_path). cycle_path is non-empty only when found_cycle."""
        if node in path_index:
            # Back edge: cycle from path_index[node] to current path end, then back to node
            start = path_index[node]
            cycle = path[start:] + [node]
            return True, cycle
        if node in visited:
            return False, []

        visited.add(node)
        path_index[node] = len(path)
        path.append(node)

        for succ in adj.get(node, []):
            found, cycle_path = dfs(succ)
            if found:
                return True, cycle_path

        path.pop()
        del path_index[node]
        return False, []

    for n in all_ids:
        if n not in visited:
            found, cycle_path = dfs(n)
            if found:
                return ValidateDagResult(ok=False, cycle_path=tuple(cycle_path))

    return ValidateDagResult(ok=True)
