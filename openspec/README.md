# OpenSpec — GuildBoard

本目錄為 [OpenSpec](https://github.com/Fission-AI/OpenSpec) 工作區，用於以變更為單位的規格與實作流程。

## 目錄結構

- **`specs/`** — 主規格（main specs）  
  - `guild-board-mcp/spec.md`：GuildBoard MCP 可實作規格（與 `Doc/GuildBoard.Spec.md` 對齊）
- **`changes/`** — 進行中的變更（proposal → specs → design → tasks）
- **`changes/archive/`** — 已歸檔的變更（完成後移入，格式：`YYYY-MM-DD-<name>`）

## 常用指令（Cursor）

| 指令 | 說明 |
|------|------|
| `/opsx:new` | 建立新變更，逐步產出 proposal / specs / design / tasks |
| `/opsx:ff` | 快速建立變更所需的所有 artifact |
| `/opsx:continue` | 在既有變更上繼續產出下一個 artifact |
| `/opsx:apply` | 依 tasks 實作變更 |
| `/opsx:verify` | 驗證實作與 artifact 一致 |
| `/opsx:archive` | 將完成的變更歸檔 |
| `/opsx:sync` | 將變更的 delta spec 同步回 main spec |
| `/opsx:explore` | 探索模式（釐清問題與方案，不寫碼） |

## 規格來源

- 主規格內容以 **`Doc/GuildBoard.Spec.md`** 為準；架構說明見 **`Doc/Architecture.md`**。
- `openspec/specs/guild-board-mcp/spec.md` 為 OpenSpec 的 main spec，供後續 change 的 delta spec 對照與 sync。
