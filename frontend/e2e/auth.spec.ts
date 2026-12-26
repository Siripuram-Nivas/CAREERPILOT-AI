import { expect, test } from '@playwright/test';
import { loginViaUi, registerViaUi } from './helpers';

test.describe('authentication', () => {
  test('protected route redirects to login when unauthenticated', async ({ page }) => {
    await page.goto('/dashboard');
    await page.waitForURL(/login/);
    await expect(page.getByText(/welcome back/i)).toBeVisible();
  });

  test('invalid login shows backend error', async ({ page }) => {
    await page.goto('/login');
    await page.getByLabel(/email/i).fill('nobody.special@example.com');
    await page.getByLabel(/^password$/i).fill('WrongPass123');
    await page.getByRole('button', { name: /^log in$/i }).click();
    await expect(page.getByText(/incorrect email or password/i)).toBeVisible();
  });

  test('registration reaches onboarding; duplicate email is rejected', async ({ page }) => {
    const creds = await registerViaUi(page, 'Dup Tester');
    // Logout from onboarding sidebar, then try registering the same email.
    await page.getByRole('button', { name: /logout/i }).click();
    await page.waitForURL(/login/);
    await page.goto('/register');
    await page.getByLabel(/full name/i).fill('Dup Tester');
    await page.getByLabel(/email/i).fill(creds.email);
    await page.getByLabel(/^password$/i).fill(creds.password);
    await page.getByLabel(/confirm password/i).fill(creds.password);
    await page.getByRole('button', { name: /create account/i }).click();
    await expect(page.getByText(/already exists/i)).toBeVisible();
  });

  test('refresh token is HttpOnly, rotates on reload, and is absent from JS storage', async ({ page }) => {
    const creds = await registerViaUi(page, 'Cookie Tester');
    await page.waitForURL(/onboarding/);
    // Go to dashboard via login round-trip would rotate; instead capture cookie now.
    const cookies1 = await page.context().cookies();
    const refresh1 = cookies1.find((c) => c.name === 'cp_refresh_token');
    expect(refresh1, 'refresh cookie present').toBeTruthy();
    expect(refresh1!.httpOnly).toBe(true);

    const storage = await page.evaluate(() => ({
      local: localStorage.getItem('cp_refresh_token'),
      session: sessionStorage.getItem('cp_refresh_token'),
      docCookieHasToken: document.cookie.includes('cp_refresh_token'),
    }));
    expect(storage.local).toBeNull();
    expect(storage.session).toBeNull();
    expect(storage.docCookieHasToken).toBe(false); // HttpOnly => invisible to JS

    // Reload triggers the cookie refresh exchange -> cookie rotates, still logged in.
    await page.reload();
    await page.waitForURL(/onboarding|dashboard/, { timeout: 30_000 });
    await expect(page.getByRole('button', { name: /logout/i })).toBeVisible({ timeout: 30_000 });
    const cookies2 = await page.context().cookies();
    const refresh2 = cookies2.find((c) => c.name === 'cp_refresh_token');
    expect(refresh2?.value).not.toBe(refresh1!.value);

    // Logout clears the session.
    await page.getByRole('button', { name: /logout/i }).click();
    await page.waitForURL(/login/);
    await expect(page.getByText(/welcome back/i)).toBeVisible();
    void creds;
  });

  test('valid login works after logout', async ({ page }) => {
    const creds = await registerViaUi(page, 'Relogin Tester');
    await page.getByRole('button', { name: /logout/i }).click();
    await page.waitForURL(/login/);
    await loginViaUi(page, creds.email, creds.password);
    await expect(page.getByText(/welcome back|overview|completed tasks/i).first()).toBeVisible();
  });
});
