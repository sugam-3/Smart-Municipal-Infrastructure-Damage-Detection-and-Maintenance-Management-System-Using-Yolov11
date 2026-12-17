import { api } from './client';

export type Health = {
  status: string;
  service: string;
  database: string;
};

export async function getHealth(): Promise<Health> {
  const response = await api.get<{ data: Health }>('/health');
  return response.data.data;
}
