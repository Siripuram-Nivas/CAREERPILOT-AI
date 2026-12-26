import { apiRequest } from './client';
import type { CareerDetail, CareerSummary, SkillSummary } from '../../types/api';

export const careerApi = {
  listCareers: () => apiRequest<CareerSummary[]>('/api/v1/careers', { auth: false }),
  getCareer: (careerId: string) => apiRequest<CareerDetail>(`/api/v1/careers/${careerId}`, { auth: false }),
  listSkills: () => apiRequest<SkillSummary[]>('/api/v1/skills', { auth: false }),
};
