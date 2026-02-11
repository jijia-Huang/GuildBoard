export type TaskStatus = 'TODO' | 'IN_PROGRESS' | 'REVIEW' | 'DONE';
export type EffectiveStatus = TaskStatus | 'BLOCKED';
export type TaskPriority = 'HIGH' | 'MEDIUM' | 'LOW';

export interface TaskResource {
  type: string;
  uri: string;
  description?: string | null;
}

export interface TaskDependencies {
  blocked_by: string[];
  blocking: string[];
}

export interface AcceptanceCriterion {
  description: string;
  checked: boolean;
  checked_at?: string | null;
}

export interface Task {
  id: string;
  title: string;
  description: string;
  status: TaskStatus;
  effective_status: EffectiveStatus;
  priority: TaskPriority | string;

  created_at: string;
  updated_at: string;
  started_at?: string | null;
  completed_at?: string | null;

  resources: TaskResource[];
  dependencies: TaskDependencies;
  acceptance_criteria: AcceptanceCriterion[];
}

export interface TaskContextPayload {
  task_id: string;
  title: string;
  description: string;
  resources: TaskResource[];
}

export interface AnalyzeDependenciesPayload {
  is_blocked: boolean;
  reason: string;
  suggestion: string;
  blocked_by?: Array<{ id: string; title: string | null; status: string | null }>;
  blocking?: Array<{ id: string; title: string | null; status: string | null }>;
}

export interface ValidateDagOk {
  ok: true;
}

