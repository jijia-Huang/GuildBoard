import type { ReactNode } from "react";

import "./TransportErrorCard.css";

/**
 * Shows a transport/network error and a link to MCP-Setup for connection issues.
 * Use on any page that may show MCP or connection errors so users can open the setup guide.
 */
export interface TransportErrorCardProps {
  /** Error message to display. */
  message: string;
  /** Callback when user clicks "Open MCP-Setup guide". */
  onOpenSetupDoc: () => void;
  /** Optional extra content (e.g. retry button). */
  children?: ReactNode;
}

export function TransportErrorCard({
  message,
  onOpenSetupDoc,
  children,
}: TransportErrorCardProps) {
  return (
    <div className="gb-card gb-card--error gb-transport-error" role="alert">
      <strong className="gb-transport-error__heading">Error</strong>
      <div className="gb-card__mono gb-transport-error__message">{message}</div>
      <p className="gb-transport-error__hint">
        For connection issues, see the{" "}
        <button
          type="button"
          className="gb-nav__link gb-nav__link--inline"
          onClick={onOpenSetupDoc}
        >
          MCP-Setup guide
        </button>
        .
      </p>
      {children}
    </div>
  );
}
