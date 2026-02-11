# Tasks: frontend-kanban

**Change:** frontend-kanban

---

## 1. Project and MCP client setup

- [x] 1.1 Initialize frontend project (Tauri + React/Vue or chosen stack) and document in repo
- [x] 1.2 Implement MCP client connection (connect to user-started MCP or configured command) and connection failure UI with link to MCP-Setup
- [ ] 1.3 Implement MCP tool wrappers for list_tasks, get_task, create_task, update_task, complete_task, get_next_task, add_dependency, remove_dependency, validate_dag, attach_resource, check_criterion, get_task_context, search_tasks, analyze_dependencies
- [ ] 1.4 Add global Guidance display component (message + next_steps) and use it for any MCP Guidance response

## 2. Application shell and navigation

- [ ] 2.1 Implement app shell with navigation: board, task detail, new/edit task, suggested next task
- [ ] 2.2 Implement routing so board → task detail → back to board and new/edit → save/cancel → board or detail
- [ ] 2.3 Add "suggested next task" entry in shell (nav or button) that leads to get_next_task view

## 3. Board (frontend-board)

- [ ] 3.1 Implement board view that calls list_tasks and displays tasks as cards or list (title, status/effective_status, priority)
- [ ] 3.2 Add filters for status, effective_status, and priority; apply to displayed list
- [ ] 3.3 Add sort options (e.g. priority, updated_at) and apply to list
- [ ] 3.4 Apply guild board / task wall visual style (cards, status colors/labels, priority badges) per Frontend-Spec §7
- [ ] 3.5 Wire card/row click to task detail view (navigate with task id)

## 4. Task detail and create/edit (frontend-task-flow)

- [ ] 4.1 Implement task detail view: show title, description, status, effective_status (read-only), priority, timestamps, resources, dependencies, acceptance_criteria
- [ ] 4.2 Implement create-task form: required title, description, priority; optional resources, blocked_by, acceptance_criteria; call create_task and handle Guidance
- [ ] 4.3 Implement edit form: editable title, description, status (excluding DONE), priority; call update_task and handle Guidance
- [ ] 4.4 Add "complete task" action that calls complete_task and display Guidance (message + next_steps) on failure
- [ ] 4.5 Implement acceptance criteria list with check/uncheck calling check_criterion and refresh
- [ ] 4.6 Implement "attach resource" (type, uri, description) calling attach_resource and refresh task
- [ ] 4.7 Implement add/remove blocked_by dependency (add_dependency, remove_dependency); optionally call validate_dag and show DAG cycle warning or Guidance

## 5. Agent handoff (frontend-agent-handoff)

- [ ] 5.1 Implement "suggested next task" view: call get_next_task, show result and link to task detail
- [ ] 5.2 Add "hand off to Agent" entry: expose task_id and/or context (e.g. get_task_context) for user to copy into Cursor/agent
- [ ] 5.3 Optional: show get_task_context result in task detail or handoff panel
- [ ] 5.4 Optional (v2): show analyze_dependencies result for a task in a readable form

## 6. Data refresh and polish

- [ ] 6.1 After any create/update/complete/dependency/criterion/resource action, refresh list or task (re-fetch list_tasks or get_task)
- [ ] 6.2 Optional: add periodic refresh (e.g. every 30–60s) on board to reflect Agent-side changes
- [ ] 6.3 Ensure all error paths show Guidance (message + next_steps) and document or link MCP-Setup for connection issues
