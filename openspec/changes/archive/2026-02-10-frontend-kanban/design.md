# Design: frontend-kanban

**Change:** frontend-kanban

---

## Context

- GuildBoard 後端僅暴露 MCP（stdio），無 HTTP API。前端需作為 MCP 客戶端與後端通訊。
- [Doc/Frontend-Spec.md](../../Doc/Frontend-Spec.md) 已定案：連線方式為「前端即 MCP 客戶端」、視覺為「公會佈告欄/任務牆」。
- 本機 app 可 spawn 或連線既有 MCP 進程；純 Web 需 MCP-over-SSE 或本機 proxy，目前後端未提供。MVP 範圍可先做看板列表、任務詳情、新增/編輯、完成、建議下一個。

## Goals / Non-Goals

**Goals:**

- 提供看板式 UI，讓人能檢視、篩選、排序任務，檢視與編輯單一任務，完成任務，取得建議下一個並帶入 Agent。
- 前端以 MCP 客戶端身分呼叫既有 MCP 工具，與 Agent 共用同一後端；不新增 HTTP API。
- 視覺與體驗符合「公會佈告欄/任務牆」方向；錯誤時顯示 Guidance（message + next_steps）。

**Non-Goals:**

- 第一版不實作多專案/多看板（Core 無 board_id）。
- 不變更後端或 MCP 協定；不實作 MCP-over-SSE（除非選型為純 Web 且需此路徑）。
- 依賴視覺化圖與 analyze_dependencies UI 可列第二版，不在 MVP 必做範圍。

## Decisions

### 1. 技術棧：本機 app（Tauri）優先

- **選擇**：MVP 採用 **Tauri** 建置本機 app，前端用 Web 技術（如 React/Vue + TypeScript），透過 Tauri 的 sidecar 或已啟動的 MCP 進程連線（stdio 或 localhost）。
- **理由**：MCP 目前為 stdio，本機 app 可直接 spawn 或連線既有 `guildboard-mcp` 進程，無需後端改動；Tauri 體積小、與現有 Web 技能銜接。
- **替代**：Electron（體積較大）；純 Web 需本機 proxy 或後端提供 MCP-over-SSE，留待後續若需瀏覽器使用再評估。

### 2. MCP 連線方式：連線使用者已啟動的 MCP Server

- **選擇**：前端不自動 spawn MCP，而是**連線使用者已依 [MCP-Setup](../../Doc/MCP-Setup.md) 啟動的 MCP Server**（例如 Cursor 已啟用 guildboard 時，或使用者手動啟動的獨立進程）。若採用 Tauri，可提供「指定 MCP 指令/路徑並由 app 代為 spawn」的選項。
- **理由**：與 Cursor/Agent 共用同一 MCP 實例與同一 store，資料一致；避免多進程寫同一 JSON 檔的競爭。
- **替代**：前端獨自 spawn 一隻 MCP 進程並指定同一 `GUILDBOARD_STORE_PATH`；需文件明確說明與 Cursor 共用 store 時只開一個 MCP。

### 3. 資料更新策略：操作後重讀 + 可選輪詢

- **選擇**：任何寫入或完成操作後**重讀 list_tasks（或 get_task）**以更新 UI；可選在看板頁開啟**定時輪詢**（例如每 30–60 秒）以反映 Agent 端變更。
- **理由**：後端無 WebSocket；輪詢成本低，實作簡單。
- **替代**：僅手動重整；或未來後端支援 SSE 再改為訂閱。

### 4. MVP 範圍

- **納入**：看板/任務列表（篩選 status、effective_status、priority；排序）、任務詳情、新增/編輯任務、完成任務、驗收勾選、資源附加、依賴新增/刪除（含 validate_dag 提示）、建議下一個任務、帶入 Agent 入口、Guidance 顯示。
- **可延後**：依賴關係圖視覺化、analyze_dependencies 專用 UI 列為第二版；搜尋（search_tasks）可做簡單關鍵字欄位，進階 search_in 可後補。

### 5. 視覺實作要點（對齊 Frontend-Spec §7）

- **組件**：任務以卡片呈現，邊界清楚；狀態/effective_status 用標籤或色塊；priority 用邊框或角標。
- **字型**：標題用 display 字型（偏告示/復古），內文易讀；避免 Inter 等通用無襯線。
- **配色**：一組主色 + TODO/IN_PROGRESS/BLOCKED/REVIEW/DONE 狀態色，整體偏暖（羊皮紙/木/墨）或偏冷（石板/金屬）擇一貫徹。
- **Guidance**：後端回傳 Guidance 時，UI 必須顯示 `message` 與 `next_steps`（列表或段落），不可只顯示「錯誤」。

## Risks / Trade-offs

| 風險 | 緩解 |
|------|------|
| 使用者未啟動 MCP 或路徑錯誤 | 連線失敗時顯示明確錯誤與 MCP-Setup 文件連結；Tauri 可選「由 app 啟動 MCP」並記錄路徑。 |
| 多客戶端同時寫入同一 store | 文件與 UI 提示：與 Cursor 共用時僅啟動一個 MCP；寫入後重讀以取得最新狀態。 |
| 輪詢延遲導致畫面與 Agent 不同步 | 提供手動重整；可選輪詢間隔設短一點（例如 30s），或第二版改 SSE。 |
| Tauri 與現有 Python MCP 的整合方式 | 透過 Tauri 的 Command 或側載腳本呼叫系統/使用者設定的 MCP 指令，或連線本機轉發（若未來有 stdio→WebSocket 小 proxy）。 |

## Migration Plan

- **部署**：前端為新應用，不影響既有 MCP/Core；使用者依 MCP-Setup 啟動 MCP 後再啟動前端 app 即可。
- **回滾**：移除或替換前端 app 即可，無後端或資料遷移。

## Open Questions

- 若未來要支援「純瀏覽器」使用，是否由本專案提供一個輕量 MCP-over-SSE proxy（或依賴 Cursor 以外之既有實現）？
- 依賴視覺化（圖/列表）與 analyze_dependencies 第二版的具體 UI 形式（內嵌在看板 vs 獨立頁）可於實作第一版後再定。
