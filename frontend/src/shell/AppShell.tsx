import { useMemo } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";

import { GuidanceGlobal } from "../components";
import { useMcpConnection } from "../mcp/McpConnectionProvider";
import "./AppShell.css";

function navClassName({ isActive }: { isActive: boolean }) {
  return `gb-nav__link${isActive ? " gb-nav__link--active" : ""}`;
}

export function AppShell() {
  const { connection, reconnect, openSetupDoc } = useMcpConnection();
  const location = useLocation();

  const statusPill = useMemo(() => {
    switch (connection.status) {
      case "connected":
        return <span className="gb-pill gb-pill--ok">MCP: connected</span>;
      case "connecting":
        return <span className="gb-pill">MCP: connecting…</span>;
      case "failed":
        return <span className="gb-pill gb-pill--warn">MCP: failed</span>;
      default:
        return <span className="gb-pill">MCP: idle</span>;
    }
  }, [connection.status]);

  return (
    <div className="gb-shell">
      <aside className="gb-nav">
        <h1 className="gb-brand">
          GuildBoard
          <span className="gb-brand__sub">Kanban + MCP client</span>
        </h1>
        <ul className="gb-nav__list">
          <li>
            <NavLink to="/board" className={navClassName}>
              Board
            </NavLink>
          </li>
          <li>
            <NavLink to="/tasks/new" className={navClassName}>
              New task
            </NavLink>
          </li>
          <li>
            <NavLink to="/next" className={navClassName}>
              Suggested next
            </NavLink>
          </li>
          <li>
            <NavLink to="/connection" className={navClassName}>
              Connection
            </NavLink>
          </li>
        </ul>
      </aside>

      <main className="gb-main">
        <header className="gb-header">
          <div className="gb-header__left">
            <p className="gb-header__title">App</p>
            <span className="gb-header__crumb">{location.pathname || "/"}</span>
          </div>
          <div className="gb-header__right">
            {statusPill}
            <button
              type="button"
              className="gb-button"
              onClick={() => void reconnect()}
              disabled={connection.status === "connecting"}
            >
              Reconnect
            </button>
            <button
              type="button"
              className="gb-button"
              onClick={() => void openSetupDoc()}
            >
              MCP-Setup
            </button>
            <NavLink to="/board" className="gb-nav__link">
              Back to board
            </NavLink>
          </div>
        </header>

        <GuidanceGlobal />
        <div className="gb-content">
          <Outlet />
        </div>
      </main>
    </div>
  );
}

