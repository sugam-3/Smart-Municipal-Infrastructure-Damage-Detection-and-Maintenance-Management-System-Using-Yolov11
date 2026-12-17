import { api } from './client';
import type { EngineerDashboard } from './types';

export async function getEngineerDashboard(): Promise<EngineerDashboard> {
  const response = await api.get<{ data: EngineerDashboard }>('/dashboard/engineer');
  return response.data.data;
}
