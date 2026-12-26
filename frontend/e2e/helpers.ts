import type { Page } from '@playwright/test';

export function uniqueEmail(prefix = 'e2e'): string {
  return `${prefix}.${Date.now()}.${Math.floor(Math.random() * 1e9)}@example.com`;
}

/** Register through the UI; lands on onboarding. Returns credentials. */
export async function registerViaUi(page: Page, name = 'E2E Student') {
  const email = uniqueEmail();
  const password = 'SecurePass123';
  await page.goto('/register');
  await page.getByLabel(/full name/i).fill(name);
  await page.getByLabel(/email/i).fill(email);
  await page.getByLabel(/^password$/i).fill(password);
  await page.getByLabel(/confirm password/i).fill(password);
  await page.getByRole('button', { name: /create account/i }).click();
  await page.waitForURL(/onboarding/, { timeout: 30_000 });
  return { email, password, name };
}

export async function loginViaUi(page: Page, email: string, password: string) {
  await page.goto('/login');
  await page.getByLabel(/email/i).fill(email);
  await page.getByLabel(/^password$/i).fill(password);
  await page.getByRole('button', { name: /^log in$/i }).click();
  await page.waitForURL(/dashboard/, { timeout: 30_000 });
}
