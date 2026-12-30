import Link from "next/link";
import type { ArticleCard, BlindSpotItem, HomeResponse, NarrativeArc, StoryCluster } from "@/lib/types";
import { categorySlug } from "@/lib/utils";
import { frontPage, printDate } from "@/lib/front";

function List({ items }: { items: ArticleCard[] }) {
  return items.map(story => (
    <Link className="fp-item" prefetch={false} key={story.entry_id} href={`/article/${story.entry_id}`}>
      <strong>{story.title}</strong>
      <span>{story.source_name}<time dateTime={story.publish_date ?? undefined}>{printDate(story.publish_date)}</time></span>
    </Link>
  ));
}

function Column({ items, title, caption }: { items: ArticleCard[]; title: string; caption: string }) {
  if (!items.length) return null;
  return (
    <div>
      <h3>{title}</h3>
      <p>{caption}</p>
      <List items={items.slice(0, 4)} />
      {items.length > 4 && (
        <details>
          <summary>More {title.toLowerCase()}</summary>
          <List items={items.slice(4)} />
        </details>
      )}
    </div>
  );
}

interface Props {
  page: ReturnType<typeof frontPage>;
  topics: HomeResponse["trending_topics"];
  clusters: StoryCluster[];
  blindSpots: BlindSpotItem[];
  narratives: NarrativeArc[];
}

export default function Archive({ page, topics, clusters, blindSpots, narratives }: Props) {
  const { picks, briefs, desks, edition } = page;
  const last = briefs[0]?.publish_date;
  const byTopic = narratives.filter(arc => (arc.hype_trend ?? 0) > 0.05).slice(0, 4);
  if (!(briefs.length || picks.length || topics.length || desks.length || clusters.length || blindSpots.length || byTopic.length)) return null;
  return (
    <section className="fp-archive">
      <div className="fp-heading">
        <h2>{edition ? "From the archive" : "More coverage"}</h2>
        {last && <span>Reports through {printDate(last)}</span>}
      </div>
      <div className="fp-columns">
        <Column items={briefs} title="Latest briefs" caption="In order of publication" />
        <Column items={picks} title="Low hype picks" caption="Hype scores below 30 out of 100" />
        {!!topics.length && (
          <div className="fp-topics">
            <h3>Popular topics</h3>
            <p>Number of articles</p>
            {topics.map(t =>
              <Link key={t.topic} prefetch={false} href={t.category === t.topic
                ? `/category/${categorySlug(t.topic)}` : `/search?q=${encodeURIComponent(t.topic)}`}>
                {t.topic} <span>{t.article_count}</span>
              </Link>
            )}
          </div>
        )}
      </div>
      {!!desks.length && <div className="fp-desks">
        {desks.map(({ name, articles }) =>
          <section key={name}>
            <h3><Link prefetch={false} href={`/category/${categorySlug(name)}`}>{name} <span aria-hidden="true">→</span></Link></h3>
            <List items={articles} />
          </section>
        )}
      </div>}
      {!!clusters.length && <section className="fp-links">
        <h3>Related reporting</h3>
        <div>{clusters.slice(0, 6).map(c =>
          <Link prefetch={false} key={c.cluster_id} href={`/clusters/${c.cluster_id}`}>
            {c.label ?? c.top_categories ?? "General coverage"} <span>{c.article_count} reports</span>
          </Link>
        )}</div>
      </section>}
      {!!blindSpots.length && <section className="fp-links">
        <h3>Coverage by a single publisher</h3>
        <div>{blindSpots.map(item =>
          <Link key={item.entity_name + item.entry_id} prefetch={false} href={`/article/${item.entry_id}`}>
            {item.title} <span>{item.source_name}</span>
          </Link>
        )}</div>
      </section>}
      {!!byTopic.length && <section className="fp-links">
        <h3><Link href="/narratives">Rising hype in coverage <span aria-hidden="true">→</span></Link></h3>
        <div>{byTopic.map(arc =>
          <Link key={arc.arc_id} prefetch={false} href={`/narratives/${arc.arc_id}`}>
            {arc.subtopic} <span>{arc.article_count} reports</span>
          </Link>
        )}</div>
      </section>}
    </section>
  );
}
