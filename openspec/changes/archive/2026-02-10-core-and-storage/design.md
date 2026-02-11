## Context

- GuildBoard 規格（`Doc/GuildBoard.Spec.md`）已定義狀態、Task 模型、完成驗證與 DAG 規則；架構（`Doc/Architecture.md`）約定單一後端（MCP Server）內含 Core，前端與 Agent 共用同一 Core。
- 目前專案無實作程式碼，本 change 建立 Core 與儲存，不暴露 HTTP 或 MCP。

## Goals / Non-Goals

**Goals:**

- 實作與規格一致的 Task 領域模型（含 `status`、`effective_status`、dependencies、acceptance_criteria、resources）。
- 在 Core 內實作狀態推導、`complete_task` 驗證、DAG 環檢測，並回傳結構化 Guidance。
- 定義儲存介面（依 task id 的 CRUD），並提供至少一種持久化實作（如 JSON 檔或 SQLite），使重啟後任務可還原。

**Non-Goals:**

- 不實作 MCP Server、HTTP API 或前端。
- 不實作多專案/board_id、權限或認證。
- 不實作 WebSocket 或即時推送。

## Decisions

### 1. 語言與專案結構

- **決策**：依專案既有或團隊慣例選擇語言（如 TypeScript/Node 或 Python）；Core 與儲存放在獨立目錄（如 `core/`），對外僅暴露領域 API（建立/更新/完成任務、依賴操作、查詢、DAG 驗證）。
- **理由**：MCP Server 可為不同語言，Core 先以單一語言實作並透過介面呼叫，利於測試與之後接 MCP/HTTP。

### 2. 儲存抽象

- **決策**：定義 `TaskStore` 介面（如 `get(id)`, `list(filters)`, `create(task)`, `update(task)`, `delete(id)`），Core 依賴介面不依賴具體儲存；本階段提供一組實作（JSON 檔或 SQLite）。
- **理由**：規格允許 SQLite/JSON；介面可讓測試使用 in-memory store，之後可替換為其他後端而不改 Core。

### 3. effective_status 與 DAG 的計算時機

- **決策**：`effective_status` 在讀取任務時由 Core 即時推導（依當前 `status` 與 `blocked_by` 中任務狀態），不持久化；DAG 環檢測在 `add_dependency` 或獨立 `validate_dag` 時執行，發現環則回傳 Guidance 不寫入。
- **理由**：與規格「effective_status 為只讀、系統推導」一致；依賴變更時重算即可，避免雙寫與不一致。

### 4. Guidance 與錯誤碼

- **決策**：Core 在驗證失敗時回傳結構化物件（如 `status`, `code`, `message`, `details`, `next_steps`），對應規格 5.1；錯誤碼使用規格 5.2 建議（如 `DEPENDENCY_VIOLATION`, `CRITERIA_NOT_SATISFIED`, `DAG_CYCLE_DETECTED`, `NOT_FOUND`）。
- **理由**：MCP/API 層可直接轉成 JSON 回應，無需再解析例外訊息。

## Risks / Trade-offs

- **單檔 JSON 儲存**：並發寫入可能衝突 → 可選用單一寫入序列或本階段假設單進程；若選 SQLite 可降低此風險。
- **DAG 查詢成本**：推導 `effective_status` 需查詢 blocked_by 任務狀態 → 儲存層提供依 id 批量查詢，避免 N+1。
- **時間戳與時區**：規格要求 ISO8601 → 儲存與計算統一使用 UTC，輸出時保留 Z 或 offset。
