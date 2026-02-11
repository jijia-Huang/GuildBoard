"""GuildBoard Core: task model, status derivation, and storage abstraction."""

from core.dag import ValidateDagResult, validate_dag_from_tasks
from core.dependencies import add_dependency, remove_dependency, validate_dag
from core.effective_status import derive_effective_status
from core.store import InMemoryTaskStore, JsonFileTaskStore, ListFilters, TaskStore
from core.task_api import (
    analyze_dependencies,
    attach_resource,
    check_criterion,
    complete_task,
    create_task,
    get_task,
    get_task_context,
    get_next_task,
    search_tasks,
    update_task,
)
from core.types import (
    AcceptanceCriterion,
    Dependencies,
    EffectiveStatus,
    Guidance,
    Resource,
    Status,
    Task,
)

__all__ = [
    "AcceptanceCriterion",
    "add_dependency",
    "analyze_dependencies",
    "attach_resource",
    "check_criterion",
    "complete_task",
    "create_task",
    "get_task",
    "get_task_context",
    "get_next_task",
    "search_tasks",
    "Dependencies",
    "derive_effective_status",
    "EffectiveStatus",
    "Guidance",
    "InMemoryTaskStore",
    "JsonFileTaskStore",
    "ListFilters",
    "remove_dependency",
    "Resource",
    "Status",
    "Task",
    "TaskStore",
    "update_task",
    "ValidateDagResult",
    "validate_dag_from_tasks",
]
