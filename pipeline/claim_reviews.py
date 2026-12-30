"""Build reader-facing source comparisons and evidence checks without network calls."""
from collections import defaultdict
from datetime import date
from hashlib import sha256
import json
import re

if __package__:
    from .source_analysis import attach_coverage
    from .publication import link_key, source_host
else:
    from source_analysis import attach_coverage
    from publication import link_key, source_host


KINDS = {"official_record", "study", "survey", "company_statement", "reporting"}
STANCES = {"supports", "disputes", "context"}
DIRECT = {"supported": "supports", "contradicted": "disputes"}


def coverage(reports):
    """Only explicit, attributable disagreement counts as a conflict."""
    names, hosts, positions = set(), set(), set()
    for report in reports:
        host = source_host(report["url"])
        name = report["name"].casefold()
        stance = report["stance"]
        if not host or not name or host in hosts or name in names or stance not in STANCES:
            raise ValueError("Missing or repeated publisher, invalid link or stance")
        names.add(name)
        hosts.add(host)
        if stance != "context":
            positions.add(stance)
    if len(positions) == 2:
        return "conflict"
    count = sum(r["stance"] != "context" for r in reports)
    return "agreement" if count > 1 else "single" if count else "unattributed"


def evaluate(claim, sources, references):
    """Require a dated editorial decision and direct evidence for a firm conclusion."""
    text, result, reason = claim["text"].strip(), claim["assessment"], claim["reason"].strip()
    if not text or not reason or result not in {*DIRECT, "needs_context", "unverified"}:
        raise ValueError(f"Invalid assessment: {text}")
    origin = claim["origin"]
    if origin not in {"report", "headline", "previous_summary"}:
        raise ValueError(f"Invalid claim origin: {text}")
    reports = []
    for name, attribution in claim["reports"].items():
        if name not in sources or len(sources[name]) != 1:
            raise ValueError(f"Unknown or ambiguous publisher for {text}: {name}")
        url = next(iter(sources[name].values()))
        reports.append(dict(name=name, url=url, stance=attribution["stance"], note=attribution["note"],
                            excerpt=attribution.get("excerpt")))
    if origin == "previous_summary":
        if reports:
            raise ValueError(f"A SmartNews error cannot be assigned to a publisher: {text}")
    elif not any(r["stance"] == "supports" for r in reports):
        raise ValueError(f"No source makes this claim: {text}")
    evidence = []
    for key, stance in claim["checks"].items():
        ref = references.get(key)
        if (not ref or not ref["title"].strip() or ref["kind"] not in KINDS or stance not in STANCES
                or not ref["url"].startswith("https://") or not source_host(ref["url"])):
            raise ValueError(f"Invalid citation: {key}")
        evidence.append(dict(title=ref["title"], url=ref["url"], kind=ref["kind"], stance=stance))
    direct = {e["stance"] for e in evidence if e["kind"] in {"study", "survey", "official_record"}}
    if result in DIRECT and (direct - {"context"} != {DIRECT[result]}
                             or any(e["stance"] not in {"context", DIRECT[result]} for e in evidence)):
        raise ValueError(f"Missing or conflicting primary evidence: {text}")
    if result == "needs_context" and not evidence:
        raise ValueError(f"Missing context reference: {text}")
    return dict(text=text, origin=origin, reports=reports, coverage=coverage(reports),
                assessment=result, reason=reason, evidence=evidence)


def review(page, title, sources, ledger):
    if title != page["title"] or not page["claims"]:
        raise ValueError(f"Review no longer matches the page: {title}")
    claims = [evaluate(c, sources, ledger["references"]) for c in page["claims"]]
    if len({c["text"].casefold() for c in claims}) != len(claims):
        raise ValueError(f"Repeated claim: {title}")
    return dict(reviewed_on=ledger["reviewed_on"], claims=claims)


