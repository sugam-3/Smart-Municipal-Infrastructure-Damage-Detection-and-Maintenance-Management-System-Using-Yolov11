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

export async function updateProfile(input: { full_name: string; phone: string | null }): Promise<User> {
  const response = await api.put<{ data: User }>('/auth/me', input);
  return response.data.data;
}

/** Changing the password ends every other session, so the server returns a fresh token. */
export async function changePassword(current_password: string, new_password: string): Promise<LoginResult> {
  const response = await api.put<{ data: LoginResult }>('/auth/password', { current_password, new_password });
  return response.data.data;
}
