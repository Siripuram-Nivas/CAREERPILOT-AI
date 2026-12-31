import { render, screen } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import LandingPage from '../pages/LandingPage';

function jsonResponse(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });
}

describe('LandingPage', () => {
  it('renders CareerPilot hero, live careers, FAQ and no sneaker-store copy', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string) => {
        if (String(url).includes('/api/v1/careers')) {
          return jsonResponse(200, {
            success: true,
            total: 1,
            data: [
              {
                career_id: 'data-analyst',
                title: 'Data Analyst',
                description: 'Turn raw data into decisions.',
                is_active: true,
                is_demonstration_data: true,
                required_skill_count: 6,
              },
            ],
          });
        }
        return jsonResponse(404, { success: false, error: { code: 'ERR_NOT_FOUND', message: 'nf' } });
      }),
    );

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <LandingPage />
        </MemoryRouter>
      </QueryClientProvider>,
    );

    expect(await screen.findByRole('heading', { level: 1 })).toHaveTextContent(/Your future\.Mapped with intelligence\./i);
    expect(await screen.findByRole('heading', { name: /data analyst/i })).toBeInTheDocument();
    expect(screen.getByText(/real-time job-market data\?/i)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /get started/i })).toHaveAttribute('href', '/dashboard');

    const text = document.body.textContent ?? '';
    for (const banned of ['STRADE', 'sneaker', 'wear-test', 'run club', 'Rotterdam']) {
      expect(text.toLowerCase()).not.toContain(banned.toLowerCase());
    }
  });
});
