# Front page

The [home endpoint](../api/routers/home.py) selects the most recent published edition. It uses scored articles if no digests exist. The [front page](../frontend/app/page.tsx) sorts by unrounded importance, then publication time, then ID. Zero is a valid score. Missing scores rank last. A score describes estimated impact. The evidence on individual claims determines their review labels.

One story gets a full-width feature. Two stories share an asymmetric spread. Three or more produce a lead, two supporting stories and a smaller list for the remaining items. Phones show the lead first and compact secondary stories below. The visible date is the publication date of the edition in UTC. The previous edition keeps up to three stories in a separate row below the claim links.

- Add approved photos to the [photo catalog](../frontend/lib/photos.ts) and illustrations to the [shared illustration list](../frontend/lib/editorial.ts) when preparing new stories. The lead has a neutral illustration if no matching artwork exists. Secondary articles can use text alone.
- Publisher links go to the corresponding article’s source analysis. The count includes publishers that may rely on the same origin. Claim links require a nonzero number of reviewed claims.
- The [review selection](../frontend/components/front/Headlines.tsx) uses three questions with explicit claim numbers. Check each question against its numbered claim when changing the selection. Assessments come from the API.
- Feed entries are deduplicated by ID and link, in order of section priority. Older reports have a separate date and archive heading.
- The home page and the current edition are pre-rendered. Next.js refreshes the home page after 180 seconds on demand. Publish the data and API before building the frontend. The server includes the Vercel deployment ID in cached API URLs so first visits to category indexes, coverage and reviews use the new release.

## Checks

From the repository root with Node 22.18+ and the local preview running:

```sh
node --experimental-strip-types --test tests/front_page.test.mjs
python3 tests/check_preview.py
python3 tests/check_edition.py editions/2026-12-30.json --site http://127.0.0.1:3000
python3 tests/audit_mac.py
```

The local Lighthouse measurements use Chromium mobile emulation and block third-party requests. They cannot establish production field performance.

## Production edition

The Render Blueprint uses `smartnews-20261230-r1.duckdb` on the `db-latest` release. It contains the same editorial work as the Mac revision with absolute digest URLs for the Vercel production alias. Earlier release assets remain available. Use a new filename for the next snapshot, then update the filename and SHA-256 in the [release installer](../api/install_release.py). The [Blueprint](../render.yaml) and [quality checks](../.github/workflows/quality_gate.yml) use the same installer. The Mac script retains its loopback links.

```sh
python3 tests/check_edition.py editions/2026-12-30.json \
  --api https://smartnews-api.onrender.com \
  --site https://frontend-chi-brown-98.vercel.app
```

See the [Render](RENDER_DEPLOY_CHECKLIST.md) and [Vercel](VERCEL_DEPLOY_CHECKLIST.md) steps. No scheduled ingestion or language model calls are required to serve this site.
