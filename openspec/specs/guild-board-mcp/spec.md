# GuildBoard MCP 規格（Normative Spec）

**Project Code:** `guild-board-mcp`  
**Version:** 1.0.0  
**Source:** `Doc/GuildBoard.Spec.md` — 本文件為 OpenSpec main spec，與 Doc 規格同步。

本文件是 **GuildBoard 的「可實作規格」**：狀態、資料模型、工具介面與錯誤回傳格式皆以 **MUST/SHOULD/MAY** 的強制語氣描述，避免模糊解讀。  
- 概念與設計哲學請見 `Doc/ReadMe.md`（原 Init.md）。  
- 系統架構（前端 UI、API、MCP、Core）請見 `Doc/Architecture.md`。

---

## 1. 很重要的功能（What matters）

- **Context Binding（上下文綁定）**：任務可掛載檔案/網址/提交/測試報告等資源，讓 AI 不必靠記憶維持上下文。
- **Dependency Graph（依賴圖/DAG）**：任務之間以有向邊表達前置條件，系統能推導阻塞狀態並給出 next steps。
- **Validation Loop（驗收回饋）**：任務完成前需滿足依賴與驗收清單，失敗時回傳結構化引導而非拋例外。
- **AI 決策降噪**：提供「下一個任務建議」與「搜尋/過濾/排序」能力，降低 Agent 在任務海中的探索成本。

---

## 2. 狀態（Status）

GuildBoard 使用 **兩層狀態**：`status`（手動）與 `effective_status`（推導）。

### 2.1 `status`（由 AI/使用者設定）

**Enum（MUST）**：`TODO | IN_PROGRESS | REVIEW | DONE`

- **TODO**：尚未開始或暫不處理。
- **IN_PROGRESS**：正在處理中。
- **REVIEW**：等待測試/審查/驗證（但依賴已滿足且可被驗收）。
- **DONE**：完成（只能由 `complete_task` 設定，見 4.4）。

### 2.2 `effective_status`（系統推導，只讀）

**Enum（MUST）**：`TODO | IN_PROGRESS | BLOCKED | REVIEW | DONE`

`effective_status` MUST 依下列規則推導（見 2.3），並且 MUST 為只讀欄位（API 不接受寫入）。

### 2.3 推導規則（MUST）

給定任務 \(t\)：

1. 若 `status == DONE` → `effective_status = DONE`
2. 否則若 `dependencies.blocked_by` 中存在任一任務尚未 `DONE` → `effective_status = BLOCKED`
3. 否則 `effective_status = status`

### 2.4 `status` 狀態機（MUST）

允許轉換（針對 `status`）：

```
TODO → IN_PROGRESS → REVIEW → DONE
  ↑         │           │
  └─────────┴───────────┘  (允許退回/重開以反映現實)
```

限制（MUST）：
- `update_task` MUST NOT 將 `status` 設為 `DONE`。
- `complete_task` 是唯一允許將 `status` 設為 `DONE` 的入口。

---

## 3. 資料模型（Data Schema）

所有欄位命名採用 snake_case。以下為 **Task Object** 最小建議集合（MUST/SHOULD 以欄位註解標註）。

```json
{
  "id": "task-001",
  "title": "Fix login 500 error",
  "description": "Investigate and fix the server error during user login.",

  "status": "TODO",
  "effective_status": "TODO",
  "priority": "HIGH",

  "created_at": "2023-10-27T10:00:00Z",
  "updated_at": "2023-10-27T10:00:00Z",
  "started_at": null,
  "completed_at": null,

  "resources": [
    {
      "type": "file",
      "uri": "src/auth/login_service.py",
      "description": "Main authentication logic"
    }
  ],

  "dependencies": {
    "blocked_by": ["task-000"],
    "blocking": ["task-002"]
  },

  "acceptance_criteria": [
    { "description": "Unit tests passed", "checked": false, "checked_at": null }
  ]
}
```

### 3.1 時間戳（MUST/SHOULD）

- **created_at（MUST）**：建立時間。
- **updated_at（MUST）**：任何可觀測欄位變動時更新。
- **started_at（SHOULD）**：第一次進入 `IN_PROGRESS` 時填入；後續若退回再進入，SHOULD 保留第一次值。
- **completed_at（SHOULD）**：第一次進入 `DONE` 時填入；重開再完成時 MAY 另存歷史（若有 audit log）。

### 3.2 `resources`（SHOULD）

`resources[].type` 建議值（SHOULD）：  
`file | directory | url | git_commit | error_log | test_report | documentation | text`

### 3.3 `acceptance_criteria`（SHOULD）

- 若存在 `acceptance_criteria`，則 `complete_task` MUST 驗證全部 `checked=true`。
- `checked_at` SHOULD 在 `checked` 由 false→true 時寫入 ISO8601。

---

## 4. MCP 工具（Tool Definitions）

### 4.1 `create_task`

