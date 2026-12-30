import { photoMetadata } from "@/lib/editorial";
import Reader from "@/components/reader/Reader";
import { api, NotFoundError } from "@/lib/api";
import type { Metadata } from "next";
import { notFound } from "next/navigation";

// Render the current edition at build time, then refresh it in the background.
// Archive entries remain available on demand.
export const revalidate = 600;

export async function generateStaticParams() {
  const home = await api.home();
  return home.top_stories.filter(story => story.is_digest).map(story => ({ id: story.entry_id }));
}

interface Props {
  params: Promise<{ id: string }>;
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { id } = await params;
  try {
    const a = await api.article(id);
    const title = a.title;
    const description = a.ai_summary?.slice(0, 180) || `Sources, framing and evidence for ${a.title}`;
    return { title, description, ...photoMetadata(id, title, description) };
  } catch {
    return { title: "Article" };
  }
}

export default async function ArticlePage({ params }: Props) {
  const { id } = await params;

  let article;
  try {
    article = await api.article(id);
  } catch (err) {
    if (err instanceof NotFoundError) notFound();
    throw err;
  }

  return <Reader article={article} />;
}
