import { apiRequest } from './client';
import type { AuthTokenData, MeData } from '../../types/api';

export interface RegisterPayload {
  full_name: string;
  email: string;
  password: string;
  confirm_password?: string;
  college?: string;
  education_level?: string;
  academic_branch?: string;
}

export const authApi = {
  register: (payload: RegisterPayload) =>
    apiRequest<AuthTokenData>('/api/v1/auth/register', { method: 'POST', body: payload, auth: false, retryOn401: false }),
  login: (email: string, password: string) =>
    apiRequest<AuthTokenData>('/api/v1/auth/login', { method: 'POST', body: { email, password }, auth: false, retryOn401: false }),
  // Refresh token travels ONLY in the HttpOnly cookie (never JS-readable).
  refresh: () =>
    apiRequest<AuthTokenData>('/api/v1/auth/refresh', { method: 'POST', auth: false, retryOn401: false, csrf: true }),
  me: () => apiRequest<MeData>('/api/v1/auth/me'),
  logout: () => apiRequest('/api/v1/auth/logout', { method: 'POST', body: {}, csrf: true }),
};
