# SmartNews - AI-Enriched Tech News Platform

High-signal, claim-verified tech news platform. Ingests RSS feeds, enriches articles
with AI scores (hype, credibility, importance, freshness), groups related stories across
sources, and serves them through API + web UI.

Tagline: "News that checks its claims"

## Quick Links

- [docs/EDITORIAL_FEEDS.md](docs/EDITORIAL_FEEDS.md) - free Mac feed intake, source checks, photos and editorial releases
- [docs/FRONT_PAGE.md](docs/FRONT_PAGE.md) - edition ranking, claim links, and publishing checks
- [docs/CLAIM_REVIEWS.md](docs/CLAIM_REVIEWS.md) - evidence rules, coverage, corrections and tests
- [docs/READER.md](docs/READER.md) - article layouts, headline context, artwork and mobile checks
- [docs/SOURCE_ANALYSIS.md](docs/SOURCE_ANALYSIS.md) - source independence, headline framing and local performance testing
- [docs/MAC_RECOVERY.md](docs/MAC_RECOVERY.md) - macOS startup, reviewed Astra editions and recovery checks
- [docs/AGENT_HANDOFF.md](docs/AGENT_HANDOFF.md) - Historical April 2026 handoff
- [docs/README.md](docs/README.md) - Documentation index (active vs archived)
- [docs/VALIDATIONS.md](docs/VALIDATIONS.md) - Validation commands and acceptance checks
- [docs/LEARNINGS.md](docs/LEARNINGS.md) - Operational learnings and gotchas
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) - Technical architecture details
- [docs/PRODUCT_GOALS.md](docs/PRODUCT_GOALS.md) - Product roadmap

## Stack

| Layer | Technology | Status |
|-------|------------|--------|
| Pipeline runner | GitHub Actions | Manual dispatch only |
| Database | DuckDB (single file persisted via GitHub Releases) | April 4, 2026 snapshot at recovery |
| AI enrichment | OpenAI bulk jobs and separate GPT-6.3 Astra story tool | Manual |
| API | FastAPI + Python 3.11 or newer | Live |
| Frontend | Next.js 16 (App Router), TypeScript, Tailwind | Live |
| API hosting | Render.com | Live |
| Frontend hosting | Vercel | Live |

## Data Flow

```text
RSS Feeds
    |
    v
Bronze (raw RSS + full-text scraped)
    |
    v
Silver (cleaned, categorized, word-counted)
    |
    v
Gold (AI-enriched: scores, embeddings, story clusters, claim extraction)
    |
    v
Serve (UI-ready tables: cards, feeds, topics, detail, briefing)
    |
    v
FastAPI  ->  Next.js
```

## Pipeline Run Order

```bash
uv run python pipeline/01_bronze_ingestion.py
uv run python pipeline/01b_fulltext_scraping.py
uv run python pipeline/02_silver_transformation.py
uv run python pipeline/03_gold_aggregation.py
uv run python pipeline/04_ai_enrichment.py      # pass 1: enrich + embeddings
uv run python pipeline/03b_story_matching.py    # needs embeddings
uv run python pipeline/04b_claim_extraction.py  # extract atomic claims for matched stories
uv run python pipeline/04_ai_enrichment.py      # pass 2: compile stories
uv run python pipeline/05_serving_projection.py
uv run python pipeline/validate.py              # exits 1 on failure
```

The manual workflow in `.github/workflows/pipeline.yml` can spend API credits and replace the public database. For an offline preview use the [recovery guide](docs/MAC_RECOVERY.md).

## Local Setup

```bash
git clone https://github.com/hacktan/smartnews
cd smartnews
cp .env.example .env   # fill OPENAI_API_KEY
uv sync
```

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| OPENAI_API_KEY | AI requests only | Keep the key server-side. Viewing the existing archive requires no key. |
| AI_LLM_PROVIDER | No | `openai` (default) or `local` (OpenAI-compatible endpoint) |
| DB_PATH | No | DuckDB path (default: smartnews.duckdb) |
| OPENAI_MODEL | No | Chat model (default: gpt-4o-mini) |
| LOCAL_OPENAI_BASE_URL | Local mode | OpenAI-compatible base URL (default: `http://127.0.0.1:11434/v1`) |
| LOCAL_OPENAI_API_KEY | Local mode | API key for local endpoint (default: `ollama`) |
| ENRICHMENT_BATCH_LIMIT | No | Max articles per enrichment run (default: 50) |
| GITHUB_TOKEN | Unset on Render | The public database release is downloaded anonymously |
| GITHUB_REPOSITORY | API deploy | Repo slug (default: hacktan/smartnews) |
| GITHUB_RELEASE_TAG | API deploy | Release tag for DB lookup (default: db-latest) |
| GITHUB_DB_ASSET_NAME | API deploy | DB asset filename (default: smartnews.duckdb) |

### Local Llama/Ollama mode

`pipeline/04_ai_enrichment.py` and `pipeline/04b_claim_extraction.py` support OpenAI-compatible local providers:

```bash
AI_LLM_PROVIDER=local
OPENAI_MODEL=qwen2.5:7b-instruct
LOCAL_OPENAI_BASE_URL=http://127.0.0.1:11434/v1
LOCAL_OPENAI_API_KEY=ollama
```

Important: GitHub-hosted runners cannot access your machine's `localhost` endpoint.
For Llama/Ollama in CI, use a self-hosted runner or a network-reachable OpenAI-compatible endpoint.

When triggering workflow manually, choose a self-hosted runner if you want to use local provider mode:

```bash
gh workflow run pipeline.yml --ref main \
    -f runner=self-hosted \
    -f llm_provider=local \
    -f local_openai_base_url=http://127.0.0.1:11434/v1 \
    -f skip_scraping=false \
    -f skip_enrichment=false
```

## API Deploy (Render)

Repository includes `render.yaml` for one-click Blueprint deploy.

Manual equivalent:

```bash
pip install uv && uv sync --project api
env -u GITHUB_TOKEN GITHUB_DB_ASSET_NAME=smartnews-20261229.duckdb uv run --project api uvicorn api.main:app --host 0.0.0.0 --port $PORT
```
