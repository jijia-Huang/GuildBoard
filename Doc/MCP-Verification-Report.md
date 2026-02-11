# GuildBoard MCP 完整功能驗證報告

**日期：** 2026-02-11  
**範圍：** user-guildboard MCP 全部 8 個工具，含單一操作、錯誤情境與組合流程。

---

## 1. 單一工具測試

### 1.1 `get_task`

| 情境 | 預期 | 結果 |
|------|------|------|
| 有效 `task_id` | 回傳該任務 | ✅ 回傳完整 Task（含 effective_status、dependencies.blocking） |
| 無效 `task_id` | NOT_FOUND | ✅ `code: "NOT_FOUND"`, `details.task_id`, `next_steps` |

### 1.2 `list_tasks`

| 情境 | 預期 | 結果 |
|------|------|------|
| 無參數 | 預設 limit=10，回傳任務列表 | ✅ 回傳符合條件的任務 |
| `status=DONE` | 僅 DONE | ✅ 正確篩選 |
| `status=IN_PROGRESS` | 僅 IN_PROGRESS | ✅ 正確篩選 |
| `status=TODO` | 僅 TODO | ✅ 正確篩選 |
| `status=REVIEW` | 僅 REVIEW | ✅ 無符合時為空 |
| `limit=0` | 空列表 | ✅ |
| `limit=1` | 至多 1 筆 | ✅ |

### 1.3 `create_task`

| 情境 | 預期 | 結果 |
|------|------|------|
| 必填 title, description, priority | 建立任務，status=TODO | ✅ 回傳含 id、created_at、updated_at、dependencies 等 |

### 1.4 `update_task`

| 情境 | 預期 | 結果 |
|------|------|------|
| 僅改 `priority` | 更新成功 | ✅ |
| `status=IN_PROGRESS` | 更新且 started_at 被設定 | ✅ |
| `status=REVIEW` | 更新成功 | ✅ |
| `status=DONE` | 拒絕 | ✅ `INVALID_STATUS_TRANSITION`, next_steps 指向 complete_task |
| 無效 `task_id` | NOT_FOUND | ✅ |

### 1.5 `complete_task`

| 情境 | 預期 | 結果 |
|------|------|------|
| 無 blocker、無 acceptance_criteria | 設為 DONE，寫入 completed_at | ✅ |
| 有 blocker 未 DONE | 拒絕 | ✅ `DEPENDENCY_VIOLATION`, details.blocked_by 列出 blocker |
| 無效 task_id | NOT_FOUND | ✅ |

### 1.6 `add_dependency`

| 情境 | 預期 | 結果 |
|------|------|------|
| 有效 task_id, blocker_id | 新增 blocked_by | ✅ 回傳任務含 blocking/blocked_by 更新 |
| 無效 task_id | NOT_FOUND | ✅ |
| 無效 blocker_id | NOT_FOUND | ✅ |
| 新增後形成環 | 拒絕 | ✅ `DAG_CYCLE_DETECTED`, details.cycle_path 列出環路 |
| 重複新增同一依賴 | 冪等（成功） | ✅ 再次回傳任務，不報錯 |

### 1.7 `remove_dependency`

| 情境 | 預期 | 結果 |
|------|------|------|
| 存在之依賴 | 移除 | ✅ blocked_by 清空該項 |
| 再次移除同一依賴 | 冪等 | ✅ 仍回傳任務，不報錯 |
| 不存在的 blocker_id | 冪等 | ✅ 回傳任務 |

### 1.8 `validate_dag`

| 情境 | 預期 | 結果 |
|------|------|------|
| 無環 | `ok: true` | ✅ |
| 有環（由 add_dependency 拒絕後未變更圖） | 仍可呼叫，回傳 ok | ✅ 移除環後再次 validate 為 ok |

---

## 2. 組合流程測試

### 2.1 依賴鏈 A→B→C

1. **create_task** 建立 A, B, C  
2. **add_dependency** B blocked by A、C blocked by B  
3. **get_task(B)** → `effective_status: "BLOCKED"`, blocked_by=[A]  
4. **get_task(C)** → `effective_status: "BLOCKED"`, blocked_by=[B]  
5. **validate_dag** → `ok: true`  
6. **add_dependency** A blocked by C → 被拒絕，`DAG_CYCLE_DETECTED`，cycle_path 正確  

✅ 依賴鏈與成環檢測正常。

### 2.2 狀態流轉與完成順序

1. **update_task(A)** priority → critical、status → IN_PROGRESS → REVIEW  
2. **complete_task(B)**（此時 A 未 DONE）→ `DEPENDENCY_VIOLATION`  
3. **complete_task(A)** → 成功，status=DONE, completed_at 寫入  
4. **complete_task(B)** → 成功  
5. **complete_task(C)** → 成功  

✅ 必須依賴順序完成，且 update 不可設 DONE。

### 2.3 移除依賴後 DAG

1. **remove_dependency** C 的 blocker B  
2. **get_task(C)** → blocked_by=[]  
3. **validate_dag** → `ok: true`  

✅ 移除依賴後圖仍為 DAG。

### 2.4 list_tasks 與狀態篩選組合

- 依序以 `status=TODO | IN_PROGRESS | REVIEW | DONE` 查詢，結果與實際狀態一致。  
- 與 get_task / update_task / complete_task 之狀態變更一致。  

✅ 列表篩選與狀態一致。

---

## 3. 錯誤與 Guidance 格式

所有錯誤回傳皆符合規格 §5：

- `status: "error"`
- `code`: NOT_FOUND | DEPENDENCY_VIOLATION | DAG_CYCLE_DETECTED | INVALID_STATUS_TRANSITION
- `message`: 可讀說明
- `details`: 情境相關（task_id, blocked_by, cycle_path 等）
- `next_steps`: 建議動作（陣列）

---

## 4. 結論

| 項目 | 狀態 |
|------|------|
| 8 個 MCP 工具 | 全部通過 |
| NOT_FOUND | 正確回傳於 get_task, update_task, complete_task, add_dependency |
| DEPENDENCY_VIOLATION | complete_task 在 BLOCKED 時正確拒絕 |
| DAG_CYCLE_DETECTED | add_dependency 成環時拒絕，cycle_path 正確 |
| INVALID_STATUS_TRANSITION | update_task(status=DONE) 正確拒絕 |
| effective_status 推導 | BLOCKED / TODO / IN_PROGRESS / REVIEW / DONE 正確 |
| 冪等行為 | remove_dependency、重複 add_dependency 符合預期 |
| 組合流程 | 建立→依賴→驗證→依序完成→移除依賴 全程正常 |

**GuildBoard MCP 功能驗證完成，行為與規格一致，可正式使用。**
