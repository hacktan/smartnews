import Reader from "@/components/reader/Reader";
import { api, NotFoundError } from "@/lib/api";
import type { CompiledStoryDetail } from "@/lib/types";
import { notFound } from "next/navigation";
import type { Metadata } from "next";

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
    const story = await api.compiledStory(id);
    return {
      title: story.compiled_title ?? "Story",
      description: story.compiled_summary?.slice(0, 180) || "Compare the original reports and review claim evidence.",
    };
  } catch {
    return { title: "Story" };
  }
}

export default async function StoryDetailPage({ params }: Props) {
  const { id } = await params;
  let story: CompiledStoryDetail;
  try {
    story = await api.compiledStory(id);
  } catch (e) {
    if (e instanceof NotFoundError) notFound();
    throw e;
  }

  return <Reader story={story} />;
}
