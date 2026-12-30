# SmartNews on macOS

Use the `smartnews` repository. The retired Azure and Databricks project is independent.
The April 2026 handoff predates the change to manual ingestion. The current pipeline
has no scheduled trigger. Leave bulk jobs off during recovery.

## Run the recovered site

Run `./start_mac.sh` from the repository root with Node.js, npm, uv and a working
copy of the database. The script prefers an explicit absolute `DB_PATH`, then
the latest `data/edition/smartnews-20261230-local.duckdb`, the reviewed
`data/edition/smartnews-20261229-r5.duckdb`, the earlier
`data/edition/smartnews-20261229-r4.duckdb`,
`data/edition/smartnews-20261229-r3.duckdb`,
`data/edition/smartnews-20261229-r2.duckdb` and `data/edition/smartnews-20261229.duckdb`
snapshots, and finally `smartnews.duckdb`.
It builds the frontend and starts both services on loopback.
Open [the Mac preview](http://127.0.0.1:3000) and use Ctrl+C to stop.
The API reads the existing file with startup sync disabled. No model key is needed.
The local backup in `data/backups/` is read-only. Keep it separate from working files.

Run the checks in a second terminal from the repository root.

```bash
api/.venv/bin/python tests/test_publication_quality.py
api/.venv/bin/python tests/test_claim_reviews.py
api/.venv/bin/python tests/test_source_analysis.py
api/.venv/bin/python tests/check_claim_pages.py
python3 tests/check_preview.py
python3 tests/live_data_quality.py http://127.0.0.1:8000
python3 tests/smoke_api.py http://127.0.0.1:8000
python3 tests/contract_api.py http://127.0.0.1:8000
python3 tests/smoke_frontend.py http://127.0.0.1:3000 --api http://127.0.0.1:8000
(cd frontend && FRONTEND_BASE_URL=http://127.0.0.1:3000 API_BASE_URL=http://127.0.0.1:8000 npm run test:e2e)
```

## December 30 edition

The [feed intake and review guide](EDITORIAL_FEEDS.md) describes the current Mac
workflow. Six digests across six categories add 18 checked claims. The snapshot
has 15 categories, 1,068 article cards, 29 compiled stories and 53 story links.
Run `python3 tests/check_edition.py editions/2026-12-30.json --site http://127.0.0.1:3000`
after starting the preview. The following sections document the preceding snapshot.

## Reviewed chat edition

The [December 29 edition](../editions/2026-12-29.json) contains three English
digests drafted in GPT-6.3 Astra High from public reporting notes. Each story has
two external links. Source cards contain short original descriptions. The
support list for each claim contains zero-based indices into that story's sources.
Consensus means that both sources report the statement. They may share the same
underlying announcement. Importance, credibility and hype are editorial estimates
using the criteria in `04_ai_enrichment.py`. Claim confidence remains unset.
For sources with day precision, midnight UTC is a sorting convention.

### December 29 local revision

The [claim review guide](CLAIM_REVIEWS.md) describes the source comparisons, evidence
requirements, correction notes and material awaiting review. The [source analysis guide](SOURCE_ANALYSIS.md)
explains how to compare reporting chains and headline framing, and how to run
the local mobile performance checks. See the [reader guide](READER.md) for the new
detail layout, headline context and image handling.

Revision 5 restores paragraph breaks for 224 publisher excerpts from archived
RSS blocks. The offline builder accepts a change only when the text still
matches after whitespace removal. The previous revision remains available
under `data/edition/smartnews-20261229-r4.duckdb` for direct comparison.

The local revision uses the full April database as read-only input. The first
December snapshot lacks the Gold articles needed to reconstruct the scores
and short citations. Keep both inputs intact for comparison. The raw pipeline
validator applies to a full database. Use the edition checks above for this preview.

- All 13 category feeds cover the 1,050 cards. The edition file records
  681 article category corrections and ten compiled story category corrections.
  The review used the 1,041 archive titles and selected summaries. These labels
  are editorial judgments. The original database and previous edition retain the
  original labels. The local comparison is in `data/fixes/category-review.csv`.
  New ingestion matches whole terms so short keywords do not match inside words.
- The source index preserves titles, original links and publication metadata
  independently of feed eligibility. All 49 original references resolve, including
  11 without a feed card. Two unrelated GSA matches and four claims are excluded
  from that story. Six duplicate BBC links collapse to one link per story.
  The resulting 23 stories display 41 links. Sixteen have several publishers and
  seven have one. A publisher count alone cannot establish independent reporting.
- The restored article projections contain 193 scored archive articles, three
  editorial estimates and 854 unscored items including six current source notes.
  Missing scores stay null. Publisher averages exclude digests and count each
  qualifying URL once. Two articles have genuine 50/100 values on all three scales.
- To compare the original data, stop the preview and start with
  `DB_PATH="$PWD/data/edition/smartnews-20261229.duckdb" ./start_mac.sh`.
  This selects the legacy data with the current application code.

The builder runs offline and leaves the input archive intact. It copies the
serving tables and pending matches, then adds the reviewed content and briefing.
The result is a serving snapshot. Keep the full database for ingestion and
pipeline validation. Trending topics, clusters and narratives retain the April
archive data. The example below creates a new file and refuses to overwrite it.

```bash
uv run --frozen --python 3.12 python pipeline/build_edition.py editions/2026-12-29.json data/edition/smartnews-20261229-r5.duckdb --site http://127.0.0.1:3000
./start_mac.sh
# In a second terminal
python3 tests/check_edition.py editions/2026-12-29.json --site http://127.0.0.1:3000
```

For another date, pass the previous reviewed snapshot with `--archive` so
earlier editions remain available. Use a unique file name for each release
asset and update the pinned installer after review. Building locally
does not upload data, trigger a deployment, schedule jobs or call a model.

## Optional API preview for one story

Use a separate, writable DuckDB copy for ingestion. Stop any API process reading
that copy before running a writer. The local recovery copy is `data/refresh.duckdb`.
After ingestion, transformation, aggregation and matching, set
`SCRAPE_MATCHED_ONLY=1` for the optional full-text pass to target matched stories.
Repeat transformation and aggregation to propagate the extracted text.

```bash
uv run --frozen --python 3.12 python tests/test_astra_story.py
DB_PATH=data/refresh.duckdb uv run --frozen --python 3.12 python pipeline/04c_astra_story.py STORY_ID
```

Replace `STORY_ID` with a value from `gold.story_matches`. The default preview is
read-only and requires two distinct texts of at least 600 characters from different
hosts. Review the sources for syndication and reporting quality before spending.
The host check alone cannot establish independent reporting.

Only append `--confirm-paid` when authorizing a paid request. The script uses the
server-side `OPENAI_API_KEY`, sends at most four excerpts to GPT-6.3 Astra, limits
output to 4,096 tokens, disables automatic retries and saves a successful result
to `gold.compiled_stories`. An interrupted or rejected response may still incur
charges. Check usage before retrying. This command never publishes data.

The existing GitHub Actions workflow runs a separate bulk pipeline. It can call
multiple models, generate a briefing and replace the public database release.
Do not use it to preview a story. Keep new data private during review. Before
publishing, rebuild the serving tables on a working copy, validate content and
freshness, and verify both the deployed homepage and API from outside the Mac.
