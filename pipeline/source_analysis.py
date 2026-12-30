"""Trace selected reporting chains and show observable framing without rating ideology."""
from datetime import date
import json
from itertools import combinations
import re

if __package__:
    from .publication import link_key, source_host
else:
    from publication import link_key, source_host


# A credit is a byline signal. It is never enough to infer that a whole article was copied.
CREDITS = (
    (r"\baustralian associated press\b", "Australian Associated Press"),
    (r"\b(?:associated press|AP)\b", "Associated Press"),
    (r"\b(?:agence france[ -]presse?|AFP)\b", "Agence France-Presse"),
    (r"\breuters\b", "Reuters"),
    (r"\bpress association\b", "Press Association"),
    (r"\bpolitifact\b", "PolitiFact"),
    (r"\band agencies\b", "Unnamed agencies"),
)
CUES = (
    ("Attribution", r"\b(?:says?|said|according to|reports?|tells?|claims?|police say)\b"),
    ("Uncertainty", r"\b(?:could|might|may|suggests?|appears?|seems?|likely|possibly|reportedly|alleged(?:ly)?)\b"),
    ("Urgency", r"\b(?:urgent(?:ly)?|immediately|breaking news|must act|right now|take now)\b"),
    ("Evaluation", r"\b(?:shocking|stunning|spectacular|outrageous|brilliant|groundbreaking|disastrous|devastating|remarkable|bizarre|terrifying|game[ -]changing)\b"),
    ("Magnitude", r"\b(?:biggest|largest|smallest|record.high|record.low|millions|billions|thousands|hundreds|doubles?|triples?)\b"),
    ("Question", r"\?\s*$"),
)
STATUSES = {"single", "shared", "relayed", "mixed", "limited", "unclear", "independent"}


def credit(author):
    return next((name for pattern, name in CREDITS if re.search(pattern, author or "", re.I)), None)


def wording(headline):
    signals = []
    for label, pattern in CUES:
        for match in re.finditer(pattern, headline, re.I):
            word = match.group().strip()
            # Skip the month and common names. The matched text remains visible to the reader.
            if word == "May" or (word.lower() == "may" and re.match(r"\s+\d", headline[match.end():])):
                continue
            if label == "Attribution" and word.lower() in {"report", "claim", "tell"}:
                continue
            signals.append({"label": label, "word": word})
            break
    return signals


def shared_text(left, right):
    """High overlap in long passages warrants inspection, never a copying verdict."""
    def phrases(text):
        words = re.findall(r"[^\W_]+", text.casefold())
        if len(words) < 100:
            return set()
        return {tuple(words[i:i+7]) for i in range(len(words)-6)}
    a, b = phrases(left), phrases(right)
    return min(len(a), len(b)) >= 80 and len(a & b) / len(a | b) >= .75


def inspect_pairs(reports, texts):
    signals = []
    for x, y in combinations(reports, 2):
        if (x["name"] == y["name"] or source_host(x["url"]) == source_host(y["url"])
                or link_key(x["url"]) == link_key(y["url"])):
            continue
        pair = f"{x['name']} and {y['name']}"
        if x["agency"] and x["agency"] != "Unnamed agencies" and x["agency"] == y["agency"]:
            signals.append(f"{pair} both credit {x['agency']}. Their articles may share reporting.")
        if shared_text(texts.get(x["url"], ""), texts.get(y["url"], "")):
            signals.append(f"{pair} share extensive passages. A common statement or republication could explain the overlap.")
    return signals


def report_row(source, evidence, meta, is_note=False):
    name, title, url = source
    if not source_host(url):
        raise ValueError(f"Unknown link for {name}")
    if evidence and evidence.get("publisher", name) != name:
        raise ValueError(f"Publisher mismatch for {name}")
    # Digest source cards contain our own short titles, which must never be scored as a publisher's words.
    if "headline" in evidence and not is_note:
        raise ValueError("Only a source note can carry a separately reviewed headline")
    headline = evidence.get("headline", "" if is_note else title)
    phrase = evidence.get("phrase")
    if evidence and (not phrase or not phrase.strip() or phrase not in headline or not evidence["note"].strip()):
        raise ValueError(f"Unmatched framing phrase for {name}: {phrase}")
    attribution = evidence.get("credit")
    if attribution and (len(attribution.split()) > 20 or not attribution.strip() or attribution not in meta["body"]):
        raise ValueError(f"Missing credit in saved text for {name}")
    return dict(name=name, headline=headline, url=url, phrase=phrase, role=evidence.get("role"),
                note=evidence.get("note"), agency=meta["agency"], attribution=attribution,
                cues=wording(headline), supplied_headline=bool(evidence.get("headline")))


