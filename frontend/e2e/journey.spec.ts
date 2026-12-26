import { expect, test } from '@playwright/test';
import { registerViaUi } from './helpers';

test.describe('principal student journey', () => {
  test('register → profile → recommendations → gaps → roadmap → assessment → analytics → coach → lab', async ({ page }) => {
    const creds = await registerViaUi(page, 'Journey Student');
    expect(creds.email).toContain('@example.com');

    // --- Onboarding: set skills + target + hours, save & continue
    await page.getByLabel(/proficiency for python/i).selectOption('intermediate');
    await page.getByLabel(/proficiency for sql/i).selectOption('intermediate');
    await page.getByLabel(/proficiency for statistics/i).selectOption('advanced');
    await page.getByLabel(/available learning hours/i).fill('10');
    await page.getByLabel(/target career/i).selectOption('data-analyst');
    await page.getByRole('button', { name: /save & continue/i }).click();
    await page.waitForURL(/recommendations/, { timeout: 30_000 });

    // --- Recommendations (backend-scored)
    await page.getByRole('button', { name: /generate recommendations/i }).click();
    await expect(page.getByText(/data analyst/i).first()).toBeVisible({ timeout: 30_000 });
    await expect(page.getByText(/compatibility/i).first()).toBeVisible();
    await page.getByRole('button', { name: /why was this career recommended/i }).first().click();
    await expect(page.getByText(/skill readiness/i).first()).toBeVisible();

    // --- Skill gaps
    await page.goto('/skill-gaps');
    await expect(page.getByText(/skill comparison/i)).toBeVisible({ timeout: 30_000 });
    await expect(page.getByText(/python/i).first()).toBeVisible();

    // --- Roadmap: generate and see phases/schedule, complete first available task
    await page.goto('/roadmap');
    await page.getByRole('button', { name: /generate roadmap/i }).click();
    await expect(page.getByText(/phases & milestones/i)).toBeVisible({ timeout: 30_000 });
    await expect(page.getByText(/weekly schedule/i)).toBeVisible();
    const firstCheckbox = page.getByRole('checkbox').first();
    const wasChecked = await firstCheckbox.isChecked();
    await firstCheckbox.click();
    await expect(firstCheckbox).toBeChecked({ checked: !wasChecked, timeout: 15_000 });

    // --- Assessment: answer all, submit, see observed score
    await page.goto('/placement');
    await page.getByRole('button', { name: /begin assessment/i }).click();
    await expect(page.getByText(/question 1 of/i)).toBeVisible({ timeout: 30_000 });
    const submit = page.getByRole('button', { name: /submit assessment/i });
    await expect(submit).toBeDisabled();
    // Answer questions until submit enables (backend bank: 3 questions).
    for (let i = 0; i < 5; i++) {
      if (await submit.isEnabled()) break;
      const firstRadio = page.getByRole('radio').first();
      if (await firstRadio.count()) await firstRadio.click();
      const next = page.getByRole('button', { name: /^next$/i });
      if (await next.isEnabled().catch(() => false)) await next.click();
    }
    await submit.click();
    await page.getByRole('button', { name: /^submit for scoring$/i }).click();
    await expect(page.getByText(/observed score/i)).toBeVisible({ timeout: 30_000 });
    await expect(page.getByText(/estimated mastery/i)).toBeVisible();

    // --- Analytics
    await page.goto('/analytics');
    await expect(page.getByRole('heading', { name: /progress analytics/i }).last()).toBeVisible({ timeout: 30_000 });
    await expect(page.getByText(/completed tasks/i).first()).toBeVisible();

    // --- AI Coach
    await page.goto('/coach');
    await page.getByRole('button', { name: /what skills should i learn next/i }).click();
    await expect(page.locator('[role="log"]')).toContainText(/skill/i, { timeout: 30_000 });

    // --- AI Lab BFS (live backend)
    await page.goto('/ai-lab');
    await page.getByRole('button', { name: /run bfs/i }).click();
    await expect(page.getByText(/goal reached: true/i)).toBeVisible({ timeout: 30_000 });
  });

  test('career discovery search + details', async ({ page }) => {
    await registerViaUi(page, 'Discovery Tester');
    await page.goto('/careers');
    await page.getByLabel(/search careers/i).fill('data');
    await expect(page.getByText(/data analyst/i).first()).toBeVisible({ timeout: 30_000 });
    await page.getByRole('button', { name: /view details/i }).first().click();
    await expect(page.getByText(/required skills/i)).toBeVisible();
  });
});
