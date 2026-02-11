"""Unit tests for get_task, update_task, add_dependency, remove_dependency, validate_dag (task 7.2),
   get_next_task, search_tasks (T6a), attach_resource, check_criterion (T6b), get_task_context, analyze_dependencies (T6c)."""

from dataclasses import replace

import pytest

from core import (
    InMemoryTaskStore,
    add_dependency,
    analyze_dependencies,
    attach_resource,
    check_criterion,
    create_task,
    get_next_task,
    get_task,
    get_task_context,
    remove_dependency,
    search_tasks,
    update_task,
    validate_dag,
)
from core.types import Dependencies, Guidance, Resource, Task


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
        priority="HIGH",
        created_at="2020-01-01T00:00:00Z",
        updated_at="2020-01-01T00:00:00Z",
        dependencies=Dependencies(blocked_by=blocked_by, blocking=()),
    )


def _task_with_priority(
    id: str,
    title: str = "",
    description: str = "",
    status: str = "TODO",
    priority: str = "HIGH",
    updated_at: str = "2020-01-01T00:00:00Z",
    blocked_by: tuple[str, ...] = (),
) -> Task:
    return Task(
        id=id,
        title=title or id,
        description=description,
        status=status,
        effective_status=status,
        priority=priority,
        created_at="2020-01-01T00:00:00Z",
        updated_at=updated_at,
        dependencies=Dependencies(blocked_by=blocked_by, blocking=()),
    )


# --- get_task ---


def test_get_task_not_found() -> None:
    """When task_id does not exist, get_task returns Guidance NOT_FOUND."""
    store = InMemoryTaskStore()
    result = get_task(store, "missing")
    assert isinstance(result, Guidance)
    assert result.code == "NOT_FOUND"
    assert result.details is not None and result.details.get("task_id") == "missing"


def test_get_task_success() -> None:
    """When task exists, get_task returns task with effective_status derived."""
    store = InMemoryTaskStore()
    store.create(_task("t1", "My Task", status="IN_PROGRESS"))
    result = get_task(store, "t1")
    assert isinstance(result, Task)
    assert result.id == "t1"
    assert result.title == "My Task"
    assert result.effective_status == "IN_PROGRESS"


# --- update_task ---


def test_update_task_not_found() -> None:
    """When task_id does not exist, update_task returns Guidance NOT_FOUND."""
    store = InMemoryTaskStore()
    result = update_task(store, task_id="missing", status="IN_PROGRESS")
    assert isinstance(result, Guidance)
    assert result.code == "NOT_FOUND"


def test_update_task_reject_done() -> None:
    """When update_task is called with status DONE, return INVALID_STATUS_TRANSITION and do not persist."""
    store = InMemoryTaskStore()
    store.create(_task("t1", status="IN_PROGRESS"))
    result = update_task(store, task_id="t1", status="DONE")
    assert isinstance(result, Guidance)
    assert result.code == "INVALID_STATUS_TRANSITION"
    t = store.get("t1")
    assert t is not None and t.status == "IN_PROGRESS"


def test_update_task_success() -> None:
    """When update_task is called with valid status, task is updated and updated_at set."""
    store = InMemoryTaskStore()
    store.create(_task("t1", status="TODO"))
    result = update_task(store, task_id="t1", status="IN_PROGRESS")
    assert isinstance(result, Task)
    assert result.status == "IN_PROGRESS"
    assert result.started_at is not None
    assert result.updated_at != "2020-01-01T00:00:00Z"
    t = store.get("t1")
    assert t is not None and t.status == "IN_PROGRESS"


# --- add_dependency ---


def test_add_dependency_task_not_found() -> None:
    """When task_id does not exist, add_dependency returns NOT_FOUND."""
    store = InMemoryTaskStore()
    store.create(_task("blocker"))
    result = add_dependency(store, "missing-task", "blocker")
    assert isinstance(result, Guidance)
    assert result.code == "NOT_FOUND"
    assert result.details is not None and result.details.get("task_id") == "missing-task"


