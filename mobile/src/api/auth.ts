import { api } from './client';
import type { User } from './types';

export type LoginResult = { access_token: string; token_type: string; user: User };

export type RegisterInput = {
  full_name: string;
  email: string;
  password: string;
  phone?: string;
};

export async function login(email: string, password: string): Promise<LoginResult> {
  const response = await api.post<{ data: LoginResult }>('/auth/login', { email, password });
  return response.data.data;
}

export async function register(input: RegisterInput): Promise<User> {
  const response = await api.post<{ data: User }>('/auth/register', input);
  return response.data.data;
}

export async function getMe(): Promise<User> {
  const response = await api.get<{ data: User }>('/auth/me');
  return response.data.data;
}

export async function logout(): Promise<void> {
  await api.post('/auth/logout');
}
