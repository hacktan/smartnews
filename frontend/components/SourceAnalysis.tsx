import Link from "next/link";
import type { CoverageReport, SourceAnalysis } from "@/lib/types";

export const originLabels: Record<SourceAnalysis["status"], string> = {
  wire: "Shared agency",
  independent: "Separate firsthand reporting",
  relayed: "One reporting chain",
  shared: "Shared source",
  mixed: "Mixed sourcing",
  limited: "Partial overlap",
  unclear: "Origins unclear",
  single: "One publisher",
};

export function OriginBadge({ value }: { value: SourceAnalysis["status"] }) {
  const color = value === "wire" || value === "relayed"
    ? "bg-amber-100 text-amber-950"
    : value === "mixed" || value === "shared" ? "bg-indigo-50 text-indigo-900" : "bg-slate-100 text-slate-700";
  return <span className={`inline-flex rounded-md px-2 py-1 text-[12px] font-semibold leading-4 ${color}`}>{originLabels[value]}</span>;
}

function Headline({ report }: { report: CoverageReport }) {
  const { headline, phrase, cues } = report;
  const word = phrase ?? cues[0]?.word;
  const position = word ? headline.indexOf(word) : -1;
  if (!word || position === -1) return <>{headline}</>;
  return <>{headline.slice(0, position)}<mark className="bg-[#ffecad] text-inherit">{word}</mark>{headline.slice(position + word.length)}</>;
}

function External({ url, label }: { url: string; label: string }) {
  return /^https?:\/\//i.test(url)
    ? <a href={url} target="_blank" rel="noopener noreferrer"
        className="font-semibold text-blue-800 underline decoration-blue-200 underline-offset-2 hover:decoration-blue-800">
        {label}<span aria-hidden="true" className="ml-1 text-xs">↗</span>
      </a>
    : <span>{label}</span>;
}

function Report({ report, checked }: { report: CoverageReport; checked: boolean }) {
  return (
    <li className="rd-report min-w-0">
      <div className="flex flex-wrap items-baseline gap-x-2 gap-y-1 text-sm">
        <External url={report.url} label={report.name} />
        {report.role && <span className="text-xs text-slate-600">{report.role}</span>}
      </div>
      {report.agency && (
        <p className="mt-1 text-xs text-slate-600">Byline credit · <strong>{report.agency}</strong></p>
      )}
      {report.headline && (
        <h4 className="mt-3 break-words font-serif text-[19px] font-semibold leading-[1.3] tracking-[-0.012em] text-slate-950">
          <Headline report={report} />
        </h4>
      )}
      {report.note && <p className="mt-2 text-sm leading-relaxed text-slate-700">{report.note}</p>}
      {report.attribution && (
        <blockquote className="mt-3 border-l-2 border-indigo-200 pl-3 text-[13px] leading-relaxed text-slate-700">
          <span className="block text-xs text-slate-600">Archived attribution</span>
          “{report.attribution}”
        </blockquote>
      )}
      {!checked && report.cues.length > 0 && (
        <ul className="mt-3 flex flex-wrap gap-1.5">
          {report.cues.map(c => (
            <li key={c.label} className="rounded bg-slate-100 px-2 py-1 text-xs text-slate-700">{c.label} · {c.word}</li>
          ))}
        </ul>
      )}
    </li>
  );
}

