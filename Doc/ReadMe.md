
# GuildBoard MCP：核心概念（Concept Doc）

**Project Code:** `guild-board-mcp`
**Version:** 1.0.0
**Description:** A context-aware, dependency-enforcing task management protocol for AI Agents.

> **規格（狀態/Schema/工具/錯誤格式）請看：** `GuildBoard.Spec.md`

---

## 1. 專案概述 (Overview)

**GuildBoard** 是一個專為 LLM 設計的任務管理後端。雖然靈感來自於 RPG 遊戲中的「公會佈告欄」，但其核心是一個嚴謹的**有向無環圖 (DAG) 任務引擎**。

它旨在解決 AI 在執行長期任務時的三大痛點：

1. **上下文丟失 (Context Loss):** 忘記任務相關的檔案或背景。
2. **依賴混亂 (Dependency Hell):** 不顧前置條件，強行執行被阻塞的任務。
3. **缺乏回饋 (No Feedback Loop):** 任務完成與否缺乏客觀驗證。

---

## 2. 核心概念（只講「為什麼」）

### 2.1 任務（Task）是「工作單元」不是聊天記憶

GuildBoard 的 Task 不是給人看的待辦清單，而是給 AI 操作的工作單元。  
任務應該能承載 **目標、上下文、依賴、驗收**，並可被機器檢查。

### 2.2 DAG：把「等待誰」從狀態裡抽出去

很多系統會把「等待測試/等待驗證/等待實作」塞進 status，最後變成一堆語意重疊的狀態。  
GuildBoard 的核心想法是：  
- 「等待」是 **依賴關係**（dependency）的問題  
- 不是「任務本身狀態」的問題  

因此，阻塞應由依賴推導（見規格文件的 `effective_status` 規則），而不是靠人/AI 手動切換一堆「等待xxx」。

### 2.3 Feedback Loop：完成必須可驗收

AI 的「我好了」不等於真的好了。  
GuildBoard 用驗收清單（criteria checklist）與結構化錯誤引導，讓 AI 在完成時能：
- 知道自己缺哪一步
- 自動轉向處理 blocker 或補齊驗收證據

### 2.4 設計原則（Invariants）

- **可推導（Derivable）**：能推導的資訊不要手動存兩份（例如 BLOCKED 由依賴推導）。
- **可驗收（Verifiable）**：DONE 必須經過驗證流程，而不是任意更新欄位。
- **可導引（Guided）**：錯誤回傳應該能直接告訴 AI 下一步做什麼。
- **省決策（Decision-light）**：工具介面要幫 AI 降低搜尋與排序成本（例如 get_next_task）。

---

## 3. 規格與架構入口（請以此為準）

- **`GuildBoard.Spec.md`**：狀態/狀態機、資料模型、工具定義、錯誤格式、範例（可實作規格）
- **`Architecture.md`**：系統架構（Core、MCP 給前端與 Agent 同一條路，無另建 HTTP API），實作時需一併考慮
- **`MCP-Setup.md`**：如何安裝、啟動 GuildBoard MCP 並在 Cursor 中啟用（前端與 Agent 皆走此 MCP）
- **`Frontend-Spec.md`**：前端規格草案（看板、編排、與 Agent 協作；供討論定案後實作）
- **前端 app**：看板桌面應用位於 `frontend/`，為 Tauri 2 + React + TypeScript；說明與開發指令見 [frontend/README.md](../frontend/README.md)。