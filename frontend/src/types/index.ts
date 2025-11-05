export type JobStatus = 'PENDING' | 'RUNNING' | 'SUCCEEDED' | 'FAILED' | 'CANCELED';
export type JobType = 'data_fetch' | 'report_gen' | 'custom';

export interface Job {
  id: string;
  type: JobType;
  payload: Record<string, any>;
  priority: number;
  status: JobStatus;
  attempts: number;
  max_retries: number;
  backoff: string;
  next_run_at: string | null;
  created_at: string;
  updated_at: string;
  idempotency_key: string | null;
  result: Record<string, any> | null;
  error: Record<string, any> | null;
  tags: string[] | null;
}

export interface JobCreate {
  type: JobType;
  payload: Record<string, any>;
  priority?: number;
  max_retries?: number;
  backoff?: string;
  idempotency_key?: string;
  tags?: string[];
}

export interface JobListResponse {
  items: Job[];
  total: number;
  limit: number;
  offset: number;
}

export interface Schedule {
  id: string;
  name: string;
  cron: string;
  task_type: JobType;
  payload: Record<string, any>;
  enabled: boolean;
  timezone: string;
  created_at: string;
  updated_at: string;
  last_enqueued_at: string | null;
}

export interface ScheduleCreate {
  name: string;
  cron: string;
  task_type: JobType;
  payload: Record<string, any>;
  timezone?: string;
  enabled?: boolean;
}

export interface ScheduleUpdate {
  name?: string;
  cron?: string;
  task_type?: JobType;
  payload?: Record<string, any>;
  timezone?: string;
  enabled?: boolean;
}

export interface ScheduleListResponse {
  items: Schedule[];
  total: number;
  limit: number;
  offset: number;
}

