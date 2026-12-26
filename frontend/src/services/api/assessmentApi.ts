import { apiRequest } from './client';
import type { AssessmentQuestion, AssessmentRecord, AssessmentSubmitResult } from '../../types/api';

export interface QuestionsData { skill_id: string; questions: AssessmentQuestion[]; total: number }

export const assessmentApi = {
  questions: (skillId: string, count?: number, shuffle = false, seed?: number) => {
    const params = new URLSearchParams({ skill_id: skillId });
    if (count) params.set('count', String(count));
    if (shuffle) params.set('shuffle', 'true');
    if (seed !== undefined) params.set('seed', String(seed));
    return apiRequest<QuestionsData>(`/api/v1/assessments/questions?${params.toString()}`);
  },
  adaptive: (body: { skill_id: string; answers?: Array<{ question_id: string; selected_index: number }>; count?: number }) =>
    apiRequest('/api/v1/assessments/adaptive', { method: 'POST', body }),
  submit: (body: { skill_id: string; answers: Array<{ question_id: string; selected_index: number }>; update_profile?: boolean }) =>
    apiRequest<AssessmentSubmitResult>('/api/v1/assessments/submit', { method: 'POST', body }),
  history: () => apiRequest<AssessmentRecord[]>('/api/v1/assessments/history'),
};
