import { Platform } from 'react-native';

import { api } from './client';
import { appendPhoto, type PickedPhoto } from './inspections';
import type { MaintenanceDashboard, Officer, PageMeta, TaskDetail, TaskPriority, TaskStatus, TaskSummary } from './types';

export async function listTasks(
  filters: { status?: TaskStatus },
  page: number,
): Promise<{ items: TaskSummary[]; meta: PageMeta }> {
  const params: Record<string, string | number> = { page, per_page: 20 };
  if (filters.status) params.status = filters.status;
  const response = await api.get<{ data: TaskSummary[]; meta: PageMeta }>('/maintenance', { params });
  return { items: response.data.data, meta: response.data.meta };
}

export async function getTask(id: number): Promise<TaskDetail> {
  return (await api.get<{ data: TaskDetail }>(`/maintenance/${id}`)).data.data;
}

export type TaskInput = {
  priority?: TaskPriority;
  instructions?: string | null;
  due_date?: string | null;
  assigned_to?: number;
};

export async function createTask(inspectionId: number, input: TaskInput): Promise<TaskDetail> {
  const response = await api.post<{ data: TaskDetail }>('/maintenance', { inspection_id: inspectionId, ...input });
  return response.data.data;
}

export async function updateTask(id: number, input: TaskInput): Promise<TaskDetail> {
  return (await api.put<{ data: TaskDetail }>(`/maintenance/${id}`, input)).data.data;
}

export async function changeTaskStatus(
  id: number,
  status: 'in_progress' | 'completed' | 'cancelled',
  extra: { note?: string; repair_remarks?: string } = {},
): Promise<TaskDetail> {
  const response = await api.patch<{ data: TaskDetail }>(`/maintenance/${id}/status`, { status, ...extra });
  return response.data.data;
}

export async function addTaskPhoto(id: number, photo: PickedPhoto): Promise<TaskDetail> {
  const form = new FormData();
  await appendPhoto(form, photo);
  const response = await api.post<{ data: TaskDetail }>(`/maintenance/${id}/images`, form, {
    headers: Platform.OS === 'web' ? undefined : { 'Content-Type': 'multipart/form-data' },
    timeout: 60000,
  });
  return response.data.data;
}

export async function listOfficers(): Promise<Officer[]> {
  return (await api.get<{ data: Officer[] }>('/users/officers')).data.data;
}

export async function getMaintenanceDashboard(): Promise<MaintenanceDashboard> {
  return (await api.get<{ data: MaintenanceDashboard }>('/dashboard/maintenance')).data.data;
}
