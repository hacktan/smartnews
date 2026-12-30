import Image from "next/image";
import Link from "next/link";
import { covers, coverPath } from "@/lib/editorial";
import { impact, printDate } from "@/lib/front";
import { categorySlug } from "@/lib/utils";
import type { ArticleCard, ReviewPage } from "@/lib/types";
import { PublisherMark } from "../reader/Evidence";
import Icon from "../reader/Icon";
import { verdict } from "../ClaimReview";

function Artwork({ id, lead = false, thumbnail = false, compact = false }: { id: string; lead?: boolean; thumbnail?: boolean; compact?: boolean }) {
  const name = covers[id]?.[0] ?? "press";
  const path = coverPath(id);
  const width = lead ? 1152 : thumbnail ? 288 : 672;
  return (
    <picture className="fp-art" data-cover={name}>
      {lead && <source media="(max-width: 600px)" type="image/avif" srcSet={`${path}-small.avif`} />}
      {lead && <source media="(max-width: 600px)" srcSet={`${path}-small.webp`} />}
      {compact && <source media="(max-width: 680px)" srcSet={`${path}-thumb.webp`} />}
      <Image src={`${path}${lead ? "" : thumbnail ? "-thumb" : "-small"}.webp`} alt="" unoptimized
        width={width} height={width * 2 / 3}
        loading={lead ? "eager" : "lazy"} fetchPriority={lead ? "high" : "low"} />
    </picture>
  );
}

function EvidenceLinks({ story, review }: { story: ArticleCard; review?: ReviewPage }) {
  const path = `/article/${story.entry_id}`;
  const analysis = review?.review.analysis;
  const count = analysis?.publisher_count;
  const claims = story.reviewed_claims;
  return (
    <div className="fp-evidence">
      {count ? (
        <Link prefetch={false} href={`${path}#source-analysis`}>
          <span className="fp-press">{analysis.reports.slice(0, 3).map(report =>
            <PublisherMark key={report.url} name={report.name} />
          )}</span>
          {count} {count === 1 ? "publisher" : "publishers"}<span className="sr-only"> for {story.title}</span>
        </Link>
      ) : <span>{story.is_digest ? "SmartNews" : story.source_name}</span>}
      {!!claims && (
        <Link prefetch={false} href={`${path}#claim-review`}>
          <Icon name="review" size={16} />{claims} {claims === 1 ? "claim" : "claims"} reviewed
          <span className="sr-only"> for {story.title}</span>
        </Link>
      )}
    </div>
  );
}

function Feature({ story, reviews, rank }: { story: ArticleCard; reviews: ReviewPage[]; rank?: number }) {
  const lead = rank === 1;
  const hasArt = lead || (!!rank && !!covers[story.entry_id]);
  const score = impact(story);
  const review = reviews.find(r => r.page_id === story.entry_id && r.page_type === (story.is_digest ? "story" : "article"));
  const path = `/article/${story.entry_id}`;
  return (
    <article className={lead ? "fp-lead" : "fp-feature"} data-rank={rank}>
      {hasArt && (
        <Link className="fp-illustration" prefetch={false} href={path} tabIndex={-1} aria-hidden="true">
          <Artwork id={story.entry_id} lead={lead} compact={!!rank && rank > 1 && rank <= 3} />
        </Link>
      )}
      <div className="fp-story-text">
        <div className="fp-kicker">
          {story.category && <Link prefetch={false} href={`/category/${categorySlug(story.category)}`}>{story.category}</Link>}
          {score != null && <span>Impact {Math.round(score * 100)}<small>/100</small></span>}
          {!story.is_digest && <time dateTime={story.publish_date ?? undefined}>{printDate(story.publish_date)}</time>}
        </div>
        <h2 className={story.title.length > 90 ? "fp-long" : undefined}>
          <Link href={path} prefetch={false}>{story.title}</Link>
        </h2>
        {(lead || (!hasArt && rank && rank <= 3)) && story.summary_snippet && <p className="fp-deck">{story.summary_snippet}</p>}
        <EvidenceLinks story={story} review={review} />
      </div>
    </article>
  );
}

