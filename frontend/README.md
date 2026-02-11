# GuildBoard Frontend

Desktop kanban app for GuildBoard: Tauri 2 + React + TypeScript. Connects to the GuildBoard MCP server (user-started or configured) to list, create, and manage tasks.

## Stack

- **Tauri 2** – native shell
- **React 18** + **TypeScript**
- **Vite 5** – dev server and build

## Prerequisites

- Node.js 18+
- [Rust](https://rustup.rs/) (for Tauri)
- npm (or pnpm/yarn)

## Setup

```bash
cd frontend
npm install
```

## Develop

```bash
npm run tauri dev
```

Runs the Vite dev server and opens the Tauri window. Hot reload is enabled.

## Build

```bash
npm run tauri build
```

Produces a signed app in `src-tauri/target/release/bundle/`.  
For custom app icons, run once: `npm run tauri icon path/to/1024x1024.png`.

## Project layout

- `src/` – React app (entry: `main.tsx`, shell: `App.tsx`)
- `src-tauri/` – Rust/Tauri (config: `tauri.conf.json`, capabilities: `capabilities/`)
- `public/` – static assets

## MCP connection

The app connects to the GuildBoard MCP server by spawning the `guildboard-mcp` command (or a configured command). If the server is not installed or not on PATH, the app shows a **connection failure** screen with a clear error and a link to the setup guide. Use **Open MCP-Setup guide** to open [Doc/MCP-Setup.md](../Doc/MCP-Setup.md), or **Retry connection** after starting the server.

## Next steps (from plan)

- ~~W2a: MCP client connection and connection-failure UI~~ ✅
- W2b: Global Guidance component (message + next_steps)
- W2c: MCP tool wrappers
- Then shell, board, task flow, agent handoff, refresh/polish

See repo root [Doc/Frontend-Spec.md](../Doc/Frontend-Spec.md) and [openspec/changes/frontend-kanban/](../openspec/changes/frontend-kanban/) for specs.