def test_add_dependency_blocker_not_found() -> None:
    """When blocker_id does not exist, add_dependency returns NOT_FOUND."""
    store = InMemoryTaskStore()
    store.create(_task("task"))
    result = add_dependency(store, "task", "missing-blocker")
    assert isinstance(result, Guidance)
    assert result.code == "NOT_FOUND"
    assert result.details is not None and result.details.get("blocker_id") == "missing-blocker"


def test_add_dependency_cycle_rejected() -> None:
    """When add_dependency would create a cycle, return DAG_CYCLE_DETECTED and do not persist."""
    store = InMemoryTaskStore()
    store.create(_task("A", blocked_by=()))
    store.create(_task("B", blocked_by=("A",)))
    store.create(_task("C", blocked_by=("B",)))
    # A -> B -> C; adding C -> A would create cycle
    result = add_dependency(store, "A", "C")
    assert isinstance(result, Guidance)
    assert result.code == "DAG_CYCLE_DETECTED"
    assert result.details is not None and "cycle_path" in result.details
    a = store.get("A")
    assert a is not None and "C" not in a.dependencies.blocked_by


def test_add_dependency_success() -> None:
    """When both task and blocker exist and no cycle, dependency is added."""
    store = InMemoryTaskStore()
    store.create(_task("blocker"))
    store.create(_task("task"))
    result = add_dependency(store, "task", "blocker")
    assert isinstance(result, Task)
    assert "blocker" in result.dependencies.blocked_by
    t = store.get("task")
    assert t is not None and "blocker" in t.dependencies.blocked_by


# --- remove_dependency ---


def test_remove_dependency_task_not_found() -> None:
    """When task_id does not exist, remove_dependency returns NOT_FOUND."""
    store = InMemoryTaskStore()
    result = remove_dependency(store, "missing", "any")
    assert isinstance(result, Guidance)
    assert result.code == "NOT_FOUND"


def test_remove_dependency_success() -> None:
    """When task exists and has dependency, remove_dependency removes it."""
    store = InMemoryTaskStore()
    store.create(_task("blocker"))
    store.create(_task("task", blocked_by=("blocker",)))
    result = remove_dependency(store, "task", "blocker")
    assert isinstance(result, Task)
    assert "blocker" not in result.dependencies.blocked_by
    t = store.get("task")
    assert t is not None and "blocker" not in t.dependencies.blocked_by


# --- attach_resource (T6b) ---


def test_attach_resource_not_found() -> None:
    """When task_id does not exist, attach_resource returns Guidance NOT_FOUND."""
    store = InMemoryTaskStore()
    result = attach_resource(
        store,
        task_id="missing",
        resource_type="url",
        uri="https://example.com",
    )
    assert isinstance(result, Guidance)
    assert result.code == "NOT_FOUND"
    assert result.details is not None and result.details.get("task_id") == "missing"


def test_attach_resource_success() -> None:
    """When task exists, attach_resource appends resource and updates updated_at."""
    store = InMemoryTaskStore()
    created = create_task(
        store,
        title="T",
        description="D",
        priority="HIGH",
    )
    task_id = created.id
    result = attach_resource(
        store,
        task_id=task_id,
        resource_type="file",
        uri="file:///path/to/doc",
        description="Design doc",
    )
    assert isinstance(result, Task)
    assert result.id == task_id
    assert len(result.resources) == 1
    assert result.resources[0].type == "file"
    assert result.resources[0].uri == "file:///path/to/doc"
    assert result.resources[0].description == "Design doc"
    assert result.updated_at != created.updated_at
    t = store.get(task_id)
    assert t is not None and len(t.resources) == 1 and t.resources[0].uri == "file:///path/to/doc"