export function Headlines({ ranked, edition, reviews }: { ranked: ArticleCard[]; edition: boolean; reviews: ReviewPage[] }) {
  const [lead, ...others] = ranked;
  const date = edition && lead?.publish_date;
  const cover = lead && coverPath(lead.entry_id);
  const feature = (story: ArticleCard, index: number) =>
    <Feature key={story.entry_id} story={story} reviews={reviews} rank={index + 2} />;
  return (
    <section aria-labelledby="top-stories">
      {cover && <link rel="preload" as="image" media="(max-width: 600px)"
        href={`${cover}-small.avif`} type="image/avif" fetchPriority="high" />}
      <div className="fp-dateline">
        <h1 id="top-stories">Top stories</h1>
        {date && <time dateTime={date}>{printDate(date, true)}</time>}
        <details className="fp-method">
          <summary><Icon name="layers" size={16} />How we rank</summary>
          <p>We rank {edition ? "the latest edition" : "these stories"} by estimated impact, from 0 to 100.
            {" "}The {edition ? "editorial" : "AI"} score reflects how much a story could matter. The highest score gets the lead.
            Newer stories break ties. Open a claim review to see the evidence.</p>
        </details>
      </div>
      {lead ? (
        <div className={`fp-spread fp-count-${Math.min(ranked.length, 3)}`}>
          <Feature story={lead} reviews={reviews} rank={1} />
          {others.length > 0 && <div className="fp-side">{others.slice(0, 2).map(feature)}</div>}
        </div>
      ) : <p className="fp-status">No lead stories are available yet. <Link href="/stories">Browse stories</Link></p>}
      {others.length > 2 && <div className="fp-more">{others.slice(2).map((s, i) => feature(s, i + 2))}</div>}
    </section>
  );
}

// These prompts point to specific reviewed claims. Reuse the live assessment and link to its evidence.
const questions = [
  ["station-cooling-restored-20261229", "Did the astronauts remove the pump on December 26?", 2],
  ["sudan-food-aid-20261229", "Did 900,000 people lose aid in November alone?", 2],
  ["hydrogel-egg-drop-20261229", "Does ketchup thicken at higher shear rates?", 3],
  ["3bc28cb2116e9a29dd2bd8f00e105ca6", "Does coffee at night change how women take risks?", 1],
  ["569f1b849ec55df364e45a62d8c88c30", "Did banks need to buy Grok to work on the SpaceX IPO?", 1],
  ["fe6f61c3f1fb0e9f5274499ea5b2305c", "Did Ibrahim Traoré take power in Burkina Faso in 2023?", 1],
] as const;

export function ClaimSpotlight({ reviews }: { reviews: ReviewPage[] }) {
  const featured = questions.flatMap(([id, title, number]) => {
    const item = reviews.find(r => r.page_id === id);
    const claim = item?.review.claims[number - 1];
    if (!item || !claim) return [];
    return (
      <Link prefetch={false} key={id} href={`/${item.page_type}/${id}#claim-${number}`}>
        <Artwork id={id} thumbnail />
        <div>
          <span data-verdict={claim.assessment}>{verdict[claim.assessment][0]}</span>
          <h3>{title}</h3>
        </div>
      </Link>
    );
  });
  return featured.length > 0 ? (
    <section className="fp-checks">
      <div className="fp-heading">
        <h2><Icon name="review" size={23} />Claim reviews</h2>
        <Link href="/reviews" prefetch={false}>All reviews <span aria-hidden="true">→</span></Link>
      </div>
      <div>{featured.slice(0, 3)}</div>
    </section>
  ) : null;
}

export function PreviousEdition({ stories, reviews }: { stories?: ArticleCard[]; reviews: ReviewPage[] }) {
  if (!stories?.length) return null;
  return (
    <section className="fp-previous" aria-label="Previous edition">
      <div className="fp-heading">
        <h2>Previous edition</h2>
        <span>{printDate(stories[0].publish_date, true)}</span>
      </div>
      <div className="fp-more">
        {stories.map(story => <Feature key={story.entry_id} story={story} reviews={reviews} />)}
      </div>
    </section>
  );
}
