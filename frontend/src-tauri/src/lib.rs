#![cfg_attr(
    all(not(debug_assertions), target_os = "windows"),
    windows_subsystem = "windows"
)]

mod mcp;

use std::path::PathBuf;
use std::sync::Mutex;

use mcp::{connect, status, set_last_error, McpState, McpStatus};
use serde_json::Value as JsonValue;
use tauri::State;
use tauri_plugin_shell::ShellExt;

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_shell::init())
        .manage(Mutex::new(McpState::default()))
        .invoke_handler(tauri::generate_handler![
            connect_mcp,
            get_mcp_status,
            call_mcp_tool,
            open_mcp_setup_doc,
        ])
        .run(tauri::generate_context!())
        .expect("error while running GuildBoard application");
}

/// Connect to the GuildBoard MCP server using config file (guildboard-mcp.json, same format as Cursor mcp.json).
/// Optional configPath: path to JSON file; if omitted, looks for guildboard-mcp.json next to exe or in cwd.
#[tauri::command]
async fn connect_mcp(
    config_path: Option<String>,
    state: State<'_, Mutex<McpState>>,
) -> Result<(), String> {
    let guard = state.inner();
    match connect(guard, config_path).await {
        Ok(()) => Ok(()),
        Err(e) => {
            set_last_error(guard, e.clone());
            Err(e)
        }
    }
}

/// Return current MCP connection status for the UI.
#[tauri::command]
fn get_mcp_status(state: State<'_, Mutex<McpState>>) -> McpStatus {
    status(state.inner())
}

/// Call an MCP tool by name with JSON args. Returns JSON payload (tool-specific),
/// which may be either a success object/list or a Guidance-shaped error object.
#[tauri::command]
async fn call_mcp_tool(
    tool_name: String,
    args: Option<JsonValue>,
    state: State<'_, Mutex<McpState>>,
) -> Result<JsonValue, String> {
    let client = {
        let guard = state.inner().lock().map_err(|e| e.to_string())?;
        let conn = guard
            .connection
            .as_ref()
            .ok_or_else(|| "MCP not connected. Please connect first.".to_string())?;
        conn.client.clone()
    };

    // NOTE: avoid holding the std::sync::Mutex guard across await.
    mcp::call_tool_json(&client, tool_name, args).await
}

/// Open the MCP-Setup documentation (Doc/MCP-Setup.md) with the system default app.
/// Tries current directory and parent directory so it works when run from repo root or frontend/.
#[tauri::command]
async fn open_mcp_setup_doc(app: tauri::AppHandle) -> Result<(), String> {
    let cwd = std::env::current_dir().map_err(|e| e.to_string())?;
    let candidates: [PathBuf; 3] = [
        cwd.join("Doc").join("MCP-Setup.md"),
        cwd.join("..").join("Doc").join("MCP-Setup.md"),
        cwd.join("..").join("..").join("Doc").join("MCP-Setup.md"),
    ];
    let path = candidates
        .into_iter()
        .find(|p| p.exists())
        .ok_or_else(|| {
            "MCP-Setup.md not found. Please see the GuildBoard repo Doc/MCP-Setup.md for setup instructions."
                .to_string()
        })?;
    let path_str = path.to_string_lossy().to_string();
    app.shell()
        .open(&path_str, None)
        .map_err(|e| e.to_string())
}
