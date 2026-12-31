import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { CareerCoachPage } from '../pages/CoachLabSettingsPages';

function jsonResponse(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });
}

describe('CareerCoachPage formatting', () => {
  it('renders clean bullets and a distinct Sources section without technical metadata', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string) => {
        const u = String(url);
        if (u.includes('/api/v1/ai-coach/chat')) {
          return jsonResponse(200, {
            response:
              'Based on the knowledge base:\n\n- React requires intermediate proficiency; its prerequisites are html, css, javascript.\n- HTML covers page structure and forms.\n\nFrom your profile:\n\n- Confirmed skills: html',
            sources: [
              {
                document_id: 'doc-1',
                chunk_id: 'chunk-1',
                title: 'Full Stack Developer',
                source_type: 'seed_career',
                source_path: 'seed:careers/full-stack-developer',
                section: 'Required skills',
                category: 'career',
                version: '1',
                relevance_score: 0.42,
              },
            ],
            retrieval_status: 'ok',
            generation_mode: 'extractive',
            llm_provider: 'none',
            documents_retrieved: 1,
            confidence: 0.8,
          });
        }
        if (u.includes('/api/v1/careers')) return jsonResponse(200, { success: true, data: [], total: 0 });
        if (u.includes('/api/v1/auth/refresh')) {
          return jsonResponse(401, { success: false, error: { code: 'ERR_UNAUTHORIZED', message: 'no session' } });
        }
        return jsonResponse(200, { success: true, data: {} });
      }),
    );

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const user = userEvent.setup();
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <CareerCoachPage />
        </MemoryRouter>
      </QueryClientProvider>,
    );

    await user.click(screen.getByRole('button', { name: /what skills should i learn next\?/i }));

    expect(await screen.findByText(/React requires intermediate proficiency/i)).toBeInTheDocument();
    expect(screen.getByText(/From your profile:/i)).toBeInTheDocument();
    // Sources are visually separate and carry no relevance score.
    expect(screen.getByText('Sources')).toBeInTheDocument();
    expect(screen.getByText(/Full Stack Developer § Required skills/)).toBeInTheDocument();

    const text = document.body.textContent ?? '';
    for (const banned of ['retrieval: ok', 'generation: extractive', 'relevance 0.42', 'source chunk', 'seed:careers']) {
      expect(text).not.toContain(banned);
    }
  });
});