def candidates(title, excerpt, publisher=None, url=None):
    """Present exact passages for a future check, without inferring a verdict or a stance."""
    # Do not silently turn a question, a clipped sentence or a model summary into a fact.
    sections = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])|\n+", (excerpt or "").strip())
    passages = []
    for section in sections[:6]:
        text = section.strip()
        if (not 40 <= len(text) <= 235 or not text.endswith(".") or text.endswith("...")
                or re.search(r"https?://|<[^>]+>|[a-z]{3}[A-Z][a-z]{3}|\b(?:Mr|Dr|Mrs|Ms|U\.S)\.$", text)
                or len(text.split()) < 7 or text in passages):
            continue
        passages.append(text)
        if len(passages) == 2:
            break
    origin = "excerpt"
    if not passages and title and "?" not in title and 30 <= len(title) <= 180:
        passages, origin = [title], "headline"
    links = []
    if publisher and source_host(url):
        links.append(dict(name=publisher, url=url, stance="context", note=""))
    return dict(reviewed_on=None, claims=[
        dict(text=text, origin=origin, assessment="not_checked", coverage="unassessed",
             reason="", reports=links, evidence=[]) for text in passages
    ])


def draft(title, summary, claims):
    """Keep the editor’s original claim wording available while a new story awaits review."""
    panel = candidates(title, summary)
    texts = dict.fromkeys(c["claim"].strip() for c in claims if c.get("claim", "").strip())
    if texts:
        panel["claims"] = [dict(text=t, origin="report", assessment="not_checked", coverage="unassessed",
                                reason="", reports=[], evidence=[]) for t in texts]
    return panel


def check_excerpts(db, claims, publishers):
    """Quote only a short, exact fragment from an identified saved feed item."""
    for claim in claims:
        for report in claim["reports"]:
            quote = report.get("excerpt")
            if not quote:
                continue
            entries = [e for e, name in publishers.items() if name == report["name"]]
            if len(entries) != 1 or len(quote.split()) > 20 or not quote.strip():
                raise ValueError(f"Ambiguous or oversized excerpt from {report['name']}")
            row = db.execute("""
                SELECT clean_summary, published_at FROM archive.gold.news_articles
                WHERE entry_id = ? AND link = ?
            """, [entries[0], report["url"]]).fetchone()
            if not row or quote not in (row[0] or ""):
                raise ValueError(f"Excerpt missing from archived source: {entries[0]}")
            report["published_on"] = row[1].isoformat()[:10]


