//! MCP client connection: spawn GuildBoard MCP process and maintain stdio transport.
//! MCP server config is read from a JSON file (same shape as Cursor mcp.json: mcpServers.guildboard or a single server).

use std::collections::HashMap;
use std::sync::Arc;
use std::sync::Mutex;

use mcp_client_rs::client::Client;
use mcp_client_rs::transport::stdio::StdioTransport;
use mcp_client_rs::types::{ClientCapabilities, Implementation, MessageContent};
use serde::Deserialize;
use serde_json::Value as JsonValue;
use tokio::process::{Child, Command};
use tokio::sync::Mutex as AsyncMutex;

/// Config file name to look for (same format as Cursor mcp.json per-server entry).
pub const MCP_CONFIG_FILENAME: &str = "guildboard-mcp.json";

/// Default command when no config file is found (must be on PATH or full path).
pub const DEFAULT_MCP_COMMAND: &str = "guildboard-mcp";

/// One MCP server entry: command, args, env (same shape as Cursor mcp.json).
#[derive(Debug, Clone, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct McpServerConfig {
    pub command: String,
    #[serde(default)]
    pub args: Vec<String>,
    #[serde(default)]
    pub env: HashMap<String, String>,
}

/// Full mcp.json-style: { "mcpServers": { "guildboard": { ... } } }
#[derive(Debug, Deserialize)]
struct McpConfigFile {
    #[serde(rename = "mcpServers", default)]
    mcp_servers: HashMap<String, McpServerConfig>,
}

/// Connection state: either connected (holding child + client) or disconnected with optional last error.
pub struct McpState {
    pub last_error: Option<String>,
    pub connection: Option<McpConnection>,
}

pub struct McpConnection {
    /// Keep the child process alive; its stdin/stdout are moved into the transport.
    _child: AsyncMutex<Child>,
    pub client: Arc<Client>,
}

impl Default for McpState {
    fn default() -> Self {
        Self {
            last_error: None,
            connection: None,
        }
    }
}

/// Resolve config: (1) explicit path, (2) guildboard-mcp.json next to exe, (3) guildboard-mcp.json in cwd.
fn resolve_config(config_path: Option<&str>) -> Option<McpServerConfig> {
    let content = if let Some(p) = config_path {
        std::fs::read_to_string(p).ok()?
    } else {
        let exe_dir = std::env::current_exe().ok().and_then(|p| p.parent().map(|p| p.to_path_buf()))?;
        let by_exe = exe_dir.join(MCP_CONFIG_FILENAME);
        std::fs::read_to_string(&by_exe)
            .ok()
            .or_else(|| std::env::current_dir().ok().and_then(|cwd| std::fs::read_to_string(cwd.join(MCP_CONFIG_FILENAME)).ok()))?
    };
    parse_mcp_config(&content).ok()
}

/// Parse JSON: either { "mcpServers": { "guildboard": { command, args, env } } } or { "command", "args", "env" }.
fn parse_mcp_config(content: &str) -> Result<McpServerConfig, String> {
    let value: JsonValue = serde_json::from_str(content).map_err(|e| format!("Invalid JSON: {}", e))?;
    if value.get("mcpServers").is_some() {
        let config: McpConfigFile = serde_json::from_value(value).map_err(|e| e.to_string())?;
        let server = config
            .mcp_servers
            .get("guildboard")
            .or_else(|| config.mcp_servers.values().next())
            .cloned()
            .ok_or_else(|| "mcpServers has no entries".to_string())?;
        return Ok(server);
    }
    if value.get("command").is_some() {
        let server: McpServerConfig = serde_json::from_value(value).map_err(|e| e.to_string())?;
        return Ok(server);
    }
    Err("Config must have mcpServers.guildboard or a single { command, args?, env? }".to_string())
}

