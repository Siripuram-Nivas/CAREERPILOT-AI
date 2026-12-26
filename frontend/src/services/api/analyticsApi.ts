import { apiRequest } from './client';
import type { AnalyticsData } from '../../types/api';

const get = (section: string) => apiRequest<AnalyticsData>(`/api/v1/analytics/${section}`);

export const analyticsApi = {
  dashboard: () => get('dashboard'),
  skills: () => get('skills'),
  learning: () => get('learning'),
  assessments: () => get('assessments'),
  roadmap: () => get('roadmap'),
};
