# GuildBoard MCP 啟用說明

**Version:** 1.0.0  
**說明：** 前端與 Agent 皆透過同一 MCP Server 連線，不另建 HTTP API。本文件描述如何安裝、啟動並在 Cursor 中啟用 GuildBoard MCP。

---

## 1. 安裝

在專案根目錄（含 `pyproject.toml`）執行：

```bash
pip install -e .
```

或使用 uv：

```bash
uv pip install -e .
```

會註冊指令 **`guildboard-mcp`**，並安裝依賴 `mcp[cli]>=1.0`。

### 1.1 虛擬環境（venv / Conda）下安裝 CLI

CLI 會裝在**目前啟用的**那個環境裡，只有該環境有 `guildboard-mcp`。

**Conda（例如 GPTAction）：**

```bash
conda activate GPTAction
cd D:\Tool\GuildBoard
pip install -e .
```

之後在該環境下可直接打 `guildboard-mcp`。  
**Cursor 要呼叫 MCP 時**：在 MCP 設定裡把 `command` 設成**該環境的 `guildboard-mcp` 完整路徑**（不需 `cwd`），例如 Windows Conda：`D:\Conda\envs\GPTAction\Scripts\guildboard-mcp.exe`。詳見下方「4. 在 Cursor 中啟用 MCP」方式 B。

**venv：**

```bash
# Windows
.venv\Scripts\activate
cd D:\Tool\GuildBoard
pip install -e .

# macOS / Linux
source .venv/bin/activate
cd /path/to/GuildBoard
pip install -e .
```

Cursor 裡把 `command` 設成**這個 venv 的 `guildboard-mcp` 完整路徑**即可（不需 `cwd`），例如：`D:\Tool\GuildBoard\.venv\Scripts\guildboard-mcp.exe`（Windows）。

**重點：** 誰啟動 MCP（Cursor）就要用「已安裝 GuildBoard 的那個環境」的 `guildboard-mcp` 或 Python，不要用系統或別的環境。

---

## 2. 啟動方式（二擇一）

### 2.1 直接執行（建議給 Cursor 用）

```bash
guildboard-mcp
```

或指定 Python 環境（例如 Conda GPTAction）：

```bash
"D:\Conda\envs\GPTAction\python.exe" -m server.main
```

### 2.2 透過 MCP CLI

```bash
uv run mcp run server/main.py
```

或：

```bash
python -m server.main
```

以上皆以 **stdio** 傳輸，供 Cursor / Claude Desktop 等 MCP 客戶端連線。

---

## 3. 環境變數（可選）

| 變數 | 說明 | 預設 |
|------|------|------|
| `GUILDBOARD_STORE_PATH` | 任務儲存檔路徑（JSON） | `guildboard_tasks.json`（見下方） |

### 沒設 `GUILDBOARD_STORE_PATH` 時，任務會存在哪裡？

預設檔名是 **`guildboard_tasks.json`**，路徑會先被轉成**絕對路徑**，基準是 **MCP 進程的「當前工作目錄」（cwd）**：

- **實際儲存位置** = `<MCP 進程的 cwd>/guildboard_tasks.json`
- Cursor 啟動 MCP 時，cwd 多半是**你開啟的專案根目錄**（例如 `D:\Tool\GuildBoard`），所以檔案常會出現在 **專案根目錄下的 `guildboard_tasks.json`**。
- 若 Cursor 用別的工作目錄啟動（例如使用者目錄或其它專案），同一份設定可能寫到不同路徑，不同專案/視窗就會用到不同的任務檔。

**建議：** 若希望任務**永遠存在同一個地方**（例如固定用某個專案的檔案），在 MCP 設定的 `env` 裡設 `GUILDBOARD_STORE_PATH` 為**絕對路徑**。

範例：

```bash
set GUILDBOARD_STORE_PATH=D:\Data\my_board.json
guildboard-mcp
```

---

## 4. 在 Cursor 中啟用 MCP

1. 開啟 Cursor 設定中的 **MCP** 區塊（或編輯 `%USERPROFILE%\.cursor\mcp.json` / 專案 `.cursor/mcp.json`）。
2. 新增 GuildBoard 為 MCP Server，例如：

**方式 A：`guildboard-mcp` 在 PATH 時（例如終端已 activate 該 env）**

```json
{
  "mcpServers": {
    "guildboard": {
      "command": "guildboard-mcp",
      "args": [],
      "env": {
        "GUILDBOARD_STORE_PATH": "D:\\Tool\\GuildBoard\\guildboard_tasks.json"
      }
    }
  }
}
```

**方式 B：虛擬環境、不用 cwd（推薦）——用該環境的 CLI 完整路徑**

Cursor 不支援或不想填 `cwd` 時，改為指定**該虛擬環境裡的 `guildboard-mcp` 可執行檔完整路徑**，格式同方式 A，只改 `command`：

- **Conda（例：GPTAction）**  
  Windows：`Scripts\guildboard-mcp.exe`  
  例：`D:\Conda\envs\GPTAction\Scripts\guildboard-mcp.exe`

