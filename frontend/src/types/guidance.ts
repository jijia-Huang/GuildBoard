/**
 * Guidance object returned by MCP when an operation cannot be completed
 * (e.g. NOT_FOUND, DEPENDENCY_VIOLATION, CRITERIA_NOT_SATISFIED, DAG_CYCLE_DETECTED).
 * Aligns with GuildBoard.Spec §5 and core/types.py Guidance.
 */
export type GuidanceCode =
  | 'DEPENDENCY_VIOLATION'
  | 'INVALID_STATUS_TRANSITION'
  | 'CRITERIA_NOT_SATISFIED'
  | 'DAG_CYCLE_DETECTED'
  | 'NOT_FOUND';

export interface Guidance {
  status: 'error';
  code: GuidanceCode;
  message: string;
  details?: Record<string, unknown>;
  next_steps?: string[];
}

/**
 * Minimal shape for displaying Guidance in the UI (message + next_steps required per spec).
 */
export interface GuidanceDisplay {
  message: string;
  next_steps?: string[];
  code?: GuidanceCode;
  details?: Record<string, unknown>;
}
