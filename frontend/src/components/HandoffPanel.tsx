import { useCallback, useMemo, useState } from 'react';

import type { TaskContextPayload } from '../types/task';
import { getTaskContext } from '../mcp/tools';
import { useGuidance } from './GuidanceProvider';
import './HandoffPanel.css';

async function copyToClipboard(text: string) {
  if (navigator.clipboard?.writeText) {
    await navigator.clipboard.writeText(text);
    return;
  }

  // Fallback: old execCommand flow (best-effort).
  const ta = document.createElement('textarea');
  ta.value = text;
  ta.style.position = 'fixed';
  ta.style.left = '-9999px';
  ta.style.top = '-9999px';
  document.body.appendChild(ta);
  ta.focus();
  ta.select();
  document.execCommand('copy');
  document.body.removeChild(ta);
}

function contextUrlForTask(taskId: string) {
  const base = `${window.location.origin}${window.location.pathname}`;
  return `${base}#/tasks/${encodeURIComponent(taskId)}`;
}

function formatResources(resources: Array<{ type: string; uri: string; description?: string | null }>) {
  if (!resources || resources.length === 0) return '(none)';
  return resources
    .map((r) => {
      const desc = r.description ? ` — ${r.description}` : '';
      return `- [${r.type}] ${r.uri}${desc}`;
    })
    .join('\n');
}

function buildHandoffText(input: {
  taskId: string;
  taskTitle?: string | null;
  context?: TaskContextPayload | null;
}) {
  const url = contextUrlForTask(input.taskId);
  const title = input.context?.title ?? input.taskTitle ?? '';
  const description = input.context?.description ?? '';
  const resources = input.context?.resources ?? [];

  return [
    'GuildBoard task handoff',
    `task_id: ${input.taskId}`,
    title ? `title: ${title}` : null,
    `context_url: ${url}`,
    '',
    description ? 'Context' : 'Context (not loaded yet)',
    description ? description : 'Use "Load task context" or proceed with task_id only.',
    '',
    'Resources',
    formatResources(resources),
    '',
    'Agent instructions',
    '- Open the task in the app via context_url (or use task_id).',
    '- Propose next concrete steps and the next best view to take in the app.',
  ]
    .filter((x): x is string => Boolean(x))
    .join('\n');
}

export function HandoffPanel({
  taskId,
  taskTitle,
}: {
  taskId: string;
  taskTitle?: string | null;
}) {
  const { setGuidance, clearGuidance } = useGuidance();
  const [context, setContext] = useState<TaskContextPayload | null>(null);
  const [loadingContext, setLoadingContext] = useState(false);
  const [statusText, setStatusText] = useState<string | null>(null);

  const url = useMemo(() => contextUrlForTask(taskId), [taskId]);

  const handoffText = useMemo(
    () => buildHandoffText({ taskId, taskTitle, context }),
    [taskId, taskTitle, context],
  );

  const setTransientStatus = useCallback((text: string) => {
    setStatusText(text);
    window.setTimeout(() => setStatusText(null), 1800);
  }, []);

  const onCopyTaskId = useCallback(async () => {
    await copyToClipboard(taskId);
    setTransientStatus('Copied task_id');
  }, [taskId, setTransientStatus]);

  const onCopyUrl = useCallback(async () => {
    await copyToClipboard(url);
    setTransientStatus('Copied context URL');
  }, [url, setTransientStatus]);

  const onCopyHandoff = useCallback(async () => {
    await copyToClipboard(handoffText);
    setTransientStatus('Copied handoff text');
  }, [handoffText, setTransientStatus]);

  const onLoadContext = useCallback(async () => {
    setLoadingContext(true);
    try {
      const res = await getTaskContext(taskId);
      if (!res.ok) {
        setGuidance(res.guidance);
        setContext(null);
        return;
      }
      clearGuidance();
      setContext(res.value);
      setTransientStatus('Loaded task context');
    } catch (e) {
      const message = typeof e === 'string' ? e : e instanceof Error ? e.message : String(e);
      setGuidance({
        message: `Failed to load task context: ${message}`,
        next_steps: ['Check MCP connection', 'Retry', 'Open MCP-Setup if needed'],
      });
    } finally {
      setLoadingContext(false);
    }
  }, [taskId, setGuidance, clearGuidance, setTransientStatus]);

  return (
    <section className="gb-handoff" aria-label="Agent handoff">
      <div className="gb-handoff__header">
        <div>
          <h3 className="gb-handoff__title">Hand off to Agent</h3>
          <div className="gb-handoff__meta">
            task_id: <code>{taskId}</code>
          </div>
          {statusText && <div className="gb-handoff__status">{statusText}</div>}
        </div>
        <div className="gb-handoff__actions">
          <button type="button" className="gb-button" onClick={() => void onCopyTaskId()}>
            Copy task_id
          </button>
          <button type="button" className="gb-button" onClick={() => void onCopyUrl()}>
            Copy context URL
          </button>
          <button type="button" className="gb-button" onClick={() => void onCopyHandoff()}>
            Copy handoff text
          </button>
        </div>
      </div>

      <div className="gb-handoff__body">
        <div>
          <button
            type="button"
            className="gb-button"
            onClick={() => void onLoadContext()}
            disabled={loadingContext}
          >
            {loadingContext ? 'Loading context…' : 'Load task context'}
          </button>
        </div>

        <textarea className="gb-handoff__textarea" readOnly value={handoffText} />

        {context && (
          <details>
            <summary>Raw task context</summary>
            <pre className="gb-handoff__pre">{JSON.stringify(context, null, 2)}</pre>
          </details>
        )}
      </div>
    </section>
  );
}

