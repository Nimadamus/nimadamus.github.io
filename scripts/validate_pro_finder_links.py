#!/usr/bin/env python3
"""Check every link into the BetLegend Pro matchup finder against the live team lists.

Fails (exit 1) when a /pro/app/?sport=..&team=..&opp=.. link anywhere on the site names a sport,
team or filter the app would not understand, or when a preview page about two pro teams has no
link. Teams are matched exactly the way the app does it (frontend/src/lib/teamName.ts).

    python scripts/validate_pro_finder_links.py
"""
import collections
import html
import json
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pro_finder_links as pf  # noqa: E402

ROOT = Path(pf.ROOT)
API = "https://blp-api.trustmyrecord.com/api/guest/teams/"
ALLOWED = {"where": {"away", "home", "all"}, "years": {"3", "5", "10", "all"}, "fav": {"team_1", "team_2"},
           "spread": {"close", "moderate", "large"}, "season": {"regular", "postseason"},
           "last1": {"win", "loss"}, "last2": {"win", "loss"}, "b2b": {"team_1", "team_2"}}
IGNORED = {"sport", "team", "opp", "utm_source", "utm_medium", "utm_campaign", "utm_content"}
LINK = re.compile(r'href="((?:https://www\.betlegendpicks\.com)?/pro/app/\?[^"]*)"')


def resolve(name, teams):
    if name in teams:
        return name
    norm = lambda x: re.sub(r"[^a-z0-9 ]", "", x.lower()).strip()  # noqa: E731
    n = norm(name)
    exact = [t for t in teams if norm(t) == n]
    if exact:
        return exact[0]
    whole = [t for t in teams if n and (norm(t).endswith(" " + n) or norm(t).startswith(n + " "))]
    if len(whole) == 1:
        return whole[0]
    hits = [t for t in teams if n and n in norm(t)]
    return hits[0] if len(hits) == 1 else ""


def live_teams():
    out = {}
    for sport in pf.NICKS:
        req = urllib.request.Request(API + sport, headers={"User-Agent": "Mozilla/5.0"})
        out[sport] = json.load(urllib.request.urlopen(req, timeout=60))["teams"]
    return out


def check(url, teams):
    q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(html.unescape(url)).query))
    sport = q.get("sport", "")
    if sport not in teams:
        return f"unknown sport {sport!r}"
    if "team" in q or "opp" in q:
        a, b = resolve(q.get("team", ""), teams[sport]), resolve(q.get("opp", ""), teams[sport])
        if not a or not b or a == b:
            return f"{q.get('team')!r} / {q.get('opp')!r} do not resolve to two {sport} teams"
    for k, v in q.items():
        if k not in IGNORED and v not in ALLOWED.get(k, ()):
            return f"unknown filter {k}={v}"
    return None


def main():
    teams = live_teams()
    files = subprocess.check_output(["git", "ls-files", "--cached", "--others", "--exclude-standard", "*.html"],
                                    cwd=ROOT, text=True).splitlines()
    problems, links, previews = [], collections.Counter(), 0
    for rel in files:
        path = ROOT / rel
        if rel.startswith("pro/app/") or not path.exists():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for url in LINK.findall(text):
            links[rel.split("/")[0] if "/" in rel else "site pages"] += 1
            bad = check(url, teams)
            if bad:
                problems.append(f"{rel}: {bad}")
        name = path.name
        if "/" not in rel and "preview" in name and not pf.BLOCK_RE.search(text):
            sport = pf.SPORT_TOKEN.search(name)
            if 'http-equiv="refresh"' not in text and pf.slug_matchup(name, sport.group(1).upper() if sport else None):
                problems.append(f"{rel}: two team preview without a BetLegend Pro link")
        elif "/" not in rel and "preview" in name:
            previews += 1
            title = re.search(r"<title>(.*?)</title>", text, re.S)
            q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(html.unescape(LINK.search(text).group(1))).query))
            about = (html.unescape(title.group(1)) if title else "") + " " + name.replace("-", " ")
            for k in ("team", "opp"):
                if q[k].lower() not in about.lower():
                    problems.append(f"{rel}: link names {q[k]}, the page does not")
    for p in problems:
        print("  [BAD]", p)
    print(f"[validate_pro_finder_links] {sum(links.values())} links checked against the live team lists, "
          f"{previews} preview pages linked, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
