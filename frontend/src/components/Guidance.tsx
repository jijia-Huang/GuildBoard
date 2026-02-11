import React from 'react';
import type { GuidanceDisplay } from '../types/guidance';
import './Guidance.css';

export interface GuidanceProps extends GuidanceDisplay {
  /** Called when user dismisses the guidance (e.g. close button). */
  onDismiss?: () => void;
  /** Optional aria label for the block. */
  'aria-label'?: string;
}

/**
 * Global Guidance display component. Shows backend Guidance (message + next_steps)
 * for any MCP response that returns Guidance (e.g. NOT_FOUND, DEPENDENCY_VIOLATION,
 * CRITERIA_NOT_SATISFIED, DAG_CYCLE_DETECTED). Per Frontend-Spec §3.4 and §7:
 * UI must display message and next_steps, not only a generic "error".
 */
export const Guidance: React.FC<GuidanceProps> = ({
  message,
  next_steps,
  code,
  onDismiss,
  'aria-label': ariaLabel = 'Guidance',
}) => {
  const hasNextSteps = Array.isArray(next_steps) && next_steps.length > 0;

  return (
    <section
      className="guidance"
      role="alert"
      aria-label={ariaLabel}
    >
      <div className="guidance__inner">
        {code && <span className="guidance__code">{code}</span>}
        <p className="guidance__message">{message}</p>
        {hasNextSteps && (
          <div className="guidance__next-steps">
            <span className="guidance__next-steps-label">Next steps:</span>
            <ul className="guidance__next-steps-list">
              {next_steps!.map((step, i) => (
                <li key={i}>{step}</li>
              ))}
            </ul>
          </div>
        )}
        {onDismiss && (
          <button
            type="button"
            className="guidance__dismiss"
            onClick={onDismiss}
            aria-label="Dismiss guidance"
          >
            Dismiss
          </button>
        )}
      </div>
    </section>
  );
};

export default Guidance;
