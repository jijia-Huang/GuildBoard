# GuildBoard 前端規格

**Version:** 0.2  
**狀態：** 連線方式與視覺方向已定案；其餘可依實作再細化  
**對齊：** [Architecture.md](Architecture.md) §2.4、[GuildBoard.Spec.md](GuildBoard.Spec.md) 資料模型與工具語意

---

## 定案（Decisions）

| 項目 | 決策 |
|------|------|
| **連線方式** | **前端當 MCP 客戶端**（方案 A）。前端直接連 MCP Server，呼叫 list_tasks、create_task 等工具；不另建 HTTP API。實作形態為本機 app（如 Electron/Tauri）或需 MCP-over-SSE 的 web，待技術選型時定案。 |
| **視覺方向** | **公會佈告欄 / 任務牆**。偏「佈告欄」「看板」隱喻；卡片、釘板、區塊分明；可帶一點 RPG/任務欄氛圍但不幼稚。詳見 §7。 |

---

## 1. 目的與使用者

### 1.1 目的

- **給「人」一個介面**：看任務、編排任務、設依賴與驗收、看建議下一個任務，並能與 Agent（Cursor/Claude）協作。
- **與 MCP 同一後端**：不另建 API Server；資料來源為現有 GuildBoard 後端（目前僅暴露 MCP，見下方 2）。

### 1.2 使用者

- **主要**：開發者或 PM，在同一專案中既用 Cursor（Agent）做任務，也用看板做編排與檢視。
- **次要**：想快速「建議下一個任務」、把 task + contextURL 交給 Agent 的流程。

---

## 2. 資料來源與連線方式

**定案：** 採用 **方案 A — 前端即 MCP 客戶端**。

- 前端（本機 app 或 MCP-over-SSE web）直接連 MCP Server（stdio 或未來 SSE），呼叫 list_tasks、create_task、get_next_task 等工具。
- 不新增後端 HTTP 層；與 Agent 完全同一條路。
- **技術形態**：本機 app（Electron / Tauri）可 spawn 或連線既有 MCP Server；若要做純瀏覽器 Web，需後端提供 MCP over SSE 或本機 proxy。技術棧於實作階段選型。

---

## 3. 功能範圍（對齊 Architecture §2.4）

### 3.1 看板

- **任務列表**：依 status / effective_status / priority 篩選；排序（例如 priority、updated_at）。
- **依賴關係視覺化**：任務之間的 blocked_by / blocking 能以圖或列表形式呈現（至少能看出誰擋誰、誰被誰擋）。
- **單一任務檢視**：標題、描述、status、effective_status、priority、resources、acceptance_criteria、dependencies、時間戳。

### 3.2 編排

- **新增任務**：title、description、priority（必填）；可選 resources、blocked_by、acceptance_criteria。
- **編輯任務**：更新 title、description、status（不可設 DONE）、priority；不可直接改 effective_status。
- **設依賴**：為任務加/刪 blocked_by；UI 需避免或提示會造成 DAG 環（可呼叫 validate_dag）。
- **設驗收條件**：新增/編輯 acceptance_criteria；勾選/取消勾選（對應 check_criterion）。
- **掛資源**：為任務附加 resource（type、uri、description），對應 attach_resource。
- **完成任務**：僅能透過「完成」流程（依賴皆 DONE、驗收皆勾選），對應 complete_task；若失敗顯示 Guidance（next_steps）。

### 3.3 與 Agent 協作

- **建議下一個任務**：呼叫 get_next_task，顯示建議的一筆任務；可提供「用此任務 + handoff/context 啟動 Agent」的入口（例如複製 task_id、contextURL 到 Cursor）。
- **任務上下文**：可顯示 get_task_context 的結果（描述 + resources 摘要），方便人與 Agent 對齊。
- **依賴分析**：可顯示 analyze_dependencies（is_blocked、reason、suggestion、blocked_by、blocking），方便排程與除錯。

### 3.4 錯誤與引導

- 後端回傳 **Guidance**（如 NOT_FOUND、DEPENDENCY_VIOLATION、CRITERIA_NOT_SATISFIED、DAG_CYCLE_DETECTED）時，UI 需顯示 message 與 next_steps，而非僅「錯誤」。

---

## 4. 資料模型（與後端一致）

