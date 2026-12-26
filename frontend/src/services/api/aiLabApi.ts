import { apiRequest } from './client';

const post = <T,>(path: string, body: unknown) =>
  apiRequest<T>(path, { method: 'POST', body, auth: false });

export const aiLabApi = {
  bfs: (initialState: string, goalState: string, graph: Record<string, string[]>) =>
    post<Record<string, unknown>>('/api/v1/ai-lab/bfs', { initial_state: initialState, goal_state: goalState, graph }),
  astar: (initialState: string, goalState: string, graph: Record<string, Array<[string, number]>>, heuristic?: Record<string, number>) =>
    post<Record<string, unknown>>('/api/v1/ai-lab/astar', { initial_state: initialState, goal_state: goalState, graph, heuristic }),
  minimax: (gameState: Record<string, unknown>) =>
    post<Record<string, unknown>>('/api/v1/ai-lab/minimax', { game_state: gameState }),
  bayesian: (priorMastery: string, assessmentPerformance: string) =>
    post<Record<string, unknown>>('/api/v1/ai-lab/bayesian', { prior_mastery: priorMastery, assessment_performance: assessmentPerformance }),
  plan: (initialState: Record<string, boolean>, goalState: Record<string, boolean>) =>
    post<Record<string, unknown>>('/api/v1/ai-lab/plan', { initial_state: initialState, goal_state: goalState }),
  classifierPredict: (features: Record<string, number>) =>
    post<Record<string, unknown>>('/api/v1/ai-lab/classifier/predict', { features }),
  inference: (facts: string[]) =>
    post<Record<string, unknown>>('/api/v1/ai-lab/inference', { facts }),
  knowledge: () => apiRequest<Record<string, unknown>>('/api/v1/ai-lab/knowledge', { auth: false }),
  knowledgeQuery: (body: { query_type: string; career_id?: string; skill_id?: string; student_profile?: Record<string, unknown> }) =>
    post<Record<string, unknown>>('/api/v1/ai-lab/knowledge/query', body),
  classifierTrain: () =>
    post<Record<string, unknown>>('/api/v1/ai-lab/classifier/train', {}),
};