- **venv**  
  Windows：`.venv\Scripts\guildboard-mcp.exe`  
  例：`D:\Tool\GuildBoard\.venv\Scripts\guildboard-mcp.exe`

```json
{
  "mcpServers": {
    "guildboard": {
      "command": "D:\\Conda\\envs\\GPTAction\\Scripts\\guildboard-mcp.exe",
      "args": [],
      "env": {
        "GUILDBOARD_STORE_PATH": "D:\\Tool\\GuildBoard\\guildboard_tasks.json"
      }
    }
  }
}
```

不設 `GUILDBOARD_STORE_PATH` 時，儲存檔會寫在 Cursor 啟動 MCP 時的工作目錄；設成絕對路徑可固定儲存位置。

3. 儲存後重啟 Cursor 或重新載入 MCP，即可在對話中呼叫 GuildBoard 工具（`create_task`、`list_tasks`、`complete_task`、`add_dependency` 等）。

---

## 4.5 看板前端（Tauri App）的連線方式

看板 UI 會從 **JSON 設定檔**讀取 MCP 連線方式，**格式與 Cursor 的 mcp.json 相同**（`command`、`args`、`env`），然後由 app 自己 spawn 該指令的進程。

### 設定檔位置與檔名

- **檔名**：`guildboard-mcp.json`
- **尋找順序**：  
  1. 若呼叫時有傳入 `configPath`，只讀該路徑。  
  2. 否則：**執行檔所在目錄** 的 `guildboard-mcp.json`  
  3. 再否則：**當前工作目錄（cwd）** 的 `guildboard-mcp.json`  
- **開發時**：在 `frontend/` 下執行 `npm run tauri dev` 時，cwd 通常是 `frontend/`，所以把 `guildboard-mcp.json` 放在 **`frontend/`** 即可（專案已附範例）。

### 設定檔格式（與 Cursor mcp.json 一致）

可任選一種寫法：

**寫法 A：完整 mcp.json 格式（與 Cursor 相同）**

```json
{
  "mcpServers": {
    "guildboard": {
      "command": "D:\\Conda\\envs\\GPTAction\\Scripts\\guildboard-mcp.exe",
      "args": [],
      "env": {
        "GUILDBOARD_STORE_PATH": "D:\\Tool\\GuildBoard\\guildboard_tasks.json"
      }
    }
  }
}
```

**寫法 B：單一 server（只有一個 MCP 時）**

```json
{
  "command": "D:\\Conda\\envs\\GPTAction\\Scripts\\guildboard-mcp.exe",
  "args": [],
  "env": {
    "GUILDBOARD_STORE_PATH": "D:\\Tool\\GuildBoard\\guildboard_tasks.json"
  }
}
```

可直接複製 Cursor 裡 `mcpServers.guildboard` 的內容，或把整份 `mcp.json` 存成 `guildboard-mcp.json`（app 會讀 `mcpServers.guildboard`）。

### 行為摘要

| 問題 | 說明 |
|------|------|
| **怎麼連接 MCP？** | 一開 app 會呼叫 `connect_mcp`。Rust 端先讀 **`guildboard-mcp.json`**（見上），用裡面的 `command`、`args`、`env` 以 **`Command::new(command).args(args).envs(env)`** spawn 子進程，再把該進程的 stdin/stdout 接上 MCP stdio 並 `initialize()`。 |
| **怎麼判斷有沒有連上？** | 與先前相同：連線成功會寫入 state，前端用 **`get_mcp_status`** 的 `connected` / `error` 顯示已連線或失敗畫面。 |
| **要跑什麼指令？** | **完全由設定檔決定**。可與 Cursor 用同一段設定（同一 `command`、`env`），方便共用同一任務檔。 |

若**找不到任何設定檔**，會退回預設：`command = "guildboard-mcp"`、`args = []`、`env = {}`（需 `guildboard-mcp` 在 PATH 上）。

---

## 5. 提供的工具（與規格對齊）

| 工具名稱 | 說明 |
|----------|------|
| `create_task` | 建立任務（title, description, priority） |
| `list_tasks` | 列出任務（可篩 status、limit） |
| `get_task` | 依 task_id 取得單一任務 |
| `update_task` | 更新任務（status、priority；不可設 DONE） |
| `complete_task` | 完成任務（需依賴已完成、驗收已勾選） |
| `add_dependency` | 新增依賴（task_id blocked_by blocker_id） |
| `remove_dependency` | 移除依賴 |
| `validate_dag` | 檢查依賴圖是否有環 |

詳細參數與回傳格式見 **`GuildBoard.Spec.md`** 第 4、5 節。

---

## 6. 相關文件

- **`GuildBoard.Spec.md`**：狀態、資料模型、工具定義、錯誤與 Guidance 格式  
- **`Architecture.md`**：系統架構（前端與 Agent 皆走同一 MCP Server，不另接 HTTP API）  
- **`ReadMe.md`**：核心概念與設計原則  
