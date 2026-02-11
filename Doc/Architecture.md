# GuildBoard 架構（含 UI 與 MCP）

**Version:** 1.0.0  

本文件描述系統邊界、元件職責與資料流，**實作時需一併考慮**：使用者透過 UI 編排任務與 Agent，**前端直接接上 MCP Server 開出去的 API**，不另建一層 API Server；Agent 則透過 MCP 協定連同一服務。

---

## 1. 架構總覽：單一後端，前端直連 MCP Server 開的 API

```
                    ┌─────────────────────────────────────────────────┐
                    │                    使用者                         │
                    └─────────────────────────────────────────────────┘
                                          │
         ┌────────────────────────────────┼────────────────────────────────┐
         │                                │                                │
         ▼                                ▼                                ▼
┌─────────────────┐            ┌─────────────────────┐            ┌─────────────────┐
│   Frontend UI   │            │   AI Client         │            │  (其他 MCP 客戶端) │
│   (編排/看板)    │            │   (Cursor / Claude)  │            │                  │
└────────┬────────┘            └──────────┬──────────┘            └────────┬────────┘
         │                                  │                                │
         │ HTTP API（REST / 工具呼叫）        │ MCP (stdio / SSE)              │ MCP
         │ 由 MCP Server 同進程提供            │                                │
         ▼                                  ▼                                ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│              GuildBoard Backend ＝ MCP Server（單一服務）                          │
│  ┌─────────────────────────────────────────────────────────────────────────────┐ │
│  │  MCP Server 進程                                                             │ │
│  │  • 對外 1：HTTP API（給前端）— 與 MCP 工具語意對齊的 REST 或 POST /tools/call  │ │
│  │  • 對外 2：MCP 協定（給 Agent）— stdio / SSE                                 │ │
│  │  • 內部：呼叫同一份 Core（Domain + Storage）                                  │ │
│  └──────────────────────────────────────────┬──────────────────────────────────┘ │
│                                             │                                    │
│  ┌──────────────────────────────────────────▼──────────────────────────────────┐ │
│  │   Core（任務、依賴、狀態、驗收、儲存）                                         │ │
│  └──────────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────────┘
```

**要點：**

- **只有一個後端服務**：就是 **MCP Server** 那一個進程；前端與 Agent 都連到「它」。
- **前端直接接 MCP Server 開出去的 API**：  
  MCP Server 除了提供 MCP 協定給 Agent，**同進程內再開一組 HTTP API**（REST 或「呼叫 MCP 工具」的統一端點），前端只呼叫這組 API，**不另建 API Server**。
- **一個 Core**：任務、依賴、狀態推導、驗收、儲存只實作一份；HTTP API 與 MCP 工具都呼叫這份 Core，語意一致。

---

## 2. 元件職責

### 2.1 GuildBoard Core（核心）

- **職責**：任務 CRUD、依賴圖、`effective_status` 推導、`complete_task` 驗證、handoff 文檔路徑、儲存（如 SQLite/JSON）。
- **對外**：僅被 API 與 MCP Server 呼叫，不直接面對使用者或瀏覽器。
- **規格**：行為以 `GuildBoard.Spec.md` 為準（狀態、Schema、規則）。

### 2.2 由 MCP Server 開出的 HTTP API（給前端直連）

- **誰提供**：與 MCP Server **同一個進程**；不另起 API Server。前端只連這一個服務的 HTTP 端。
- **職責**：提供 REST 或「統一 tool-call」端點，語意與 MCP 工具對齊，回傳 JSON。
- **典型端點（與 MCP 工具對應）**：  
  - 任務：`GET/POST /tasks`、`GET/PATCH /tasks/:id`（list_tasks, create_task, update_task）。  
  - 依賴：`POST/DELETE /tasks/:id/dependencies`（add_dependency, remove_dependency）。  
  - 驗收：`POST /tasks/:id/complete`、`PATCH /tasks/:id/criteria/:idx`（complete_task, check_criterion）。  
  - 資源／handoff：`POST /tasks/:id/resources`、handoff 路徑（attach_resource、handoff_document）。  
  - 查詢：`GET /tasks/next`、`GET /tasks/search`、`GET /tasks/:id/context`（get_next_task, search_tasks, get_task_context）。  
  - DAG：`GET /tasks/:id/dependencies`、`POST /validate-dag`（analyze_dependencies, validate_dag）。
