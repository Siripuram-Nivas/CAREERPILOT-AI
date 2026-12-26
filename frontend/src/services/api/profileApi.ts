import { apiRequest } from './client';
import type { Profile, ProfileCompletion } from '../../types/api';

export type ProfileUpdatePayload = Record<string, unknown>;

export const profileApi = {
  get: () => apiRequest<Profile>('/api/v1/profile'),
  update: (payload: ProfileUpdatePayload) =>
    apiRequest<Profile>('/api/v1/profile', { method: 'PUT', body: payload }),
  patch: (payload: ProfileUpdatePayload) =>
    apiRequest<Profile>('/api/v1/profile', { method: 'PATCH', body: payload }),
  completion: () => apiRequest<ProfileCompletion>('/api/v1/profile/completion'),
};
