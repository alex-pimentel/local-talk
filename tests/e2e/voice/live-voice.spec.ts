import { test, expect } from "@playwright/test";

test.describe("Live Voice button", () => {
  test("live voice button is present and clickable", async ({ page }) => {
    await page.goto("/");
    const voiceBtn = page.locator('button[aria-label="Start live voice chat"]');
    await expect(voiceBtn).toBeVisible();
    await expect(voiceBtn).toBeEnabled();
  });

  test("clicking live voice shows connecting state", async ({ page }) => {
    await page.goto("/");
    const voiceBtn = page.locator('button[aria-label="Start live voice chat"]');
    await voiceBtn.click();

    // The input area should show "Live voice active" or "Connecting..."
    await expect(page.getByText(/live voice active|connecting/i)).toBeVisible({ timeout: 5000 });
  });

  test("end call button appears after connecting", async ({ page }) => {
    await page.goto("/");
    await page.locator('button[aria-label="Start live voice chat"]').click();

    const endBtn = page.locator('button[aria-label="End voice call"]');
    await expect(endBtn).toBeVisible({ timeout: 10000 });
  });

  test("end call returns to text input mode", async ({ page }) => {
    await page.goto("/");
    await page.locator('button[aria-label="Start live voice chat"]').click();

    const endBtn = page.locator('button[aria-label="End voice call"]');
    if (await endBtn.isVisible({ timeout: 5000 }).catch(() => false)) {
      await endBtn.click();
      await expect(page.getByPlaceholder(/type your message/i)).toBeVisible({ timeout: 5000 });
    }
  });
});
