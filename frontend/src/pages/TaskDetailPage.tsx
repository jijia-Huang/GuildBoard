import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { HandoffPanel, TransportErrorCard, useGuidance } from "../components";
import { ConnectionGate, useMcpConnection } from "../mcp/McpConnectionProvider";
import {
  addDependency,
  attachResource,
  checkCriterion,
  completeTask,
  getTask,
  removeDependency,
  searchTasks,
} from "../mcp/tools";
import type { Task } from "../types/task";
import "./TaskPages.css";

function toErrorMessage(e: unknown): string {
  return typeof e === "string" ? e : e instanceof Error ? e.message : String(e);
}

const STATUS_LABEL: Record<string, string> = {
  TODO: "TODO",
  IN_PROGRESS: "In progress",
  REVIEW: "Review",
  DONE: "Done",
  BLOCKED: "Blocked",
};

export function TaskDetailPage() {
  const { taskId } = useParams<{ taskId: string }>();
  const { setGuidance, clearGuidance } = useGuidance();
  const { openSetupDoc } = useMcpConnection();

  const [task, setTask] = useState<Task | null>(null);
  const [loading, setLoading] = useState(false);
  const [actionBusy, setActionBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [resolutionNote, setResolutionNote] = useState("Completed via GuildBoard.");

  const [resourceType, setResourceType] = useState("url");
  const [resourceUri, setResourceUri] = useState("");
  const [resourceDescription, setResourceDescription] = useState("");

  const [blockerId, setBlockerId] = useState("");
  const [searchQuery, setSearchQuery] = useState("");
  const [searchBusy, setSearchBusy] = useState(false);
  const [searchResults, setSearchResults] = useState<Task[]>([]);

  const refresh = useCallback(async () => {
    if (!taskId) return;
    setLoading(true);
    setError(null);
    try {
      const res = await getTask(taskId);
      if (!res.ok) {
        setTask(null);
        setGuidance(res.guidance);
        return;
      }
      clearGuidance();
      setTask(res.value);
    } catch (e) {
      setError(toErrorMessage(e));
    } finally {
      setLoading(false);
    }
  }, [taskId, clearGuidance, setGuidance]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const title = task?.title ?? "Task detail";
  const statusLine = useMemo(() => {
    if (!task) return null;
    const status = STATUS_LABEL[task.status] ?? task.status;
    const eff = STATUS_LABEL[task.effective_status] ?? task.effective_status;
    return `${status} • effective: ${eff} • priority: ${task.priority}`;
  }, [task]);

  const canRunActions = !!taskId && !!task && !loading;

  const runAction = useCallback(
    async <T,>(
      label: string,
      fn: () => Promise<
        | { ok: true; value: T; raw: unknown }
        | { ok: false; guidance: { message: string; next_steps?: string[] }; raw: unknown }
      >,
      onOk?: (value: T) => void,
    ) => {
      if (!taskId) return;
      setActionBusy(label);
      setError(null);
      clearGuidance();
      try {
        const res = await fn();
        if (!res.ok) {
          setGuidance(res.guidance);
          return;
        }
        onOk?.(res.value);
      } catch (e) {
        setError(toErrorMessage(e));
      } finally {
        setActionBusy(null);
      }
    },
    [taskId, clearGuidance, setGuidance],
  );

  return (
    <ConnectionGate>
      <div className="gb-page gb-task-page">
        <div className="gb-task-page__header">
          <div className="gb-task-page__header-left">
            <h2 className="gb-page__title">{title}</h2>
            <p className="gb-page__muted">
              Task id: <code>{taskId ?? "(missing)"}</code>
              {statusLine ? <> — {statusLine}</> : null}
            </p>
          </div>
          <div className="gb-task-page__header-right">
            {taskId && (
              <Link className="gb-nav__link" to={`/tasks/${encodeURIComponent(taskId)}/edit`}>
                Edit
              </Link>
            )}
            <button type="button" className="gb-button" onClick={() => void refresh()} disabled={loading}>
              Refresh
            </button>
          </div>
        </div>

        {error && (
          <TransportErrorCard message={error} onOpenSetupDoc={() => void openSetupDoc()} />
        )}

        {loading && (
          <div className="gb-card">
            <p className="gb-page__muted">Loading task…</p>
          </div>
        )}

        {!loading && !task && (
          <div className="gb-card">
            <p className="gb-page__muted">
              {taskId ? "No task loaded (see Guidance above if present)." : "Missing task id."}
            </p>
            <p>
              <Link to="/board">Back to board</Link>
            </p>
          </div>
        )}

        {task && (
          <div className="gb-task-grid">
            <section className="gb-card gb-task-grid__full">
              <h3 className="gb-card__title">Overview</h3>
              <dl className="gb-kv">
                <div>
                  <dt>Status</dt>
                  <dd>
                    <code>{task.status}</code>
                  </dd>
                </div>
                <div>
                  <dt>Effective status (read-only)</dt>
                  <dd>
                    <code>{task.effective_status}</code>
                  </dd>
                </div>
                <div>
                  <dt>Priority</dt>
                  <dd>
                    <code>{task.priority}</code>
                  </dd>
                </div>
                <div>
                  <dt>Created</dt>
                  <dd>
                    <code>{task.created_at}</code>
                  </dd>
                </div>
                <div>
                  <dt>Updated</dt>
                  <dd>
                    <code>{task.updated_at}</code>
                  </dd>
                </div>
                <div>
                  <dt>Started</dt>
                  <dd>
                    <code>{task.started_at ?? "—"}</code>
                  </dd>
                </div>
                <div>
                  <dt>Completed</dt>
                  <dd>
                    <code>{task.completed_at ?? "—"}</code>
                  </dd>
                </div>
              </dl>
              <div className="gb-divider" />
              <div className="gb-textblock">
                <h4 className="gb-card__subtitle">Description</h4>
                <pre className="gb-pre">{task.description || "(empty)"}</pre>
              </div>
            </section>

            <section className="gb-card gb-task-grid__full">
              <h3 className="gb-card__title">Agent handoff</h3>
              <p className="gb-page__muted">
                Copy a payload you can paste into Cursor / another agent, including task_id and an app deep-link.
              </p>
              <HandoffPanel taskId={task.id} taskTitle={task.title} />
              <p className="gb-page__muted" style={{ marginTop: "0.5rem" }}>
                Next view suggestion: <Link to="/next">Suggested next</Link>
              </p>
            </section>

            <section className="gb-card">
              <h3 className="gb-card__title">Complete task</h3>
              <p className="gb-page__muted">
                Status can only become <code>DONE</code> via <code>complete_task</code>.
              </p>
              <form
                className="gb-form"
                onSubmit={(e) => {
                  e.preventDefault();
                  if (!resolutionNote.trim()) {
                    setError("Please provide a resolution note.");
                    return;
                  }
                  void runAction("complete", () =>
                    completeTask({ task_id: task.id, resolution_note: resolutionNote.trim() }),
                  ).then(() => void refresh());
                }}
              >
                <label className="gb-field">
                  <span className="gb-field__label">Resolution note</span>
                  <textarea
                    className="gb-input gb-input--area"
                    value={resolutionNote}
                    onChange={(e) => setResolutionNote(e.target.value)}
                    rows={4}
                    placeholder="What changed / how it was verified…"
                    disabled={!canRunActions || actionBusy !== null}
                  />
                </label>
                <div className="gb-form__actions">
                  <button
                    type="submit"
                    className="gb-button gb-button--primary"
                    disabled={!canRunActions || actionBusy !== null || task.status === "DONE"}
                  >
                    {task.status === "DONE" ? "Already done" : actionBusy === "complete" ? "Completing…" : "Complete"}
                  </button>
                </div>
              </form>
            </section>

            <section className="gb-card">
              <h3 className="gb-card__title">Acceptance criteria</h3>
              {task.acceptance_criteria.length === 0 ? (
                <p className="gb-page__muted">(none)</p>
              ) : (
                <ul className="gb-list">
                  {task.acceptance_criteria.map((c, idx) => (
                    <li key={idx} className="gb-list__row">
                      <label className="gb-check">
                        <input
                          type="checkbox"
                          checked={!!c.checked}
                          onChange={(e) => {
                            const checked = e.target.checked;
                            void runAction("criterion", () =>
                              checkCriterion({
                                task_id: task.id,
                                criterion_index: idx,
                                checked,
                              }),
                            ).then(() => void refresh());
                          }}
                          disabled={!canRunActions || actionBusy !== null}
                        />
                        <span className="gb-check__text">{c.description}</span>
                      </label>
                      <span className="gb-list__meta">
                        {c.checked_at ? <code>{c.checked_at}</code> : <span className="gb-page__muted">—</span>}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            <section className="gb-card">
              <h3 className="gb-card__title">Resources</h3>
              {task.resources.length === 0 ? (
                <p className="gb-page__muted">(none)</p>
              ) : (
                <ul className="gb-list">
                  {task.resources.map((r, i) => (
                    <li key={`${r.type}:${r.uri}:${i}`} className="gb-list__stack">
                      <div className="gb-list__row">
                        <span className="gb-badge">{r.type}</span>
                        <code className="gb-list__grow">{r.uri}</code>
                      </div>
                      {r.description ? <div className="gb-page__muted">{r.description}</div> : null}
                    </li>
                  ))}
                </ul>
              )}

              <div className="gb-divider" />
              <form
                className="gb-form"
                onSubmit={(e) => {
                  e.preventDefault();
                  if (!resourceUri.trim()) {
                    setError("Please provide a resource URI.");
                    return;
                  }
                  void runAction("resource", () =>
                    attachResource({
                      task_id: task.id,
                      resource_type: resourceType,
                      uri: resourceUri.trim(),
                      description: resourceDescription.trim() ? resourceDescription.trim() : null,
                    }),
                  ).then(() => {
                    setResourceUri("");
                    setResourceDescription("");
                    void refresh();
                  });
                }}
              >
                <h4 className="gb-card__subtitle">Attach resource</h4>
                <div className="gb-form__grid">
                  <label className="gb-field">
                    <span className="gb-field__label">Type</span>
                    <select
                      className="gb-input"
                      value={resourceType}
                      onChange={(e) => setResourceType(e.target.value)}
                      disabled={!canRunActions || actionBusy !== null}
                    >
                      <option value="file">file</option>
                      <option value="directory">directory</option>
                      <option value="url">url</option>
                      <option value="git_commit">git_commit</option>
                      <option value="error_log">error_log</option>
                      <option value="test_report">test_report</option>
                      <option value="documentation">documentation</option>
                      <option value="text">text</option>
                    </select>
                  </label>
                  <label className="gb-field gb-field--span2">
                    <span className="gb-field__label">URI</span>
                    <input
                      className="gb-input"
                      value={resourceUri}
                      onChange={(e) => setResourceUri(e.target.value)}
                      placeholder="e.g. src/core/task_api.py or https://…"
                      disabled={!canRunActions || actionBusy !== null}
                    />
                  </label>
                  <label className="gb-field gb-field--span2">
                    <span className="gb-field__label">Description (optional)</span>
                    <input
                      className="gb-input"
                      value={resourceDescription}
                      onChange={(e) => setResourceDescription(e.target.value)}
                      placeholder="Short note for context…"
                      disabled={!canRunActions || actionBusy !== null}
                    />
                  </label>
                </div>
                <div className="gb-form__actions">
                  <button
                    type="submit"
                    className="gb-button"
                    disabled={!canRunActions || actionBusy !== null}
                  >
                    {actionBusy === "resource" ? "Attaching…" : "Attach"}
                  </button>
                </div>
              </form>
            </section>

            <section className="gb-card gb-task-grid__full">
              <h3 className="gb-card__title">Dependencies</h3>
              <div className="gb-deps">
                <div className="gb-deps__col">
                  <h4 className="gb-card__subtitle">Blocked by</h4>
                  {task.dependencies.blocked_by.length === 0 ? (
                    <p className="gb-page__muted">(none)</p>
                  ) : (
                    <ul className="gb-list">
                      {task.dependencies.blocked_by.map((id) => (
                        <li key={id} className="gb-list__row">
                          <Link to={`/tasks/${encodeURIComponent(id)}`} className="gb-nav__link gb-nav__link--inline">
                            <code>{id}</code>
                          </Link>
                          <button
                            type="button"
                            className="gb-button"
                            onClick={() =>
                              void runAction("remove-dep", () => removeDependency({ task_id: task.id, blocker_id: id }))
                                .then(() => void refresh())
                            }
                            disabled={!canRunActions || actionBusy !== null}
                          >
                            Remove
                          </button>
                        </li>
                      ))}
                    </ul>
                  )}

                  <div className="gb-divider" />
                  <form
                    className="gb-form"
                    onSubmit={(e) => {
                      e.preventDefault();
                      if (!blockerId.trim()) {
                        setError("Please provide a blocker task id.");
                        return;
                      }
                      void runAction("add-dep", () =>
                        addDependency({ task_id: task.id, blocker_id: blockerId.trim() }),
                      ).then(() => {
                        setBlockerId("");
                        void refresh();
                      });
                    }}
                  >
                    <h4 className="gb-card__subtitle">Add blocker</h4>
                    <label className="gb-field">
                      <span className="gb-field__label">Blocker task id</span>
                      <input
                        className="gb-input"
                        value={blockerId}
                        onChange={(e) => setBlockerId(e.target.value)}
                        placeholder="task-…"
                        disabled={!canRunActions || actionBusy !== null}
                      />
                    </label>
                    <div className="gb-form__actions">
                      <button type="submit" className="gb-button" disabled={!canRunActions || actionBusy !== null}>
                        {actionBusy === "add-dep" ? "Adding…" : "Add dependency"}
                      </button>
                    </div>
                  </form>

                  <div className="gb-divider" />
                  <form
                    className="gb-form"
                    onSubmit={(e) => {
                      e.preventDefault();
                      if (!searchQuery.trim()) return;
                      setSearchBusy(true);
                      setError(null);
                      clearGuidance();
                      void searchTasks({ query: searchQuery.trim() })
                        .then((res) => {
                          if (!res.ok) {
                            setSearchResults([]);
                            setGuidance(res.guidance);
                            return;
                          }
                          setSearchResults(res.value);
                        })
                        .catch((e2) => setError(toErrorMessage(e2)))
                        .finally(() => setSearchBusy(false));
                    }}
                  >
                    <h4 className="gb-card__subtitle">Search tasks (helper)</h4>
                    <div className="gb-form__grid">
                      <label className="gb-field gb-field--span2">
                        <span className="gb-field__label">Query</span>
                        <input
                          className="gb-input"
                          value={searchQuery}
                          onChange={(e) => setSearchQuery(e.target.value)}
                          placeholder="title/description contains…"
                          disabled={!canRunActions || searchBusy}
                        />
                      </label>
                    </div>
                    <div className="gb-form__actions">
                      <button type="submit" className="gb-button" disabled={!canRunActions || searchBusy}>
                        {searchBusy ? "Searching…" : "Search"}
                      </button>
                      {searchResults.length > 0 && (
                        <button
                          type="button"
                          className="gb-button"
                          onClick={() => setSearchResults([])}
                          disabled={searchBusy}
                        >
                          Clear
                        </button>
                      )}
                    </div>

                    {searchResults.length > 0 && (
                      <ul className="gb-list">
                        {searchResults.map((t) => (
                          <li key={t.id} className="gb-list__row">
                            <button
                              type="button"
                              className="gb-button"
                              onClick={() => setBlockerId(t.id)}
                              disabled={!canRunActions}
                            >
                              Use as blocker
                            </button>
                            <Link
                              to={`/tasks/${encodeURIComponent(t.id)}`}
                              className="gb-nav__link gb-nav__link--inline gb-list__grow"
                            >
                              <code>{t.id}</code> — {t.title}
                            </Link>
                            <span className="gb-list__meta">
                              <code>{t.effective_status}</code>
                            </span>
                          </li>
                        ))}
                      </ul>
                    )}
                  </form>
                </div>

                <div className="gb-deps__col">
                  <h4 className="gb-card__subtitle">Blocking</h4>
                  <p className="gb-page__muted">
                    Tasks that list this task in their <code>blocked_by</code>.
                  </p>
                  {task.dependencies.blocking.length === 0 ? (
                    <p className="gb-page__muted">(none)</p>
                  ) : (
                    <ul className="gb-list">
                      {task.dependencies.blocking.map((id) => (
                        <li key={id} className="gb-list__row">
                          <Link to={`/tasks/${encodeURIComponent(id)}`} className="gb-nav__link gb-nav__link--inline">
                            <code>{id}</code>
                          </Link>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              </div>
            </section>

            <section className="gb-card gb-task-grid__full">
              <h3 className="gb-card__title">Navigation</h3>
              <p>
                <Link to="/board">Back to board</Link>
              </p>
            </section>
          </div>
        )}
      </div>
    </ConnectionGate>
  );
}

