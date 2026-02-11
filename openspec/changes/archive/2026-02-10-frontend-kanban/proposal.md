# Proposal: frontend-kanban

**Change:** frontend-kanban  
**Schema:** spec-driven

---

## Why

GuildBoard 目前僅透過 MCP 供 Agent（如 Cursor）操作任務；缺少給「人」使用的介面。需要一個看板式前端，讓開發者或 PM 能檢視與編排任務、設依賴與驗收、取得「建議下一個任務」，並與 Agent 協作。實作依據已定案的 [Doc/Frontend-Spec.md](../../Doc/Frontend-Spec.md)：前端作為 MCP 客戶端、視覺方向為公會佈告欄/任務牆。

## What Changes

- **新增前端應用**：看板/任務列表、任務詳情、新增與編輯任務、完成任務、設依賴與驗收、掛資源。
- **MCP 客戶端整合**：前端直接連線既有 GuildBoard MCP Server（stdio 或未來 SSE），呼叫 list_tasks、create_task、update_task、complete_task、get_next_task、search_tasks、attach_resource、check_criterion、get_task_context、analyze_dependencies、validate_dag 等工具；不另建 HTTP API。
- **視覺與體驗**：公會佈告欄/任務牆風格（卡片、區塊、狀態色、可選依賴視覺化）；錯誤時顯示後端 Guidance（message + next_steps）。
- **與 Agent 協作**：提供「建議下一個任務」與將任務 + context 帶入 Agent（如 Cursor）的入口；可選顯示 get_task_context、analyze_dependencies 結果。
- **技術形態**：本機 app（Electron/Tauri）或 Web（MCP-over-SSE/本機 proxy）於設計階段選型；MVP 範圍可訂為「看板列表 + 任務詳情 + 新增/編輯 + 完成 + 建議下一個」，依賴視覺化與 analyze_dependencies 可列第二版。

## Capabilities

### New Capabilities

- `frontend-app`: 應用殼、技術棧選型（本機 app 或 Web）、MCP 客戶端連線與生命週期、導航、全域錯誤與 Guidance 顯示。
- `frontend-board`: 看板與任務列表；篩選（status / effective_status / priority）、排序；公會佈告欄/任務牆視覺；進入任務詳情。
- `frontend-task-flow`: 任務詳情檢視、新增/編輯任務表單、完成任務流程、驗收條件勾選、資源附加、依賴新增/刪除（含 DAG 驗證提示）。
- `frontend-agent-handoff`: 建議下一個任務（get_next_task）、任務上下文顯示（get_task_context）、依賴分析顯示（analyze_dependencies）、以及「帶入 Agent」入口；後端回傳 Guidance 時之呈現。

### Modified Capabilities

- （無。前端為新消費者，不變更 task-core、guild-board-mcp 之需求。）

## Impact

- **新增**：前端程式庫或應用（新目錄/倉庫或 monorepo 內之 frontend）；依技術選型引入 Electron/Tauri 或 Web 框架與 MCP 客戶端 SDK。
- **後端**：無變更；沿用既有 MCP Server 與 Core，前端與 Agent 共用同一 MCP 端點。
- **文件**：實作時可補充 Frontend-Spec 之 UI 對應表（畫面 ↔ MCP 工具）、元件結構；MCP-Setup 已涵蓋如何啟動 MCP，前端需能連線同一設定。
