# Source independence and headline framing

The [local coverage index](http://127.0.0.1:3000/coverage) lists each reviewed case once. Follow a link to the **Sources & framing** section on the article or story. A review answers three separate questions.

1. Where did the information come from? Trace the reporting to an interview, statement, document, study or earlier report when the evidence allows.
2. How did the outlets present it? Compare the subject, verb, scale and level of certainty in each headline. A highlighted phrase shows the wording behind the interpretation. The alternative headline is a SmartNews suggestion. The closing question identifies what more a reader could check.
3. What supports each claim? Use the separate [claim review](CLAIM_REVIEWS.md) and its evidence. Multiple reports can accurately repeat a single source. Agreement alone adds no independent confirmation.

The analysis describes the reporting available for a particular claim or event. It does not rate an outlet's politics, infer a writer's intent, establish common ownership or change the article's credibility score. An absent perspective can reflect limited evidence in this archive.

## December 29 Mac edition

The [coverage file](../editions/2026-12-29-coverage.json) contains 23 compiled story reviews, eight standalone reviews and one pair of agency reports. The 23 stories include 47 feed entries mapping to 41 distinct links. The six repeated BBC links appear once each within their stories. All 17 claims marked as agreements in the compiled stories have a note about the origin of the information.

| Reader label | Cases | What the evidence permits |
| --- | ---: | --- |
| Shared agency | 1 | Both archived bylines credit the same agency for the same event. They may also contain separate edits. |
| One reporting chain | 1 | A saved passage explicitly credits the other report. |
| Shared source | 9 | The relevant fact can be traced to a common account or record. |
| Mixed sourcing | 2 | Some facts share an origin and a separate check supports a narrower point. |
| Partial overlap | 1 | The stories cover related subjects with little overlap on the question being compared. |
| Origins unclear | 3 | The available material cannot establish which reports rely on one another. |
| One publisher | 15 | The reviewed set contains one publisher. Other reporting may exist elsewhere. |
| Separate firsthand reporting | 0 | This requires documented, distinct firsthand accounts. |

The same review can appear on multiple pages. All 23 story pages and 49 of 1,050 article pages carry reviewed comparisons, including digest mirrors, linked source views and both sides of the agency pair. The other 1,001 articles show automatic reading notes only. Of those, 170 contain a recognized headline cue and 25 have a recognized byline credit. These groups can overlap. Missing cues do not establish neutrality. The counts for reviewed factual claims differ because the two reviews have separate criteria.

### Examples on the Mac

- [The Guardian and NPR](http://127.0.0.1:3000/article/e4d4dc46cb8253e96f7ae6c9d94802d4#source-analysis) show how different headlines can share an Associated Press credit. The saved bylines do not establish that the full texts are identical.
- [SpaceX](http://127.0.0.1:3000/story/569f1b849ec55df364e45a62d8c88c30#source-analysis) shows how the attribution in a second report points back to the first.
- [Claude Desktop](http://127.0.0.1:3000/story/claude-desktop-test-20261229#source-analysis) separates the scope of a company disclosure from what can be checked by inspecting software.

## How to maintain the reviews

1. Set `coverage` in the [edition manifest](../editions/2026-12-29.json) to a sibling JSON file with a review date, `stories`, `articles` and `pairs`. Use the archived entry IDs and source URLs. Pin one report per distinct link. Only separately checked headlines may replace the short titles used on digest source cards.
2. Read each source and record the precise question, origin, rationale and limits. Select the most specific supported status. For each agreement in a reviewed story, key an `agreements` note to the exact claim text. If one outlet cites another, preserve a short matching passage in `credit` of at most 20 words.
3. Copy a brief verbatim `phrase` from the headline and explain its effect in `note`. Include the report's role, a cautious SmartNews `alternative` and a specific unanswered `question`. Use a reference ID from the evidence file or a source ID in this comparison. Recheck the underlying documents when revising an interpretation.
4. Build a fresh snapshot using the [Mac guide](MAC_RECOVERY.md). Keep the original archive for checks against saved text. Existing comparisons can carry forward when building on a prior reviewed snapshot. Inspect the pages and index before sharing.

[The builder](../pipeline/source_analysis.py) attaches the analysis to `claim_review.analysis` and the sourcing notes to individual claims as `origin_note`. The [API](../api/routers/claims.py) exposes one canonical record per reviewed case at `GET /api/coverage`. Exact link matches let an original article show its unique parent comparison. The index omits mirrors and automatic notes.

### Automated checks and limits

- Byline credits come from saved author fields. The matcher distinguishes Australian Associated Press from Associated Press and keeps unnamed agencies separate. The same named agency and different publishers can suggest a pair if the headlines share at least four distinct filtered words of four or more letters and at least a third of the smaller set. Only explicitly reviewed pairs appear together.
- Within a story, the builder compares saved passages from different publishers and hosts. Each must have at least 100 words and 80 distinct sequences of seven consecutive words. A Jaccard similarity of at least 0.75 between those sets flags overlap for review. A common statement can explain the match. Missing text, paraphrase or translation can hide overlap.
- The separate firsthand status requires at least two reports with distinct checked attributions in the saved text, a firsthand role for each, no agency credit and no overlap flags. A reviewer still needs to read the accounts. Structural validation cannot establish independent reporting by itself.
- English headline rules mark attribution, uncertainty, urgency, evaluation, magnitude and questions. They can miss context, quotations and irony. A cue is a prompt to read the article. The automatic path cannot assign political bias, establish truth or certify independence.

## Regression checks and local mobile measurements

With the Mac preview running, follow the [full check list](MAC_RECOVERY.md) or run these focused checks from the repository root.

```bash
api/.venv/bin/python tests/test_source_analysis.py
api/.venv/bin/python tests/check_claim_pages.py
(cd frontend && FRONTEND_BASE_URL=http://127.0.0.1:3000 API_BASE_URL=http://127.0.0.1:8000 npm run test:e2e -- coverage.spec.ts)
```

Install Lighthouse once outside the application dependency tree. The audit uses the project's installed Playwright Chromium browser. If missing, run `(cd frontend && npx playwright install chromium)`.

```bash
mkdir -p data/independence/audit
npm install --prefix data/independence/audit --ignore-scripts --no-audit --no-fund --save-exact lighthouse@13.9.1
(cd frontend && npm run test:perf)
```

[The test](../tests/audit_mac.py) runs each route three times against the local production build. It blocks HTTPS requests and saves per-run reports and a median summary under `data/independence/audit-*/`. It fails for median LCP of 2,500 ms or higher, median CLS of 0.1 or higher, or any median category score below 90.

These measurements predate the reader redesign. The [reader guide](READER.md) records the current illustrated pages.

| Mobile sample | Performance | Accessibility | Best practices | SEO | Median LCP | Median CLS |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Claude Desktop before changes | 100 | 92 | 100 | 100 | 904 ms | 0 |
| Claude Desktop after changes | 100 | 100 | 100 | 100 | 903 ms | 0 |
| Coverage index | 100 | 100 | 100 | 100 | 903 ms | 0 |
| Agency pair | 100 | 100 | 100 | 100 | 903 ms | 0 |

Lighthouse simulated mobile throttling with 4× CPU slowdown, 150 ms RTT and 1,638.4 kbps throughput. The one-millisecond difference is within run-to-run variation. Contrast and link target sizes improved. The [Next.js metadata setting](https://nextjs.org/docs/app/api-reference/config/next-config-js/htmlLimitedBots) puts the description into the first HTML head for every browser. This can delay the initial response if metadata retrieval is slow. The local sample does not cover deployed network conditions, real-user interactions, field INP or all accessibility needs.
