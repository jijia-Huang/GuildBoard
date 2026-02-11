## Why

Core 與儲存已完成（task-core）；要讓 Agent（如 Cursor）透過 MCP 操作任務，需有一層 **MCP Server** 將工具呼叫轉成對 Core 的呼叫。

## What Changes

- 新增 **MCP Server** 進程：註冊 MCP 工具（`create_task`, `list_tasks`, `get_task`, `update_task`, `complete_task`, `add_dependency`, `remove_dependency`, `validate_dag` 等），參數與回傳對齊 `openspec/specs/guild-board-mcp/spec.md` 第 4 節。
- 工具實作委派給既有 **Core**（`core/task_api.py`、`core/dependencies.py`）；Core 回傳 `Task` 或 `Guidance` 時，MCP 層轉成 MCP 協定格式。
- 本階段僅實作「規格中已有 Core 對應」的工具；尚未在 Core 實作的工具（如 `get_next_task`, `search_tasks`, `attach_resource`, `check_criterion`, `get_task_context`, `analyze_dependencies`）可列為後續或本 change 的擴充項目。

## Capabilities

### New Capabilities

- `mcp-server`: MCP Server 進程——依賴 MCP SDK、單一 TaskStore 實例（如 JsonFileTaskStore）由 Server 建立並注入 Core、註冊並實作上述任務與依賴類工具，回傳格式對齊 guild-board-mcp 規格與 Guidance Object。

### Modified Capabilities

- 無。行為以既有 `guild-board-mcp` 主規格為準，本 change 僅實作不增修需求。

## Impact

- 新增 MCP Server 程式（例如 `server/` 或 `mcp/`）；依賴 MCP SDK（如 Python 的 mcp 或 TypeScript 的 @modelcontextprotocol/sdk）。
- 單一 TaskStore 實例由 Server 建立並注入 Core，供所有工具共用。
- 無對既有 Core 或儲存介面之破壞性變更；僅新增對外 MCP 暴露層。
