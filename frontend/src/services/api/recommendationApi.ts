import { apiRequest } from './client';
import type { Recommendation, RecommendationData } from '../../types/api';

export interface RecommendationRequestBody {
  target_careers?: string[];
  target_preferences?: string[];
  available_hours_per_week?: number;
  weights?: { skill: number; preference: number; evidence: number };
}

export interface RecommendationHistoryItem {
  analysis_id: string;
  career_id: string;
  career_title: string;
  match_score: number;
  compatibility_score: number;
  skill_score?: number | null;
  score_breakdown?: Record<string, unknown> | null;
  top_priority_gaps: string[];
  matched_skills: string[];
  missing_skills: string[];
  algorithm_version: string;
  created_at?: string | null;
}

export const recommendationApi = {
  generate: (body: RecommendationRequestBody = {}) =>
    apiRequest<RecommendationData>('/api/v1/recommendations', { method: 'POST', body }),
  compatibility: (careerId: string) =>
    apiRequest<Recommendation>(`/api/v1/recommendations/${careerId}/compatibility`),
  history: () => apiRequest<RecommendationHistoryItem[]>('/api/v1/recommendations/history'),
};
