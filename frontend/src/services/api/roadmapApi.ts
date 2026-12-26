import { apiRequest } from './client';
import type { Roadmap } from '../../types/api';

export const roadmapApi = {
  generate: (targetCareerId: string, availableHoursPerWeek?: number) =>
    apiRequest<Roadmap>('/api/v1/roadmaps/generate', {
      method: 'POST',
      body: { target_career_id: targetCareerId, available_hours_per_week: availableHoursPerWeek },
    }),
  current: () => apiRequest<Roadmap>('/api/v1/roadmaps/current'),
  get: (roadmapId: string) => apiRequest<Roadmap>(`/api/v1/roadmaps/${roadmapId}`),
  updateTask: (taskId: string, completionStatus: string) =>
    apiRequest(`/api/v1/roadmaps/tasks/${taskId}`, { method: 'PATCH', body: { completion_status: completionStatus } }),
  reschedule: (roadmapId: string, availableHoursPerWeek?: number) =>
    apiRequest<Roadmap>(`/api/v1/roadmaps/${roadmapId}/schedule`, {
      method: 'POST',
      body: { available_hours_per_week: availableHoursPerWeek },
    }),
};
