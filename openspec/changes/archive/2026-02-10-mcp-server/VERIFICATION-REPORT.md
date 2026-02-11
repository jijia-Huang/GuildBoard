# Verification Report: mcp-server

**Date:** 2026-02-10  
**Change:** mcp-server  
**Schema:** spec-driven  
**Artifacts present:** proposal only (no design.md, specs/, or tasks.md)

---

## Summary

| Dimension    | Status |
|--------------|--------|
| Completeness | Proposal scope fully implemented (8 tools, Core delegation, single store, MCP format) |
| Correctness  | Implementation matches proposal and guild-board-mcp spec §4; tests cover tool registration and E2E flow |
| Coherence    | No design.md to verify; code structure and patterns consistent with proposal |

**Checks performed:** Proposal vs implementation; main spec §4 (tool names/behavior) and §5 (Guidance); no design/specs/tasks artifacts → graceful degradation per verify skill.

---

## Completeness

### Proposal commitments

- **MCP Server with 8 tools** (create_task, list_tasks, get_task, update_task, complete_task, add_dependency, remove_dependency, validate_dag): **Done.** All registered in `server/main.py` and listed in `tests/test_mcp_integration.py` EXPECTED_TOOL_NAMES.
- **Delegation to Core** (`core/task_api.py`, `core/dependencies.py`): **Done.** Every tool calls the corresponding Core function; no business logic in server layer.
- **MCP layer converts Task/Guidance to protocol format**: **Done.** `server/response_adapter.py` implements `core_result_to_mcp`, `validate_dag_result_to_mcp`; Task → JSON (§3), Guidance → error/guidance (§5).
- **Single TaskStore instance (e.g. JsonFileTaskStore) created by Server and injected**: **Done.** `app_lifespan` in `server/main.py` creates one `JsonFileTaskStore`; `AppContext.store` passed to all tools.
- **Only tools with Core counterpart implemented**: **Done.** No get_next_task, search_tasks, etc.; proposal allows these as future scope.

**Result:** No completeness issues.

---

## Correctness

### Tool behavior vs spec

- **create_task / list_tasks / get_task / update_task / complete_task**: Arguments and behavior align with `openspec/specs/guild-board-mcp/spec.md` §4.1–4.4; Core returns `Task` or `Guidance`; adapter returns JSON or guidance-shaped dict.
- **add_dependency / remove_dependency / validate_dag**: Align with §4.7, §4.10; DAG cycle result converted via `validate_dag_result_to_mcp` (ok + cycle_path / DAG_CYCLE_DETECTED).

### Tests

- **Tool registration:** `test_all_tools_registered` asserts all 8 tool names.
- **Single-store E2E:** `test_single_store_e2e_flow` covers list → create → list → get → update → add_dependency → validate_dag → complete_task (blocker then task) → list with filter → remove_dependency.
- **Response adapter:** `tests/test_response_adapter.py` covers Task/Guidance/list/ValidateDagResult → MCP JSON.

**Result:** No correctness issues; implementation matches proposal and spec intent.

---

## Coherence

- **Design:** No design.md in change; design adherence check skipped (per verify skill graceful degradation).
- **Code patterns:** `server/` for MCP entry and tools, `server/response_adapter.py` for Core→MCP conversion; consistent with proposal (“新增 MCP Server 程式（例如 server/ 或 mcp/）”).
- **Dependencies:** pyproject.toml has `mcp[cli]>=1.0` and entry point `guildboard-mcp = "server.main:main"`; matches Impact.

**Result:** No coherence issues.

---

## Issues by Priority

### CRITICAL

- None.

### WARNING

- None.

### SUGGESTION

- **Optional:** Add design.md and/or tasks.md (and delta specs if desired) for future traceability; not required for this verification since implementation already matches proposal.

---

## Final assessment

**All checks passed. Ready for archive.**

- Completeness: All proposal commitments implemented (8 tools, Core delegation, single store, MCP format).
- Correctness: Tool behavior and response format align with proposal and guild-board-mcp spec §4–5; tests cover registration and E2E.
- Coherence: No design artifact; code structure and dependencies match proposal.

You can run `/opsx:archive` to archive this change (and optionally sync any future delta specs to main).
