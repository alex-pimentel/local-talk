import { test, expect } from "@playwright/test";

test.describe("Responsive layout", () => {
  test("page loads and shows header", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByText("Local Talk")).toBeVisible();
  });

  test("shows empty state when no messages", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByText("Ask anything")).toBeVisible();
  });

  test("sidebar is present on desktop", async ({ page }) => {
    test.skip(page.viewportSize()?.width ?? 0 < 768, "desktop-only");
    await page.goto("/");
    await expect(page.getByText("+ New Chat")).toBeVisible();
  });

  test("input area contains live voice button", async ({ page }) => {
    await page.goto("/");
    const voiceBtn = page.locator('button[aria-label="Start live voice chat"]');
    await expect(voiceBtn).toBeVisible();
  });

  test("settings bar shows model and voice selectors", async ({ page }) => {
    await page.goto("/");
    await expect(page.locator("select[aria-label='Select LLM model']")).toBeVisible();
    await expect(page.locator("select[aria-label='Select TTS voice']")).toBeVisible();
  });

  test("autoplay toggle exists and toggles", async ({ page }) => {
    await page.goto("/");
    const checkbox = page.locator('input[type="checkbox"]');
    await expect(checkbox).toBeVisible();
    await expect(checkbox).toBeChecked();
    await checkbox.uncheck();
    await expect(checkbox).not.toBeChecked();
  });

  test("empty state shows drop hint", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByText(/drag & drop files/i)).toBeVisible();
  });
});
