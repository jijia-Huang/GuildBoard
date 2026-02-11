# Frontend App — Delta Spec

**Capability:** frontend-app  
**Change:** frontend-kanban  
**Type:** ADDED (new capability)

---

## ADDED Requirements

### Requirement: Application shell and navigation

The frontend SHALL provide an application shell with navigation to at least: board (task list), task detail, new/edit task, and suggested next task. The shell SHALL expose a consistent way to navigate back to the board.

#### Scenario: User opens app and sees board

- **WHEN** the user launches the application
- **THEN** the app SHALL show the board (task list) or a connection/onboarding screen if MCP is not connected
- **AND** navigation to board, task detail, new/edit task, and suggested next task SHALL be available

#### Scenario: User navigates to task detail from board

- **WHEN** the user selects a task from the board
- **THEN** the app SHALL navigate to the task detail view for that task
- **AND** the user SHALL be able to return to the board

### Requirement: MCP client connection and lifecycle

The frontend SHALL act as an MCP client and SHALL connect to the GuildBoard MCP Server (e.g. user-configured process or app-spawned process). The app SHALL use the same MCP tools as the spec (list_tasks, create_task, update_task, complete_task, get_next_task, and others). Connection failure SHALL be surfaced with a clear message and reference to setup documentation.

#### Scenario: MCP connection succeeds

- **WHEN** the user has started the MCP Server and the app connects
- **THEN** the app SHALL be able to call MCP tools (e.g. list_tasks)
- **AND** the board SHALL display tasks or an empty state

#### Scenario: MCP connection fails

- **WHEN** the app cannot connect to the MCP Server
- **THEN** the app SHALL show a clear error message
- **AND** SHALL provide or reference setup documentation (e.g. MCP-Setup) so the user can fix the connection

### Requirement: Global error and Guidance display

When the backend returns a Guidance object (e.g. NOT_FOUND, DEPENDENCY_VIOLATION, CRITERIA_NOT_SATISFIED, DAG_CYCLE_DETECTED), the app SHALL display the Guidance `message` and `next_steps` to the user. The app SHALL NOT show only a generic "error" without the Guidance content.

#### Scenario: User action returns Guidance

- **WHEN** an MCP call returns a Guidance response (error with message and next_steps)
- **THEN** the UI SHALL display the Guidance message
- **AND** the UI SHALL display next_steps (as a list or paragraph) so the user can follow them

#### Scenario: Network or transport error

- **WHEN** a call fails due to connection or transport (e.g. MCP disconnected)
- **THEN** the app SHALL show an appropriate error and SHALL allow retry or reconnection

### Requirement: Technology stack supports MCP client

The application SHALL be implemented with a technology stack that can act as an MCP client (e.g. local app with Tauri/Electron connecting to an MCP process, or Web with MCP-over-SSE/proxy). The chosen stack SHALL be documented in the design.

#### Scenario: App can invoke MCP tools

- **WHEN** the app is running and connected to MCP
- **THEN** the app SHALL be able to invoke at least list_tasks, create_task, update_task, complete_task, get_next_task
- **AND** SHALL handle success and Guidance responses according to the spec