/// Try to connect to the MCP server using config file (or override), then spawn with command/args/env.
/// Config file: guildboard-mcp.json next to exe or in cwd; format same as Cursor mcp.json (mcpServers.guildboard or single server).
/// If no config file is found and no config_path was given, falls back to DEFAULT_MCP_COMMAND with no args/env.
pub async fn connect(
    state: &Mutex<McpState>,
    config_path: Option<String>,
) -> Result<(), String> {
    let config = match (config_path.as_deref(), resolve_config(config_path.as_deref())) {
        (Some(path), None) => {
            return Err(format!(
                "Config file not found or invalid: {}. See MCP-Setup for {} format.",
                path, MCP_CONFIG_FILENAME
            ));
        }
        (_, Some(c)) => c,
        (None, None) => McpServerConfig {
            command: DEFAULT_MCP_COMMAND.to_string(),
            args: vec![],
            env: HashMap::new(),
        },
    };

    // If already connected, disconnect first
    {
        let mut s = state.lock().map_err(|e| e.to_string())?;
        if s.connection.is_some() {
            s.connection = None;
            s.last_error = None;
        }
    }

    let mut child = Command::new(&config.command)
        .args(&config.args)
        .envs(&config.env)
        .stdin(std::process::Stdio::piped())
        .stdout(std::process::Stdio::piped())
        .stderr(std::process::Stdio::null())
        .spawn()
        .map_err(|e| {
            format!(
                "Failed to start MCP server \"{}\". Error: {}",
                config.command, e
            )
        })?;

    let stdin = child
        .stdin
        .take()
        .ok_or_else(|| "Failed to take child stdin".to_string())?;
    let stdout = child
        .stdout
        .take()
        .ok_or_else(|| "Failed to take child stdout".to_string())?;

    let transport = StdioTransport::with_streams(stdout, stdin).map_err(|e| e.to_string())?;
    let client = Client::new(Arc::new(transport));

    let implementation = Implementation {
        name: "GuildBoard Kanban".to_string(),
        version: "0.1.0".to_string(),
    };
    let capabilities = ClientCapabilities::default();

    client
        .initialize(implementation, capabilities)
        .await
        .map_err(|e| format!("MCP initialization failed: {}", e))?;

    let conn = McpConnection {
        _child: AsyncMutex::new(child),
        client: Arc::new(client),
    };

    let mut s = state.lock().map_err(|e| e.to_string())?;
    s.connection = Some(conn);
    s.last_error = None;
    Ok(())
}

/// Return current connection status for the UI.
pub fn status(state: &Mutex<McpState>) -> McpStatus {
    let s = state.lock();
    match s {
        Ok(guard) => McpStatus {
            connected: guard.connection.is_some(),
            error: guard.last_error.clone(),
        },
        Err(_) => McpStatus {
            connected: false,
            error: Some("State lock failed".to_string()),
        },
    }
}

/// Set last error when a connection attempt fails (used if we want to record without replacing state).
pub fn set_last_error(state: &Mutex<McpState>, err: String) {
    if let Ok(mut s) = state.lock() {
        s.last_error = Some(err);
        s.connection = None;
    }
}

/// Call an MCP tool and return a JSON payload.
///
/// The GuildBoard MCP server tools return JSON-serializable dict/list values.
/// This helper converts the client tool response into a plain JSON value that
/// the frontend (TypeScript) can consume directly.
pub async fn call_tool_json(
    client: &Arc<Client>,
    tool_name: String,
    args: Option<JsonValue>,
) -> Result<JsonValue, String> {
    // mcp_client_rs API details vary; we keep the conversion here so the rest
    // of the app always deals in serde_json::Value.
    //
    // Expected: tool args are a JSON object (or null/None for no-arg tools like validate_dag).
    let arguments = args.unwrap_or(JsonValue::Object(Default::default()));

    // Try the most common call pattern for MCP clients: call_tool(name, args_json).
    // If the crate returns a typed structure, we serialize it down to JSON.
    let resp = client
        .call_tool(&tool_name, arguments)
        .await
        .map_err(|e| format!("MCP tool call failed: {}", e))?;

    // GuildBoard tools return JSON-serializable objects/lists. With this client,
    // results are typically returned as text content containing JSON.
    let mut out_items: Vec<JsonValue> = Vec::new();
    for item in resp.content {
        match item {
            MessageContent::Text { text } => {
                let trimmed = text.trim();
                if (trimmed.starts_with('{') && trimmed.ends_with('}'))
                    || (trimmed.starts_with('[') && trimmed.ends_with(']'))
                {
                    match serde_json::from_str::<JsonValue>(trimmed) {
                        Ok(v) => out_items.push(v),
                        Err(_) => out_items.push(JsonValue::String(text)),
                    }
                } else {
                    out_items.push(JsonValue::String(text));
                }
            }
            MessageContent::Image { uri, alt_text } => {
                out_items.push(serde_json::json!({ "type": "image", "uri": uri, "alt_text": alt_text }));
            }
            MessageContent::Resource { resource } => {
                out_items.push(serde_json::json!({ "type": "resource", "resource": resource }));
            }
        }
    }

    if out_items.len() == 1 {
        Ok(out_items.remove(0))
    } else {
        Ok(JsonValue::Array(out_items))
    }
}

#[derive(Clone, serde::Serialize)]
pub struct McpStatus {
    pub connected: bool,
    pub error: Option<String>,
}
