import type { Guidance, GuidanceDisplay, GuidanceCode } from '../types/guidance';

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null;
}

function isStringArray(value: unknown): value is string[] {
  return Array.isArray(value) && value.every((v) => typeof v === 'string');
}

/**
 * Best-effort detection for a Guidance object coming back from MCP calls.
 * We accept both the full Guidance shape and any object that at least has
 * message + optional next_steps (per UI requirement).
 */
export function toGuidanceDisplay(value: unknown): GuidanceDisplay | null {
  if (!isRecord(value)) return null;

  const message = value.message;
  if (typeof message !== 'string' || message.trim().length === 0) return null;

  const nextStepsRaw = value.next_steps;
  const next_steps = isStringArray(nextStepsRaw) ? nextStepsRaw : undefined;

  const codeRaw = value.code;
  const code =
    typeof codeRaw === 'string' ? (codeRaw as GuidanceCode) : undefined;

  const details = isRecord(value.details) ? value.details : undefined;

  return { message, next_steps, code, details };
}

export function isGuidance(value: unknown): value is Guidance {
  if (!isRecord(value)) return false;
  return (
    value.status === 'error' &&
    typeof value.code === 'string' &&
    typeof value.message === 'string'
  );
}

