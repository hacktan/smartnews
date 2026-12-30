import Link from "next/link";
import { ScoreBar } from "@/components/ScoreBadge";
import { api } from "@/lib/api";

export const revalidate = 180;

export default async function SourcesLeaderboardPage() {
  const { sources } = await api.sourcesLeaderboard();

  return (
    <div className="mx-auto max-w-3xl flex flex-col gap-8">
      <div>
        <p className="text-[11px] font-semibold tracking-widest uppercase text-blue-500 mb-1.5">Rankings</p>
        <h1 className="text-3xl font-extrabold tracking-tight text-gray-900">Source Leaderboard</h1>
        <p className="mt-1 text-sm text-gray-600">
          Publishers with at least two scored articles, ranked by average AI credibility estimate.
          Each link counts once. SmartNews digests and unscored articles are excluded.
          A high score does not establish that a claim is true.
        </p>
      </div>

      <div className="rounded-2xl bg-white border border-gray-100 shadow-sm overflow-hidden">
        {sources.length === 0 ? (
          <div className="px-5 py-10 text-center text-sm text-gray-600">No source statistics available yet.</div>
        ) : (
          sources.map((source, index) => (
            <div
              key={`${source.source_name ?? "unknown"}-${index}`}
              className="flex items-center gap-4 px-5 py-4 border-b border-gray-50 last:border-0 hover:bg-gray-50/60 transition-colors"
            >
              <span className="w-6 shrink-0 text-sm font-bold text-gray-500 text-right">{index + 1}</span>

              <div className="flex-1 min-w-0">
                <p className="text-sm font-semibold text-gray-900 truncate">{source.source_name ?? "Unknown source"}</p>
                <p className="text-[11px] text-gray-600 mt-0.5">{source.article_count} articles analyzed</p>
              </div>

              <div className="hidden sm:flex items-center gap-8 shrink-0">
                <div className="flex flex-col gap-1.5 w-28">
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] font-semibold uppercase tracking-wide text-gray-600">Credibility</span>
                    <span className="text-[11px] font-semibold text-green-700">
                      {source.avg_credibility != null ? (source.avg_credibility * 100).toFixed(0) + "/100" : "-"}
                    </span>
                  </div>
                  <ScoreBar score={source.avg_credibility} />
                </div>
                <div className="flex flex-col gap-1.5 w-28">
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] font-semibold uppercase tracking-wide text-gray-600">Hype</span>
                    <span className="text-[11px] font-semibold text-orange-700">
                      {source.avg_hype != null ? (source.avg_hype * 100).toFixed(0) + "/100" : "-"}
                    </span>
                  </div>
                  <ScoreBar score={source.avg_hype} type="hype" />
                </div>
              </div>

              <div className="sm:hidden flex flex-col items-end gap-1 shrink-0 text-right">
                <span className="text-[11px] text-gray-500">
                  Cred <span className="font-semibold text-green-700">{source.avg_credibility != null ? (source.avg_credibility * 100).toFixed(0) + "/100" : "-"}</span>
                </span>
                <span className="text-[11px] text-gray-500">
                  Hype <span className="font-semibold text-orange-700">{source.avg_hype != null ? (source.avg_hype * 100).toFixed(0) + "/100" : "-"}</span>
                </span>
              </div>
            </div>
          ))
        )}
      </div>

      <p className="text-xs text-gray-600 text-center">
        These AI estimates update with each published edition.
      </p>

      <p className="text-center">
        <Link href="/" className="text-sm text-blue-600 hover:underline">Back to Home</Link>
      </p>
    </div>
  );
}