def reference(key, reports, references):
    if not key:
        return None
    if key in reports:
        return dict(title=reports[key]["name"], url=reports[key]["url"])
    ref = references.get(key)
    if not ref or not ref["title"].strip() or not source_host(ref["url"]) or not ref["url"].startswith("https://"):
        raise ValueError(f"Invalid origin reference: {key}")
    return dict(title=ref["title"], url=ref["url"])


def wire_candidates(entries, metadata):
    """Suggest same-topic agency articles. Only explicitly reviewed matches get linked."""
    groups = {}
    for entry, (publisher, title, _) in entries.items():
        name = metadata[entry]["agency"]
        if not name or name == "Unnamed agencies":
            continue
        tokens = set(re.findall(r"[a-z]{4,}", title.casefold()))
        tokens -= {"with", "says", "about", "after", "this", "that", "were", "from", "before", "their"}
        groups.setdefault(name, []).append((entry, publisher, tokens))
    return {frozenset((a, b)) for group in groups.values()
            for (a, pa, x), (b, pb, y) in combinations(group, 2)
            if pa != pb and len(x & y) >= 4 and 3 * len(x & y) >= min(len(x), len(y))}


def framing_fields(page):
    if not page:
        return {}
    if not page.get("alternative", "").strip() or not page.get("question", "").strip().endswith("?"):
        raise ValueError("A reviewed comparison needs an attributed rewrite and a reader question")
    return dict(alternative=page["alternative"], question=page["question"])


def validate_firsthand(reports, signals):
    """Only allow independent reporting after a specific, explicit source review."""
    records = {r.get("attribution", "").strip().casefold() for r in reports if r.get("attribution")}
    if (signals or len(records) != len(reports) or len(reports) < 2
            or any(r["agency"] or r["role"] != "Firsthand reporting" for r in reports)):
        raise ValueError("Independence requires separate, checked firsthand accounts")


def compare(key, ids, page, entries, metadata, panel, reviewed, references, digest):
    selected = page.get("reports", {})
    keep = {}
    links = set()
    for entry in sorted(ids, key=lambda e: e not in selected):
        if entry not in entries:
            raise ValueError(f"Missing source for {key}")
        source = entries[entry]
        identity = link_key(source[2])
        if identity in links:
            continue
        links.add(identity)
        keep[entry] = report_row(source, selected.get(entry, {}), metadata[entry], digest)
    reports = list(keep.values())
    publishers = {r["name"] for r in reports}
    solo = len(publishers) == 1
    status = page.get("status", "single" if solo else "unclear")
    if page:
        if set(keep) != set(selected) or not selected:
            raise ValueError(f"Stale report list for {key}")
        if (status not in STATUSES or (status == "single") != solo
                or len({source_host(r["url"]) for r in reports}) < len(publishers)):
            raise ValueError(f"Invalid source comparison for {key}")
        if not all(page[field].strip() for field in ("focus", "origin", "explanation", "framing")):
            raise ValueError(f"Missing rationale for {key}")
        if status == "relayed" and not any(r["attribution"] for r in reports):
            raise ValueError("A relay requires a saved attribution")
        notes = page.get("agreements", {})
        matches = {c["text"]: c for c in panel["claims"] if c["coverage"] == "agreement"}
        if set(matches) != set(notes) or any(not v.strip() for v in notes.values()):
            raise ValueError(f"Check claim-level sourcing for {key}")
        for text, claim in matches.items():
            claim["origin_note"] = notes[text]
    texts = {r["url"]: metadata[i]["body"] for i, r in keep.items()}
    signals = inspect_pairs(reports, texts)
    if status == "independent":
        validate_firsthand(reports, signals)
    return dict(story_id=key, reviewed_on=reviewed if page else None, status=status,
                publisher_count=len(publishers), feed_count=len(ids), reports=reports,
                focus=page.get("focus"), origin=page.get("origin"), explanation=page.get("explanation"),
                framing=page.get("framing"), reference=reference(page.get("reference"), keep, references),
                signals=signals, **framing_fields(page))


