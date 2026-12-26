import { apiRequest } from './client';

export interface CoachAnalyzeResult {
  analysis_id?: string;
  recommendations: Array<Record<string, unknown>>;
  matched_skills?: unknown;
  explanation?: string;
  algorithm_version?: string;
  [key: string]: unknown;
}

export interface ChatSource {
  document_id: string;
  chunk_id: string;
  title: string;
  source_type: string;
  source_path: string;
  section: string;
  category: string;
  version: string;
  relevance_score: number;
}

export interface ChatResponse {
  response: string;
  sources: ChatSource[];
  retrieval_status: string;
  generation_mode: string;
  llm_provider: string;
  documents_retrieved: number;
  confidence: number;
}

export const aiCoachApi = {
  chat: (message: string) =>
    apiRequest<ChatResponse>('/api/v1/ai-coach/chat', { method: 'POST', body: { message } }),
  analyze: (studentProfile: Record<string, unknown>, targetCareerId?: string) =>
    apiRequest<CoachAnalyzeResult>('/api/v1/ai-coach/analyze', {
      method: 'POST',
      body: { student_profile: studentProfile, target_career_id: targetCareerId ?? null },
      auth: false,
    }),
  skillGaps: (message: string, profile: Record<string, unknown>) =>
    apiRequest<{ response: string; sources: unknown[]; confidence: number }>('/api/v1/ai-coach/skill-gaps', {
      method: 'POST',
      body: { message, profile },
      auth: false,
    }),
};
