import { expect, test } from "@playwright/test";

/**
 * NOT RUN in the environment where this was written (no browser could be downloaded).
 * Public-page checks need only `next start`. Signed-in checks need the backend, Postgres and Redis
 * running locally with EMAIL_BACKEND=console and these env vars: E2E_EMAIL, E2E_PASSWORD (a verified account).
 */
test("landing page loads and explains the product", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  await expect(page.getByRole("link", { name: "Cookies" })).toBeVisible();
});

test("cookie banner: reject optional is one click and the choice persists", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Reject optional" }).click();
  await expect(page.getByRole("button", { name: "Accept all" })).toHaveCount(0);
  await page.reload();
  await expect(page.getByRole("button", { name: "Reject optional" })).toHaveCount(0);
  expect(await page.evaluate(() => JSON.parse(localStorage.getItem("kobiq_consent") ?? "null")?.functional)).toBe(false);
});

test("signed-out visitors are sent to sign in", async ({ page }) => {
  await page.goto("/app/pay");
  await expect(page).toHaveURL(/\/login/);
});

test.describe("signed in", () => {
  test.skip(!process.env.E2E_EMAIL, "needs E2E_EMAIL / E2E_PASSWORD and a running backend");
  test.beforeEach(async ({ page }) => {
    await page.goto("/login");
    await page.getByLabel("Email").fill(process.env.E2E_EMAIL!);
    await page.getByLabel("Password").fill(process.env.E2E_PASSWORD!);
    await page.getByRole("button", { name: /sign in/i }).click();
    await expect(page).toHaveURL(/\/app/);
  });
  for (const [name, path] of [["Home", "/app"], ["Twin", "/app/twin"], ["Protect", "/app/protect"], ["Opportunities", "/app/opportunities"], ["Activity", "/app/activity"], ["Savings", "/app/plans"], ["Pay", "/app/pay"]] as const) {
    test(`${name} renders without a page error`, async ({ page }) => {
      const errors: string[] = [];
      page.on("pageerror", (e) => errors.push(e.message));
      await page.goto(path);
      await expect(page.getByRole("main")).toBeVisible();
      expect(errors).toEqual([]);
    });
  }
  test("no horizontal overflow at 360px", async ({ page }) => {
    await page.setViewportSize({ width: 360, height: 780 });
    for (const p of ["/app", "/app/money", "/app/pay"]) {
      await page.goto(p);
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
    }
  });
});
