import Link from "next/link";
import { covers, coverPath, font } from "@/lib/editorial";
import { photos } from "@/lib/photos";
import type { ArticleDetail, CompiledStoryDetail, Entity } from "@/lib/types";
import { categorySlug } from "@/lib/utils";
import ClaimReviewPanel from "../ClaimReview";
import SourceAnalysisPanel from "../SourceAnalysis";
import ReadingBar from "./ReadingBar";
import LeadImage from "./LeadImage";
import Evidence, { PublisherMark } from "./Evidence";
import Icon, { WordmarkSymbol } from "./Icon";
import "./reader.css";

type Props = { article: ArticleDetail; story?: never } | { story: CompiledStoryDetail; article?: never };

function parseList(raw: string | null): unknown[] {
  try {
    const value = JSON.parse(raw ?? "[]");
    return Array.isArray(value) ? value : [];
  } catch {
    return [];
  }
}

function day(iso: string) {
  return new Date(iso).toLocaleDateString("en-US", {
    month: "short", day: "numeric", year: "numeric", timeZone: "UTC",
  });
}

function paragraphs(value?: string | null) {
  return (value ?? "").trim().split(/\n+/).map(s => s.trim()).filter(Boolean);
}

// Use complete sentences for the introduction and keep the remaining text in reading order.
function splitIntro(text: string) {
  if (text.length <= 265) return [text, ""];
  const ends = [...text.slice(0, 265).matchAll(/[.?!][”"]?\s+(?=[A-Z“])/g)];
  const end = ends.find(m => (m.index ?? 0) >= 92);
  if (!end || end.index == null) return ["", text];
  const at = end.index + end[0].length;
  return [text.slice(0, at).trim(), text.slice(at)];
}

function prepareText({ article, story }: Props, showContext: boolean) {
  const digest = !!story || !!article.is_digest;
  const summary = (story?.compiled_summary ?? article?.ai_summary ?? "").trim();
  const pending = /^(AI synthesis pending|AI full synthesis is pending)/.test(summary);
  const original = story?.compiled_body ?? article?.full_text;
  const body = /^This story has been matched across multiple sources/.test(original ?? "") ? [] : paragraphs(original);
  const excerpt = !body.length && !!article;
  if (excerpt) {
    const feed = paragraphs(article.clean_summary?.replace(/\s*Continue reading(?:…|\.\.\.)\s*$/i, ""));
    if (feed.join(" ") !== summary) body.push(...feed);
  }
  const [lead, rest] = splitIntro(pending ? "" : summary);
  if (!showContext && !lead && !summary && excerpt && body.length) {
    // A publisher's short, standalone excerpt belongs in the article, once.
    if (body.length > 1 && body[0].length <= 230 && body[0].length > 45) {
      return { lead: body.shift(), rest: "", body, pending, excerpt, digest };
    }
    const [opening, following] = splitIntro(body[0]);
    if (opening && following.length > 80) {
      body[0] = following;
      return { lead: opening, rest: "", body, pending, excerpt, digest };
    }
  }
  return { lead, rest, body, pending, excerpt, digest };
}

function Topics({ raw }: { raw: string | null }) {
  const entities = parseList(raw).filter((entry): entry is Entity => !!entry && typeof entry === "object"
    && "name" in entry && typeof entry.name === "string" && entry.name.trim().length > 0);
  if (!entities.length) return null;
  return (
    <section className="rd-topics">
      <h2>In this article</h2>
      <div>
        {entities.map((entry, i) => <Link key={i} href={`/entity/${encodeURIComponent(entry.name)}`}>{entry.name}</Link>)}
      </div>
    </section>
  );
}

function FurtherReading({ story, article }: Props) {
  const collection = story ? story.source_articles.filter(item => /^https?:\/\//i.test(item.link ?? "")) : article.related_articles;
  if (!collection?.length) return null;
  return (
    <section className="rd-related">
      <h2>{story ? "Source articles" : article.is_digest ? "Source notes" : "Related stories"}</h2>
      <ul>
        {collection.map(item => (
          <li key={item.entry_id}>
            <Link href={story ? item.link! : `/article/${encodeURIComponent(item.entry_id)}`}
              prefetch={false} target={story ? "_blank" : undefined} rel={story ? "noopener noreferrer" : undefined}>
              <span>{item.source_name}{item.published_at && <time dateTime={item.published_at}>{day(item.published_at)}</time>}</span>
              <h3>{item.title}{story && <Icon name="external" size={16}/>}</h3>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}

export default function Reader(props: Props) {
  const { article, story } = props;
  const id = story ? story.story_id : article.entry_id;
  const title = story ? story.compiled_title || "Story" : article.title;
  const category = (story ?? article).category;
  const review = (story ?? article).claim_review;
  const analysis = review?.analysis;
  const headlineIndex = review?.reviewed_on ? review.claims.findIndex(
    c => c.origin === "headline" && c.assessment === "needs_context",
  ) : -1;
  const headlineCheck = review?.claims[headlineIndex];
  const { lead, rest, body, pending, excerpt, digest } = prepareText(props, !!headlineCheck);
  const date = story ? story.last_published : article.published_at;
  const publisher = digest ? "SmartNews" : article?.source_name?.trim() || "Original report";
  const publishers = story ? story.source_count ?? parseList(story.sources_used).length : analysis?.publisher_count;
  const checked = review?.reviewed_on ? review.claims.length : 0;
  const origin = analysis?.canonical_article;
  const coverId = covers[id] ? id : origin || id;
  const cover = covers[coverId];
  const photo = photos[coverId];
  const image = cover ? `${coverPath(coverId)}.webp` : article?.image_url;
  const words = article?.word_count || body.join(" ").split(/\s+/).length;
  const minutes = article?.estimated_read_time_min || Math.max(1, Math.ceil(words / 225));
  const readLink = article?.link;
  const subtopic = article?.subtopic?.trim();
  const conflict = review?.claims.some(c => c.coverage === "conflict");
  const action = !checked ? "Claims awaiting review" : checked === 1 ? "Claims, 1 claim reviewed" : `${checked} claims reviewed`;

  return (
    <article id="reader" className={`news-reader ${font.variable}`} data-kind={story ? "story" : "article"}>
      <header className="rd-lead">
        <div className="rd-headline">
          <div className="rd-section">
            {category && <Link href={`/category/${categorySlug(category)}`}>{category}</Link>}
            {subtopic && subtopic !== category && <span>{subtopic}</span>}
          </div>
          <h1 className={title.length > 88 ? "rd-long" : undefined}>{title}</h1>
          {headlineCheck && (
            <div className="rd-headline-check">
              <a href={`#claim-${headlineIndex + 1}`}>Headline needs context</a>
              <p>{headlineCheck.reason}</p>
            </div>
          )}
          {lead && <p className="rd-deck">
            {!digest && article?.ai_summary && <span className="rd-ai">AI summary</span>}{lead}
          </p>}
          <div className="rd-byline">
            <span className="rd-publisher">
              {digest ? <WordmarkSymbol /> : <PublisherMark name={publisher} />}
              <strong>{publisher}</strong>
            </span>
            {date && <time dateTime={date} title={story ? "Latest source date" : "Publication date"}>
              {story && <span className="sr-only">Latest source </span>}{day(date)}
            </time>}
            {(words > 1 || article?.estimated_read_time_min) && (
              <span title={article?.word_count ? `${article.word_count.toLocaleString("en-US")} words` : undefined}>
                <Icon name="time" size={15} />{minutes} min read
              </span>
            )}
          </div>
        </div>
        {image && (cover || /^https:\/\//i.test(image)) && <LeadImage key={id}
          src={image} alt={cover ? cover[1] : ""} local={!!cover}
          credit={photo ? <>
            {photo.caption}{" "}<a href={photo.original}>{photo.credit}</a>{" · "}
            <a href={photo.terms}>{photo.license}</a>
          </> : cover ? "AI illustration by SmartNews" : `Image from ${publisher}`} />}
      </header>
      <ReadingBar key={id}>
        <a href="#article-text"><Icon name="story" size={18}/>{digest ? "Story" : "Article"}</a>
        <a href="#claim-review" aria-label={action} data-count={checked || undefined}>
          <Icon name="review" size={19}/>Claims
        </a>
        {analysis && (
          <a href="#source-analysis" data-count={publishers || undefined}
            aria-label={publishers && publishers > 1 ? `Compare sources, ${publishers} publishers` : "Sources and framing"}>
            <Icon name="compare" size={20}/>Sources
          </a>
        )}
      </ReadingBar>
      <div className="rd-grid">
        <div className="rd-text" id="article-text">
          {conflict && <a className="rd-notice" href="#claim-review">Reports conflict. See the evidence.</a>}
          {review?.revision && <a className="rd-notice" href="#claim-review">{review.revision.kind === "update" ? "Updated" : "Correction"} on {review.reviewed_on && day(review.reviewed_on)}. Read the review.</a>}
          {story && publishers === 1 && <p className="rd-notice"><strong>Single publisher.</strong> All references lead to {analysis?.reports[0]?.name || story.source_articles[0]?.source_name || "one outlet"}.</p>}
          {pending && <p className="rd-notice">Synthesis in progress. You can compare the linked articles below.</p>}
          {article?.dehyped_title && (article.hype_score ?? 0) > .6 && (
            <p className="rd-notice"><strong>Alternative headline</strong> {article.dehyped_title}</p>
          )}
          {article?.why_it_matters && (
            <section className="rd-why">
              <h2><Icon name="context" size={20} />Why it matters</h2>
              <p>{article.why_it_matters}</p>
            </section>
          )}
          {rest && <p className="rd-rest">{rest}</p>}
          {!digest && body.length > 0 && <h2 className="rd-excerpt">{excerpt ? "Publisher summary" : "Article text"}</h2>}
          <div className="rd-prose">
            {body.map((paragraph, i) => <p key={i}>{paragraph}</p>)}
          </div>
          {article && readLink && /^https?:\/\//i.test(readLink) && <a className="rd-original" href={readLink}
            target={article.is_digest ? undefined : "_blank"} rel="noopener noreferrer">
            {article.is_digest ? "View sources and claims" : "Read the original article"}<Icon name="external" size={16} />
          </a>}
          {(digest || article?.ai_summary) && <p className="rd-credit">
            {article?.is_digest ? `AI-assisted summary by ${article.source_name || "SmartNews"}.` :
              story ? "SmartNews prepared this AI-assisted story from the linked reports. Some sources may be excerpts." :
                "SmartNews used AI to summarize the original reporting."}
          </p>}
        </div>
        <Evidence review={review} article={article} />
        <div className="rd-analysis">
          <ClaimReviewPanel review={review} />
          <SourceAnalysisPanel analysis={analysis} />
          {article && <Topics raw={article.entities} />}
        </div>
      </div>
      <FurtherReading {...props} />
      <div className="rd-end">
        <Link href={story ? "/stories" : "/"}><Icon name="back" size={17}/>{story ? "All stories" : "Home"}</Link>
        <a href="#reader">Back to top<Icon name="up" size={16} /></a>
      </div>
    </article>
  );
}
