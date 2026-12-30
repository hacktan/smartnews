import { expect, test } from "@playwright/test";

const base = process.env.FRONTEND_BASE_URL?.replace(/\/$/, "") ?? "";
const local = /^http:\/\/(127\.0\.0\.1|localhost)(:\d+)?$/.test(base);
test.skip(!local, "Edition fixtures belong to the local Mac preview.");

test.beforeEach(async ({ page }) => {
  await page.route("**/*", route => {
    const host = new URL(route.request().url()).hostname;
    return ["127.0.0.1", "localhost"].includes(host) ? route.continue() : route.abort();
  });
});

test("read a reviewed digest from a home card", async ({ page }) => {
  await page.goto(base);
  const link = page.locator('main a[href="/article/house-ai-hearing-20261229#claim-review"]').first();
  await expect(link).toContainText("3 claims reviewed");
  await link.click();
  await expect(page.locator("#review-heading")).toBeInViewport();
  await expect(page.locator("#claim-review h3")).toHaveCount(3);
  await expect(page.locator("#claim-3")).toContainText("Unverified");
});

test("filter the review index and compare the archived sources", async ({ page }) => {
  await page.goto(base + "/reviews");
  const filters = page.getByRole("navigation", { name: "Filter claim reviews" });
  await filters.getByRole("link", { name: /Reports conflict/ }).click();
  await expect(page).toHaveURL(/filter=conflicts/);
  const links = page.locator("main ol a");
  await expect(links.filter({ hasText: "The astronauts removed the failed pump" })).toHaveAttribute(
    "href", "/story/station-cooling-restored-20261229#claim-2"
  );
  await links.filter({ hasText: "Ibrahim Traoré took power" }).click();
  await expect(page).toHaveURL(/\/story\/.+#claim-1/);
  const claim = page.locator("#claim-1");
  await expect(claim).toBeInViewport({ ratio: 0.6 });
  await expect(claim).toContainText("Contradicted");
  await expect(claim).toContainText("September 30, 2022");
  await expect(claim.locator("blockquote")).toHaveCount(2);
  await expect(claim.getByRole("link", { name: "BBC", exact: true })).toHaveAttribute("href", /bbc.com/);
  await expect(claim.getByRole("link", { name: /European Parliament/ })).toHaveAttribute("href", /europarl.europa.eu/);
  await expect(page.locator("main")).not.toContainText("Model confidence");
  await page.getByText("How we check claims").click();
  await expect(page.getByText(/Two outlets can repeat one account/)).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
});

test("jump from a science headline to the original study", async ({ page }) => {
  await page.goto(base + "/article/3bc28cb2116e9a29dd2bd8f00e105ca6");
  await page.getByRole("link", { name: /2 claims reviewed/ }).click();
  await expect(page).toHaveURL(/#claim-review/);
  const panel = page.locator("#claim-review");
  await expect(panel.getByRole("heading", { name: "Claim review" })).toBeInViewport();
  await expect(panel.locator("#claim-1")).toContainText("Needs context");
  await expect(panel.locator("#claim-2")).toContainText("Supported");
  await expect(panel.getByRole("link", { name: /Caffeine and motor inhibition/ }).first())
    .toHaveAttribute("href", "https://pubmed.ncbi.nlm.nih.gov/40809001/");
  await panel.getByText("What each source says").first().click();
  await expect(panel.getByText(/extends the finding to women/)).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
});

test("unreviewed articles keep their provisional status", async ({ page }) => {
  await page.goto(base + "/article/992c15cdc864e1ebea3ea484525abbf3");
  const panel = page.locator("#claim-review");
  await expect(panel).toContainText("Not checked");
  await expect(panel).not.toContainText("Supported");
  await panel.getByText(/awaiting review/).click();
  await expect(panel.getByText(/25% contained/)).toBeVisible();
});

test("the new edition links directly to the disputed repair date and its photo credit", async ({ page }) => {
  await page.goto(base);
  const items = page.locator("main article[data-rank]");
  await expect(items).toHaveCount(6);
  await expect(items.locator("img")).toHaveCount(6);
  await expect(page.getByRole("region", { name: "Previous edition" }).locator("article")).toHaveCount(3);
  await page.getByRole("link", { name: /Did the astronauts remove the pump/ }).click();
  const claim = page.locator("#claim-2");
  await expect(claim).toBeInViewport();
  await expect(claim).toContainText("Reports conflict");
  await expect(claim).toContainText("December 27");
  await expect(claim).toContainText("Space.com");
  await expect(claim).toContainText("NASA");
  const caption = page.locator(".rd-image figcaption");
  await expect(caption).toContainText("NASA / Anil Menon");
  await expect(caption.locator("a")).toHaveCount(2);
  await page.getByRole("button", { name: "Enlarge image" }).click();
  await expect(page.getByRole("dialog").locator("img")).toHaveAttribute("src", "/photos/iss.webp");
  await page.keyboard.press("Escape");
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
});
