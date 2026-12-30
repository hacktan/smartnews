import Link from "next/link";
import type { ClaimReview, ReviewedClaim } from "@/lib/types";

type ReviewProps = { review?: ClaimReview | null };
type Assessment = ReviewedClaim["assessment"];

export const verdict = {
  supported: ["Supported", "bg-emerald-50 text-emerald-800", "M5 12l4 4L19 6"],
  contradicted: ["Contradicted", "bg-rose-50 text-rose-800", "M6 6l12 12M6 18L18 6"],
  needs_context: ["Needs context", "bg-amber-50 text-amber-900", "M12 6v7m0 4h.01"],
  unverified: ["Unverified", "bg-slate-100 text-slate-700", "M8 9a4 4 0 1 1 6 3.5Q12 14 12 15m0 3h.01"],
  not_checked: ["Not checked", "bg-slate-100 text-slate-600", "M12 6v6l4 2"],
};
const coverage = {
  conflict: "Reports conflict",
  agreement: "Reports agree",
  single: "One reporting source",
  unattributed: "Earlier SmartNews summary",
  unassessed: "Awaiting review",
};
const evidenceType = {
  study: "Research paper", survey: "Original poll", official_record: "Official record",
  company_statement: "Company statement", reporting: "Reporting",
};
const position = { supports: "Supports", disputes: "Disputes", context: "Context" };

export function AssessmentBadge({ value }: { value: Assessment }) {
  const [label, style, path] = verdict[value];
  return (
    <span className={`inline-flex shrink-0 items-center gap-1.5 rounded-md px-2 py-1 text-[12px] font-semibold leading-4 ${style}`}>
      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor"
        strokeWidth="2.1" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        <circle cx="12" cy="12" r="10.5" opacity=".55" /><path d={path} />
      </svg>
      {label}
    </span>
  );
}

function ReviewIcon() {
  return (
    <svg aria-hidden="true" width="19" height="19" viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="10.5" cy="10.5" r="7.5" /><path d="m16 16 5 5M7 10.5l2.5 2.4L14 8.5" />
    </svg>
  );
}

function SourceLink({ href, children }: { href: string; children: string }) {
  return /^https?:\/\//i.test(href) ? (
    <a href={href} target="_blank" rel="noopener noreferrer"
      className="font-medium text-blue-700 underline decoration-blue-200 underline-offset-2 hover:decoration-blue-600">
      {children}<span aria-hidden="true" className="ml-0.5 text-xs">↗</span>
    </a>
  ) : <span>{children}</span>;
}

