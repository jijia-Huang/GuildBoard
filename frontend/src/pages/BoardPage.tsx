import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { TransportErrorCard } from "../components/TransportErrorCard";
import { useGuidance } from "../components/GuidanceProvider";
import { ConnectionGate, useMcpConnection } from "../mcp/McpConnectionProvider";
import { listTasks } from "../mcp/tools";
import type { EffectiveStatus, Task, TaskStatus } from "../types/task";
import "./BoardPage.css";

type SortKey = "updated_at" | "created_at" | "priority";
type SortDir = "asc" | "desc";

type BoardFilters = {
  status: TaskStatus | "";
  effectiveStatus: EffectiveStatus | "";
  priority: string;
};

const EFFECTIVE_COLUMNS: EffectiveStatus[] = [
  "TODO",
  "IN_PROGRESS",
  "BLOCKED",
  "REVIEW",
  "DONE",
];

function formatCompactDate(value: string) {
  const ms = Date.parse(value);
  if (!Number.isFinite(ms)) return value;
  return new Date(ms).toLocaleString(undefined, {
    year: "2-digit",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function priorityRank(priority: string) {
  switch (priority.toUpperCase()) {
    case "HIGH":
      return 3;
    case "MEDIUM":
      return 2;
    case "LOW":
      return 1;
    default:
      return 0;
  }
}

function getEffectiveStatus(task: Task): EffectiveStatus {
  // Backend always provides it, but be defensive in UI.
  const raw = (task as unknown as { effective_status?: unknown }).effective_status;
  if (typeof raw === "string" && raw.length > 0) return raw as EffectiveStatus;
  return task.status;
}

function getPriority(task: Task) {
  return String(task.priority ?? "").trim() || "MEDIUM";
}

const POLL_INTERVAL_OFF = 0;
const POLL_INTERVAL_30S = 30_000;
const POLL_INTERVAL_60S = 60_000;

export function BoardPage() {
  const navigate = useNavigate();
  const { setGuidance, clearGuidance } = useGuidance();
  const { openSetupDoc } = useMcpConnection();

  const [loading, setLoading] = useState(false);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [error, setError] = useState<string | null>(null);

  const [filters, setFilters] = useState<BoardFilters>({
    status: "",
    effectiveStatus: "",
    priority: "",
  });

  const [sortKey, setSortKey] = useState<SortKey>("updated_at");
  const [sortDir, setSortDir] = useState<SortDir>("desc");

  /** Optional periodic refresh (e.g. to reflect Agent-side changes). */
  const [pollIntervalMs, setPollIntervalMs] = useState<number>(POLL_INTERVAL_OFF);

  const loadTasks = useCallback(async () => {
    setLoading(true);
    setError(null);
    clearGuidance();
    try {
      const res = await listTasks({
        status: filters.status || undefined,
        limit: 250,
      });

      if (!res.ok) {
        setGuidance(res.guidance);
        setTasks([]);
        return;
      }

      const value = res.value;
      if (!Array.isArray(value)) {
        setError("Unexpected response from list_tasks (not an array).");
        setTasks([]);
        return;
      }

      setTasks(value as Task[]);
    } catch (e) {
      const message = typeof e === "string" ? e : e instanceof Error ? e.message : String(e);
      setError(message);
      setTasks([]);
    } finally {
      setLoading(false);
    }
  }, [filters.status, setGuidance, clearGuidance]);

  useEffect(() => {
    let cancelled = false;
    async function run() {
      await loadTasks();
      if (cancelled) return;
    }
    void run();
    return () => {
      cancelled = true;
    };
  }, [loadTasks]);

  useEffect(() => {
    if (pollIntervalMs <= 0) return;
    const id = setInterval(() => void loadTasks(), pollIntervalMs);
    return () => clearInterval(id);
  }, [pollIntervalMs, loadTasks]);

  const availablePriorities = useMemo(() => {
    const set = new Set<string>();
    for (const t of tasks) set.add(getPriority(t).toUpperCase());
    const values = Array.from(set);
    values.sort((a, b) => priorityRank(b) - priorityRank(a) || a.localeCompare(b));
    return values;
  }, [tasks]);

  const filteredAndSorted = useMemo(() => {
    const priorityFilter = filters.priority.trim().toUpperCase();
    const effectiveFilter = filters.effectiveStatus;

    const filtered = tasks.filter((t) => {
      if (filters.status && t.status !== filters.status) return false;
      if (effectiveFilter && getEffectiveStatus(t) !== effectiveFilter) return false;
      if (priorityFilter && getPriority(t).toUpperCase() !== priorityFilter) return false;
      return true;
    });

    const dir = sortDir === "asc" ? 1 : -1;
    const sorted = [...filtered].sort((a, b) => {
      if (sortKey === "priority") {
        const d = priorityRank(getPriority(a)) - priorityRank(getPriority(b));
        if (d !== 0) return d * dir;
        const ta = Date.parse(a.updated_at);
        const tb = Date.parse(b.updated_at);
        return (ta - tb) * -1;
      }

      const da = Date.parse(sortKey === "created_at" ? a.created_at : a.updated_at);
      const db = Date.parse(sortKey === "created_at" ? b.created_at : b.updated_at);
      if (Number.isFinite(da) && Number.isFinite(db) && da !== db) return (da - db) * dir;
      return a.title.localeCompare(b.title) * dir;
    });

    return sorted;
  }, [tasks, filters, sortKey, sortDir]);

  const grouped = useMemo(() => {
    const map = new Map<EffectiveStatus, Task[]>();
    for (const col of EFFECTIVE_COLUMNS) map.set(col, []);
    for (const t of filteredAndSorted) {
      const key = getEffectiveStatus(t);
      if (!map.has(key)) map.set(key, []);
      map.get(key)!.push(t);
    }
    return map;
  }, [filteredAndSorted]);

  const visibleColumns = useMemo(() => {
    if (filters.effectiveStatus) return [filters.effectiveStatus];
    return EFFECTIVE_COLUMNS;
  }, [filters.effectiveStatus]);

  return (
    <ConnectionGate>
      <div className="gb-page gb-board">
        <header className="gb-board__header">
          <div className="gb-board__titleWrap">
            <h2 className="gb-board__title">Guild Board</h2>
            <p className="gb-board__subtitle">Pick a contract. Track progress. Clear blockers.</p>
          </div>
          <div className="gb-board__actions">
            <button
              type="button"
              className="gb-button"
              onClick={() => void loadTasks()}
              disabled={loading}
            >
              {loading ? "Loading…" : "Refresh"}
            </button>
            <Link className="gb-button gb-board__primary" to="/tasks/new">
              Post new task
            </Link>
          </div>
        </header>

        {error && (
          <TransportErrorCard message={error} onOpenSetupDoc={() => void openSetupDoc()} />
        )}

        <section className="gb-board__controls" aria-label="Board controls">
          <div className="gb-board__controlsRow">
            <label className="gb-field">
              <span className="gb-field__label">Status</span>
              <select
                className="gb-field__control"
                value={filters.status}
                onChange={(e) =>
                  setFilters((f) => ({ ...f, status: (e.target.value as TaskStatus) || "" }))
                }
              >
                <option value="">Any</option>
                <option value="TODO">TODO</option>
                <option value="IN_PROGRESS">IN_PROGRESS</option>
                <option value="REVIEW">REVIEW</option>
                <option value="DONE">DONE</option>
              </select>
            </label>

            <label className="gb-field">
              <span className="gb-field__label">Effective</span>
              <select
                className="gb-field__control"
                value={filters.effectiveStatus}
                onChange={(e) =>
                  setFilters((f) => ({
                    ...f,
                    effectiveStatus: (e.target.value as EffectiveStatus) || "",
                  }))
                }
              >
                <option value="">Any</option>
                <option value="TODO">TODO</option>
                <option value="IN_PROGRESS">IN_PROGRESS</option>
                <option value="BLOCKED">BLOCKED</option>
                <option value="REVIEW">REVIEW</option>
                <option value="DONE">DONE</option>
              </select>
            </label>

            <label className="gb-field">
              <span className="gb-field__label">Priority</span>
              <select
                className="gb-field__control"
                value={filters.priority}
                onChange={(e) => setFilters((f) => ({ ...f, priority: e.target.value }))}
              >
                <option value="">Any</option>
                {availablePriorities.map((p) => (
                  <option key={p} value={p}>
                    {p}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <div className="gb-board__controlsRow">
            <label className="gb-field">
              <span className="gb-field__label">Sort</span>
              <select
                className="gb-field__control"
                value={sortKey}
                onChange={(e) => setSortKey(e.target.value as SortKey)}
              >
                <option value="updated_at">updated_at</option>
                <option value="created_at">created_at</option>
                <option value="priority">priority</option>
              </select>
            </label>

            <label className="gb-field">
              <span className="gb-field__label">Order</span>
              <select
                className="gb-field__control"
                value={sortDir}
                onChange={(e) => setSortDir(e.target.value as SortDir)}
              >
                <option value="desc">desc</option>
                <option value="asc">asc</option>
              </select>
            </label>

            <label className="gb-field gb-board__poll">
              <span className="gb-field__label">Auto-refresh</span>
              <select
                className="gb-field__control"
                value={pollIntervalMs}
                onChange={(e) => setPollIntervalMs(Number(e.target.value))}
                aria-label="Periodic refresh interval"
              >
                <option value={POLL_INTERVAL_OFF}>Off</option>
                <option value={POLL_INTERVAL_30S}>Every 30s</option>
                <option value={POLL_INTERVAL_60S}>Every 60s</option>
              </select>
            </label>

            <div className="gb-board__summary" aria-label="Board summary">
              <span className="gb-board__count">
                {loading ? "Loading…" : `${filteredAndSorted.length} task(s)`}
              </span>
            </div>
          </div>
        </section>

        {error ? (
          <section className="gb-board__empty" aria-label="Error state">
            <p className="gb-board__emptyBody">
              After fixing the issue, click Refresh above to reload the board.
            </p>
          </section>
        ) : !loading && filteredAndSorted.length === 0 ? (
          <section className="gb-board__empty" aria-label="Empty state">
            <p className="gb-board__emptyTitle">No tasks found.</p>
            <p className="gb-board__emptyBody">
              Try clearing filters, or post a new task to the guild board.
            </p>
            <Link className="gb-button gb-board__primary" to="/tasks/new">
              Create a task
            </Link>
          </section>
        ) : (
          <section className="gb-board__wall" aria-label="Task wall">
            <div className="gb-board__columns">
              {visibleColumns.map((col) => {
                const items = grouped.get(col) ?? [];
                return (
                  <div key={col} className="gb-column">
                    <div className={`gb-column__header gb-column__header--${col}`}>
                      <span className="gb-column__title">{col}</span>
                      <span className="gb-column__count">{items.length}</span>
                    </div>
                    <div className="gb-column__list">
                      {items.map((t) => {
                        const eff = getEffectiveStatus(t);
                        const pri = getPriority(t).toUpperCase();
                        return (
                          <button
                            key={t.id}
                            type="button"
                            className="gb-task"
                            onClick={() => navigate(`/tasks/${encodeURIComponent(t.id)}`)}
                            aria-label={`Open task ${t.title}`}
                          >
                            <div className="gb-task__pin" aria-hidden="true" />
                            <div className="gb-task__top">
                              <span className={`gb-badge gb-badge--status gb-badge--${eff}`}>
                                {eff}
                              </span>
                              <span className={`gb-badge gb-badge--pri gb-badge--pri-${pri}`}>
                                {pri}
                              </span>
                            </div>
                            <div className="gb-task__title">{t.title || "(untitled)"}</div>
                            <div className="gb-task__meta">
                              <span className="gb-task__id">#{t.id}</span>
                              <span className="gb-task__status">status: {t.status}</span>
                            </div>
                            <div className="gb-task__time">
                              updated: <span>{formatCompactDate(t.updated_at)}</span>
                            </div>
                          </button>
                        );
                      })}
                    </div>
                  </div>
                );
              })}
            </div>
          </section>
        )}
      </div>
    </ConnectionGate>
  );
}

