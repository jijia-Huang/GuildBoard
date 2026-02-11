"""
GuildBoard MCP Server entry point.

W1 scaffold: single TaskStore (JsonFileTaskStore), empty tool list, stdio transport.
Run: python -m server.main
Or:  uv run mcp run server/main.py
"""

from __future__ import annotations

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path

from core.dependencies import add_dependency as core_add_dependency
from core.dependencies import remove_dependency as core_remove_dependency
from core.dependencies import validate_dag as core_validate_dag
from core.store import JsonFileTaskStore, ListFilters, TaskStore
from core.task_api import attach_resource as core_attach_resource
from core.task_api import check_criterion as core_check_criterion
from core.task_api import create_task as core_create_task
from core.task_api import get_task as core_get_task
from core.task_api import get_next_task as core_get_next_task
from core.task_api import get_task_context as core_get_task_context
from core.task_api import list_tasks as core_list_tasks
from core.task_api import search_tasks as core_search_tasks
from core.task_api import complete_task as core_complete_task
from core.task_api import update_task as core_update_task
from core.task_api import analyze_dependencies as core_analyze_dependencies
from core.types import Guidance
from mcp.server.fastmcp import Context, FastMCP
from mcp.server.session import ServerSession

from server.response_adapter import (
    core_result_to_mcp,
    guidance_to_mcp_json,
    validate_dag_result_to_mcp,
)


# Default store path; override with GUILDBOARD_STORE_PATH
def _store_path() -> Path:
    raw = os.environ.get("GUILDBOARD_STORE_PATH", "guildboard_tasks.json")
    return Path(raw).expanduser().resolve()


@dataclass
class AppContext:
    """Lifespan context: single TaskStore for all tools."""

    store: TaskStore


@asynccontextmanager
async def app_lifespan(server: FastMCP) -> AsyncIterator[AppContext]:
    """Create a single JsonFileTaskStore at startup; no cleanup needed."""
    path = _store_path()
    store: TaskStore = JsonFileTaskStore(path)
    yield AppContext(store=store)


# Server: tools from T3, T4, T5
mcp = FastMCP(
    "GuildBoard",
    lifespan=app_lifespan,
    instructions="GuildBoard task and dependency management. Tools will be registered in later work packages.",
)


# --- W3: Task tools (T3, T4) ---


@mcp.tool()
def create_task(
    title: str,
    description: str,
    priority: str,
    ctx: Context[ServerSession, AppContext],
) -> dict:
    """Create a new task. Required: title, description, priority. Initial status is TODO."""
    store = ctx.request_context.lifespan_context.store
    result = core_create_task(store, title=title, description=description, priority=priority)
    _ok, payload = core_result_to_mcp(result)
    return payload  # type: ignore[return-value]


@mcp.tool()
def list_tasks(
    status: str | None = None,
    limit: int = 10,
    ctx: Context[ServerSession, AppContext] | None = None,
) -> list:
    """List tasks with optional status filter (TODO|IN_PROGRESS|REVIEW|DONE). limit defaults to 10. Returns list of task objects."""
    store = ctx.request_context.lifespan_context.store
    filters: ListFilters | None = {"status": status} if status else None
    tasks = core_list_tasks(store, filters=filters)
    limited = tasks[:limit]
    _ok, payload = core_result_to_mcp(limited)
    return payload  # type: ignore[return-value]


@mcp.tool()
def get_next_task(
    consider_priority: bool = True,
    consider_blockers: bool = True,
    ctx: Context[ServerSession, AppContext] | None = None,
) -> dict:
    """Suggest the next task to work on. Excludes BLOCKED tasks when consider_blockers is true; sorts by priority then updated_at. Returns a single task or guidance when none available."""
    store = ctx.request_context.lifespan_context.store
    result = core_get_next_task(
        store,
        consider_priority=consider_priority,
        consider_blockers=consider_blockers,
    )
    _ok, payload = core_result_to_mcp(result)
    return payload  # type: ignore[return-value]


@mcp.tool()
def search_tasks(
    query: str,
    search_in: list[str] | None = None,
    ctx: Context[ServerSession, AppContext] | None = None,
) -> list:
    """Search tasks by substring in title/description. query: substring to match (case-insensitive). search_in defaults to [\"title\", \"description\"]. Returns list of matching task objects."""
    store = ctx.request_context.lifespan_context.store
    tasks = core_search_tasks(store, query=query, search_in=search_in)
    _ok, payload = core_result_to_mcp(tasks)
    return payload  # type: ignore[return-value]


@mcp.tool()
def get_task(
    task_id: str,
    ctx: Context[ServerSession, AppContext],
) -> dict:
    """Get a single task by id. Returns task object or error (e.g. NOT_FOUND)."""
    store = ctx.request_context.lifespan_context.store
    result = core_get_task(store, task_id)
    _ok, payload = core_result_to_mcp(result)
    return payload  # type: ignore[return-value]


@mcp.tool()
def update_task(
    task_id: str,
    status: str | None = None,
    priority: str | None = None,
    ctx: Context[ServerSession, AppContext] | None = None,
) -> dict:
    """Update an existing task by id. Optional: status (TODO|IN_PROGRESS|REVIEW), priority. Must not set status to DONE; use complete_task instead."""
    store = ctx.request_context.lifespan_context.store  # type: ignore[union-attr]
    result = core_update_task(store, task_id=task_id, status=status, priority=priority)
    _ok, payload = core_result_to_mcp(result)
    return payload  # type: ignore[return-value]


