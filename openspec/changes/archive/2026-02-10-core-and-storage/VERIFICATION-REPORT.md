# Verification Report: core-and-storage

**Change:** core-and-storage  
**Schema:** spec-driven  
**Date:** 2026-02-10  

---

## Summary

| Dimension    | Status |
|--------------|--------|
| Completeness | 17/17 tasks, 6/6 requirements |
| Correctness  | 6/6 requirements with implementation evidence; spec scenarios covered by tests |
| Coherence    | Design decisions followed; no HTTP/MCP; Core-only API |

---

## Completeness

### Task completion

- **tasks.md**: All 17 checkboxes are `[x]` (1.1–1.3, 2.1–2.2, 3.1–3.2, 4.1–4.3, 5.1–5.3, 6.1–6.2, 7.1–7.2).
- **Result**: 17/17 tasks complete. No CRITICAL.

### Spec coverage (task-core spec)

| Requirement | Implementation evidence |
|-------------|-------------------------|
| Task model and schema | `core/types.py`: `Task` dataclass with snake_case fields (id, title, description, status, effective_status, priority, created_at, updated_at, started_at, completed_at, resources, dependencies, acceptance_criteria). `effective_status` not persisted in `core/store.py` `_task_to_persist_dict`. |
| Status derivation (effective_status) | `core/effective_status.py`: `derive_effective_status(task, get_task_by_id)`; `core/task_api.py`: `get_task` / `list_tasks` inject via `derive_effective_status`, do not write back. |
| complete_task validation | `core/task_api.py`: `complete_task` validates blocked_by all DONE (else DEPENDENCY_VIOLATION), acceptance_criteria all checked (else CRITERIA_NOT_SATISFIED); on success sets DONE, completed_at, updated_at. |
| update_task must not set DONE | `core/task_api.py`: `update_task` returns Guidance INVALID_STATUS_TRANSITION when status DONE; sets started_at when status→IN_PROGRESS and started_at was None. |
| DAG cycle detection | `core/dag.py`: `validate_dag_from_tasks(tasks)`; `core/dependencies.py`: `add_dependency` simulates add, calls `validate_dag_from_tasks`, returns DAG_CYCLE_DETECTED and does not persist when cycle. |
| Task storage interface and persistence | `core/store.py`: `TaskStore` Protocol (get, list, create, update, delete); `InMemoryTaskStore`, `JsonFileTaskStore`; JSON persist does not store effective_status. |

**Result**: All requirements have implementation evidence. No CRITICAL.

---

## Correctness

### Requirement-to-code mapping

- **Task model**: Implemented in `core/types.py`; persisted shape in `core/store.py` matches (no effective_status in JSON).
- **derive_effective_status**: Logic in `core/effective_status.py` matches spec (DONE→DONE; any blocker not DONE→BLOCKED; else status).
- **complete_task**: Validation order and Guidance codes (NOT_FOUND, DEPENDENCY_VIOLATION, CRITERIA_NOT_SATISFIED) and success path match spec.
- **update_task**: DONE rejected; started_at set on first IN_PROGRESS; updated_at set.
- **validate_dag / add_dependency**: Cycle detection in `core/dag.py`; `add_dependency` in `core/dependencies.py` uses simulated task list and does not write on cycle.
- **NOT_FOUND**: Returned from `get_task`, `update_task`, `complete_task`, `add_dependency`, `remove_dependency` when task or blocker missing.

No divergence detected. No WARNING.

### Scenario coverage (tests)

| Spec scenario | Test / location |
|---------------|-----------------|
| Task has required and optional fields | `core/types.py` + store round-trip in tests |
| Effective status when blocked | Covered by derive logic and get_task/list_tasks usage |
| Effective status when unblocked | Same |
| Complete blocked task returns guidance | `tests/test_complete_task.py`: `test_complete_blocked_task_returns_dependency_violation` |
| Complete with unchecked criteria returns guidance | `tests/test_complete_task.py`: `test_complete_with_unchecked_criteria_returns_guidance` |
| Complete when valid sets DONE and timestamps | `tests/test_complete_task.py`: `test_complete_when_valid_sets_done_and_timestamps` |
| Update to DONE is rejected | `tests/test_task_api.py`: update_task with status DONE |
| Adding dependency that creates cycle is rejected | `tests/test_task_api.py`: cycle test, `assert result.code == "DAG_CYCLE_DETECTED"` |
| Tasks persist across restart | `tests/test_store_persistence.py`: `test_json_file_store_second_instance`, `test_json_file_store_restart_effective_status_and_dag` |

**Result**: Spec scenarios covered by implementation and tests. No WARNING.

---

## Coherence

### Design adherence

- **Decision 1 (language/structure)**: Core in `core/`; domain API only (create_task, update_task, complete_task, get_task, list_tasks, add_dependency, remove_dependency, validate_dag). No HTTP/MCP. **Followed.**
- **Decision 2 (TaskStore abstraction)**: `TaskStore` Protocol; Core depends on interface; InMemory and JsonFile implementations. **Followed.**
- **Decision 3 (effective_status / DAG timing)**: effective_status derived on read in get_task/list_tasks; not persisted. DAG check in add_dependency; cycle returns Guidance and does not write. **Followed.**
- **Decision 4 (Guidance and error codes)**: Guidance with status, code, message, details, next_steps; codes DEPENDENCY_VIOLATION, CRITERIA_NOT_SATISFIED, DAG_CYCLE_DETECTED, NOT_FOUND, INVALID_STATUS_TRANSITION. **Followed.**

### Code patterns

- Single `core/` package; types, store, effective_status, dag, dependencies, task_api separated. Naming and structure consistent with design. No SUGGESTION.

---

## Issues by priority

### 1. CRITICAL (must fix before archive)

- None.

### 2. WARNING (should fix)

- None.

### 3. SUGGESTION (nice to have)

- None.

---

## Final assessment

**All checks passed. Ready for archive.**

- Completeness: 17/17 tasks done; all 6 task-core requirements have implementation.
- Correctness: Requirement implementation and spec scenarios aligned with code and tests.
- Coherence: Design decisions followed; no HTTP/MCP; Core-only API as intended.

You can run `/opsx:archive` to archive this change (and optionally sync delta specs to main).