前端顯示與表單欄位需對齊 [GuildBoard.Spec.md](GuildBoard.Spec.md) §3：

- **Task**：id, title, description, status, effective_status, priority, created_at, updated_at, started_at, completed_at, resources, dependencies, acceptance_criteria。
- **status**：TODO | IN_PROGRESS | REVIEW | DONE（手動）。
- **effective_status**：TODO | IN_PROGRESS | BLOCKED | REVIEW | DONE（唯讀、系統推導）。
- **resources**：type, uri, description（type 建議值：file | directory | url | git_commit | …）。
- **acceptance_criteria**：description, checked, checked_at。

---

## 5. 關鍵畫面與流程（草案）

### 5.1 畫面清單

| 畫面 | 說明 |
|------|------|
| **看板 / 任務列表** | 篩選、排序、列表或卡片；可點進任務詳情。 |
| **任務詳情** | 單一任務完整資訊；編輯、設依賴、勾驗收、掛資源、完成。 |
| **新增 / 編輯任務** | 表單：title, description, priority；可選依賴、驗收條件、資源。 |
| **建議下一個任務** | 顯示 get_next_task 結果；提供「帶入 Agent」的入口。 |
| **依賴視覺化** | 可為列表的一部份或獨立視圖；顯示 blocked_by / blocking。 |

### 5.2 關鍵流程

- **建立任務 → 設依賴 → 勾驗收 → 完成**：與 Spec 一致；完成失敗時顯示 Guidance。
- **看建議下一個 → 在 Cursor 開該任務 context**：減少人工找「該做哪一項」的成本。
- **搜尋任務**：對應 search_tasks（query + search_in）。

---

## 6. 非功能需求（待討論）

- **即時更新**：目前後端無 WebSocket；可輪詢 list_tasks 或「操作後重讀」。
- **多專案/多看板**：目前 Core 無 board_id；若未來要支援，前端需預留篩選或切換。
- **Handoff 文檔路徑**：規格有 handoff_document；若後端未來支援，UI 可顯示並提供 contextURL 給 Agent。

---

## 7. 視覺與體驗方向（定案：公會佈告欄 / 任務牆）

**定案：** 採用 **公會佈告欄 / 任務牆** 風格，與 [frontend-design](c:\Users\jijiahuang\.claude\skills\frontend-design\SKILL.md) 對齊時可依下列要點實作。

### 7.1 概念

- **隱喻**：佈告欄、任務牆、看板；任務即「貼在牆上的委託單」或「公會佈告欄上的任務條」。
- **氛圍**：可帶一點 RPG/公會任務欄的聯想，但保持成熟、不幼稚；偏「工作委託」而非「遊戲 UI」。

### 7.2 視覺要點

- **卡片 / 區塊**：任務以卡片或區塊呈現，邊界清楚；可運用紙張感、釘板、木紋或輕量紋理增加「佈告欄」質感。
- **層次**：status / effective_status（如 BLOCKED）可用顏色或標籤區分；priority 可透過邊框、角標或圖示表達。
- **字型**：標題可選有性格的 display 字型（偏手寫/告示/復古但不花俏）；內文保持易讀。避免通用無襯線（如 Inter）。
- **配色**：一組主色 + 明確的狀態色（TODO / IN_PROGRESS / BLOCKED / REVIEW / DONE）；可偏暖（羊皮紙、木、墨）或偏冷（石板、金屬），需一致。
- **依賴**：連線或箭頭表示 blocked_by / blocking；可與「佈告欄上任務之間拉線」的意象結合。

### 7.3 原則

- 避免通用 AI 感（Inter + 紫色漸層、預設圓角卡片）。
- 字型、配色、版面需有明確主張，並與「任務 / DAG / 驗收」語意一致。

---

## 8. 待定項（實作前可再決策）

1. **技術棧**：本機 app（Electron/Tauri）或 Web（若 Web，是否接受本機 proxy / MCP-over-SSE）？
2. **MVP 範圍**：第一版是否只做「看板列表 + 任務詳情 + 新增/編輯 + 完成 + 建議下一個」，依賴視覺化與 analyze_dependencies 放第二版？

以上定案後即可進入 UI 設計與實作（元件結構、MCP 工具呼叫對應表）。