def test_attach_resource_appends() -> None:
    """attach_resource appends to existing resources."""
    store = InMemoryTaskStore()
    created = create_task(
        store,
        title="T",
        description="D",
        priority="HIGH",
        resources=[{"type": "text", "uri": "first", "description": "First"}],
    )
    task_id = created.id
    result = attach_resource(
        store,
        task_id=task_id,
        resource_type="url",
        uri="https://second",
    )
    assert isinstance(result, Task)
    assert len(result.resources) == 2
    assert result.resources[0].uri == "first"
    assert result.resources[1].uri == "https://second"
    t = store.get(task_id)
    assert t is not None and len(t.resources) == 2


# --- check_criterion (T6b) ---


def test_check_criterion_task_not_found() -> None:
    """When task_id does not exist, check_criterion returns Guidance NOT_FOUND."""
    store = InMemoryTaskStore()
    result = check_criterion(store, task_id="missing", criterion_index=0)
    assert isinstance(result, Guidance)
    assert result.code == "NOT_FOUND"
    assert result.details is not None and result.details.get("task_id") == "missing"


def test_check_criterion_index_out_of_range() -> None:
    """When criterion_index is out of range, check_criterion returns Guidance NOT_FOUND."""
    store = InMemoryTaskStore()
    created = create_task(
        store,
        title="T",
        description="D",
        priority="HIGH",
        acceptance_criteria=[
            {"description": "AC1"},
            {"description": "AC2"},
        ],
    )
    task_id = created.id
    result = check_criterion(store, task_id=task_id, criterion_index=2)
    assert isinstance(result, Guidance)
    assert result.code == "NOT_FOUND"
    assert "out of range" in result.message
    assert result.details is not None
    assert result.details.get("criterion_index") == 2
    assert result.details.get("criteria_count") == 2

    result_neg = check_criterion(store, task_id=task_id, criterion_index=-1)
    assert isinstance(result_neg, Guidance)
    assert result_neg.code == "NOT_FOUND"


def test_check_criterion_success_checked_true() -> None:
    """When criterion_index is valid and checked=True, criterion is updated and checked_at set."""
    store = InMemoryTaskStore()
    created = create_task(
        store,
        title="T",
        description="D",
        priority="HIGH",
        acceptance_criteria=[
            {"description": "AC1", "checked": False},
            {"description": "AC2", "checked": False},
        ],
    )
    task_id = created.id
    result = check_criterion(store, task_id=task_id, criterion_index=0, checked=True)
    assert isinstance(result, Task)
    assert result.acceptance_criteria[0].checked is True
    assert result.acceptance_criteria[0].checked_at is not None
    assert result.acceptance_criteria[1].checked is False
    assert result.updated_at != created.updated_at
    t = store.get(task_id)
    assert t is not None and t.acceptance_criteria[0].checked is True and t.acceptance_criteria[0].checked_at is not None


def test_check_criterion_success_checked_false() -> None:
    """When checked=False, criterion is unchecked (checked_at can remain)."""
    store = InMemoryTaskStore()
    created = create_task(
        store,
        title="T",
        description="D",
        priority="HIGH",
        acceptance_criteria=[{"description": "AC1", "checked": True}],
    )
    task_id = created.id
    result = check_criterion(store, task_id=task_id, criterion_index=0, checked=False)
    assert isinstance(result, Task)
    assert result.acceptance_criteria[0].checked is False
    t = store.get(task_id)
    assert t is not None and t.acceptance_criteria[0].checked is False


# --- validate_dag ---


def test_validate_dag_ok() -> None:
    """When store has no cycle, validate_dag returns ok=True."""
    store = InMemoryTaskStore()
    store.create(_task("A"))
    store.create(_task("B", blocked_by=("A",)))
    r = validate_dag(store)
    assert r.ok is True
    assert r.cycle_path == ()


def test_validate_dag_cycle() -> None:
    """When store has a cycle, validate_dag returns ok=False and cycle_path."""
    store = InMemoryTaskStore()
    store.create(_task("A", blocked_by=("B",)))
    store.create(_task("B", blocked_by=("A",)))
    r = validate_dag(store)
    assert r.ok is False
    assert len(r.cycle_path) >= 2
    assert r.cycle_path[0] == r.cycle_path[-1]


