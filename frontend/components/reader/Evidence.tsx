import type { ArticleDetail, ClaimReview, ReviewedClaim } from "@/lib/types";
import { hasScores, scoreBar, credibilitySoftLabel, hypeSoftLabel, importanceSoftLabel } from "@/lib/utils";
import { verdict } from "../ClaimReview";
import { originLabels } from "../SourceAnalysis";
import Icon from "./Icon";

type Result = ReviewedClaim["assessment"];
const results: Result[] = ["supported", "needs_context", "contradicted", "unverified"];

function Ratings({ article }: { article: ArticleDetail }) {
  if (!hasScores(article)) return <p className="rd-unscored"><strong>Unscored</strong>. No ratings are available for this article.</p>;
  const measures = [
    { label: "Credibility", score: article.credibility_score, description: credibilitySoftLabel(article.credibility_score) },
    { label: "Importance", score: article.importance_score, description: importanceSoftLabel(article.importance_score) },
    { label: "Hype", score: article.hype_score, description: hypeSoftLabel(article.hype_score) },
  ];
  return (
    <section className="rd-ratings">
      <h3>{article.is_digest ? "Editorial estimates" : "AI estimates"}</h3>
      <dl>
        {measures.map(({ label, score, description }) => score == null ? null : (
          <div key={label}>
            <dt>{label}</dt>
            <dd><span>{description}</span><b>{scoreBar(score)}<small>/100</small></b></dd>
          </div>
        ))}
      </dl>
      <p>Scores describe the article as a whole. See the claim review for evidence.</p>
    </section>
  );
}

export function PublisherMark({ name }: { name: string }) {
  const clean = name.replace(/^The /, "");
  const initials = clean === "Associated Press" ? "AP" : clean === "Axios" ? "Ax" : (/^[A-Z]{2,3}\b/.exec(clean)?.[0] ?? clean.slice(0, 1));
  return <span aria-hidden="true" className="rd-monogram" data-initials={initials} title={name} />;
}

export default function Evidence({ review, article }: { review?: ClaimReview | null; article?: ArticleDetail }) {
  const analysis = review?.analysis;
  const reports = analysis?.reports ?? [];
  const checked = review?.reviewed_on;
  const claims = checked ? review.claims : [];
  const records = results.map(status => ({
    status,
    first: claims.findIndex(c => c.assessment === status) + 1,
    count: claims.filter(c => c.assessment === status).length,
  })).filter(item => item.count);
  return (
    <aside className="rd-rail" aria-label="Evidence overview">
      <div className="rd-evidence">
        <h2><Icon name="layers" size={21} />At a glance</h2>
        <section>
          <h3><a href="#claim-review">Claim review<Icon name="external" size={15}/></a></h3>
          {checked && claims.length ? (
            <>
              <div aria-hidden="true" className="rd-meter">
                {records.map(r => <span key={r.status} data-status={r.status} style={{ flex: r.count }} />)}
              </div>
              <ul>
                {records.map(r => (
                  <li key={r.status} data-status={r.status}>
                    <a href={`#claim-${r.first}`} title={`Jump to claim ${r.first}`}>
                      <i />{verdict[r.status][0]}<strong>{r.count}</strong>
                    </a>
                  </li>
                ))}
              </ul>
            </>
          ) : <p>Claim review pending</p>}
        </section>
        {analysis && reports.length > 0 && (
          <section>
            <h3><a href="#source-analysis">
              {analysis.publisher_count} {analysis.publisher_count === 1 ? "publisher" : "publishers"}
              <Icon name="external" size={15} />
            </a></h3>
            <ul className="rd-outlets">
              {reports.map(r => (
                <li key={r.url}>
                  <PublisherMark name={r.name} />
                  <span>{r.name}</span>
                </li>
              ))}
            </ul>
            {analysis.reviewed_on && <p><b>{originLabels[analysis.status]}</b>{analysis.origin && <> &middot; {analysis.origin}</>}</p>}
          </section>
        )}
        {article && <Ratings article={article} />}
      </div>
    </aside>
  );
}
