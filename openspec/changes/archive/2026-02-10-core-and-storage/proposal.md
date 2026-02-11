## Why

GuildBoard 目前只有規格（`Doc/GuildBoard.Spec.md`）與架構說明，尚無可執行的後端。要讓 MCP Server 與未來的 HTTP API 提供任務與依賴能力，必須先有 **Core（領域模型與規則）** 以及 **任務持久化**。本 change 建立階段 1+2：Core 與最小儲存，作為後續 MCP/API 的單一依賴。

## What Changes

- 新增 **Core 模組**：Task 資料模型、`status` / `effective_status` 推導、`complete_task` 驗證（依賴 + 驗收條件）、DAG 環檢測、Guidance 結構化錯誤。
- 新增 **儲存抽象與一組實作**：任務的建立/讀取/更新/刪除可持久化；介面與 Core 解耦，便於之後替換為 SQLite 等。
- 不變更既有規格語意；實作嚴格對齊 `openspec/specs/guild-board-mcp/spec.md`（與 `Doc/GuildBoard.Spec.md`）。

## Capabilities

### New Capabilities

- `task-core`: Core 領域層與儲存層——Task 模型、狀態推導、完成驗證、DAG 驗證、持久化介面與最小實作（如 JSON 檔或 SQLite），供後續 MCP/API 呼叫。

### Modified Capabilities

- 無。行為以既有 `guild-board-mcp` 主規格為準，本 change 僅實作不增修需求。

## Impact

- 新增程式目錄：`core/`（或專案約定之目錄）含領域邏輯與儲存介面；可能新增 `storage/` 或於 core 內含一組儲存實作。
- 無對外 API 或 MCP 變更（本階段不暴露 HTTP/MCP）。
- 依專案語言可引入測試框架與型別/序列化庫（如 TypeScript/Node 或 Python）。
