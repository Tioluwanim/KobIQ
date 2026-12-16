import { test, expect } from '@playwright/test';
for (const width of [375, 768, 1440]) {
  test(`Public navigation and protected routes at ${width}px`, async ({page}) => {
    await page.setViewportSize({width, height: 850});
    for (const path of ['/', '/login', '/register', '/reset', '/privacy', '/terms']) {
      await page.goto(path);
      await expect(page.locator('h1').first()).toBeVisible();
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    }
    await page.goto('/reset-password#token=example-for-routing-only');
    await expect(page.getByLabel('New password')).toBeVisible();
    await expect(page.getByLabel('Email')).toHaveCount(0);
    await expect(page).toHaveURL(/reset-password$/);
    for (const route of ['/app/pay','/onboarding']) {
      await page.goto(route);
      await expect(page).toHaveURL(/\/login\?/);
    }
  });
}
