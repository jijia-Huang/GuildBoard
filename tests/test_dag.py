"""Unit tests for validate_dag_from_tasks (W4 / task 5.2 graph algorithm)."""

from core.types import Dependencies, Task
from core.dag import validate_dag_from_tasks, ValidateDagResult


def _task(id: str, *blocked_by: str) -> Task:
    return Task(
        id=id,
        title=id,
        description="",
        status="TODO",
        effective_status="TODO",
        priority="",
        created_at="",
        updated_at="",
        dependencies=Dependencies(blocked_by=blocked_by, blocking=()),
    )


def test_no_cycle_linear():
    """Linear chain A -> B -> C has no cycle."""
    tasks = [_task("A"), _task("B", "A"), _task("C", "B")]
    r = validate_dag_from_tasks(tasks)
    assert r == ValidateDagResult(ok=True, cycle_path=())


def test_cycle_two_nodes():
    """A blocked_by B, B blocked_by A => cycle."""
    tasks = [_task("A", "B"), _task("B", "A")]
    r = validate_dag_from_tasks(tasks)
    assert r.ok is False
    assert len(r.cycle_path) >= 2
    assert r.cycle_path[0] == r.cycle_path[-1]


def test_cycle_three_nodes():
    """A -> B -> C -> A => cycle."""
    tasks = [_task("A", "C"), _task("B", "A"), _task("C", "B")]
    r = validate_dag_from_tasks(tasks)
    assert r.ok is False
    assert len(r.cycle_path) >= 2
    assert r.cycle_path[0] == r.cycle_path[-1]


def test_empty_tasks():
    """Empty list is a valid DAG."""
    r = validate_dag_from_tasks([])
    assert r == ValidateDagResult(ok=True, cycle_path=())


def test_single_task_no_deps():
    """Single task with no dependencies."""
    r = validate_dag_from_tasks([_task("X")])
    assert r == ValidateDagResult(ok=True, cycle_path=())
