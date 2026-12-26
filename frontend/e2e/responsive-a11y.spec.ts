import { expect, test } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { registerViaUi } from './helpers';

async function expectNoCriticalAxe(page: import('@playwright/test').Page) {
  const results = await new AxeBuilder({ page }).analyze();
  const critical = results.violations.filter((v) => v.impact === 'critical' || v.impact === 'serious');
  expect(critical, JSON.stringify(critical.map((v) => v.id))).toEqual([]);
}

test.describe('responsive layout', () => {
  test('mobile: sidebar hidden behind drawer toggle, drawer opens', async ({ browser }) => {
    const ctx = await browser.newContext({ viewport: { width: 390, height: 844 } });
    const page = await ctx.newPage();
    await registerViaUi(page, 'Mobile Tester');
    await page.goto('/dashboard');
    await expect(page.getByRole('button', { name: /open navigation/i })).toBeVisible();
    await page.getByRole('button', { name: /open navigation/i }).click();
    await expect(page.getByRole('navigation', { name: /primary/i }).first()).toBeVisible();
    await ctx.close();
  });

  test('tablet 768: content scrolls without horizontal overflow on dashboard', async ({ browser }) => {
    const ctx = await browser.newContext({ viewport: { width: 768, height: 1024 } });
    const page = await ctx.newPage();
    await registerViaUi(page, 'Tablet Tester');
    await page.goto('/dashboard');
    await expect(page.getByText(/completed tasks/i).first()).toBeVisible();
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1);
    expect(overflow).toBe(true);
    await ctx.close();
  });

  test('desktop 1440: fixed sidebar visible with nav labels', async ({ page }) => {
    await registerViaUi(page, 'Desktop Tester');
    await page.goto('/dashboard');
    await expect(page.getByRole('link', { name: /learning roadmap/i })).toBeVisible();
    await expect(page.getByRole('link', { name: /ai lab/i })).toBeVisible();
  });
});

test.describe('accessibility (axe)', () => {
  test('login page has no critical/serious axe violations', async ({ page }) => {
    await page.goto('/login');
    await expectNoCriticalAxe(page);
  });

  test('dashboard has no critical/serious axe violations', async ({ page }) => {
    await registerViaUi(page, 'A11y Tester');
    await page.goto('/dashboard');
    await expect(page.getByText(/completed tasks/i).first()).toBeVisible();
    await expectNoCriticalAxe(page);
  });

  test('keyboard: login form fields are reachable and focusable', async ({ page }) => {
    await page.goto('/login');
    await page.keyboard.press('Tab');
    const focused = await page.evaluate(() => document.activeElement?.tagName);
    expect(['INPUT', 'BUTTON', 'A']).toContain(focused);
    await page.getByLabel(/email/i).focus();
    await page.keyboard.type('keyboard@example.com');
    await expect(page.getByLabel(/email/i)).toHaveValue('keyboard@example.com');
  });
});