export default function SourceAnalysisPanel({ analysis }: { analysis?: SourceAnalysis | null }) {
  if (!analysis) return null;
  const { reports, reviewed_on, framing, origin, reference, signals } = analysis;
  const many = reports.length > 1;
  const checked = Boolean(reviewed_on);
  const List = (
    <ul className={`grid divide-slate-200 ${many ? "divide-y sm:grid-cols-2 sm:divide-x sm:divide-y-0" : ""}
      ${reports.length > 2 ? "sm:[&>li:last-child]:col-span-2 sm:[&>li:last-child]:border-t sm:[&>li:nth-child(2)]:border-r-0" : ""}`}>
      {reports.map(r => <Report key={r.url} report={r} checked={checked} />)}
    </ul>
  );
  return (
    <section id="source-analysis" aria-labelledby="coverage-title"
      className="rd-panel">
      <header className="rd-panel-head">
        <h2 id="coverage-title" className="flex items-center gap-2 text-lg font-bold tracking-tight">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor"
            strokeWidth="1.7" className="text-blue-700" aria-hidden="true">
            <circle cx="8.5" cy="12" r="7" /><circle cx="15.5" cy="12" r="7" />
          </svg>
          Sources &amp; framing
        </h2>
        {checked ? <OriginBadge value={analysis.status} /> :
          <span className="text-xs font-medium text-slate-600">Automatic reading notes</span>}
      </header>
      {checked ? (
        <>
          {origin && (
            <div className="rd-origin">
              <div className="flex flex-wrap items-center justify-between gap-x-2 gap-y-1 text-xs font-medium text-slate-600">
                <h3 className="rd-subheading">Source independence</h3>
                <span>{analysis.publisher_count} {analysis.publisher_count === 1 ? "publisher" : "publishers"}
                  {analysis.feed_count > reports.length && ` · ${analysis.feed_count} feed entries · ${reports.length} unique link${many ? "s" : ""}`}
                </span>
              </div>
              <p className="mt-2 text-base font-semibold leading-snug">
                {reference?.title === origin ? <External url={reference.url} label={origin} /> : origin}
              </p>
              <p className="mt-1.5 text-sm leading-relaxed text-slate-700">{analysis.explanation}</p>
              {signals.map(s => <p key={s} className="mt-2 text-sm font-medium text-slate-700">{s}</p>)}
              {reference && reference.title !== origin && <p className="mt-2 text-[13px]"><External url={reference.url} label={reference.title} /></p>}
            </div>
          )}
          <h3 className="rd-subheading pt-6">
            {many ? "How the headlines differ" : "Headline framing"}
          </h3>
          {List}
          {framing && <p className="rd-takeaway">
            {framing}
          </p>}
          {analysis.alternative && analysis.question && (
            <details className="mb-5 rounded-lg border border-slate-200 text-sm">
              <summary className="cursor-pointer px-4 py-3 font-semibold text-blue-800 hover:bg-indigo-50/40">
                Compare a SmartNews rewrite
              </summary>
              <div className="border-t border-slate-100 px-4 pb-4 pt-3">
                <p className="text-xs font-medium text-slate-600">Alternative headline · SmartNews</p>
                <p className="mt-1 font-serif text-lg font-semibold leading-snug">{analysis.alternative}</p>
                <p className="mt-3 text-xs font-medium text-slate-600">A question to ask</p>
                <p className="mt-1 leading-relaxed text-slate-800">{analysis.question}</p>
              </div>
            </details>
          )}
          {!origin && reference && <p className="mb-5 text-sm">Check against · <External url={reference.url} label={reference.title} /></p>}
        </>
      ) : (
        <>
          <h3 className="sr-only">Headline wording</h3>
          {List}
          <div className="pb-5 text-sm leading-relaxed text-slate-600">
            {signals.map(s => <p key={s} className="mb-2">{s}</p>)}
            {reports.some(r => r.cues.length) ? "These phrases match simple language patterns. Their meaning depends on context."
              : "No clear wording cue was found by the current rules."}
            {" "}No editorial assessment of bias or independent sourcing is available here.
          </div>
        </>
      )}
      <footer className="rd-methods">
        <details className="min-w-40 flex-1 text-slate-600">
          <summary className="w-fit cursor-pointer py-1 font-medium hover:text-blue-800">How we assess framing</summary>
          <p className="mt-2 leading-relaxed">We look at wording, attribution and emphasis. Highlighted phrases show where an interpretation comes from. Word choice alone cannot establish intent or political leaning.</p>
          <p className="mt-2 leading-relaxed">A shared statement can lead to different reporting. Outlet counts group duplicate links and sections. We use saved headlines, bylines and available excerpts. Live articles can change.</p>
          {reviewed_on && <p className="mt-2">AI-assisted review · <time dateTime={reviewed_on}>{reviewed_on}</time></p>}
        </details>
        <Link href="/coverage" className="py-1 font-medium text-blue-700 hover:underline">All comparisons</Link>
      </footer>
    </section>
  );
}
