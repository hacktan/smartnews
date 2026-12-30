import type { Metadata } from "next";
import Link from "next/link";
import { api } from "@/lib/api";
import { OriginBadge } from "@/components/SourceAnalysis";
import type { CoveragePage } from "@/lib/types";

export const dynamic = "force-dynamic";
export const metadata: Metadata = {
  title: "Sources & framing",
  description: "Follow a claim to its origin, compare newsroom headlines and see how word choice changes emphasis.",
};

const filters = [
  ["all", "All"],
  ["wire", "Same agency"],
  ["relayed", "Cites another outlet"],
  ["shared", "Shared source"],
  ["mixed", "Mixed sourcing"],
  ["independent", "Separate firsthand reporting"],
  ["limited", "Partial overlap"],
  ["unclear", "Origins unclear"],
  ["single", "One publisher"],
];

export default async function Coverage({ searchParams }: { searchParams: Promise<{ filter?: string }> }) {
  const { filter } = await searchParams;
  const active = filters.find(([id]) => id === filter)?.[0] ?? "all";
  let pages: CoveragePage[];
  try {
    pages = await api.coverage();
  } catch {
    return <p className="text-center text-slate-700">Coverage comparisons are temporarily unavailable. Please try again later.</p>;
  }
  const matches = (key: string) => pages.filter(p => key === "all" || key === p.analysis.status);
  let items = matches(active);
  // Start with a concrete example of each type before showing the rest in date order.
  if (active === "all") {
    const examples = ["wire", "relayed", "mixed", "shared"].map(k => matches(k)[0]).filter(Boolean);
    items = [...examples, ...items.filter(item => !examples.includes(item))];
  }
  return (
    <div className="mx-auto max-w-4xl text-slate-950">
      <nav className="mb-5 text-sm text-slate-600" aria-label="Breadcrumb">
        <Link href="/stories" className="hover:text-blue-800">Stories</Link> / Sources &amp; framing
      </nav>
      <h1 className="text-3xl font-extrabold tracking-tight">Sources &amp; framing</h1>
      <p className="mt-2 max-w-2xl text-sm leading-relaxed text-slate-700">
        Two publishers can cite the same report. Trace a claim back to its source and compare how each headline directs attention.
      </p>
      <nav className="my-5 flex flex-wrap gap-2" aria-label="Filter by sourcing">
        {filters.filter(([id]) => id === "all" || matches(id).length > 0).map(([id, label]) => (
          <Link key={id} href={id === "all" ? "/coverage" : `/coverage?filter=${id}`}
            prefetch={false} aria-current={active === id ? "page" : undefined}
            className={`rounded-full border px-3 py-2 text-[13px] font-medium ${active === id ?
              "border-indigo-800 bg-indigo-800 text-white" : "border-slate-200 bg-white text-slate-700 hover:border-indigo-400"}`}>
            {label}<span className="ml-1.5 tabular-nums">{matches(id).length}</span>
          </Link>
        ))}
      </nav>
      {items.length > 0 ? (
        <ol className="divide-y divide-slate-200 overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
          {items.map(({ page_type, page_id, title, analysis: a }) => (
            <li key={page_id}>
              <Link href={`/${page_type}/${page_id}#source-analysis`} prefetch={false}
                className="group block px-4 py-5 hover:bg-indigo-50/35 focus-visible:-outline-offset-2 sm:px-6">
                <div className="flex flex-wrap items-center gap-x-3 gap-y-2 text-[13px] text-slate-600">
                  <OriginBadge value={a.status} />
                  <span>{a.reports.map(r => r.name).join(" · ")}</span>
                </div>
                <h2 className="mt-2 text-lg font-semibold leading-snug tracking-tight group-hover:text-indigo-900">
                  {a.focus ?? title}
                </h2>
                <p className="mt-1 text-sm leading-relaxed text-slate-700">
                  {a.explanation ?? a.reports[0]?.note}
                </p>
                <div className="mt-3 flex flex-wrap items-center gap-2 text-[13px]">
                  {a.reports.map(r => r.phrase && (
                    <span key={r.url} className="rounded border border-slate-200 bg-slate-50 px-2 py-1 text-slate-800">
                      “{r.phrase}”
                    </span>
                  ))}
                  <span className="ml-auto py-1 font-semibold text-indigo-800">
                    {a.reports.length > 1 ? "Compare headlines" : "See framing"} →
                  </span>
                </div>
              </Link>
            </li>
          ))}
        </ol>
      ) : <p className="py-6 text-slate-600">No comparisons in this view yet.</p>}
      <p className="mt-5 text-sm leading-relaxed text-slate-600">
        These assessments apply to the selected reporting. Common wording can reflect a shared event or statement.
        Each claim has its own evidence check where available. <Link className="font-medium text-blue-700 hover:underline" href="/reviews">See claim reviews →</Link>
      </p>
    </div>
  );
}