- **可選**：同進程內再開 WebSocket，用於看板即時更新。
- **認證**：若有多使用者/多專案，此 API 需有 auth（session/API key），與 MCP 授權策略一致。

**實作方式（二選一或並存）**：  
- **A. REST 對應**：每個 MCP 工具對應一至多個 REST 路徑（如上），前端直接打 `GET/POST /tasks/...`。  
- **B. 統一 tool-call**：單一端點如 `POST /mcp/tools/call`，body 為 `{ "name": "list_tasks", "arguments": {} }`，由 MCP Server 轉成工具呼叫再回傳。前端可任選 A 或 B。

### 2.3 MCP 協定（給 Agent）

- **職責**：同一 MCP Server 進程對外提供 MCP 協定（stdio 或 SSE），將工具呼叫轉成對 Core 的呼叫；回傳符合 Spec 的 Guidance Object。
- **部署**：與 2.2 的 HTTP API 同進程；Agent 透過 stdio/SSE 連此服務，前端透過 HTTP 連此服務。

### 2.4 Frontend UI（給使用者）

- **職責**：  
  - 看板：任務列表、篩選（status/effective_status/priority）、依賴關係視覺化。  
  - 編排：新增/編輯任務、設依賴、設優先級、填驗收條件、設定 handoff 文檔路徑。  
  - 與 Agent 協作：顯示「建議下一個任務」、觸發執行（例如把 task_id + contextURL 交給 Cursor/Claude）、顯示完成/阻塞狀態與錯誤引導。
- **通訊**：**直接接 MCP Server 開出去的 HTTP API**（2.2），不另接其他後端、不實作 MCP 協定。
- **ContextURL**：UI 可把「當前任務的 handoff_document 路徑」當 contextURL 提供給 Agent 使用，讓 Agent 開啟正確的交接文檔。

---

## 3. 資料流（典型情境）

1. **使用者在 UI 建立任務、設依賴與 handoff 路徑**  
   Frontend → HTTP API（MCP Server 提供）→ Core 寫入。

2. **使用者在 UI 點「建議下一個任務」**  
   Frontend → `GET /tasks/next`（同上 API）→ Core → 回傳建議任務；UI 可再提供「用此任務 + handoff 路徑當 context 啟動 Agent」。

3. **Agent 執行任務（透過 MCP）**  
   AI Client 呼叫 MCP 的 `get_task_context`、`update_task`、`complete_task` 等 → 同一 MCP Server → Core；結果與 Spec 一致。

4. **使用者在看板看到即時更新**  
   Core 狀態變更後，經同一服務的 WebSocket 推送到 Frontend，或 Frontend 輪詢 `GET /tasks`。

---

## 4. 實作時需考慮的點

- **API 與 MCP 語意一致**：同一動作（例如 complete_task）在 API 與 MCP 的規則、錯誤碼、Guidance 格式應一致，避免前端與 Agent 行為不一致。
- **專案/工作區邊界**：若支援多專案，Core 需有 board_id/project_id；API 與 MCP 都要帶入該邊界（例如 API 的 path 或 MCP 的 context）。
- **Handoff 文檔路徑**：路徑為專案本地路徑；API 與 MCP 皆能讀寫該欄位；UI 顯示「交接文檔」並可提供給 Agent 當 contextURL。
- **權限**：誰可以 complete_task、誰可以改依賴，若需區分「使用者 vs Agent」，要在 API 與 MCP 層做區隔（例如 API 用 user token，MCP 用 service/agent token）。

---

## 5. 規格與本文件的關係

- **行為與資料格式**：以 `GuildBoard.Spec.md` 為準。  
- **本文件**：說明「單一後端 = MCP Server，前端直連其開出的 API；Agent 連同一服務的 MCP」的邊界與資料流，實作時不另建 API Server。
