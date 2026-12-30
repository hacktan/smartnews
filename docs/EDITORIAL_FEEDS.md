# Editorial feed intake

The Mac workflow collects public RSS and Atom entries for an editor to review. It does not call a model or a paid service. The command runs on demand. A feed update cannot publish a story or change an existing release.

## Collect

Run in the repository root with the pipeline environment.

```sh
uv run --frozen --python 3.12 python pipeline/01_bronze_ingestion.py --edition
uv run --frozen --python 3.12 python tests/test_editorial_feeds.py
```

Keep the `--edition` flag. The default mode uses the older general pipeline database. Editorial mode ignores `DB_PATH` and writes to `data/ingestion/editorial.duckdb` and `data/ingestion/latest.json`. The entire directory stays outside Git. Only feed endpoints are requested. The collector does not open article links, download candidate images or call the scraper.

## Sources

The [feed catalog](../pipeline/editorial_feeds.py) has 13 endpoints from 10 publishers. The following reflects the December 30, 2026 UTC sample. Feed formats and availability can change.

| Publisher | Feed | Intake policy |
| --- | --- | --- |
| NASA | [News](https://www.nasa.gov/feed/) and [Space Station](https://www.nasa.gov/blogs/spacestation/feed/) | Article body, inline figures and captions |
| MIT News | [Research and campus](https://news.mit.edu/rss/feed) | Article body, media and credits |
| Space.com | [Space](https://www.space.com/feeds/all) | Longest content part, media and credits |
| Global Voices | [World](https://globalvoices.org/feed/) | Article body and media |
| The Conversation | [US edition](https://theconversation.com/us/articles.atom) | Atom body and inline images |
| Wikimedia Diff | [Community](https://diff.wikimedia.org/feed/) | Article body and inline figures |
| UN News | [World](https://news.un.org/feed/subscribe/en/news/all/rss.xml) | Excerpt and enclosure |
| Mongabay | [Environment](https://news.mongabay.com/feed/) | Excerpt and image candidate |
| Ars Technica | [Technology and science](https://feeds.arstechnica.com/arstechnica/index) | Excerpt and media |
| The Guardian | [Sport](https://www.theguardian.com/sport/rss), [business](https://www.theguardian.com/business/rss) and [world](https://www.theguardian.com/world/rss) | Excerpts and media |

The two intake runs each yielded the same 407 canonical URLs. There were 195 body candidates and 212 excerpts. Of the 195, 194 also had an image candidate. Seven endpoints qualify for body collection. This classification describes the content supplied in a feed. An editor still compares the chosen text with the original before quoting it or relying on a detail.

- `bronze.rss_raw` stores the headline, summary, URL, publisher, timestamp and selected image URL. A missing publication date stays null.
- `bronze.article_fulltext` holds only body candidates. A long summary alone never qualifies. Duplicate summaries, common truncation markers and bodies under 60 words are held back. Scraping and robots fields stay null because no publisher page was scraped.
- `bronze.feed_evidence` stores the intake type, credit and caption when available. Every candidate image needs a rights review. Media credits identify the creator when supplied and do not convey permission.
- Canonical links remove common tracking parameters and fragments. The entry ID uses the same URL digest as the edition builder. A refresh updates the matching record and removes a stale body if the publisher replaces it with a teaser. A failed feed leaves prior rows in place and the command exits nonzero. The manifest lists the errors and successful items for this run.

## Review and publish

1. Select candidates from `data/ingestion/latest.json`. Look up their `entry_id` in the local database. Use the reporting date and event date separately. Check an original source such as a regulator’s release, match record or journal article. Keep the provenance of shared claims visible.
2. Write an original digest, short source notes, the claim review and the coverage comparison. For feed sources record `feed_entry_id` and the canonical URL. External sources retain their original URLs. The December 30 edition combines six linked feed items and six separately identified reports or records. Use the [review guide](CLAIM_REVIEWS.md) and [source analysis guide](SOURCE_ANALYSIS.md).
3. Confirm each photo’s terms independently. Publish only approved files with source, date, author, alt text and license in the [photo catalog](../frontend/lib/photos.ts). The [photo credits page](../frontend/app/photo-credits/page.tsx) lists each original. The article reader displays the date and source next to the photo. The WebP and AVIF derivatives preserve the original aspect ratio. CSS crops previews.
4. Check for changes to the publishers or headlines in the local inbox. Only item keys and original source URLs go into the manifest alongside the editorial work. The release builder never reads the inbox.

```sh
uv run --frozen --python 3.12 python pipeline/01_bronze_ingestion.py --verify-edition editions/2026-12-30.json
```

The offline check compares the link, publisher and observed headline with the reviewed comparison. It cannot verify prose, rights or accuracy. A changed headline calls for another look at the source.

For the December 30 edition, the [reviewed stories](../editions/2026-12-30.json), [claim ledger](../editions/2026-12-30-reviews.json) and [source comparisons](../editions/2026-12-30-coverage.json) build on the December 29 snapshots. Run the following only for new output paths. The builder refuses to replace an existing file.

```sh
uv run --frozen --python 3.12 python pipeline/build_edition.py editions/2026-12-30.json data/edition/smartnews-20261230-local.duckdb \
  --archive data/edition/smartnews-20261229-r5.duckdb --site http://127.0.0.1:3000
uv run --frozen --python 3.12 python pipeline/build_edition.py editions/2026-12-30.json data/edition/smartnews-20261230-r1.duckdb \
  --archive data/edition/smartnews-20261229-r6.duckdb --site https://frontend-chi-brown-98.vercel.app
```

Use [the publishing checks](FRONT_PAGE.md) before deployment. The public snapshot contains the new SmartNews digests and source notes. The private intake database, original feed bodies and candidate images stay off the public release.
