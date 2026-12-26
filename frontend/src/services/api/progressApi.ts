import { apiRequest } from './client';
import type { AnalyticsData } from '../../types/api';

export const progressApi = {
  list: () => apiRequest<AnalyticsData>('/api/v1/progress'),
  log: (body: { task_id: string; roadmap_id?: string; completion_status: string; completion_percentage?: number; notes?: string }) =>
    apiRequest('/api/v1/progress', { method: 'POST', body }),
};
