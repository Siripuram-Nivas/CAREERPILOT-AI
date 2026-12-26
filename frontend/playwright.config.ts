import { defineConfig, devices } from '@playwright/test';

/**
 * E2E against the REAL backend (uvicorn + configured MongoDB from
 * backend/.env). Tests create synthetic accounts with unique emails and
 * never touch existing records destructively.
 */
export default defineConfig({
  testDir: './e2e',
  timeout: 120_000,
  expect: { timeout: 15_000 },
  fullyParallel: false,
  workers: 1,
  reporter: [['list'], ['html', { outputFolder: 'playwright-report', open: 'never' }]],
  use: {
    baseURL: process.env.E2E_BASE_URL ?? 'http://localhost:5173',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
  },
  projects: [
    { name: 'chromium-desktop', use: { ...devices['Desktop Chrome'], viewport: { width: 1440, height: 900 } } },
  ],
  webServer: [
    {
      command: 'python -m uvicorn app.main:app --port 8000 --host 127.0.0.1',
      cwd: '../backend',
      url: 'http://127.0.0.1:8000/api/v1/health',
      reuseExistingServer: false,
      timeout: 180_000,
    },
    {
      command: 'npm run dev -- --port 5173 --host 127.0.0.1',
      url: 'http://localhost:5173',
      reuseExistingServer: false,
      timeout: 180_000,
      env: { VITE_API_BASE_URL: 'http://localhost:8000' },
    },
  ],
});