def sync_story(db, key, page, payload, publishers):
    """Keep earlier API clients consistent with the curated attributions."""
    revision = page.get("revision")
    if revision:
        kind = revision.get("type", "correction")
        if kind not in {"update", "correction"} or not all(revision[f].strip() for f in ("title", "summary", "body", "note")):
            raise ValueError(f"Invalid revision: {key}")
        payload["revision"] = dict(kind=kind, note=revision["note"])
        db.execute("""
            UPDATE serve.compiled_stories SET compiled_title=?, compiled_summary=?, compiled_body=?
            WHERE story_id=?
        """, [revision["title"], revision["summary"], revision["body"], key])
    db.execute("DELETE FROM serve.story_claims WHERE story_id=?", [key])
    groups, agreement, conflicts = [], [], []
    for c in payload["claims"]:
        if c["origin"] == "previous_summary":
            continue
        text = c["text"]
        by = [r["name"] for r in c["reports"] if r["stance"] == "supports"]
        against = [r["name"] for r in c["reports"] if r["stance"] == "disputes"]
        entries = [e for e, name in publishers.items() if name in by + against]
        if against:
            conflicts.append(c["reason"])
        elif len(by) > 1:
            agreement.append(text)
        groups.append(dict(claim=text, confirmed_by=by, disputed_by=against, confidence=None))
        verdict = "DISPUTED" if against else "CONSENSUS" if len(by) > 1 else "SINGLE_SOURCE"
        db.execute("""
            INSERT INTO serve.story_claims
              (story_id, claim_group_id, claim_text, claim_normalized, verdict, confirm_count,
               dispute_count, sources_confirming, sources_disputing, entry_ids, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, [key, sha256((key+text).encode()).hexdigest()[:32], text, text.casefold(), verdict,
              len(by), len(against), json.dumps(by), json.dumps(against), json.dumps(entries),
              payload["reviewed_on"]])
    db.execute("""
        UPDATE serve.compiled_stories SET key_claims=?, consensus_points=?, divergence_points=?
        WHERE story_id=?
    """, [json.dumps(groups), json.dumps(agreement), json.dumps(conflicts), key])


def project_reviews(db, ledger=None, previous=False, coverage_file=None, gold_table=None):
    """Materialize one panel per page. Reuse earlier edition checks when extending a snapshot."""
    ledger = ledger or {}
    if ledger and date.fromisoformat(ledger["reviewed_on"]) > date.today():
        raise ValueError("Review date is in the future")
    stories = ledger.get("stories", {})
    articles = ledger.get("articles", {})
    sources = {i: (name, url, key) for i, name, url, key in db.execute(
        "SELECT entry_id, source_name, link, link_key FROM serve.story_sources").fetchall()}
    panels = {}
    if previous:
        for kind, key, payload in db.execute("SELECT * FROM archive.serve.claim_reviews").fetchall():
            panels[(kind, key)] = json.loads(payload)
    linked = defaultdict(list)
    for key, title, summary, raw, original in db.execute("""
        SELECT story_id, compiled_title, compiled_summary, entry_ids, key_claims
        FROM serve.compiled_stories ORDER BY story_id
    """).fetchall():
        page = stories.get(key)
        ids = json.loads(raw)
        if page:
            if sorted(ids) != page["source_ids"]:
                raise ValueError(f"Sources changed since review: {key}")
            named = defaultdict(dict)
            publishers = {}
            for entry in ids:
                name, url, identity = sources[entry]
                named[name][identity] = url
                publishers[entry] = name
            payload = review(page, title, named, ledger)
            if db.execute("SELECT 1 FROM serve.article_detail WHERE entry_id=?", [key]).fetchone():
                if page.get("revision"):
                    raise ValueError("Edit the digest itself before reviewing a new revision")
                attributed = {c["text"]: [r["name"] for r in c["reports"] if r["stance"] == "supports"]
                              for c in payload["claims"]}
                if attributed != {c["claim"]: c["confirmed_by"] for c in json.loads(original)}:
                    raise ValueError(f"Digest claims changed since review: {key}")
            check_excerpts(db, payload["claims"], publishers)
            sync_story(db, key, page, payload, publishers)
        else:
            payload = panels.get(("story", key)) or draft(title, summary, json.loads(original or "[]"))
        panels[("story", key)] = payload
        if payload["reviewed_on"]:
            for c in payload["claims"]:
                for report in c["reports"]:
                    if report["stance"] != "context":
                        linked[link_key(report["url"])].append((payload["reviewed_on"], key, c))

    for entry, title, excerpt in db.execute("""
        SELECT entry_id, title, clean_summary FROM serve.article_detail ORDER BY entry_id
    """).fetchall():
        name, url, identity = sources.get(entry, (None, None, None))
        if entry in articles:
            payload = review(articles[entry], title, {name: {identity: url}}, ledger)
            check_excerpts(db, payload["claims"], {entry: name})
        elif ("story", entry) in panels:
            payload = panels[("story", entry)]
        elif identity in linked:
            # Show only claims made or challenged by this article. Retain the comparison.
            matches = linked[identity]
            payload = dict(reviewed_on=min(d for d, _, _ in matches),
                           source_story_ids=sorted({key for _, key, _ in matches}),
                           claims=[c for _, _, c in matches])
        else:
            payload = panels.get(("article", entry)) or candidates(title, excerpt, name, url)
        panels[("article", entry)] = payload
    for kind, pages in (("story", stories), ("article", articles)):
        if any((kind, key) not in panels for key in pages):
            raise ValueError(f"Unmatched {kind} review")
    attach_coverage(db, panels, coverage_file or {}, ledger.get("references", {}), gold_table)
    db.execute("""
        CREATE OR REPLACE TABLE serve.claim_reviews (
            page_type VARCHAR, page_id VARCHAR, payload VARCHAR NOT NULL,
            PRIMARY KEY (page_type, page_id)
        )
    """)
    if panels:
        db.executemany("INSERT INTO serve.claim_reviews VALUES (?, ?, ?)",
                       [(kind, key, json.dumps(p, ensure_ascii=False)) for (kind, key), p in panels.items()])
