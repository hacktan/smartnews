import type { Metadata } from "next";
import Link from "next/link";
import { AssessmentBadge } from "@/components/ClaimReview";
import { api } from "@/lib/api";
import type { ReviewPage, ReviewedClaim } from "@/lib/types";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Claim reviews" };

const filters: { key: string; label: string; matches: (c: ReviewedClaim) => boolean }[] = [
  { key: "all", label: "All", matches: () => true },
  { key: "conflicts", label: "Reports conflict", matches: c => c.coverage === "conflict" },
  { key: "contradicted", label: "Contradicted", matches: c => c.assessment === "contradicted" },
  { key: "context", label: "Needs context", matches: c => c.assessment === "needs_context" },
  { key: "supported", label: "Supported", matches: c => c.assessment === "supported" },
  { key: "unverified", label: "Unverified", matches: c => c.assessment === "unverified" },
  { key: "research", label: "Research papers", matches: c => c.evidence.some(e => e.kind === "study") },
];

export default async function ReviewsPage({ searchParams }: { searchParams: Promise<{ filter?: string }> }) {
  const { filter } = await searchParams;
  const active = filters.find(f => f.key === filter) ?? filters[0];
  let pages: ReviewPage[];
  try {
    pages = await api.reviews();
  } catch {
    return <p className="text-center text-slate-600">Claim reviews are temporarily unavailable. Please try again later.</p>;
  }
  const claims = pages.flatMap(page =>
    page.review.claims.map((claim, i) => ({ page, claim, number: i + 1 }))
  );
  const results = claims.filter(r => active.matches(r.claim));
  return (
    <div className="mx-auto max-w-3xl">
      <header>
        <div className="mb-2 flex items-center gap-2 text-sm text-slate-600">
          <Link className="hover:text-blue-700" href="/stories">Stories</Link> / Claim reviews
        </div>
        <h1 className="text-3xl font-extrabold tracking-tight text-slate-950">Claim reviews</h1>
        <p className="mt-2 max-w-2xl text-sm leading-relaxed text-slate-600">
          Explore {claims.length} claims across {pages.length} stories and articles.
          Compare what publishers say with the records and studies behind each finding.
          Reports can agree even when the evidence is limited.
        </p>
      </header>
      <nav className="mb-5 mt-5 flex flex-wrap gap-2" aria-label="Filter claim reviews">
        {filters.map(f => (
          <Link key={f.key} href={f.key === "all" ? "/reviews" : `/reviews?filter=${f.key}`}
            aria-current={active === f ? "page" : undefined}
            className={`rounded-full border px-3 py-2 text-[13px] font-medium transition-colors ${active === f
              ? "border-blue-700 bg-blue-700 text-white"
              : "border-slate-200 bg-white text-slate-700 hover:border-blue-300 hover:text-blue-700"}`}>
            {f.label}<span className="ml-1.5 tabular-nums opacity-80">{claims.filter(r => f.matches(r.claim)).length}</span>
          </Link>
        ))}
      </nav>
      {results.length === 0 && <p className="py-8 text-slate-600">No matching reviews in this edition.</p>}
      <ol className="divide-y divide-slate-200 overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
        {results.map(({ page, claim, number }) => (
          <li key={`${page.page_id}_${number}`}>
            <Link href={`/${page.page_type}/${page.page_id}#claim-${number}`} prefetch={false}
              className="group block p-4 hover:bg-blue-50/40 focus-visible:-outline-offset-2 sm:p-5">
              <div className="flex flex-wrap items-center gap-2 text-xs">
                <AssessmentBadge value={claim.assessment} />
                {claim.coverage === "conflict" && <span className="font-semibold text-orange-800">Reports conflict</span>}
                {claim.origin === "previous_summary" && <span className="text-slate-600">Earlier SmartNews summary</span>}
                {claim.evidence.some(e => e.kind === "study") && <span className="text-slate-600">Research paper</span>}
              </div>
              <h2 className="mt-2 font-semibold leading-snug text-slate-950 group-hover:text-blue-800">{claim.text}</h2>
              <p className="mt-1 text-sm leading-relaxed text-slate-600">{claim.reason}</p>
              <div className="mt-3 flex items-center gap-4 text-[13px] font-medium text-blue-700">
                <span className="truncate">{page.title}</span><span className="ml-auto" aria-hidden="true">→</span>
              </div>
            </Link>
          </li>
        ))}
      </ol>
    </div>
  );
}