- **Args（MUST）**：`title`, `description`, `priority`
- **Behavior（MUST）**：
  - 建立新任務，初始化 `status=TODO`。
  - `effective_status` 由系統推導（初始通常為 TODO，除非建立時就有 blocked_by）。

### 4.2 `list_tasks`

- **Args（MAY）**：
  - `status`: `["TODO","IN_PROGRESS","REVIEW","DONE"]`
  - `effective_status`: `["TODO","IN_PROGRESS","BLOCKED","REVIEW","DONE"]`
  - `priority`
  - `has_blockers`（boolean）
  - `sort_by`: `priority | created_at | updated_at`
  - `limit`（default: 10）

### 4.3 `update_task`

- **Args（MUST）**：`task_id`
- **Args（MAY）**：`status`, `priority`
- **Rules（MUST）**：
  - MUST NOT 設 `status=DONE`
  - MUST NOT 寫入 `effective_status`
  - 若 `status` 由 TODO→IN_PROGRESS，系統 SHOULD 設定 `started_at`（若尚未設定）。
  - 任何更新 MUST 觸發 `updated_at` 更新。

### 4.4 `complete_task`

- **Args（MUST）**：`task_id`, `resolution_note`
- **Validation（MUST）**：
  1. `dependencies.blocked_by` 全部任務 `status == DONE`
  2. 若有 `acceptance_criteria`，則全部 `checked == true`
  3. 若驗證失敗，回傳 Guidance Object（見第 5 節）
- **On success（MUST）**：
  - 設定 `status=DONE`
  - 設定 `completed_at`（若尚未設定）
  - 更新 `updated_at`

### 4.5 `attach_resource`

- **Args（MUST）**：`task_id`, `resource_type`, `uri`, `description`
- **Rules（SHOULD）**：
  - `resource_type` SHOULD 使用 3.2 建議值，以利 AI 精準理解。

### 4.6 `get_task_context`

- **Args（MUST）**：`task_id`
- **Behavior（SHOULD）**：回傳任務描述 + resources 摘要（或必要時的內容節錄）。

### 4.7 `add_dependency` / `remove_dependency`

- **add_dependency Args（MUST）**：`task_id`, `blocker_id`
- **remove_dependency Args（MUST）**：`task_id`, `blocker_id`
- **Rules（MUST）**：
  - 變更依賴後 MUST 重新推導 `effective_status`
  - SHOULD 呼叫/或內部觸發 `validate_dag`

### 4.8 `analyze_dependencies`

- **Args（MUST）**：`task_id`
- **Args（MAY）**：`direction` = `blocked_by | blocking | both`（default: both）
- **Return（SHOULD）**：包含 `is_blocked/reason/suggestion`，並在 `direction` 為 blocking 時列出「有哪些任務在等它」。

### 4.9 `analyze_blockers`（Deprecated）

- **Args（MUST）**：`task_id`
- **Behavior（MUST）**：等價於 `analyze_dependencies(direction="blocked_by")`

### 4.10 `validate_dag`

- **Args**：none
- **Behavior（MUST）**：
  - 檢查是否存在 cycle；若存在 MUST 回傳可定位的 cycle path。

### 4.11 `check_criterion`

- **Args（MUST）**：`task_id`, `criterion_index`
- **Args（MAY）**：`checked`（default: true）
- **Behavior（MUST）**：
  - 更新指定 criterion 的 `checked`
  - 若設為 true，SHOULD 寫入 `checked_at`
  - 更新 `updated_at`

### 4.12 `get_next_task`

- **Args（MAY）**：`consider_priority`（default: true）, `consider_blockers`（default: true）
- **Behavior（SHOULD）**：
  - 優先回傳 `effective_status != BLOCKED` 的任務
  - 依 `priority`、`updated_at` 等排序規則給出建議

### 4.13 `search_tasks`

- **Args（MUST）**：`query`
- **Args（MAY）**：`search_in`（default: `["title","description"]`）

---

## 5. 錯誤與引導（Guidance Object）

系統在「邏輯不允許」時 **MUST** 回傳 Guidance Object（而非丟出未結構化 Exception）。

### 5.1 範例：依賴違反（Dependency Violation）

```json
{
  "status": "error",
  "code": "DEPENDENCY_VIOLATION",
  "message": "Cannot complete task-001. It is currently BLOCKED.",
  "details": {
    "blocked_by": [
      { "id": "task-000", "title": "Setup Environment", "status": "IN_PROGRESS" }
    ]
  },
  "next_steps": [
    "Work on task-000 first.",
    "Or remove dependency using remove_dependency() if it is no longer valid."
  ]
}
```

### 5.2 建議錯誤碼（SHOULD）

- `DEPENDENCY_VIOLATION`
- `INVALID_STATUS_TRANSITION`
- `CRITERIA_NOT_SATISFIED`
- `DAG_CYCLE_DETECTED`
- `NOT_FOUND`