# --- get_next_task (T6a) ---


def test_get_next_task_empty_store() -> None:
    """When store is empty, get_next_task returns Guidance NOT_FOUND."""
    store = InMemoryTaskStore()
    result = get_next_task(store)
    assert isinstance(result, Guidance)
    assert result.code == "NOT_FOUND"
    assert "No next task" in result.message


def test_get_next_task_single_task() -> None:
    """When one non-BLOCKED task exists, get_next_task returns it."""
    store = InMemoryTaskStore()
    store.create(_task_with_priority("t1", "Only task", priority="MEDIUM"))
    result = get_next_task(store)
    assert isinstance(result, Task)
    assert result.id == "t1"
    assert result.title == "Only task"


def test_get_next_task_all_blocked_returns_guidance() -> None:
    """When all tasks are BLOCKED (effective_status), get_next_task returns Guidance NOT_FOUND."""
    store = InMemoryTaskStore()
    # Blocker not DONE -> dependent is BLOCKED
    store.create(_task_with_priority("blocker", status="IN_PROGRESS"))
    store.create(_task_with_priority("dependent", blocked_by=("blocker",)))
    result = get_next_task(store)
    assert isinstance(result, Guidance)
    assert result.code == "NOT_FOUND"
    assert "BLOCKED" in result.message or "blocked" in result.details.get("reason", "").lower()


def test_get_next_task_sorted_by_priority_then_updated_at() -> None:
    """get_next_task returns the task with highest priority, then oldest updated_at."""
    store = InMemoryTaskStore()
    store.create(_task_with_priority("low1", "Low A", priority="LOW", updated_at="2020-01-03T00:00:00Z"))
    store.create(_task_with_priority("high1", "High A", priority="HIGH", updated_at="2020-01-02T00:00:00Z"))
    store.create(_task_with_priority("high2", "High B", priority="HIGH", updated_at="2020-01-01T00:00:00Z"))
    result = get_next_task(store)
    assert isinstance(result, Task)
    assert result.priority == "HIGH"
    assert result.updated_at == "2020-01-01T00:00:00Z"
    assert result.id == "high2"


def test_get_next_task_consider_blockers_false_includes_blocked() -> None:
    """When consider_blockers=False, BLOCKED tasks are included; next task can be BLOCKED."""
    store = InMemoryTaskStore()
    store.create(_task_with_priority("blocker", status="IN_PROGRESS"))
    store.create(_task_with_priority("blocked", blocked_by=("blocker",), priority="HIGH"))
    result = get_next_task(store, consider_blockers=False)
    assert isinstance(result, Task)
    # With priority sort, blocked has HIGH, blocker has default; blocked comes first
    assert result.effective_status == "BLOCKED"
    assert result.id == "blocked"


def test_get_next_task_consider_priority_false_sorts_by_updated_at_only() -> None:
    """When consider_priority=False, tasks are sorted by updated_at only (older first)."""
    store = InMemoryTaskStore()
    store.create(_task_with_priority("high_late", "H", priority="HIGH", updated_at="2020-01-03T00:00:00Z"))
    store.create(_task_with_priority("low_early", "L", priority="LOW", updated_at="2020-01-01T00:00:00Z"))
    result = get_next_task(store, consider_priority=False)
    assert isinstance(result, Task)
    assert result.updated_at == "2020-01-01T00:00:00Z"
    assert result.id == "low_early"


# --- search_tasks (T6a) ---


def test_search_tasks_empty_query_returns_empty() -> None:
    """When query is empty or whitespace, search_tasks returns []."""
    store = InMemoryTaskStore()
    store.create(_task_with_priority("t1", title="Foo", description="Bar"))
    assert search_tasks(store, "") == []
    assert search_tasks(store, "   ") == []


