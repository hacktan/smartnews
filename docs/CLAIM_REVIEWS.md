# Claim reviews

[Review index](http://127.0.0.1:3000/reviews) · [Publisher conflict](http://127.0.0.1:3000/story/fe6f61c3f1fb0e9f5274499ea5b2305c#claim-review) · [Research examples](http://127.0.0.1:3000/reviews?filter=research)

## What the two labels mean

**Coverage** describes who makes a claim. Compare the same subject, time, unit and population before marking a conflict. An omitted detail or a later development does not establish disagreement. Group repeated feeds from the same publisher. Several publishers may repeat a single statement.

**Assessment** describes how the evidence bears on the wording. A newsroom score, a model confidence estimate or a publisher count cannot decide it. Each reviewed claim has a rationale. The date describes the review, which may be later than the news.

| Label | Editorial standard |
| --- | --- |
| Supported | A directly applicable record, study or original poll supports the precise proposition. |
| Contradicted | Direct evidence rules out the proposition under the same conditions. Identify whose wording was wrong. |
| Needs context | A limit on interpretation materially changes what a reader could infer. Explain the scope and identify the supporting reference. |
| Unverified | The claim was examined and the material falls short of a conclusion. Say what is missing. |
| Not checked | No evidence assessment has been published. A headline or saved passage can be shown as a candidate. |

Official notices establish what an institution scheduled, filed or announced. A charge alone cannot establish guilt. Treat a company’s claim about its own operations as a statement until it can be checked independently. For research, distinguish the measured outcome from the headline, people from animal models, an association from causation and a sample from the general population. Retain uncertainty when studies disagree.

## December 29 Mac edition

The [edition](../editions/2026-12-29.json) points to the [claim and evidence file](../editions/2026-12-29-reviews.json). The reviewed set contains 52 selected claims from 23 compiled stories and eight standalone articles. The index counts each once. Its filters overlap because a source conflict and a research citation are independent of the assessment.

| Assessment | Claims |
| --- | ---: |
| Supported | 22 |
| Contradicted | 5 |
| Needs context | 9 |
| Unverified | 16 |

Four contradicted claims originated in earlier SmartNews summaries. One concerns conflicting saved reports. The edition contains 12 correction notes and one later development. A correction can remove unsupported wording without declaring it false.

All 1,050 article pages and 23 story pages have a panel. The 46 article pages with reviewed material include three digest mirrors and 35 original source pages that show only their matching claims. The other 1,004 article pages await a check. A review covers selected claims, not every sentence. The source pages preserve the publisher’s text. The local serving copy includes corrected SmartNews summaries alongside notes describing the changes.

The [source analysis guide](SOURCE_ANALYSIS.md) describes the separate review of reporting origins and headline framing. Each reviewed agreement carries an origin note explaining what the reports share.

## Preparing an edition

1. Write one independently checkable proposition per claim. For a digest, keep the same text and publisher order in the edition and its review file. Use the existing article or story ID and exact title. Pin the source entry IDs for compiled stories.
2. In `reports`, name only the publishers tied to those entries. Mark each `supports`, `disputes` or `context`. Reserve `previous_summary` for a SmartNews error and leave its reports empty. When quoting a saved feed, include a short exact `excerpt`. The builder verifies the source entry, URL and wording against the full input archive.
3. Cite the specific public record, study, original survey, company statement or reporting in `references`. For each claim, map reference IDs to their direction in `checks`. A second link to the same statement adds no independence.
4. Choose the assessment and explain the evidence in plain English. For a revised archive story supply the corrected title, summary, body and change note. Use `update` for information that emerged after publication. Keep the previous snapshot for comparison.
5. Build to a fresh local path using the [Mac instructions](MAC_RECOVERY.md). Check the rendered evidence, original links and source dates before sharing. A new review requires reading the cited material. The offline checks validate structure and attribution and cannot determine the meaning of arbitrary documents.

The builder fails on stale titles or source IDs, invalid citations, repeated publishers, ambiguous archive fragments, and firm decisions missing direct evidence. It does not call an AI service or fetch the cited links. A subsequent edition using a reviewed snapshot as input inherits earlier reviews. Raw pipeline projections without an editorial file default to unchecked material.

## Reader contract

- `serve.claim_reviews` has one record per page type and ID. Pre-review snapshots remain readable and show no assessment.
- `GET /api/article/{id}` and `GET /api/story/{id}` embed the same typed `claim_review` object for a digest. A source view includes the comparison only for claims it reports or disputes.
- `GET /api/story/{id}/claims` keeps the legacy grouped items for compatibility. Only `claim_review` carries evidence assessments.
- `GET /api/reviews` returns the latest 100 reviewed canonical pages, excluding source mirrors. Reviewed counts on cards exclude provisional passages.
- `tests/test_claim_reviews.py` checks the materialized data, editorial safeguards, source matching and reuse in a later snapshot. `tests/check_claim_pages.py` opens all local pages and checks that citations appear in the rendered HTML. Browser tests exercise filters, anchors, disclosures and pending states on desktop and mobile.
