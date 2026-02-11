# Task Core — 規格（Main Spec）

**Capability:** task-core  
**Source:** Synced from change `core-and-storage` (delta spec).  
**Purpose:** Core 領域層與儲存層：Task 模型、狀態推導、完成驗證、DAG 驗證、TaskStore 介面與持久化。供 MCP/API 呼叫，不暴露 HTTP 或 MCP 端點。

---

## Requirements

### Requirement: Task model and schema

Core SHALL represent tasks with the schema defined in the guild-board-mcp main spec: id, title, description, status, effective_status (derived, read-only), priority, created_at, updated_at, started_at, completed_at, resources, dependencies (blocked_by, blocking), acceptance_criteria. All field names SHALL use snake_case.

#### Scenario: Task has required and optional fields

- **WHEN** a task is created or loaded from storage
- **THEN** it SHALL have id, title, description, status, priority, created_at, updated_at
- **AND** effective_status SHALL be derived by Core and SHALL NOT be persisted as writable
- **AND** started_at, completed_at, resources, dependencies, acceptance_criteria MAY be present per main spec

### Requirement: Status derivation (effective_status)

Core SHALL derive effective_status for a task as follows: if status is DONE then effective_status is DONE; else if any task in dependencies.blocked_by is not DONE then effective_status is BLOCKED; else effective_status equals status. effective_status SHALL be read-only from the caller's perspective.

#### Scenario: Effective status when blocked

- **WHEN** a task has status IN_PROGRESS and at least one task in blocked_by has status not DONE
- **THEN** effective_status SHALL be BLOCKED

#### Scenario: Effective status when unblocked

- **WHEN** a task has status IN_PROGRESS and all tasks in blocked_by have status DONE
- **THEN** effective_status SHALL be IN_PROGRESS

### Requirement: complete_task validation

Core SHALL allow setting a task to DONE only through a dedicated complete operation. That operation SHALL succeed only when: (1) every task in dependencies.blocked_by has status DONE, and (2) if acceptance_criteria exist, every criterion has checked equal true. On validation failure, Core SHALL return a Guidance Object (status, code, message, details, next_steps) and SHALL NOT change the task status.

#### Scenario: Complete blocked task returns guidance

- **WHEN** complete is invoked for a task that has at least one blocker not DONE
- **THEN** Core SHALL return a Guidance Object with code DEPENDENCY_VIOLATION
- **AND** SHALL NOT set the task status to DONE

#### Scenario: Complete with unchecked criteria returns guidance

- **WHEN** complete is invoked for a task that has acceptance_criteria with any checked false
- **THEN** Core SHALL return a Guidance Object with code CRITERIA_NOT_SATISFIED
- **AND** SHALL NOT set the task status to DONE

#### Scenario: Complete when valid sets DONE and timestamps

- **WHEN** complete is invoked and all blockers are DONE and all criteria are checked
- **THEN** Core SHALL set status to DONE and set completed_at if not set and update updated_at

### Requirement: update_task must not set DONE

Core SHALL NOT allow update_task to set status to DONE. Only the complete operation SHALL set status to DONE. If update sets status to IN_PROGRESS and started_at is not set, Core SHOULD set started_at. Any update SHALL update updated_at.

#### Scenario: Update to DONE is rejected

- **WHEN** update_task is called with status DONE
- **THEN** Core SHALL reject the update (return error or Guidance) and SHALL NOT persist status DONE via update

### Requirement: DAG cycle detection

Core SHALL provide a validate_dag operation that checks for cycles in the dependency graph. If a cycle exists, Core SHALL return a Guidance Object including a cycle path (e.g. code DAG_CYCLE_DETECTED) and SHALL NOT allow the dependency change that would create the cycle to be persisted.

#### Scenario: Adding dependency that creates cycle is rejected

- **WHEN** add_dependency (or equivalent) would create a cycle in the graph
- **THEN** Core SHALL reject the change and SHALL return Guidance with cycle information
- **AND** SHALL NOT persist the new dependency

### Requirement: Task storage interface and persistence

Core SHALL use a TaskStore abstraction for persistence (e.g. get, list, create, update, delete by task id). At least one concrete implementation SHALL persist tasks so that after process restart, tasks can be loaded and effective_status and DAG rules still hold when recomputed.

#### Scenario: Tasks persist across restart

- **WHEN** tasks are created and updated, then the process restarts and the same store is used
- **THEN** Core SHALL be able to load tasks and derive correct effective_status and run complete_task / validate_dag per spec
