import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { TransportErrorCard, useGuidance } from "../components";
import { ConnectionGate, useMcpConnection } from "../mcp/McpConnectionProvider";
import { createTask, getTask, updateTask } from "../mcp/tools";
import type { TaskPriority, TaskStatus } from "../types/task";
import "./TaskPages.css";

function toErrorMessage(e: unknown): string {
  return typeof e === "string" ? e : e instanceof Error ? e.message : String(e);
}

const STATUS_OPTIONS: Array<{ value: TaskStatus; label: string }> = [
  { value: "TODO", label: "TODO" },
  { value: "IN_PROGRESS", label: "IN_PROGRESS" },
  { value: "REVIEW", label: "REVIEW" },
];

const PRIORITY_OPTIONS: Array<{ value: TaskPriority; label: string }> = [
  { value: "HIGH", label: "HIGH" },
  { value: "MEDIUM", label: "MEDIUM" },
  { value: "LOW", label: "LOW" },
];

export function TaskEditPage() {
  const { taskId } = useParams<{ taskId?: string }>();
  const isEdit = !!taskId;
  const navigate = useNavigate();
  const { setGuidance, clearGuidance } = useGuidance();
  const { openSetupDoc } = useMcpConnection();

  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [status, setStatus] = useState<TaskStatus>("TODO");
  const [priority, setPriority] = useState<TaskPriority>("MEDIUM");

  const pageTitle = useMemo(() => (isEdit ? "Edit task" : "New task"), [isEdit]);

  const load = useCallback(async () => {
    if (!taskId) return;
    setLoading(true);
    setError(null);
    try {
      const res = await getTask(taskId);
      if (!res.ok) {
        setGuidance(res.guidance);
        return;
      }
      clearGuidance();
      setTitle(res.value.title ?? "");
      setDescription(res.value.description ?? "");
      setStatus(res.value.status);
      setPriority((res.value.priority as TaskPriority) ?? "MEDIUM");
    } catch (e) {
      setError(toErrorMessage(e));
    } finally {
      setLoading(false);
    }
  }, [taskId, clearGuidance, setGuidance]);

  useEffect(() => {
    if (!isEdit) return;
    void load();
  }, [isEdit, load]);

  return (
    <ConnectionGate>
      <div className="gb-page gb-task-page">
        <div className="gb-task-page__header">
          <div className="gb-task-page__header-left">
            <h2 className="gb-page__title">{pageTitle}</h2>
            <p className="gb-page__muted">
              {isEdit ? (
                <>
                  Editing task <code>{taskId}</code>.
                </>
              ) : (
                <>Create a new task (required: title, description, priority).</>
              )}
            </p>
          </div>
          <div className="gb-task-page__header-right">
            {isEdit && (
              <Link className="gb-nav__link" to={`/tasks/${encodeURIComponent(taskId!)}`}>
                Back to detail
              </Link>
            )}
            <Link className="gb-nav__link" to="/board">
              Back to board
            </Link>
          </div>
        </div>

        {error && (
          <TransportErrorCard message={error} onOpenSetupDoc={() => void openSetupDoc()} />
        )}

        <section className="gb-card">
          <h3 className="gb-card__title">{isEdit ? "Edit" : "Create"}</h3>
          {loading ? (
            <p className="gb-page__muted">Loading…</p>
          ) : (
            <form
              className="gb-form"
              onSubmit={(e) => {
                e.preventDefault();
                setError(null);
                clearGuidance();

                if (!isEdit) {
                  if (!title.trim()) {
                    setError("Title is required.");
                    return;
                  }
                  if (!description.trim()) {
                    setError("Description is required.");
                    return;
                  }
                }

                setSaving(true);
                const run = async () => {
                  if (!isEdit) {
                    const res = await createTask({
                      title: title.trim(),
                      description: description.trim(),
                      priority,
                    });
                    if (!res.ok) {
                      setGuidance(res.guidance);
                      return;
                    }
                    navigate(`/tasks/${encodeURIComponent(res.value.id)}`, { replace: true });
                    return;
                  }

                  const res = await updateTask({
                    task_id: taskId!,
                    status,
                    priority,
                  });
                  if (!res.ok) {
                    setGuidance(res.guidance);
                    return;
                  }
                  navigate(`/tasks/${encodeURIComponent(res.value.id)}`, { replace: true });
                };

                void run()
                  .catch((e2) => setError(toErrorMessage(e2)))
                  .finally(() => setSaving(false));
              }}
            >
              <label className="gb-field">
                <span className="gb-field__label">Title</span>
                <input
                  className="gb-input"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="Short, descriptive title"
                  disabled={saving || isEdit}
                />
              </label>
              {isEdit && (
                <p className="gb-page__muted">
                  Title/description edits are not supported by the current MCP <code>update_task</code> tool (status +
                  priority only). Use this page to adjust status/priority; keep description as reference.
                </p>
              )}
              <label className="gb-field">
                <span className="gb-field__label">Description</span>
                <textarea
                  className="gb-input gb-input--area"
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  rows={8}
                  placeholder="What is this task? What does “done” mean?"
                  disabled={saving || isEdit}
                />
              </label>

              <div className="gb-form__grid">
                {isEdit && (
                  <label className="gb-field">
                    <span className="gb-field__label">Status</span>
                    <select
                      className="gb-input"
                      value={status}
                      onChange={(e) => setStatus(e.target.value as TaskStatus)}
                      disabled={saving}
                    >
                      {STATUS_OPTIONS.map((o) => (
                        <option key={o.value} value={o.value}>
                          {o.label}
                        </option>
                      ))}
                    </select>
                  </label>
                )}

                <label className="gb-field">
                  <span className="gb-field__label">Priority</span>
                  <select
                    className="gb-input"
                    value={priority}
                    onChange={(e) => setPriority(e.target.value as TaskPriority)}
                    disabled={saving}
                  >
                    {PRIORITY_OPTIONS.map((o) => (
                      <option key={o.value} value={o.value}>
                        {o.label}
                      </option>
                    ))}
                  </select>
                </label>
              </div>

              <div className="gb-form__actions">
                <button type="submit" className="gb-button gb-button--primary" disabled={saving}>
                  {saving ? "Saving…" : isEdit ? "Save changes" : "Create task"}
                </button>
                {isEdit && (
                  <button type="button" className="gb-button" onClick={() => void load()} disabled={saving}>
                    Reload
                  </button>
                )}
              </div>
            </form>
          )}
        </section>
      </div>
    </ConnectionGate>
  );
}

