import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { describe, expect, it, vi } from 'vitest';
import { RoadmapTaskCard } from '../pages/SkillGapRoadmapPages';
import { PlacementPrepPage } from '../pages/PlacementAnalyticsPages';
import { AuthProvider } from '../context/AuthContext';
import { MemoryRouter } from 'react-router-dom';
import type { RoadmapTask } from '../types/api';

const baseTask: RoadmapTask = {
  task_id: 't2',
  title: 'React Basics',
  description: 'Components and hooks',
  required_skills: ['react'],
  estimated_duration: 10,
  estimated_hours: 10,
  prerequisite_task_ids: ['t1'],
  completion_status: 'not_started',
  task_kind: 'learning_task',
};

describe('RoadmapTaskCard', () => {
  it('shows blocked state when prerequisites are incomplete', () => {
    render(<RoadmapTaskCard task={baseTask} blocked onToggle={() => {}} toggling={false} />);
    expect(screen.getByText(/blocked by prerequisites/i)).toBeInTheDocument();
    expect(screen.getByText(/complete its prerequisites first/i)).toBeInTheDocument();
  });

  it('shows complete state and fires toggle', async () => {
    const onToggle = vi.fn();
    const user = userEvent.setup();
    render(<RoadmapTaskCard task={{ ...baseTask, completion_status: 'complete' }} blocked={false} onToggle={onToggle} toggling={false} />);
    expect(screen.getByText(/complete/i)).toBeInTheDocument();
    await user.click(screen.getByRole('checkbox'));
    expect(onToggle).toHaveBeenCalled();
  });
});

function jsonResponse(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });
}

describe('PlacementPrepPage answer secrecy', () => {
  it('renders questions without correct answers and disables submit until answered', async () => {
    const skills = [{ skill_id: 'python', name: 'Python', category: 'Programming', description: '', proficiency_levels: {}, prerequisite_skills: [], difficulty_weight: 8, is_demonstration_data: true }];
    const questions = [
      { question_id: 'python-q1', skill_id: 'python', topic: 'collections', prompt: 'Which syntax creates a list?', options: ['(1, 2)', '[1, 2]', '{1, 2}', '<1, 2>'], difficulty: 'beginner' },
      { question_id: 'python-q2', skill_id: 'python', topic: 'sequences', prompt: "What does len('career') return?", options: ['5', '6', '7', 'Error'], difficulty: 'beginner' },
    ];
    vi.stubGlobal('fetch', vi.fn(async (url: string) => {
      const u = String(url);
      if (u.includes('/api/v1/skills')) return jsonResponse(200, { success: true, data: skills, total: 1 });
      if (u.includes('/api/v1/assessments/questions')) return jsonResponse(200, { success: true, data: { skill_id: 'python', questions, total: 2 } });
      if (u.includes('/api/v1/assessments/history')) return jsonResponse(200, { success: true, data: [], total: 0 });
      if (u.includes('/api/v1/auth/refresh')) return jsonResponse(401, { success: false, error: { code: 'ERR_UNAUTHORIZED', message: 'no session' } });
      return jsonResponse(404, { success: false, error: { code: 'ERR_NOT_FOUND', message: 'nf' } });
    }));

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const user = userEvent.setup();
    render(
      <QueryClientProvider client={qc}>
        <AuthProvider>
          <MemoryRouter>
            <PlacementPrepPage />
          </MemoryRouter>
        </AuthProvider>
      </QueryClientProvider>,
    );

    await user.click(await screen.findByRole('button', { name: /begin assessment/i }));
    expect(await screen.findByText(/which syntax creates a list/i)).toBeInTheDocument();
    expect(document.body.textContent).not.toContain('correct_index');
    expect(document.body.textContent).not.toContain('explanation');
    // Submit stays disabled until every question is answered.
    expect(screen.getByRole('button', { name: /submit assessment/i })).toBeDisabled();
    await user.click(screen.getByText('[1, 2]'));
    await waitFor(() => expect(screen.getByRole('button', { name: /submit assessment/i })).toBeDisabled()); // q2 still open
  });
});
