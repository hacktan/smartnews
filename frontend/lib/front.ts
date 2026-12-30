import type { ArticleCard, HomeResponse } from "./types";

export function impact(story: ArticleCard) {
  const score = story.importance_score;
  return score != null && Number.isFinite(score) && score >= 0 && score <= 1 ? score : null;
}

function published(story: ArticleCard) {
  const when = Date.parse(story.published_at ?? story.publish_date ?? "");
  return Number.isFinite(when) ? when : -Infinity;
}

// Match the API order even when using the latest briefs during an edition gap.
// An explicit zero takes precedence over an unknown score.
export function frontPage(home: HomeResponse) {
  const used = new Set<string>();
  function distinct(stories: ArticleCard[], limit = Infinity) {
    const chosen: ArticleCard[] = [];
    for (const story of stories) {
      if (!story.title?.trim() || !story.entry_id || used.has(story.entry_id) || (story.link && used.has(story.link))) continue;
      used.add(story.entry_id);
      if (story.link) used.add(story.link);
      chosen.push(story);
      if (chosen.length === limit) break;
    }
    return chosen;
  }
  const top = home.top_stories?.filter(s => s.title?.trim() && s.entry_id);
  const candidates = top?.length ? top : (home.latest_briefs ?? []).slice(0, 6);
  const ranked = distinct(candidates.slice().sort((a, b) =>
    (impact(b) ?? -1) - (impact(a) ?? -1) ||
    published(b) - published(a) || a.entry_id.localeCompare(b.entry_id, "en")
  ));
  const edition = ranked.length > 0 && ranked.every(story => story.is_digest);
  const picks = distinct(home.low_hype_picks ?? []);
  const briefs = distinct(home.latest_briefs ?? []);
  const desks = Object.entries(home.category_rows ?? {})
    .map(([name, articles]) => ({ name, articles: distinct(articles, 3) }))
    .filter(desk => desk.articles.length);
  return { ranked, edition, picks, briefs, desks };
}

export function printDate(value?: string | null, long = false) {
  if (!value || !Number.isFinite(Date.parse(value))) return "";
  return new Date(value).toLocaleDateString("en-US", {
    weekday: long ? "long" : undefined, month: long ? "long" : "short",
    day: "numeric", year: "numeric", timeZone: "UTC",
  });
}
