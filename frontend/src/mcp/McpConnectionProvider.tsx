import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { invoke } from "@tauri-apps/api/core";

import { MCPConnectionFailure } from "../components/MCPConnectionFailure";

export type ConnectionState =
  | { status: "idle" }
  | { status: "connecting" }
  | { status: "connected" }
  | { status: "failed"; message: string };

type McpConnectionContextValue = {
  connection: ConnectionState;
  reconnect: () => Promise<void>;
  openSetupDoc: () => Promise<void>;
};

const McpConnectionContext = createContext<McpConnectionContextValue | null>(null);

export function McpConnectionProvider({ children }: { children: ReactNode }) {
  const [connection, setConnection] = useState<ConnectionState>({ status: "idle" });

  const reconnect = useCallback(async () => {
    setConnection({ status: "connecting" });
    try {
      await invoke("connect_mcp", {});
      const status = await invoke<{ connected: boolean; error: string | null }>("get_mcp_status");
      if (status.connected) {
        setConnection({ status: "connected" });
      } else {
        setConnection({
          status: "failed",
          message:
            status.error ??
            "Connection failed. See MCP-Setup for how to start the MCP server.",
        });
      }
    } catch (e) {
      const message =
        typeof e === "string" ? e : e instanceof Error ? e.message : String(e);
      setConnection({ status: "failed", message });
    }
  }, []);

  const openSetupDoc = useCallback(async () => {
    await invoke("open_mcp_setup_doc");
  }, []);

  useEffect(() => {
    if (connection.status !== "idle") return;
    void reconnect();
  }, [connection.status, reconnect]);

  const value = useMemo<McpConnectionContextValue>(
    () => ({ connection, reconnect, openSetupDoc }),
    [connection, reconnect, openSetupDoc],
  );

  return <McpConnectionContext.Provider value={value}>{children}</McpConnectionContext.Provider>;
}

export function useMcpConnection() {
  const ctx = useContext(McpConnectionContext);
  if (!ctx) {
    throw new Error("useMcpConnection must be used within McpConnectionProvider");
  }
  return ctx;
}

/**
 * Simple gate to ensure pages show connection/onboarding when MCP isn't ready.
 * Navigation remains available via the app shell.
 */
export function ConnectionGate({
  children,
}: {
  children: ReactNode;
}) {
  const { connection, reconnect } = useMcpConnection();

  if (connection.status === "connecting" || connection.status === "idle") {
    return (
      <div className="gb-page">
        <h2 className="gb-page__title">Connecting</h2>
        <p className="gb-page__muted">Connecting to MCP server…</p>
      </div>
    );
  }

  if (connection.status === "failed") {
    return (
      <div className="gb-page">
        <h2 className="gb-page__title">MCP connection</h2>
        <MCPConnectionFailure
          message={connection.message}
          onRetry={reconnect}
          loading={false}
        />
      </div>
    );
  }

  return <>{children}</>;
}

