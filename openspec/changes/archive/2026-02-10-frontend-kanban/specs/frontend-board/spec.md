# Frontend Board — Delta Spec

**Capability:** frontend-board  
**Change:** frontend-kanban  
**Type:** ADDED (new capability)

---

## ADDED Requirements

### Requirement: Task list display

The board SHALL display a list (or card grid) of tasks. Each task entry SHALL show at least: id or title, status or effective_status, and priority. The user SHALL be able to open a task to view its detail.

#### Scenario: Board shows tasks from list_tasks

- **WHEN** the board is loaded and MCP list_tasks returns one or more tasks
- **THEN** the board SHALL display each task with at least title and status/effective_status
- **AND** each task SHALL be openable to show full task detail

#### Scenario: Board shows empty state

- **WHEN** list_tasks returns no tasks
- **THEN** the board SHALL show an empty state
- **AND** SHALL offer a way to create a new task

### Requirement: Filtering by status, effective_status, and priority

The board SHALL allow the user to filter tasks by status, effective_status, and/or priority. Filtering SHALL apply to the list displayed (client-side or by passing parameters to list_tasks if supported).

#### Scenario: User filters by effective_status

- **WHEN** the user selects a filter (e.g. effective_status = BLOCKED)
- **THEN** the board SHALL show only tasks matching that filter
- **AND** the user SHALL be able to clear or change the filter

#### Scenario: User filters by priority

- **WHEN** the user selects a priority filter (e.g. HIGH)
- **THEN** the board SHALL show only tasks with that priority
- **AND** the user SHALL be able to clear or change the filter

### Requirement: Sorting

The board SHALL allow the user to sort tasks by at least one of: priority, updated_at, or created_at. The sort order SHALL be visible or configurable (e.g. ascending/descending).

#### Scenario: User sorts by priority

- **WHEN** the user chooses to sort by priority
- **THEN** the task list SHALL be ordered by priority (e.g. HIGH before LOW)
- **AND** the list SHALL update without requiring full reload

#### Scenario: User sorts by updated_at

- **WHEN** the user chooses to sort by updated_at
- **THEN** the task list SHALL be ordered by updated_at (e.g. newest first or oldest first)
- **AND** the list SHALL update accordingly

### Requirement: Guild board / task wall visual style

The board SHALL follow the "guild board / task wall" visual direction: tasks as cards or distinct blocks, clear boundaries, status/effective_status indicated by color or labels, priority by border or badge. Typography and palette SHALL avoid generic AI aesthetics (e.g. default Inter + purple gradient) and SHALL be consistent with the Frontend-Spec §7.

#### Scenario: Tasks appear as cards or blocks

- **WHEN** the user views the board
- **THEN** each task SHALL be presented as a card or block with clear boundaries
- **AND** status or effective_status SHALL be visually distinct (e.g. color or label)

#### Scenario: Priority is visible

- **WHEN** a task has a priority (e.g. HIGH, LOW)
- **THEN** the board SHALL show priority (e.g. border, badge, or icon)
- **AND** the style SHALL be consistent across the board

### Requirement: Navigate to task detail

The board SHALL allow the user to open a single task to view its full detail (task detail view). The action (e.g. click on card or row) SHALL be obvious.

#### Scenario: User opens task from board

- **WHEN** the user clicks or selects a task on the board
- **THEN** the app SHALL navigate to the task detail view for that task
- **AND** the task detail SHALL show the full task data (title, description, status, effective_status, priority, resources, dependencies, acceptance_criteria, timestamps)
