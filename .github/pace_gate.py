#!/usr/bin/env python3
"""Hard weekly article limit for this blog (owner 2026-11-29).

The cap lives in .github/pace.json, committed here on purpose: it is NOT read
from the ai-os pace_plan at build time, so a manual merge to `main` cannot
bypass the indexation-based pace. Raise the number only when Google indexes
more of the blog (onradar: 3% indexed -> 1 new article/week).

An "article" = a root-level *.html that is not one of the site's fixed pages,
or a new _posts/*.md. Counted as ADDED in the last `window_days` days on the
reviewed revision, so the same check works for a pull request, a direct push
and the pace-gate commit status posted by ai-os.

    python3 .github/pace_gate.py [--rev SHA]
"""
import json
import re
import subprocess
import sys
from pathlib import Path


def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], capture_output=True, text=True)


ARGS = sys.argv[1:]
REV = ARGS[ARGS.index("--rev") + 1] if "--rev" in ARGS else "HEAD"
ROOT = Path(git("rev-parse", "--show-toplevel").stdout.strip())

_cfg = git("show", f"{REV}:.github/pace.json")
CFG = json.loads(_cfg.stdout) if _cfg.returncode == 0 else json.loads((ROOT / ".github/pace.json").read_text())
PER_WEEK = int(CFG["per_week"])
WINDOW = int(CFG["window_days"])

FIXED = {
    "index.html", "blog.html", "about.html", "contact.html", "privacy.html",
    "terms.html", "disclosure.html", "editorial-policy.html", "sitemap.html",
    "products.html", "care.html", "breeds.html", "tips.html",
    "news-and-events.html", "national-days.html", "404.html",
}


def added_files(days: int) -> list[str]:
    out = git("log", f"--since={days}.days", "--diff-filter=A", "--name-only",
              "--pretty=format:", REV).stdout
    return [p.strip() for p in out.splitlines() if p.strip()]


def is_article(path: str) -> bool:
    if path.startswith(("assets/", "_layouts/", "scripts/", ".github/", "_site/")):
        return False
    if "/" in path:
        return bool(re.fullmatch(r"_posts/.+\.(md|html)", path))
    return path.endswith(".html") and path not in FIXED


articles = [p for p in added_files(WINDOW) if is_article(p)]
print(f"new articles in the last {WINDOW} days: {len(articles)} (limit {PER_WEEK})")
for a in articles:
    print(f"  + {a}")
if len(articles) > PER_WEEK:
    print(f"::error::weekly article limit exceeded: {len(articles)} > {PER_WEEK}. "
          "Wait until older articles fall out of the window before merging another one.")
    sys.exit(1)
