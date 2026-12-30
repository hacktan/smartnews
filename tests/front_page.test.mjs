import assert from "node:assert/strict";
import { test } from "node:test";
import { frontPage, printDate } from "../frontend/lib/front.ts";

function article(id, impact, day = 12) {
  return {
    entry_id: id, title: id, link: "https://example.org/" + id,
    is_digest: true, importance_score: impact,
    published_at: `2026-04-${day}T08:30:00Z`,
  };
}

test("the highest impact story leads any size of edition without mutating the response", () => {
  for (const n of [1, 2, 3, 5, 10]) {
    const top_stories = Array.from({ length: n }, (_, i) => article(String(i), (i + 1) / n));
    const { ranked, edition } = frontPage({ top_stories });
    assert.equal(ranked.length, n);
    assert.equal(ranked[0].importance_score, 1);
    assert.equal(edition, true);
    assert.equal(top_stories[0].entry_id, "0");
  }
});

test("use date and ID for ties, rank zero above missing or invalid values", () => {
  const { ranked } = frontPage({ top_stories: [
    article("zero", 0), article("missing", null), article("early", 0.9, 10),
    article("b", 0.9), article("a", 0.9), article("nan", NaN), article("out", 1.1),
  ] });
  assert.deepEqual(ranked.map(s => s.entry_id), ["a", "b", "early", "zero", "missing", "nan", "out"]);
});

test("an article appears once even with two IDs or multiple archive placements", () => {
  const lead = article("lead", 0.9);
  const picked = article("picked", 0.64);
  const brief = article("latest", null);
  const page = frontPage({
    top_stories: [lead, { ...lead, entry_id: "duplicate", importance_score: 0.1 }], low_hype_picks: [picked, lead],
    latest_briefs: [brief, picked], category_rows: { Science: [brief], World: [picked, article("unique", 0)] },
  });
  assert.deepEqual(page.ranked, [lead]);
  assert.deepEqual(page.picks, [picked]);
  assert.deepEqual(page.briefs, [brief]);
  assert.deepEqual(page.desks.map(d => d.articles[0].entry_id), ["unique"]);
});

test("briefs can fill an empty edition without acquiring the digest label", () => {
  const report = { ...article("published", 0.79), is_digest: false };
  const page = frontPage({ top_stories: [], latest_briefs: [report] });
  assert.deepEqual(page.ranked, [report]);
  assert.equal(page.edition, false);
  assert.deepEqual(frontPage({}).ranked, []);
  assert.equal(printDate("invalid"), "");
  assert.equal(printDate("2026-12-29", true), "Tuesday, December 29, 2026");
});

test("cached API requests use a deployment key without losing query parameters", async t => {
  const { api } = await import("../frontend/lib/api.ts");
  const original = process.env.VERCEL_DEPLOYMENT_ID;
  t.after(() => {
    if (original == null) delete process.env.VERCEL_DEPLOYMENT_ID;
    else process.env.VERCEL_DEPLOYMENT_ID = original;
  });
  const calls = [];
  t.mock.method(globalThis, "fetch", async url => {
    calls.push(new URL(url));
    return Response.json({});
  });
  for (const id of ["old", "new"]) {
    process.env.VERCEL_DEPLOYMENT_ID = id;
    await api.categoryFeed("sports", 2);
    await api.reviews();
  }
  await api.search("egg drop");
  delete process.env.VERCEL_DEPLOYMENT_ID;
  await api.coverage();
  assert.deepEqual(calls.map(url => url.searchParams.get("sn_build")), ["old", "old", "new", "new", null, null]);
  assert.equal(calls[2].searchParams.get("page"), "2");
  assert.equal(calls[4].searchParams.get("q"), "egg drop");
});
