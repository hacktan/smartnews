import type { Metadata } from "next";
import { api } from "@/lib/api";
import { covers, coverPath, font } from "@/lib/editorial";
import { frontPage } from "@/lib/front";
import { ClaimSpotlight, Headlines, PreviousEdition } from "@/components/front/Headlines";
import Archive from "@/components/front/Archive";
import "@/components/reader/reader.css";
import "@/components/front/front.css";

// Keep a rendered edition available when the free API instance is waking up.
export const revalidate = 180;
const site = process.env.NEXT_PUBLIC_SITE_URL ?? "https://frontend-chi-brown-98.vercel.app";

export async function generateMetadata(): Promise<Metadata> {
  const [lead] = frontPage(await api.home()).ranked;
  const [, alt] = covers[lead?.entry_id] ?? ["press", "A magnifying glass over a newspaper."];
  const title = "SmartNews — Top stories, sources and claim reviews";
  const description = "Read the top stories by impact, compare the publishers behind them and check the evidence for individual claims.";
  const image = new URL(`${coverPath(lead?.entry_id)}.webp`, site).href;
  return {
    title: { absolute: title },
    description,
    alternates: { canonical: site },
    openGraph: {
      type: "website", siteName: "SmartNews", url: site, title,
      description: lead ? `Lead story · ${lead.title}` : description,
      images: [{ url: image, alt }],
    },
    twitter: { card: "summary_large_image", title, description: lead?.title ?? description, images: [image] },
  };
}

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
      <PreviousEdition stories={home.previous_stories} reviews={reviews} />
      <Archive page={page} topics={home.trending_topics ?? []} clusters={clusters}
        blindSpots={blindSpots} narratives={narratives} />
    </div>
  );
}
