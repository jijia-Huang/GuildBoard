## 1. 專案與型別

- [x] 1.1 建立 Core 模組目錄與專案結構（如 `core/` 或 `src/core/`），並加入依賴（測試、型別/序列化）
- [x] 1.2 定義 Task 型別/介面（id, title, description, status, effective_status, priority, created_at, updated_at, started_at, completed_at, resources, dependencies, acceptance_criteria）對齊規格 snake_case
- [x] 1.3 定義 Status 與 EffectiveStatus 列舉（TODO, IN_PROGRESS, REVIEW, DONE；EffectiveStatus 含 BLOCKED），以及 Guidance 結構（status, code, message, details, next_steps）

## 2. 儲存介面

- [x] 2.1 定義 TaskStore 介面：get(id), list(filters?), create(task), update(task), delete(id)
- [x] 2.2 實作 InMemoryTaskStore（供單元測試與之後替換）

## 3. 狀態推導

- [x] 3.1 實作 effective_status 推導函式：依 status 與 blocked_by 中任務狀態計算 BLOCKED / 否則等於 status
- [x] 3.2 在「取得單一任務」與「列出任務」時注入 effective_status（從 store 取 blocked_by 任務狀態後計算，不寫回 store）

## 4. 任務寫入與完成規則

- [x] 4.1 實作 create_task：產生 id、created_at/updated_at，status=TODO，寫入 store 並回傳含 effective_status 的 Task
- [x] 4.2 實作 update_task：禁止將 status 設為 DONE；若 status→IN_PROGRESS 且 started_at 未設則設定；更新 updated_at 後寫入 store
- [x] 4.3 實作 complete_task：驗證 blocked_by 皆 DONE、acceptance_criteria 皆 checked；失敗回傳 Guidance（DEPENDENCY_VIOLATION / CRITERIA_NOT_SATISFIED）；成功則設 status=DONE、completed_at（若未設）、updated_at 並寫入

## 5. 依賴與 DAG

- [x] 5.1 實作 add_dependency / remove_dependency：更新 task.dependencies，寫入 store 後觸發 effective_status 重算
- [x] 5.2 實作 validate_dag（或於 add_dependency 內呼叫）：偵測環路，若有則回傳 Guidance（DAG_CYCLE_DETECTED）且不寫入該依賴
- [x] 5.3 在 add_dependency 時呼叫 DAG 檢查，通過才寫入

## 6. 持久化實作

- [x] 6.1 實作一種持久化 TaskStore（JSON 檔或 SQLite）：create/update/delete 寫入磁碟，get/list 從磁碟讀取
- [x] 6.2 確保重啟後載入任務，effective_status 與 complete_task / validate_dag 行為與規格一致

## 7. 驗證與錯誤碼

- [x] 7.1 未找到任務時回傳 Guidance code NOT_FOUND
- [x] 7.2 為 complete_task、update_task、add_dependency、validate_dag 撰寫單元測試（含 blocked、criteria、cycle、happy path）
