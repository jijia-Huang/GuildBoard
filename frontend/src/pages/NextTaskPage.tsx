import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';

import { ConnectionGate } from "../mcp/McpConnectionProvider";
import { HandoffPanel, useGuidance } from '../components';
import { getNextTask } from '../mcp/tools';
import type { Task } from '../types/task';

export function NextTaskPage() {
  const { setGuidance, clearGuidance } = useGuidance();
  const [loading, setLoading] = useState(false);
  const [task, setTask] = useState<Task | null>(null);
  const [emptyMessage, setEmptyMessage] = useState<string | null>(null);

  const loadSuggested = useCallback(async () => {
    setLoading(true);
    setEmptyMessage(null);
    try {
      const res = await getNextTask({ consider_blockers: true, consider_priority: true });
      if (!res.ok) {
        setGuidance(res.guidance);
        setTask(null);
        return;
      }
      clearGuidance();

      const next = res.value;
      if (!next || typeof next !== 'object' || !('id' in next)) {
        setTask(null);
        setEmptyMessage('No suggested next task returned.');
        return;
      }

      setTask(next as Task);
    } catch (e) {
      const message = typeof e === 'string' ? e : e instanceof Error ? e.message : String(e);
      setGuidance({
        message: `Failed to load suggested next task: ${message}`,
        next_steps: ['Check MCP connection', 'Retry', 'Open MCP-Setup if needed'],
      });
      setTask(null);
    } finally {
      setLoading(false);
    }
  }, [setGuidance, clearGuidance]);

  useEffect(() => {
    void loadSuggested();
  }, [loadSuggested]);

  return (
    <ConnectionGate>
      <div className="gb-page">
        <h2 className="gb-page__title">Suggested next task</h2>
        <p className="gb-page__muted">
          Calls <code>get_next_task</code> and suggests the next view.
        </p>

        <div style={{ marginTop: '0.75rem', display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
          <button
            type="button"
            className="gb-button"
            onClick={() => void loadSuggested()}
            disabled={loading}
          >
            {loading ? 'Loading…' : 'Refresh suggestion'}
          </button>
          <Link to="/board">Back to board</Link>
        </div>

        {emptyMessage && (
          <p className="gb-page__muted" style={{ marginTop: '0.75rem' }}>
            {emptyMessage}
          </p>
        )}

        {task && (
          <div style={{ marginTop: '0.9rem' }}>
            <p style={{ margin: 0 }}>
              <strong>Next:</strong>{' '}
              <Link to={`/tasks/${encodeURIComponent(task.id)}`}>Open task detail</Link>
            </p>
            <p className="gb-page__muted" style={{ marginTop: '0.25rem' }}>
              <span>
                <code>{task.id}</code>
              </span>
              {task.title ? <> — {task.title}</> : null}
            </p>

            <HandoffPanel taskId={task.id} taskTitle={task.title} />
          </div>
        )}
      </div>
    </ConnectionGate>
  );
}

