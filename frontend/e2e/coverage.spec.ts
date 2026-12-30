import { expect, test } from "@playwright/test";

const base = process.env.FRONTEND_BASE_URL?.replace(/\/$/, "") ?? "";
test.skip(!/^http:\/\/(127\.0\.0\.1|localhost)(:\d+)?$/.test(base), "Local edition fixtures only.");

test.beforeEach(async ({ page }) => {
  await page.route("**/*", route => ["127.0.0.1", "localhost"].includes(new URL(route.request().url()).hostname)
    ? route.continue() : route.abort());
});

test("shared agency links to an attributed headline comparison", async ({ page }) => {
  await page.goto(base + "/coverage");
  const filters = page.getByRole("navigation", { name: "Filter by sourcing" });
  await filters.getByRole("link", { name: /Same agency/ }).click();
  await expect(page).toHaveURL(/filter=wire/);
  const links = page.locator("main ol a");
  await expect(links).toHaveCount(1);
  await links.first().click();
  await expect(page).toHaveURL(/#source-analysis/);
  const panel = page.locator("#source-analysis");
  await expect(page.locator("#coverage-title")).toBeInViewport();
  await expect(panel.getByText("Byline credit", { exact: false })).toHaveCount(2);
  await expect(panel.locator("mark")).toHaveText(["White House", "Trump effort"]);
  await expect(page.locator("#claim-review")).toContainText("Not checked");
  const disclosure = panel.getByText("Compare a SmartNews rewrite");
  await disclosure.focus();
  await page.keyboard.press("Enter");
  await expect(panel.getByText(/Which universities are covered/)).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
});

test("same claim, different checks for the app disclosure and code inspection", async ({ page }) => {
  await page.goto(base + "/article/claude-desktop-test-20261229#claim-review");
  const trail = page.locator("#claim-1").getByRole("link", { name: /Source trail/ });
  await trail.click();
  await expect(page.locator("#coverage-title")).toBeInViewport();
  const panel = page.locator("#source-analysis");
  await expect(panel).toContainText("Mixed sourcing");
  await expect(panel).toContainText("Code inspection");
  await expect(panel.locator("mark")).toHaveCount(2);
  await panel.getByText("How we assess framing").click();
  await expect(panel.getByText(/political leaning/)).toBeVisible();
  await panel.getByRole("link", { name: /All comparisons/ }).click();
  await expect(page.getByRole("heading", { name: "Sources & framing", level: 1 })).toBeVisible();
});

test("relay credits and single publisher examples preserve the original claims", async ({ page }) => {
  await page.goto(base + "/story/569f1b849ec55df364e45a62d8c88c30");
  await page.getByRole("link", { name: /Compare sources/ }).click();
  await expect(page.locator("#source-analysis blockquote")).toContainText("The New York Times reported today");
  await expect(page.locator("#claim-1")).toContainText("Unverified");
  await page.goto(base + "/story/b039b5aadbf67da095512edcc39165f2#source-analysis");
  await expect(page.locator("#source-analysis")).toContainText("2 feed entries · 1 unique link");
  await expect(page.locator("#source-analysis mark")).toHaveCount(1);
});

test("unreviewed headlines get wording cues only", async ({ page }) => {
  await page.goto(base + "/article/992c15cdc864e1ebea3ea484525abbf3");
  const panel = page.locator("#source-analysis");
  await expect(panel).toContainText("Automatic reading notes");
  await expect(panel).toContainText("Unnamed agencies");
  await expect(panel.getByText("Compare a SmartNews rewrite")).toHaveCount(0);
  await expect(panel).not.toContainText("independent confirmation");
});
