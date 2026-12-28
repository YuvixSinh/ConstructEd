import { expect, test, type Page } from "@playwright/test";
import { mkdir } from "node:fs/promises";

async function captureReviewImage(page: Page, name: string) {
  if (!process.env.TEACHBACK_CAPTURE_SCREENSHOTS) return;
  await mkdir(".local/screenshots", { recursive: true });
  await page.screenshot({ path: `.local/screenshots/${name}.png`, fullPage: true });
}

async function startSession(page: Page): Promise<string> {
  await page.goto("/");
  await page.getByRole("link", { name: "Start teaching" }).click();
  await expect(page).toHaveURL(/\/topics/);
  await page.getByRole("button", { name: "Start session" }).click();
  await page.waitForURL(/\/learn\/[a-z0-9-]+/);
  return new URL(page.url()).pathname.split("/").at(-1)!;
}

test("teach, inspect evidence, and review a private check", async ({ page, request }) => {
  let sessionId: string | undefined;
  try {
    if (process.env.TEACHBACK_CAPTURE_SCREENSHOTS) {
      await page.goto("/");
      await expect(page.getByRole("link", { name: "Start teaching" })).toBeVisible();
      await captureReviewImage(page, "home");
    }
    sessionId = await startSession(page);
    const explanation = "Light provides energy for photosynthesis.";
    await page.getByLabel("Your explanation").fill(explanation);
    await page.getByRole("button", { name: "Send explanation" }).click();
    await expect(page.getByText(explanation, { exact: true })).toBeVisible();

    await page.getByRole("button", { name: "Tree", exact: true }).click();
    await expect(page.getByText("Learning Tree", { exact: true })).toBeVisible();
    await page.getByRole("button", { name: "Map", exact: true }).click();
    await expect(page.getByText("Concept Map", { exact: true })).toBeVisible();

    const demonstratedLink = page.getByRole("button", {
      name: /Light energy.*supplies energy to.*Photosynthesis.*Demonstrated/i,
    });
    await expect(demonstratedLink).toBeVisible();
    await captureReviewImage(page, "workspace");
    await demonstratedLink.click();
    await expect(page.getByText(explanation, { exact: true }).last()).toBeVisible();
    await page.getByRole("button", { name: /Close evidence/i }).click();

    await page.getByRole("link", { name: "End session" }).click();
    await expect(page).toHaveURL(new RegExp(`/session/${sessionId}/summary`));
    await page.getByRole("button", { name: /Run practice check/i }).click();
    await expect(page.getByRole("heading", { name: "Bot Knowledge Check" })).toBeVisible();
  } finally {
    if (sessionId) await request.delete(`/api/sessions/${sessionId}`);
  }
});

test("a saved session resumes after refresh and navigation", async ({ page, request }) => {
  let sessionId: string | undefined;
  try {
    sessionId = await startSession(page);
    const explanation = "Plants get food from soil.";
    await page.getByLabel("Your explanation").fill(explanation);
    await page.getByRole("button", { name: "Send explanation" }).click();
    await expect(page.getByText(explanation, { exact: true })).toBeVisible();
    await page.reload();
    await expect(page.getByText(explanation, { exact: true })).toBeVisible();
    await page.getByRole("link", { name: "Pause", exact: true }).click();
    await expect(page).toHaveURL(/\/sessions/);
    await page.locator(`a[href="/learn/${sessionId}"]`).click();
    await expect(page.getByText(explanation, { exact: true })).toBeVisible();
  } finally {
    if (sessionId) await request.delete(`/api/sessions/${sessionId}`);
  }
});

test("narrow viewport preserves the draft when changing views", async ({ page, request }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  let sessionId: string | undefined;
  try {
    sessionId = await startSession(page);
    const explanation = "Plants use light to make sugar.";
    await page.getByLabel("Your explanation").fill(explanation);
    await page.getByRole("button", { name: "Learning record", exact: true }).click();
    await expect(page.getByRole("heading", { name: "Learning record" })).toBeVisible();
    await page.getByRole("button", { name: "Conversation", exact: true }).click();
    await expect(page.getByLabel("Your explanation")).toHaveValue(explanation);
  } finally {
    if (sessionId) await request.delete(`/api/sessions/${sessionId}`);
  }
});

test("keyboard navigation and display preferences work after refresh", async ({ page }) => {
  await page.goto("/");
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: "Skip to content" })).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/#main-content$/);

  await page.getByRole("link", { name: "Settings", exact: true }).focus();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", { name: "Accessibility settings" })).toBeVisible();
  await page.getByLabel("Color theme").selectOption("dark");
  await page.getByLabel("Larger text").check();
  await page.getByRole("combobox", { name: "Motion", exact: true }).selectOption("reduced");
  await page.reload();
  await expect(page.getByLabel("Color theme")).toHaveValue("dark");
  await expect(page.getByLabel("Larger text")).toBeChecked();
  await expect(page.getByRole("combobox", { name: "Motion", exact: true })).toHaveValue("reduced");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.getByRole("button", { name: "Reset preferences" }).click();
  await expect(page.getByLabel("Color theme")).toHaveValue("system");
  await expect(page.getByLabel("Larger text")).not.toBeChecked();
});
