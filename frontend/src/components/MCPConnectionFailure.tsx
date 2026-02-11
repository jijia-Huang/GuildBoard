import { invoke } from "@tauri-apps/api/core";

import "./MCPConnectionFailure.css";

const MCP_SETUP_DOC_PATH = "Doc/MCP-Setup.md";

export interface MCPConnectionFailureProps {
  /** Error message from the backend (e.g. spawn failed, init failed). */
  message: string;
  /** Callback when user clicks Retry. */
  onRetry: () => void;
  /** Whether a retry or open-doc action is in progress. */
  loading?: boolean;
}

export function MCPConnectionFailure({
  message,
  onRetry,
  loading = false,
}: MCPConnectionFailureProps) {
  const handleOpenSetupDoc = async () => {
    try {
      await invoke("open_mcp_setup_doc");
    } catch (e) {
      console.warn("Could not open MCP-Setup doc:", e);
      // Fallback: show path so user can open manually
      alert(
        `Could not open the file. Please open the following file manually:\n\n${MCP_SETUP_DOC_PATH}\n\nIt is in the GuildBoard repository under Doc/MCP-Setup.md.`
      );
    }
  };

  return (
    <div className="mcp-connection-failure" role="alert">
      <h2 className="mcp-connection-failure__title">MCP connection failed</h2>
      <p className="mcp-connection-failure__message">{message}</p>
      <p className="mcp-connection-failure__hint">
        Make sure the GuildBoard MCP server is installed and started. See the
        setup guide for how to install and configure it.
      </p>
      <div className="mcp-connection-failure__actions">
        <button
          type="button"
          className="mcp-connection-failure__button mcp-connection-failure__button--primary"
          onClick={handleOpenSetupDoc}
          disabled={loading}
        >
          Open MCP-Setup guide
        </button>
        <button
          type="button"
          className="mcp-connection-failure__button"
          onClick={onRetry}
          disabled={loading}
        >
          {loading ? "Connecting…" : "Retry connection"}
        </button>
      </div>
      <p className="mcp-connection-failure__doc-ref">
        Setup documentation: <code>{MCP_SETUP_DOC_PATH}</code> (in the
        GuildBoard repo)
      </p>
    </div>
  );
}
