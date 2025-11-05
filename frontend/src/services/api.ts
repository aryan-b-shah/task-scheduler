import axios from 'axios';
import type {
  Job,
  JobCreate,
  JobListResponse,
  Schedule,
  ScheduleCreate,
  ScheduleListResponse,
  ScheduleUpdate,
} from '../types';

// Use relative path for nginx proxy in production, or absolute URL if specified
const API_BASE_URL = import.meta.env.VITE_API_URL || '/api';
const API_KEY = import.meta.env.VITE_API_KEY || 'devapikey';

const apiClient = axios.create({
  baseURL: `${API_BASE_URL}/v1`,
  headers: {
    'X-API-Key': API_KEY,
    'Content-Type': 'application/json',
  },
});

export const jobsApi = {
  list: async (params?: {
    status?: string;
    type?: string;
    tag?: string;
    limit?: number;
    offset?: number;
  }): Promise<JobListResponse> => {
    const response = await apiClient.get<JobListResponse>('/jobs', { params });
    return response.data;
  },

  get: async (jobId: string): Promise<Job> => {
    const response = await apiClient.get<Job>(`/jobs/${jobId}`);
    return response.data;
  },

  create: async (job: JobCreate, idempotencyKey?: string): Promise<Job> => {
    const headers = idempotencyKey ? { 'Idempotency-Key': idempotencyKey } : {};
    const response = await apiClient.post<Job>('/jobs', job, { headers });
    return response.data;
  },

  cancel: async (jobId: string): Promise<Job> => {
    const response = await apiClient.post<Job>(`/jobs/${jobId}/cancel`);
    return response.data;
  },
};

export const schedulesApi = {
  list: async (params?: {
    enabled?: boolean;
    limit?: number;
    offset?: number;
  }): Promise<ScheduleListResponse> => {
    const response = await apiClient.get<ScheduleListResponse>('/schedules', { params });
    return response.data;
  },

  get: async (scheduleId: string): Promise<Schedule> => {
    const response = await apiClient.get<Schedule>(`/schedules/${scheduleId}`);
    return response.data;
  },

  create: async (schedule: ScheduleCreate): Promise<Schedule> => {
    const response = await apiClient.post<Schedule>('/schedules', schedule);
    return response.data;
  },

  update: async (scheduleId: string, schedule: ScheduleUpdate): Promise<Schedule> => {
    const response = await apiClient.patch<Schedule>(`/schedules/${scheduleId}`, schedule);
    return response.data;
  },

  delete: async (scheduleId: string): Promise<void> => {
    await apiClient.delete(`/schedules/${scheduleId}`);
  },
};

export const healthApi = {
  live: async (): Promise<{ status: string; timestamp: string; checks: Record<string, string> }> => {
    const response = await apiClient.get('/health/live');
    return response.data;
  },
};

