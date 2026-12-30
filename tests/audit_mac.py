"""Run a repeatable, isolated, local-only Lighthouse sample of the reader experience."""
from datetime import datetime
import json
import os
from pathlib import Path
import shutil
from statistics import median
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "data/independence/audit"
LIGHTHOUSE = TOOLS / "node_modules/.bin/lighthouse"
SITE = "http://127.0.0.1:3000"
ROUTES = {
    "front": "/",
    "mixed": "/story/claude-desktop-test-20261229",
    "lead": "/article/house-ai-hearing-20261229",
    "text": "/article/992c15cdc864e1ebea3ea484525abbf3",
    "coverage": "/coverage",
    "wire": "/article/e4d4dc46cb8253e96f7ae6c9d94802d4",
}
CATEGORIES = ("performance", "accessibility", "best-practices", "seo")


def measure(name, path, output, env):
    runs = []
    for attempt in range(1, 4):
        target = output / f"{name}-{attempt}.json"
        subprocess.run([
            str(LIGHTHOUSE), SITE + path, "--quiet", "--output=json", f"--output-path={target}",
            "--chrome-flags=--headless --disable-background-networking --no-first-run",
            "--only-categories=" + ",".join(CATEGORIES), "--blocked-url-patterns=https://*",
        ], env=env, cwd=TOOLS, timeout=120, check=True)
        result = json.loads(target.read_text())
        if result.get("runtimeError") or result["finalDisplayedUrl"] != SITE + path:
            raise RuntimeError(f"Unexpected navigation. Inspect {target}")
        audits = result["audits"]
        scores = {k: round(result["categories"][k]["score"] * 100) for k in CATEGORIES}
        runs.append(dict(scores, lcp_ms=round(audits["largest-contentful-paint"]["numericValue"]),
                         cls=audits["cumulative-layout-shift"]["numericValue"],
                         tbt_ms=audits["total-blocking-time"]["numericValue"]))
        print(f"{name} {attempt}/3", runs[-1], flush=True)
    mid = {k: median(r[k] for r in runs) for k in runs[0]}
    return {"path": path, "median": mid, "samples": runs}


def main():
    if not LIGHTHOUSE.exists() or not shutil.which("node"):
        sys.exit("Install the local test tools described in docs/SOURCE_ANALYSIS.md")
    chrome = subprocess.check_output(
        ["node", "-p", "require('playwright').chromium.executablePath()"],
        cwd=ROOT / "frontend", text=True).strip()
    if not Path(chrome).is_file():
        sys.exit("The Playwright Chromium browser is missing.")
    output = TOOLS.parent / datetime.now().strftime("audit-%Y%m%d-%H%M%S")
    output.mkdir()
    print("Writing local reports to", output, flush=True)
    env = dict(os.environ, CHROME_PATH=chrome)
    results = {name: measure(name, path, output, env) for name, path in ROUTES.items()}
    (output / "summary.json").write_text(json.dumps(results, indent=2) + "\n")
    for result in results.values():
        median_run = result["median"]
        if (median_run["lcp_ms"] >= 2500 or median_run["cls"] >= .1
                or min(median_run[k] for k in CATEGORIES) < 90):
            sys.exit(f"Review the local audit for {result['path']}")
    print("PASS local mobile lab sample. Field experience is unmeasured.")


if __name__ == "__main__":
    main()
