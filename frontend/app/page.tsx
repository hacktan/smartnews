import type { Metadata } from "next";
import { api } from "@/lib/api";
import { font } from "@/lib/editorial";
import { frontPage } from "@/lib/front";
import { ClaimSpotlight, Headlines } from "@/components/front/Headlines";
import Archive from "@/components/front/Archive";
import "@/components/reader/reader.css";
import "@/components/front/front.css";

// Keep a rendered edition available when the free API instance is waking up.
export const revalidate = 180;
export const metadata: Metadata = {
  title: { absolute: "SmartNews — Top stories, sources and claim reviews" },
  description: "Read the top stories by impact, compare the publishers behind them and check the evidence for individual claims.",
};

export default async function HomePage() {
  const [home, reviews, clusters, blindSpots, narratives] = await Promise.all([
    api.home(),
    api.reviews().catch(() => []),
    api.clusters().catch(() => []),
    api.blindSpots(8).then(r => r.items).catch(() => []),
    api.narratives(6).then(r => r.items).catch(() => []),
  ]);
  const page = frontPage(home);
  return (
    <div className={`news-front ${font.variable}`}>
      <Headlines ranked={page.ranked} edition={page.edition} reviews={reviews} />
      <ClaimSpotlight reviews={reviews} />
      <Archive page={page} topics={home.trending_topics ?? []} clusters={clusters}
        blindSpots={blindSpots} narratives={narratives} />
    </div>
  );
}
