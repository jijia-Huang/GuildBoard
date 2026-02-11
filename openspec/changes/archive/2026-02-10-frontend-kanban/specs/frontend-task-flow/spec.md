# Frontend Task Flow — Delta Spec

**Capability:** frontend-task-flow  
**Change:** frontend-kanban  
**Type:** ADDED (new capability)

---

## ADDED Requirements

### Requirement: Task detail view

The app SHALL provide a task detail view that displays: title, description, status, effective_status (read-only), priority, created_at, updated_at, started_at, completed_at, resources, dependencies (blocked_by, blocking), and acceptance_criteria. The user SHALL be able to edit the task (open edit form) from this view.

#### Scenario: User views task detail

- **WHEN** the user opens a task (e.g. from the board)
- **THEN** the detail view SHALL show all task fields listed above
- **AND** effective_status SHALL be read-only (no edit control for effective_status)

#### Scenario: User opens edit from detail

- **WHEN** the user chooses to edit the task from the detail view
- **THEN** the app SHALL show the edit form with editable fields (title, description, status, priority; not DONE via edit)
- **AND** the user SHALL be able to save or cancel

### Requirement: Create and edit task form

The app SHALL provide a form to create a new task with required fields: title, description, priority. The form SHALL support optional fields: resources, blocked_by, acceptance_criteria. For edit, the form SHALL allow updating title, description, status (not DONE), and priority. The app SHALL NOT allow setting effective_status directly. Creating or updating SHALL call create_task or update_task respectively and SHALL handle Guidance on failure.

#### Scenario: User creates a task

- **WHEN** the user submits the create form with valid title, description, and priority
- **THEN** the app SHALL call create_task with those fields and any optional fields
- **AND** on success SHALL update the UI (e.g. return to board or show new task)
- **AND** on Guidance SHALL display message and next_steps

#### Scenario: User edits a task

- **WHEN** the user submits the edit form with changed title, description, status (not DONE), or priority
- **THEN** the app SHALL call update_task with the task id and updated fields
- **AND** on success SHALL refresh the task detail or list
- **AND** on Guidance SHALL display message and next_steps

#### Scenario: Edit form does not allow setting status to DONE

- **WHEN** the user is editing a task
- **THEN** the status field SHALL NOT offer DONE as an option (or SHALL be disabled for DONE)
- **AND** completing a task SHALL only be done via the complete task flow

### Requirement: Complete task flow

The app SHALL provide a "complete task" action that calls complete_task. If the backend returns Guidance (e.g. CRITERIA_NOT_SATISFIED, DEPENDENCY_VIOLATION), the app SHALL display the Guidance message and next_steps. The user SHALL not be able to set status to DONE via the edit form; only via this complete flow.

#### Scenario: User completes a task successfully

- **WHEN** the user triggers "complete task" and the task satisfies dependencies and acceptance criteria
- **THEN** the app SHALL call complete_task
- **AND** on success SHALL refresh the task (status/effective_status DONE) and update the UI

#### Scenario: Complete task returns Guidance

- **WHEN** the user triggers "complete task" and the backend returns Guidance (e.g. CRITERIA_NOT_SATISFIED)
- **THEN** the app SHALL display the Guidance message and next_steps
- **AND** SHALL NOT show only a generic error

### Requirement: Acceptance criteria and check_criterion

The app SHALL display acceptance_criteria for a task and SHALL allow the user to check or uncheck a criterion. Checking or unchecking SHALL call check_criterion with the task id and criterion index (or identifier). The UI SHALL reflect the updated checked state and checked_at when supported.

#### Scenario: User checks a criterion

- **WHEN** the user checks an acceptance criterion for a task
- **THEN** the app SHALL call check_criterion with the task id and the criterion identifier/index
- **AND** on success SHALL update the displayed criterion to checked (and checked_at if available)

#### Scenario: User unchecks a criterion

- **WHEN** the user unchecks an acceptance criterion
- **THEN** the app SHALL call check_criterion to set checked to false (if the API supports toggling)
- **AND** the UI SHALL reflect the unchecked state

### Requirement: Attach resource

The app SHALL allow the user to attach a resource to a task: type, uri, and optional description. The app SHALL call attach_resource with the task id and resource payload. New resources SHALL appear in the task's resources list.

#### Scenario: User adds a resource

- **WHEN** the user submits a new resource (type, uri, and optionally description) for a task
- **THEN** the app SHALL call attach_resource
- **AND** on success SHALL refresh the task so the new resource is shown in the resources list

### Requirement: Add and remove dependency with DAG validation

The app SHALL allow the user to add or remove a blocked_by dependency for a task. Before or after adding a dependency, the app MAY call validate_dag to detect cycles. If the user adds a dependency that would create a cycle, the app SHALL warn or prevent the action, or SHALL display the Guidance (e.g. DAG_CYCLE_DETECTED) if the backend returns it.

#### Scenario: User adds a dependency

- **WHEN** the user adds a blocked_by dependency (e.g. selects another task as blocker)
- **THEN** the app SHALL call add_dependency (or the equivalent MCP tool)
- **AND** on success SHALL refresh the task's dependencies
- **AND** on DAG cycle SHALL show a warning or Guidance message and next_steps

#### Scenario: User removes a dependency

- **WHEN** the user removes a blocked_by dependency
- **THEN** the app SHALL call remove_dependency
- **AND** on success SHALL refresh the task's dependencies
