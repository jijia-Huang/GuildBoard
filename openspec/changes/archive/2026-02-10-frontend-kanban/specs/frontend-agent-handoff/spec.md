# Frontend Agent Handoff — Delta Spec

**Capability:** frontend-agent-handoff  
**Change:** frontend-kanban  
**Type:** ADDED (new capability)

---

## ADDED Requirements

### Requirement: Suggested next task (get_next_task)

The app SHALL provide a way to request the "suggested next task" by calling get_next_task. The result SHALL be displayed to the user (e.g. task summary and link to detail). The app SHALL offer an entry to "hand off to Agent" (e.g. copy task_id or contextURL for use in Cursor or another agent).

#### Scenario: User requests suggested next task

- **WHEN** the user triggers "suggested next task" (e.g. button or menu)
- **THEN** the app SHALL call get_next_task
- **AND** SHALL display the returned task (or a message if none)
- **AND** SHALL provide a way to open that task in detail or to hand off to Agent

#### Scenario: User hands off task to Agent

- **WHEN** the user chooses to "hand off to Agent" for a task (e.g. from suggested next or from task detail)
- **THEN** the app SHALL provide task_id and/or context information (e.g. contextURL, get_task_context result) in a form the user can copy or use in Cursor/agent
- **AND** the flow SHALL be documented or obvious enough for the user to paste into the agent environment

### Requirement: Task context display (get_task_context)

The app MAY display the result of get_task_context for a task (description and resources summary) so that the user and Agent can align on context. If implemented, the app SHALL call get_task_context with the task id and SHALL show the returned context in a readable form.

#### Scenario: User views task context for handoff

- **WHEN** the user requests task context for a task (e.g. from task detail or handoff panel)
- **THEN** the app SHALL call get_task_context with the task id
- **AND** SHALL display the context (e.g. description and resources summary) so the user can share or copy for the Agent

### Requirement: Guidance display on any MCP error

Whenever the backend returns a Guidance object (e.g. NOT_FOUND, DEPENDENCY_VIOLATION, CRITERIA_NOT_SATISFIED, DAG_CYCLE_DETECTED), the app SHALL display the Guidance `message` and `next_steps`. This SHALL apply to all flows that call MCP tools (create, update, complete, add_dependency, check_criterion, etc.), not only the suggested-next or handoff flows.

#### Scenario: Any MCP call returns Guidance

- **WHEN** any MCP tool returns a Guidance response
- **THEN** the UI SHALL show the Guidance message
- **AND** SHALL show next_steps (list or paragraph)
- **AND** SHALL NOT show only a generic "error" without this content

### Requirement: Optional dependency analysis display (analyze_dependencies)

The app MAY display the result of analyze_dependencies for a task (is_blocked, reason, suggestion, blocked_by, blocking). If implemented, the app SHALL call analyze_dependencies with the task id and SHALL present the result in a readable form (e.g. list or inline) to help scheduling and debugging. This capability MAY be deferred to a second version.

#### Scenario: User views dependency analysis

- **WHEN** the user requests dependency analysis for a task and the feature is implemented
- **THEN** the app SHALL call analyze_dependencies with the task id
- **AND** SHALL display is_blocked, reason, suggestion, and blocked_by/blocking in a clear way
