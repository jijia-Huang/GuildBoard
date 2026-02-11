## Why

MCP Server 已有基本 CRUD（create/list/get/update/complete、add/remove dependency、validate_dag），但缺「建議下一個任務」、「搜尋」、「掛資源」、「勾驗收」、「看上下文」、「分析依賴」，導致 Agent 只能線性操作。本 change 擴充 Core 與 MCP，補齊規格 §4.5–4.13 已定義但尚未實作的工具。

## What Changes

- **Core** 新增 6 個函式：`get_next_task`、`search_tasks`、`attach_resource`、`check_criterion`、`get_task_context`、`analyze_dependencies`（實作於 `core/task_api.py`，對齊 `Doc/GuildBoard.Spec.md` §4.5–4.13）。
- **MCP** 註冊 7 個工具：上述 6 個 + `analyze_blockers`（等價 `analyze_dependencies(direction="blocked_by")`）；回傳格式沿用既有 adapter 或 dict。
- **測試**：30+ 單元測試（Core 各新函式）+ 整合測試（MCP 新工具可呼叫）。

## Capabilities

### New Capabilities

- 無。本 change 僅擴充既有能力。

### Modified Capabilities

- **task-core**：Core API 擴充（6 個新函式）。
- **guild-board-mcp**：MCP 工具擴充（7 個新工具）。

## Impact

- 無破壞性變更；既有 8 個 MCP 工具保持不變，新增 7 個工具供選用。
- 程式皆在既有 `core/task_api.py` 與 `server/main.py` 內，未新增模組或目錄。
