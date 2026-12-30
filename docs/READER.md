# SmartNews article reader

[Open the illustrated lead](http://127.0.0.1:3000/article/house-ai-hearing-20261229) on the Mac after following the [startup instructions](MAC_RECOVERY.md). The design applies to `/article/[id]` and `/story/[id]`. Both route handlers render the same [server component](../frontend/components/reader/Reader.tsx) with their existing API responses. The article page can include context, scores and topic links. The compiled story retains the list of original reports, publisher count and single-publisher warning.

## How to read the page

- The opening identifies the category, publisher and date. Dates use UTC. Newsreader sets the headline and reading text. Inter sets controls, explanatory notes and evidence. The article view keeps the site navigation on one line and makes the category list available from the menu.
- The Story or Article, Claims and Sources links move between sections. Existing links to `#claim-review`, `#claim-N` and `#source-analysis` still work. The bar follows the current section. It also offers a four-step text size control, a link copier that preserves the current fragment and a desktop print action. The size preference stays in this browser under `smartnews.text-size.v1`.
- At a glance summarizes the evidence count, publishers and any available estimates. A colored segment represents a **count of reviewed claims**. Each result links to the first claim with that assessment. Pending checks have no result bar. The [claim review](CLAIM_REVIEWS.md) and [reporting comparison](SOURCE_ANALYSIS.md) keep their separate scopes.
- Five reviewed science and health headlines have a headline-specific “Needs context” finding. The [caffeine example](http://127.0.0.1:3000/article/3bc28cb2116e9a29dd2bd8f00e105ca6) displays the existing assessment next to the original headline and links to the paper in the claim panel. The publisher excerpt stays below the navigation.
- Six subject illustrations and one fallback are labeled as AI illustrations. The [art register](READER_ART.md) contains the prompts and paths. Original HTTPS photos stay on the publisher’s server and are requested without a referrer. If an external image fails, the reader uses the local press illustration and switches the caption. Pages with no assigned art or image URL use a [text-led layout](http://127.0.0.1:3000/article/992c15cdc864e1ebea3ea484525abbf3).
- Revision 5 recovers paragraphs in 224 archived feed excerpts. The offline builder checks the original RSS blocks against the stored text before applying whitespace changes. A comparison with revision 4 found no differences in non-whitespace characters or stored claim review records.

## Verification

Run the [Mac checks](MAC_RECOVERY.md) against the production build on loopback. The rendered-page check verifies a single primary heading, unique IDs, working local fragments, claim and coverage content, image dimensions and corresponding illustration files. Review phone and desktop layouts in a browser as well. Check the image dialog, navigation drawer, keyboard focus, large type, link copier, a missing photo and direct jumps to individual claims.

The local suite passed 41 Python tests and 18 browser cases across desktop and mobile, plus all 1,073 rendered articles and stories. API smoke, data quality, contracts, lint, type checking and the Next.js build passed. Results apply to the December 29 edition.

## Mobile lab measurements

Use the [local Lighthouse setup](SOURCE_ANALYSIS.md) with `(cd frontend && npm run test:perf)`. The standard set covers the Claude Desktop compilation, the House hearing digest, a text-only article, the coverage index and the agency pair. For this review the same runner also measured the caffeine article. Each route used three fresh navigations in headless Chromium 147 with Lighthouse 13.9.1 on the Mac. The lab simulated a 412 × 823 phone with 4× CPU slowdown, 1,638.4 kbps throughput and 150 ms RTT. The audit blocks external HTTPS traffic. Local measurements exclude publisher image latency, hosting delays and field interactions.

The old Claude Desktop and agency pages were text-only. Each had a median LCP of 903 ms. In the first illustrated version the phone selected the 307 KB desktop fingerprint image, and the serif font included an additional optical size axis. The result was a median LCP of 3,828 ms for Claude Desktop. The final phone layout uses a 69 KB image and loads the weight axis only. The enlarged image loads on demand. The table shows medians with the observed LCP range in parentheses.

| Page | Performance | Accessibility | Best practices | SEO | LCP in ms | CLS |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Claude Desktop](http://127.0.0.1:3000/story/claude-desktop-test-20261229) | 99 | 100 | 100 | 100 | 2253 (2252–2253) | 0 |
| [House hearing](http://127.0.0.1:3000/article/house-ai-hearing-20261229) | 99 | 100 | 100 | 100 | 2102 (2028–2103) | 0 |
| [Text-only article](http://127.0.0.1:3000/article/992c15cdc864e1ebea3ea484525abbf3) | 100 | 100 | 100 | 100 | 1053 (1053–1057) | 0 |
| [Coverage index](http://127.0.0.1:3000/coverage) | 100 | 100 | 100 | 100 | 902 (902–903) | 0 |
| [Agency pair](http://127.0.0.1:3000/article/e4d4dc46cb8253e96f7ae6c9d94802d4) | 99 | 100 | 100 | 100 | 2253 (2253–2253) | 0 |
| [Caffeine study](http://127.0.0.1:3000/article/3bc28cb2116e9a29dd2bd8f00e105ca6) | 99 | 100 | 100 | 100 | 2103 (2102–2103) | 0 |

No field dataset exists for this local preview. A perfect automated accessibility score does not establish full accessibility. The lab has no real-user INP data or screen reader study.