def attach_coverage(db, panels, ledger, references, gold_table=None):
    """Join only exact URL identities. Carry saved assessments across offline editions."""
    reviewed = ledger.get("reviewed_on")
    if ledger and date.fromisoformat(reviewed) > date.today():
        raise ValueError("Future coverage date")
    stories, articles = ledger.get("stories", {}), ledger.get("articles", {})
    entries = {entry: (name, title, url) for entry, name, title, url in db.execute(
        "SELECT entry_id, source_name, title, link FROM serve.story_sources").fetchall()}
    metadata = {e: dict(agency=None, body="") for e in entries}
    if gold_table:
        if gold_table not in ("gold.news_articles", "archive.gold.news_articles"):
            raise ValueError("Unsupported archive")
        for entry, author, body in db.execute(f"""
            SELECT a.entry_id, a.author, a.full_text FROM {gold_table} a
            JOIN serve.story_sources s USING (entry_id)
        """).fetchall():
            metadata[entry] = dict(agency=credit(author), body=body or "")
    digests = {key for kind, key in panels if kind == "article" and ("story", key) in panels}
    linked = {}
    source_notes = set()
    for key, raw in db.execute("SELECT story_id, entry_ids FROM serve.compiled_stories ORDER BY story_id").fetchall():
        panel = panels["story", key]
        ids = json.loads(raw)
        if key in digests:
            source_notes.update(ids)
        if key in stories or not panel.get("analysis"):
            panel["analysis"] = compare(key, ids, stories.get(key, {}), entries, metadata,
                                        panel, reviewed, references, key in digests)
        analysis = panel["analysis"]
        # Multiple feed entries may point to a single article in the same story.
        for identity in {link_key(entries[entry][2]) for entry in ids}:
            linked.setdefault(identity, []).append((key, panel))
    pairs = ledger.get("pairs", {})
    matched = set()
    candidates = wire_candidates(entries, metadata)
    for primary, page in pairs.items():
        ids = list(page["reports"])
        if (primary not in ids or len(ids) != 2 or page["status"] != "wire" or
                frozenset(ids) not in candidates or metadata[primary]["agency"] != page["origin"] or
                any(("article", e) not in panels or e in matched or e in articles or
                    link_key(entries[e][2]) in linked for e in ids)):
            raise ValueError(f"Unverified or overlapping agency match: {primary}")
        records = [report_row(entries[e], page["reports"][e], metadata[e]) for e in ids]
        analysis = dict(story_id=None, canonical_article=primary, reviewed_on=reviewed,
                        status="wire", publisher_count=2, feed_count=2, reports=records,
                        focus=page["focus"], origin=page["origin"], explanation=page["explanation"],
                        framing=page["framing"], reference=None, signals=[], **framing_fields(page))
        for entry in ids:
            panels["article", entry]["analysis"] = analysis
            matched.add(entry)
    for (kind, key), panel in panels.items():
        if kind != "article" or key in digests or key not in entries:
            continue
        name, _, url = entries[key]
        item = articles.get(key)
        matches = linked.get(link_key(url), [])
        if item:
            row = report_row(entries[key], item, metadata[key])
            panel["analysis"] = dict(story_id=None, reviewed_on=reviewed, status="single",
                publisher_count=1, feed_count=1, reports=[row], focus=None, origin=None, explanation=None,
                framing=None, reference=reference(item["reference"], {}, references), signals=[], **framing_fields(item))
        elif len(matches) == 1:
            _, parent = matches[0]
            panel["analysis"] = parent["analysis"]
            parent_claims = {c["text"]: c for c in parent["claims"]}
            for c in panel["claims"]:
                if c["text"] in parent_claims and "origin_note" in parent_claims[c["text"]]:
                    c["origin_note"] = parent_claims[c["text"]]["origin_note"]
        elif not panel.get("analysis"):
            row = report_row(entries[key], {}, metadata[key], key in source_notes)
            panel["analysis"] = dict(story_id=None, reviewed_on=None, status="single",
                publisher_count=1, feed_count=1, reports=[row], focus=None, origin=None, explanation=None,
                framing=None, reference=None, signals=[])
    for kind, pages in (("story", stories), ("article", articles)):
        if any(not panels.get((kind, key), {}).get("analysis") for key in pages):
            raise ValueError(f"Unknown {kind} in coverage file")
