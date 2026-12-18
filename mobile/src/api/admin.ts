import { api } from './client';
import type { AdminDashboard, AuditEntry, PageMeta, Role, User } from './types';

export async function getAdminDashboard(): Promise<AdminDashboard> {
  return (await api.get<{ data: AdminDashboard }>('/dashboard/admin')).data.data;
}

export type UserFilters = { account_status?: User['account_status']; q?: string };

export async function listUsers(filters: UserFilters, page: number): Promise<{ items: User[]; meta: PageMeta }> {
  const params: Record<string, string | number> = { page, per_page: 20 };
  if (filters.account_status) params.account_status = filters.account_status;
  if (filters.q) params.q = filters.q;
  const response = await api.get<{ data: User[]; meta: PageMeta }>('/users', { params });
  return { items: response.data.data, meta: response.data.meta };
}

export async function getUser(id: number): Promise<User> {
  return (await api.get<{ data: User }>(`/users/${id}`)).data.data;
}

/** Approving an account means sending its role together with account_status "active". */
export async function updateUser(id: number, changes: { role?: Role; account_status?: 'active' | 'disabled' }): Promise<User> {
  return (await api.put<{ data: User }>(`/users/${id}`, changes)).data.data;
}

export async function listAuditLogs(_filters: object, page: number): Promise<{ items: AuditEntry[]; meta: PageMeta }> {
  const response = await api.get<{ data: AuditEntry[]; meta: PageMeta }>('/audit-logs', { params: { page, per_page: 30 } });
  return { items: response.data.data, meta: response.data.meta };
}