function ClaimItem({ claim, index }: { claim: ReviewedClaim; index: number }) {
  const clash = claim.coverage === "conflict";
  const reports = claim.reports;
  return (
    <li id={`claim-${index + 1}`} className="rd-claim">
      <div className="mb-2 flex flex-wrap items-center gap-x-3 gap-y-1">
        <AssessmentBadge value={claim.assessment} />
        <span className={clash ? "text-[13px] font-semibold text-orange-800" : "text-[13px] text-slate-600"}>
          {claim.origin === "headline" && "Headline · "}{coverage[claim.coverage]}
        </span>
        <a href={`#claim-${index + 1}`} aria-label={`Link to claim ${index + 1}`}
          className="ml-auto flex min-h-8 min-w-8 items-center justify-end text-sm font-semibold tabular-nums text-slate-600 hover:text-blue-700">
          #{index + 1}
        </a>
      </div>
      <h3 className="rd-claim-title">{claim.text}</h3>
      <p className="rd-reason">{claim.reason}</p>
      {claim.origin_note && (
        <p className="mt-2 border-l-2 border-blue-200 pl-3 text-[13px] leading-relaxed text-slate-700">
          <a className="rd-trail" href="#source-analysis">Source trail</a>
          {" "}{claim.origin_note}
        </p>
      )}
      {clash && (
        <div className="mt-3 grid gap-2 sm:grid-cols-2">
          {reports.map(r => (
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm" key={r.url}>
              <span className="mr-2 text-xs font-medium text-slate-600">{position[r.stance]}</span>
              <SourceLink href={r.url}>{r.name}</SourceLink>
              {r.excerpt && r.published_on ? (
                <>
                  <blockquote className="mt-1.5 font-medium leading-relaxed text-slate-900">“{r.excerpt}”</blockquote>
                  <p className="mt-1.5 text-xs text-slate-600">
                    Archived excerpt · <time dateTime={r.published_on}>{new Date(r.published_on).toLocaleDateString("en-US",
                      { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" })}</time>
                  </p>
                </>
              ) : <p className="mt-1 text-slate-700">{r.note}</p>}
            </div>
          ))}
        </div>
      )}
      {!clash && reports.length > 0 && (
        <div className="mt-3 flex flex-wrap items-baseline gap-x-3 gap-y-1 text-[13px]">
          <span className="text-slate-600">{reports.every(r => r.stance === "supports") ? "Reported by" : "Sources"}</span>
          {reports.map(r => (
            <span key={r.url}>
              {r.stance !== "supports" && <span className="text-slate-600">{position[r.stance]} · </span>}
              <SourceLink href={r.url}>{r.name}</SourceLink>
            </span>
          ))}
        </div>
      )}
      {claim.evidence.length > 0 && (
        <ul className="mt-3 space-y-1.5 border-l-2 border-blue-200 pl-3 text-[13px]">
          {claim.evidence.map(e => (
            <li key={e.url} className="flex flex-wrap items-baseline gap-x-2">
              <span className="text-slate-600">{evidenceType[e.kind]} · {position[e.stance]}</span>
              <SourceLink href={e.url}>{e.title}</SourceLink>
            </li>
          ))}
        </ul>
      )}
      {!clash && reports.some(r => r.note) && (
        <details className="mt-3 text-[13px] text-slate-600">
          <summary className="w-fit cursor-pointer font-medium hover:text-blue-700">What each source says</summary>
          {reports.filter(r => r.note).map(r => (
            <p key={r.url} className="mt-1.5"><strong>{r.name}</strong> · {r.note}</p>
          ))}
        </details>
      )}
    </li>
  );
}

export default function ClaimReviewPanel({ review }: ReviewProps) {
  const claims = review?.claims ?? [];
  const checked = review?.reviewed_on;
  const revision = review?.revision;
  return (
    <section id="claim-review" aria-labelledby="review-heading"
      className="rd-panel">
      <div className="rd-panel-head">
        <h2 id="review-heading" className="flex items-center gap-2 text-lg font-bold tracking-tight">
          <span className="text-blue-700"><ReviewIcon /></span>Claim review
        </h2>
        {checked ? <span className="text-xs text-slate-600">Reviewed <time dateTime={checked}>
          {new Date(checked).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" })}
        </time></span> : <AssessmentBadge value="not_checked" />}
      </div>
      {revision && (
        <div className="border-b border-blue-100 bg-blue-50/70 px-4 py-3 text-sm leading-relaxed text-blue-950 sm:px-6">
          <strong>{revision.kind === "update" ? "Update" : "Correction"}</strong> · {revision.note}
        </div>
      )}
      {checked ? (
        <ol className="divide-y divide-slate-200">
          {claims.map((claim, i) => <ClaimItem key={i} claim={claim} index={i} />)}
        </ol>
      ) : (
        <div className="py-5 text-[15px] leading-relaxed text-slate-700">
          No evidence check is available for this article. Its scores cannot establish whether a claim is true.
          {claims.length > 0 && (
            <details className="mt-2">
              <summary className="cursor-pointer font-medium text-blue-700">
                View {claims.length === 1 ? "passage" : "passages"} awaiting review
              </summary>
              {claims.map((c, i) => (
                <p key={i} className="mt-3 border-l-2 border-slate-200 pl-3">{c.text}</p>
              ))}
              {claims[0].reports.map(r => <p key={r.url} className="mt-3"><SourceLink href={r.url}>{r.name}</SourceLink></p>)}
            </details>
          )}
        </div>
      )}
      {review?.source_story_ids.map(id => (
        <Link key={id} href={`/story/${id}#claim-review`} className="block border-t border-slate-100 px-4 py-3 text-sm font-medium text-blue-700 hover:underline sm:px-6">
          Compare all claims in the full story →
        </Link>
      ))}
      <div className="rd-methods">
        <details className="min-w-40 flex-1 text-slate-600">
          <summary className="cursor-pointer font-medium hover:text-blue-700">How we check claims</summary>
          <p className="mt-2 leading-relaxed">SmartNews compares selected claims in saved reports. Two outlets can repeat one account. A conflict requires incompatible statements about the same fact.</p>
          <p className="mt-2 leading-relaxed">A direct record, study or poll can support or contradict a claim. “Needs context” marks a limit on interpretation. “Unverified” means the available evidence falls short. Reviews are AI-assisted and reflect the date shown.</p>
        </details>
        <Link href="/reviews" className="font-medium text-blue-700 hover:underline">All claim reviews</Link>
      </div>
    </section>
  );
}
