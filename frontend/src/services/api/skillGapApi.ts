import { apiRequest } from './client';
import type { SkillGap } from '../../types/api';

export interface SkillGapResult {
  target_career_id: string;
  target_career_title: string;
  student_skills: Record<string, string>;
  gaps: SkillGap[];
  priority_gaps: string[];
  summary: {
    total_skills: number;
    skills_with_gaps: number;
    skills_met: number;
    skills_unknown: number;
    weighted_gap: number;
    average_gap_severity: string;
  };
}

export const skillGapApi = {
  analyze: (targetCareerId: string) =>
    apiRequest<SkillGapResult>('/api/v1/skill-gaps/analyze', { method: 'POST', body: { target_career_id: targetCareerId } }),
};
