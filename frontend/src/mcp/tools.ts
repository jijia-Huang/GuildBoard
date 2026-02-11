import { invoke } from '@tauri-apps/api/core';

import type { GuidanceDisplay } from '../types/guidance';
import type {
  AnalyzeDependenciesPayload,
  Task,
  TaskContextPayload,
  ValidateDagOk,
} from '../types/task';
import { toGuidanceDisplay } from '../utils/guidance';

type ToolName =
  | 'list_tasks'
  | 'get_task'
  | 'create_task'
  | 'update_task'
  | 'complete_task'
  | 'get_next_task'
  | 'add_dependency'
  | 'remove_dependency'
  | 'validate_dag'
  | 'attach_resource'
  | 'check_criterion'
  | 'get_task_context'
  | 'search_tasks'
  | 'analyze_dependencies';

export type McpCallOk<T> = { ok: true; value: T; raw: unknown };
export type McpCallGuidance = {
  ok: false;
  guidance: GuidanceDisplay;
  raw: unknown;
};
export type McpCallResult<T> = McpCallOk<T> | McpCallGuidance;

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null;
}

/**
 * Normalize the tool payload coming back from the Rust MCP client.
 *
 * Depending on the MCP client library, tool responses may be returned as:
 * - a plain JSON value (dict/list)
 * - a wrapper object with `content: [{ type: "text", text: "..." }]`
 * - a wrapper object with `result` containing `content`
 *
 * This function extracts the most likely JSON payload and falls back to the raw value.
 */
export function normalizeToolPayload(raw: unknown): unknown {
  const unwrap = (value: unknown): unknown => {
    if (!isRecord(value)) return value;
    if ('result' in value) return unwrap((value as Record<string, unknown>).result);
    if (!('content' in value)) return value;

    const content = (value as Record<string, unknown>).content;
    if (!Array.isArray(content) || content.length === 0) return value;

    const first = content[0];
    if (!isRecord(first)) return value;

    // Common: { type: "text", text: "<json>" }
    const text = first.text;
    if (typeof text === 'string') {
      const trimmed = text.trim();
      if (
        (trimmed.startsWith('{') && trimmed.endsWith('}')) ||
        (trimmed.startsWith('[') && trimmed.endsWith(']'))
      ) {
        try {
          return JSON.parse(trimmed);
        } catch {
          // fall through
        }
      }
      return text;
    }

    // Sometimes: { type: "json", json: <payload> }
    if ('json' in first) return (first as Record<string, unknown>).json;

    return value;
  };

  return unwrap(raw);
}

async function callTool<T>(
  tool_name: ToolName,
  args?: Record<string, unknown>,
): Promise<McpCallResult<T>> {
  const raw = await invoke<unknown>('call_mcp_tool', {
    toolName: tool_name,
    args: args ?? null,
  });

  const payload = normalizeToolPayload(raw);
  const guidance = toGuidanceDisplay(payload);
  if (guidance) return { ok: false, guidance, raw: payload };
  return { ok: true, value: payload as T, raw: payload };
}

/**
 * list_tasks may return a bare array or an object wrapping it (e.g. MCP protocol shape).
 * Normalize to an array so the UI always receives Task[].
 */
function ensureTaskArray(payload: unknown): Task[] {
  if (Array.isArray(payload)) return payload as Task[];
  if (!isRecord(payload)) return [];
  if (Array.isArray(payload.tasks)) return payload.tasks as Task[];
  if (Array.isArray(payload.items)) return payload.items as Task[];
  const content = payload.content;
  if (Array.isArray(content) && content.length > 0) {
    const first = content[0];
    if (isRecord(first) && typeof first.text === 'string') {
      try {
        const parsed = JSON.parse(first.text.trim()) as unknown;
        return Array.isArray(parsed) ? (parsed as Task[]) : [];
      } catch {
        // fall through
      }
    }
    if (content.every((c: unknown) => isRecord(c) && 'id' in c)) return content as Task[];
  }
  return [];
}

export async function listTasks(
  params?: { status?: string; limit?: number },
): Promise<McpCallResult<Task[]>> {
  const res = await callTool<Task[]>('list_tasks', params);
  if (!res.ok) return res;
  const value = ensureTaskArray(res.raw);
  return { ok: true, value, raw: res.raw };
}

export function getTask(task_id: string) {
  return callTool<Task>('get_task', { task_id });
}

export function createTask(input: {
  title: string;
  description: string;
  priority: string;
}) {
  return callTool<Task>('create_task', input);
}

export function updateTask(input: {
  task_id: string;
  status?: string | null;
  priority?: string | null;
}) {
  return callTool<Task>('update_task', input);
}

export function completeTask(input: { task_id: string; resolution_note: string }) {
  return callTool<Task>('complete_task', input);
}

export function getNextTask(params?: {
  consider_priority?: boolean;
  consider_blockers?: boolean;
}) {
  return callTool<Task>('get_next_task', params);
}

export function addDependency(input: { task_id: string; blocker_id: string }) {
  return callTool<Task>('add_dependency', input);
}

export function removeDependency(input: { task_id: string; blocker_id: string }) {
  return callTool<Task>('remove_dependency', input);
}

export function validateDag() {
  return callTool<ValidateDagOk>('validate_dag');
}

export function attachResource(input: {
  task_id: string;
  resource_type: string;
  uri: string;
  description?: string | null;
}) {
  return callTool<Task>('attach_resource', input);
}

export function checkCriterion(input: {
  task_id: string;
  criterion_index: number;
  checked?: boolean;
}) {
  return callTool<Task>('check_criterion', input);
}

export function getTaskContext(task_id: string) {
  return callTool<TaskContextPayload>('get_task_context', { task_id });
}

export function searchTasks(input: { query: string; search_in?: string[] }) {
  return callTool<Task[]>('search_tasks', input);
}

export function analyzeDependencies(input: {
  task_id: string;
  direction?: 'blocked_by' | 'blocking' | 'both';
}) {
  return callTool<AnalyzeDependenciesPayload>('analyze_dependencies', input);
}

