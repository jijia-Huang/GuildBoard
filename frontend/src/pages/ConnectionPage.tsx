import { useMcpConnection } from "../mcp/McpConnectionProvider";

export function ConnectionPage() {
  const { connection, reconnect, openSetupDoc } = useMcpConnection();

  return (
    <div className="gb-page">
      <h2 className="gb-page__title">Connection</h2>
      <p className="gb-page__muted">
        Current MCP status: <code>{connection.status}</code>
      </p>

      {connection.status === "failed" && (
        <p className="gb-page__muted">
          Last error: <code>{connection.message}</code>
        </p>
      )}

      <div style={{ display: "flex", gap: "0.5rem", marginTop: "0.75rem" }}>
        <button
          type="button"
          className="gb-button"
          onClick={() => void reconnect()}
          disabled={connection.status === "connecting"}
        >
          Reconnect
        </button>
        <button type="button" className="gb-button" onClick={() => void openSetupDoc()}>
          Open MCP-Setup
        </button>
      </div>
    </div>
  );
}