def test_search_tasks_no_match_returns_empty() -> None:
    """When no task matches query, search_tasks returns []."""
    store = InMemoryTaskStore()
    store.create(_task_with_priority("t1", title="Alpha", description="Beta"))
    result = search_tasks(store, "Gamma")
    assert result == []


def test_search_tasks_match_title() -> None:
    """search_tasks finds tasks where query appears in title."""
    store = InMemoryTaskStore()
    store.create(_task_with_priority("t1", title="Implement feature X", description="Details"))
    result = search_tasks(store, "feature")
    assert len(result) == 1
    assert result[0].id == "t1"
    assert "feature" in (result[0].title or "").lower()


def test_search_tasks_match_description() -> None:
    """search_tasks finds tasks where query appears in description."""
    store = InMemoryTaskStore()
    store.create(_task_with_priority("t1", title="Task", description="Fix the bug in parser"))
    result = search_tasks(store, "parser")
    assert len(result) == 1
    assert result[0].id == "t1"
    assert "parser" in (result[0].description or "").lower()


def test_search_tasks_case_insensitive() -> None:
    """search_tasks is case-insensitive."""
    store = InMemoryTaskStore()
    store.create(_task_with_priority("t1", title="FOO bar", description="Quux"))
    result = search_tasks(store, "foo")
    assert len(result) == 1
    assert result[0].id == "t1"
    result2 = search_tasks(store, "BAR")
    assert len(result2) == 1
    assert result2[0].id == "t1"


def test_search_tasks_search_in_title_only() -> None:
    """When search_in is ['title'], only title is searched."""
    store = InMemoryTaskStore()
    store.create(_task_with_priority("t1", title="UniqueTitle", description="UniqueDesc"))
    result = search_tasks(store, "UniqueDesc", search_in=["title"])
    assert result == []
    result2 = search_tasks(store, "UniqueTitle", search_in=["title"])
    assert len(result2) == 1 and result2[0].id == "t1"


def test_search_tasks_search_in_description_only() -> None:
    """When search_in is ['description'], only description is searched."""
    store = InMemoryTaskStore()
    store.create(_task_with_priority("t1", title="UniqueTitle", description="UniqueDesc"))
    result = search_tasks(store, "UniqueTitle", search_in=["description"])
    assert result == []
    result2 = search_tasks(store, "UniqueDesc", search_in=["description"])
    assert len(result2) == 1 and result2[0].id == "t1"


def test_search_tasks_multiple_matches() -> None:
    """search_tasks returns all tasks matching query in title or description."""
    store = InMemoryTaskStore()
    store.create(_task_with_priority("t1", title="Deploy to prod", description=""))
    store.create(_task_with_priority("t2", title="Other", description="Deploy script"))
    store.create(_task_with_priority("t3", title="No match", description="Nope"))
    result = search_tasks(store, "deploy")
    assert len(result) == 2
    ids = {t.id for t in result}
    assert ids == {"t1", "t2"}


# --- get_task_context (T6c) ---


def test_get_task_context_not_found() -> None:
    """When task_id does not exist, get_task_context returns Guidance NOT_FOUND."""
    store = InMemoryTaskStore()
    result = get_task_context(store, "missing")
    assert isinstance(result, Guidance)
    assert result.code == "NOT_FOUND"
    assert result.details is not None and result.details.get("task_id") == "missing"


def test_get_task_context_success() -> None:
    """When task exists, get_task_context returns dict with task_id, title, description, resources."""
    store = InMemoryTaskStore()
    store.create(_task("t1", "My Task"))
    result = get_task_context(store, "t1")
    assert isinstance(result, dict)
    assert result["task_id"] == "t1"
    assert result["title"] == "My Task"
    assert result["description"] == ""
    assert result["resources"] == []