@mcp.tool()
def complete_task(
    task_id: str,
    resolution_note: str,
    ctx: Context[ServerSession, AppContext] | None = None,
) -> dict:
    """Complete a task: set status to DONE. Requires all blockers DONE and all acceptance_criteria checked. resolution_note describes how the task was resolved."""
    store = ctx.request_context.lifespan_context.store  # type: ignore[union-attr]
    result = core_complete_task(store, task_id)
    _ok, payload = core_result_to_mcp(result)
    return payload  # type: ignore[return-value]


# --- Resource / criterion tools (T5) ---


@mcp.tool()
def attach_resource(
    task_id: str,
    resource_type: str,
    uri: str,
    description: str | None = None,
    ctx: Context[ServerSession, AppContext] | None = None,
) -> dict:
    """Attach a resource to a task. Required: task_id, resource_type, uri. Optional: description. Appends to task.resources and updates the task."""
    store = ctx.request_context.lifespan_context.store  # type: ignore[union-attr]
    result = core_attach_resource(
        store,
        task_id=task_id,
        resource_type=resource_type,
        uri=uri,
        description=description,
    )
    _ok, payload = core_result_to_mcp(result)
    return payload  # type: ignore[return-value]


@mcp.tool()
def check_criterion(
    task_id: str,
    criterion_index: int,
    checked: bool = True,
    ctx: Context[ServerSession, AppContext] | None = None,
) -> dict:
    """Mark an acceptance criterion as checked or unchecked. Required: task_id, criterion_index (0-based). Optional: checked (default true). Updates checked_at when setting to true."""
    store = ctx.request_context.lifespan_context.store  # type: ignore[union-attr]
    result = core_check_criterion(
        store,
        task_id=task_id,
        criterion_index=criterion_index,
        checked=checked,
    )
    _ok, payload = core_result_to_mcp(result)
    return payload  # type: ignore[return-value]


# --- Dependency tools ---


@mcp.tool()
def add_dependency(
    task_id: str,
    blocker_id: str,
    ctx: Context[ServerSession, AppContext],
) -> dict:
    """Add a dependency: task_id is blocked by blocker_id. Fails if task or blocker not found, or if adding would create a cycle."""
    store = ctx.request_context.lifespan_context.store
    result = core_add_dependency(store, task_id, blocker_id)
    _ok, payload = core_result_to_mcp(result)
    return payload  # type: ignore[return-value]


@mcp.tool()
def remove_dependency(
    task_id: str,
    blocker_id: str,
    ctx: Context[ServerSession, AppContext],
) -> dict:
    """Remove blocker_id from task_id's blocked_by. Idempotent if dependency is not present."""
    store = ctx.request_context.lifespan_context.store
    result = core_remove_dependency(store, task_id, blocker_id)
    _ok, payload = core_result_to_mcp(result)
    return payload  # type: ignore[return-value]


@mcp.tool()
def validate_dag(ctx: Context[ServerSession, AppContext]) -> dict:
    """Check the task dependency graph for cycles. Returns ok: true if acyclic, or error with cycle_path if a cycle exists."""
    store = ctx.request_context.lifespan_context.store
    result = core_validate_dag(store)
    _ok, payload = validate_dag_result_to_mcp(result)
    return payload


# --- W4 (T4b): Context and dependency analysis tools ---


@mcp.tool()
def get_task_context(
    task_id: str,
    ctx: Context[ServerSession, AppContext],
) -> dict:
    """Get task context: task description and resources summary (task_id, title, description, resources). Returns error (e.g. NOT_FOUND) if task does not exist."""
    store = ctx.request_context.lifespan_context.store
    result = core_get_task_context(store, task_id)
    if isinstance(result, Guidance):
        return guidance_to_mcp_json(result)
    return result


@mcp.tool()
def analyze_dependencies(
    task_id: str,
    direction: str = "both",
    ctx: Context[ServerSession, AppContext] | None = None,
) -> dict:
    """Analyze dependencies for a task. direction: 'blocked_by' | 'blocking' | 'both'. Returns is_blocked, reason, suggestion, and optionally blocked_by / blocking lists. Returns error (e.g. NOT_FOUND) if task does not exist."""
    store = ctx.request_context.lifespan_context.store  # type: ignore[union-attr]
    result = core_analyze_dependencies(store, task_id, direction=direction)
    if isinstance(result, Guidance):
        return guidance_to_mcp_json(result)
    return result


@mcp.tool()
def analyze_blockers(
    task_id: str,
    ctx: Context[ServerSession, AppContext],
) -> dict:
    """Analyze what blocks this task (same as analyze_dependencies with direction='blocked_by'). Returns is_blocked, reason, suggestion, blocked_by list. Returns error (e.g. NOT_FOUND) if task does not exist."""
    store = ctx.request_context.lifespan_context.store
    result = core_analyze_dependencies(store, task_id, direction="blocked_by")
    if isinstance(result, Guidance):
        return guidance_to_mcp_json(result)
    return result


def main() -> None:
    """Run server with stdio transport (default for Cursor/agents)."""
    mcp.run()


if __name__ == "__main__":
    main()