def test_get_task_context_success_with_resources() -> None:
    """When task has resources, get_task_context includes structured resource summaries."""
    store = InMemoryTaskStore()
    task = replace(
        _task("t1", "Task With Resources"),
        description="Do the thing",
        resources=(
            Resource(type="file", uri="src/main.py", description="Entry point"),
            Resource(type="url", uri="https://example.com", description=None),
        ),
    )
    store.create(task)
    result = get_task_context(store, "t1")
    assert isinstance(result, dict)
    assert result["task_id"] == "t1"
    assert result["title"] == "Task With Resources"
    assert result["description"] == "Do the thing"
    assert len(result["resources"]) == 2
    assert result["resources"][0] == {
        "type": "file",
        "uri": "src/main.py",
        "description": "Entry point",
    }
    assert result["resources"][1] == {
        "type": "url",
        "uri": "https://example.com",
        "description": None,
    }


# --- analyze_dependencies (T6c) ---


def test_analyze_dependencies_not_found() -> None:
    """When task_id does not exist, analyze_dependencies returns Guidance NOT_FOUND."""
    store = InMemoryTaskStore()
    result = analyze_dependencies(store, "missing")
    assert isinstance(result, Guidance)
    assert result.code == "NOT_FOUND"
    assert result.details is not None and result.details.get("task_id") == "missing"


def test_analyze_dependencies_direction_blocked_by() -> None:
    """With direction=blocked_by, payload has blocked_by list and no blocking."""
    store = InMemoryTaskStore()
    store.create(_task("blocker", status="TODO"))
    store.create(_task("task", blocked_by=("blocker",)))
    result = analyze_dependencies(store, "task", direction="blocked_by")
    assert isinstance(result, dict)
    assert "blocked_by" in result
    assert "blocking" not in result
    assert len(result["blocked_by"]) == 1
    assert result["blocked_by"][0]["id"] == "blocker"
    assert result["is_blocked"] is True


def test_analyze_dependencies_direction_blocking() -> None:
    """With direction=blocking, payload has blocking list and no blocked_by."""
    store = InMemoryTaskStore()
    store.create(_task("blocker"))
    store.create(_task("dependent", blocked_by=("blocker",)))
    result = analyze_dependencies(store, "blocker", direction="blocking")
    assert isinstance(result, dict)
    assert "blocked_by" not in result
    assert "blocking" in result
    assert len(result["blocking"]) == 1
    assert result["blocking"][0]["id"] == "dependent"


def test_analyze_dependencies_direction_both() -> None:
    """With direction=both, payload has both blocked_by and blocking."""
    store = InMemoryTaskStore()
    store.create(_task("A"))
    store.create(_task("B", blocked_by=("A",)))
    store.create(_task("C", blocked_by=("B",)))
    result = analyze_dependencies(store, "B", direction="both")
    assert isinstance(result, dict)
    assert "blocked_by" in result
    assert "blocking" in result
    assert len(result["blocked_by"]) == 1 and result["blocked_by"][0]["id"] == "A"
    assert len(result["blocking"]) == 1 and result["blocking"][0]["id"] == "C"


def test_analyze_dependencies_is_blocked() -> None:
    """When task has blockers not DONE, is_blocked is True with reason and suggestion."""
    store = InMemoryTaskStore()
    store.create(_task("blocker", status="IN_PROGRESS"))
    store.create(_task("task", blocked_by=("blocker",)))
    result = analyze_dependencies(store, "task", direction="both")
    assert isinstance(result, dict)
    assert result["is_blocked"] is True
    assert "blocked" in result["reason"].lower()
    assert len(result["suggestion"]) > 0


def test_analyze_dependencies_not_blocked() -> None:
    """When task has no blockers or all blockers DONE, is_blocked is False."""
    store = InMemoryTaskStore()
    store.create(_task("task"))
    result = analyze_dependencies(store, "task")
    assert isinstance(result, dict)
    assert result["is_blocked"] is False
    assert "not blocked" in result["reason"].lower()
    assert result["suggestion"] == ""

    store.create(_task("blocker", status="DONE"))
    store.create(_task("task2", blocked_by=("blocker",)))
    result2 = analyze_dependencies(store, "task2")
    assert isinstance(result2, dict)
    assert result2["is_blocked"] is False
