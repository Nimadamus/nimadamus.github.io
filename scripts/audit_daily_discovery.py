#!/usr/bin/env python3
"""Audit daily publishing discovery, indexability, freshness, and navigation.

The audit intentionally fails on the latest generated surfaces only. It is a
deployment guard against fresh regressions, not a full historical SEO cleanup.
"""

from __future__ import annotations

import argparse,hashlib,json
from zoneinfo import ZoneInfo
from featured_reading import links, TARGETS
import datetime as dt
import re
import sys
import urllib.error
import urllib.robotparser
import urllib.request
from pathlib import Path
from xml.etree import ElementTree as ET


REPO = Path(__file__).resolve().parents[1]
BASE_URL = "https://www.betlegendpicks.com"
CURRENT_MONTH_PREFIX = dt.date.today().strftime("%Y-%m")
CURRENT_MONTH_LABEL = dt.date.today().strftime("%B %Y")
NAV_TOKENS = ["Handicapping Hub", "Game Previews", "Resources", "Game of the Day"]
SPORT_INDEXES = {
    "mlb": "mlb-previews.html",
    "nba": "nba-previews.html",
    "nhl": "nhl-previews.html",
}
# Approximate offseason windows (month, day) - (start, end), inclusive, where
# a sport genuinely has no games and no new preview content is expected.
# Generous rather than precise: better to under-cover (start blocking a few
# days late/early) than to mistake real content silence during the season for
# an offseason gap. Added Aug 1 2026 after this check hard-failed CI for
# NBA (season ends mid-June, next tips off in October) with no way to pass
# until October - a flat 7-day rule has no seasonal awareness on its own.
SPORT_OFFSEASON = {
    "nba": ((6, 20), (10, 15)),
    "nhl": ((6, 20), (10, 1)),
    "mlb": ((11, 5), (3, 15)),
}


def in_offseason(sport: str, today: dt.date) -> bool:
    window = SPORT_OFFSEASON.get(sport)
    if not window:
        return False
    (start_m, start_d), (end_m, end_d) = window
    start = dt.date(today.year, start_m, start_d)
    end = dt.date(today.year, end_m, end_d)
    if start <= end:
        return start <= today <= end
    # Window wraps the new year (e.g. MLB: Nov 5 -> Mar 15)
    return today >= start or today <= end
DATE_RE = re.compile(
    r"(january|february|march|april|may|june|july|august|september|october|november|december)-(\d{1,2})-(\d{4})",
    re.I,
)
MONTHS = {
    "january": "01",
    "february": "02",
    "march": "03",
    "april": "04",
    "may": "05",
    "june": "06",
    "july": "07",
    "august": "08",
    "september": "09",
    "october": "10",
    "november": "11",
    "december": "12",
}


class AuditError(Exception):
    pass


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Audit the public website instead of local files.")
    parser.add_argument("--max-age-days", type=int, default=7)
    parser.add_argument("--base-url", default=BASE_URL)
    parser.add_argument("--daily-only",action="store_true",help="Isolate daily delivery from the additional mandatory long-form checks")
    return parser.parse_args()


def local_read(rel: str) -> tuple[int, dict[str, str], str]:
    if rel.startswith(BASE_URL + "/"):
        rel = rel[len(BASE_URL) + 1 :]
    path = REPO / rel
    if rel in {"", "/"}:
        path = REPO / "index.html"
    if not path.exists():
        raise AuditError(f"Missing local file: {rel}")
    return 200, {}, path.read_text(encoding="utf-8", errors="ignore")


def live_read(rel_or_url: str, base_url: str) -> tuple[int, dict[str, str], str]:
    url = rel_or_url if rel_or_url.startswith("http") else base_url.rstrip("/") + "/" + rel_or_url.lstrip("/")
    req = urllib.request.Request(url, headers={"User-Agent": "BetLegend discovery audit"})
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            body = response.read().decode("utf-8", errors="ignore")
            headers = {k.lower(): v for k, v in response.headers.items()}
            return response.status, headers, body
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="ignore")
        headers = {k.lower(): v for k, v in exc.headers.items()}
        return exc.code, headers, body


def read(rel: str, args: argparse.Namespace) -> tuple[int, dict[str, str], str]:
    return live_read(rel, args.base_url) if args.live else local_read(rel)


def html_files() -> list[str]:
    return sorted(path.relative_to(REPO).as_posix() for path in REPO.glob("*.html"))


def date_from_filename(name: str) -> str | None:
    match = DATE_RE.search(name)
    if not match:
        return None
    month, day, year = match.groups()
    return f"{year}-{MONTHS[month.lower()]}-{int(day):02d}"


def latest_sport_page(sport: str) -> tuple[str, str]:
    # URLs are dateless (May 3, 2026 directive), so the post date comes from the
    # generated calendar data, not the filename. ARCHIVE_DATA is newest-first.
    cal = REPO / "scripts" / f"{sport}-calendar.js"
    candidates = []
    if cal.exists():
        content = cal.read_text(encoding="utf-8", errors="ignore")
        for page_date, rel in re.findall(
            r'\{\s*date:\s*"(\d{4}-\d{2}-\d{2})",\s*page:\s*"([^"]+)"', content
        ):
            name = Path(rel).name.lower()
            # The previews-discovery audit gates on PREVIEW content. Standalone
            # pick / prediction pages are a separate section/template, and hub /
            # archive / record pages are not daily previews.
            if any(v in name for v in ("-history.", "-ats.", "splits", "trends")):continue
            if "archive" in name or "record" in name or "previews.html" in name:
                continue
            if "pick" in name or "prediction" in name:
                continue
            if not (REPO / rel).exists():
                continue
            candidates.append((page_date, rel))
    if not candidates:
        # Fallback for sports whose calendar data is missing: legacy dated slugs.
        for rel in html_files():
            name = Path(rel).name.lower()
            if sport not in name or "archive" in name or "record" in name:
                continue
            if "pick" in name or "prediction" in name:
                continue
            page_date = date_from_filename(name)
            if page_date:
                candidates.append((page_date, rel))
    if not candidates:
        raise AuditError(f"No dated {sport.upper()} page candidates found")
    return max(candidates)


def featured_entries() -> list[tuple[str, str]]:
    path = REPO / "featured-games-data.js"
    if not path.exists():
        raise AuditError("Missing featured-games-data.js")
    content = path.read_text(encoding="utf-8", errors="ignore")
    entries = re.findall(r'date:\s*"(\d{4}-\d{2}-\d{2})"\s*,\s*page:\s*"([^"]+)"', content)
    if not entries:
        raise AuditError("No FEATURED_GAMES entries found")
    return entries


def latest_featured_page() -> tuple[str, str]:
    return max(featured_entries())


def sitemap_urls(args: argparse.Namespace) -> set[str]:
    status, _, content = read("sitemap.xml", args)
    if status != 200:
        raise AuditError(f"sitemap.xml returned HTTP {status}")
    root = ET.fromstring(content.encode("utf-8"))
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    child_locs = [el.text or "" for el in root.findall("sm:sitemap/sm:loc", ns)]
    urls = {el.text or "" for el in root.findall("sm:url/sm:loc", ns)}
    for loc in child_locs:
        status, _, child = read(loc, args)
        if status != 200:
            raise AuditError(f"Child sitemap {loc} returned HTTP {status}")
        child_root = ET.fromstring(child.encode("utf-8"))
        urls.update(el.text or "" for el in child_root.findall("sm:url/sm:loc", ns))
    return urls


def canonical(content: str) -> str | None:
    match = re.search(r'<link[^>]+rel=["\']canonical["\'][^>]+href=["\']([^"\']+)["\']', content, re.I)
    if not match:
        match = re.search(r'<link[^>]+href=["\']([^"\']+)["\'][^>]+rel=["\']canonical["\']', content, re.I)
    return match.group(1).strip() if match else None


def has_noindex(content: str, headers: dict[str, str]) -> bool:
    if "noindex" in headers.get("x-robots-tag", "").lower():
        return True
    robots = re.findall(r'<meta[^>]+name=["\']robots["\'][^>]+content=["\']([^"\']+)["\']', content, re.I)
    robots += re.findall(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+name=["\']robots["\']', content, re.I)
    return any("noindex" in value.lower() for value in robots)


def robots_allows(rel: str, args: argparse.Namespace) -> bool:
    status, _, robots = read("robots.txt", args)
    if status != 200:
        raise AuditError(f"robots.txt returned HTTP {status}")
    parser = urllib.robotparser.RobotFileParser()
    parser.set_url(args.base_url.rstrip("/") + "/robots.txt")
    parser.parse(robots.splitlines())
    full_url = args.base_url.rstrip("/") + "/" + rel.lstrip("/")
    return parser.can_fetch("*", full_url)


def require_page(rel: str, args: argparse.Namespace, urls: set[str], allow_canonical_target: bool = False) -> str:
    status, headers, content = read(rel, args)
    if status != 200:
        raise AuditError(f"{rel} returned HTTP {status}")
    if has_noindex(content, headers):
        raise AuditError(f"{rel} is noindexed")
    if not robots_allows(rel, args):
        raise AuditError(f"{rel} is blocked by robots.txt")
    if not re.search(r"<title>\s*[^<]+", content, re.I):
        raise AuditError(f"{rel} has blank or missing title")
    if not (
        re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\'][^"\']+', content, re.I)
        or re.search(r'<meta[^>]+content=["\'][^"\']+["\'][^>]+name=["\']description["\']', content, re.I)
    ):
        raise AuditError(f"{rel} is missing meta description")
    full_url = args.base_url.rstrip("/") + "/" + rel.lstrip("/")
    canon = canonical(content)
    if not canon:
        raise AuditError(f"{rel} is missing a canonical tag")
    if canon and not allow_canonical_target and canon.rstrip("/") != full_url.rstrip("/"):
        raise AuditError(f"{rel} canonical mismatch: {canon}")
    if full_url not in urls:
        raise AuditError(f"{rel} is missing from sitemap")
    if not all(token in content for token in NAV_TOKENS):
        raise AuditError(f"{rel} is missing current full navigation tokens")
    return content


def assert_linked(source_rel: str, target_rel: str, args: argparse.Namespace) -> None:
    status, _, content = read(source_rel, args)
    if status != 200:
        raise AuditError(f"{source_rel} returned HTTP {status}")
    if target_rel.lstrip("/") not in content:
        raise AuditError(f"{target_rel} is not linked from {source_rel}")


def assert_surfaces_latest(source_rel: str, target_rel: str, args: argparse.Namespace) -> None:
    """The permanent Featured Game hub surfaces the newest featured page either
    by a static link OR via the documented data-driven redirect (it loads
    featured-games-data.js and window.location.replace to the newest entry).
    The redirect is always-current, so it satisfies the no-stale-hub intent."""
    status, _, content = read(source_rel, args)
    if status != 200:
        raise AuditError(f"{source_rel} returned HTTP {status}")
    if target_rel.lstrip("/") in content:
        return
    if "featured-games-data.js" in content and "location.replace" in content:
        return
    raise AuditError(
        f"{source_rel} neither links {target_rel} nor redirects via featured-games-data.js"
    )


def assert_reachable_from_hub(hub_rel: str, target_rel: str, sport: str, args: argparse.Namespace) -> None:
    """A JS-driven previews hub reaches every dated page through its sport
    calendar (ARCHIVE_DATA in scripts/<sport>-calendar.js), not a static <a> in
    the hub HTML. Accept either a static link OR presence in that calendar JS."""
    status, _, content = read(hub_rel, args)
    if status != 200:
        raise AuditError(f"{hub_rel} returned HTTP {status}")
    target = target_rel.lstrip("/")
    if target in content:
        return
    js_status, _, js = read(f"scripts/{sport}-calendar.js", args)
    if js_status == 200 and target in js:
        return
    raise AuditError(
        f"{target_rel} is not reachable from {hub_rel} (no static link and not in {sport} calendar)"
    )


def in_place_coverage(page,args,today):
    # Only accept dated research on the indexed page itself. Never infer a
    # publication date from a refreshed scoreboard, game date or file mtime.
    manifest=REPO/'.github/matchup-evidence.json'
    if not manifest.exists():return False
    item=json.loads(manifest.read_text('utf8')).get(page)
    if not item:return False
    checked=dt.datetime.fromisoformat(item['checked']).astimezone(ZoneInfo("America/Los_Angeles")).date()
    if not 0<=(today-checked).days<=args.max_age_days:return False
    body=read(page,args)[2].replace("\r\n","\n")
    m=re.search('<!--MATCHUP-NOTE-START-->(.*?)<!--MATCHUP-NOTE-END-->',body,re.S)
    if not m or hashlib.sha256(m[1].encode()).hexdigest()!=item['checksum']:return False
    if len(m[1].split())<260 or len(item['sources'])<4 or min(item['samples'])<5:return False
    if not all(x.replace('&','&amp;') in m[1] for x in item['sources']):return False
    dates=re.search('data-game-date="([0-9-]+)" data-through="([0-9-]+)"',m[1])
    if not dates:return False
    event,through=map(dt.date.fromisoformat,dates.groups())
    start=dt.datetime.fromisoformat(item["start"].replace("Z","+00:00"))
    if start.astimezone(ZoneInfo("America/New_York")).date()!=event:return False
    if dt.datetime.now(dt.timezone.utc)>=start:return False
    if not through<=checked<=event or (today-through).days>args.max_age_days or event<today:return False
    if 'id="'+item['id']+'"' not in m[1]:return False
    assert_linked('featured-game-calendar.html',page+'#'+item['id'],args)
    print(f'Verified in-place coverage {page} through {through}, event {event}, checked {checked}')
    return True


def audit(args: argparse.Namespace) -> None:
    urls = sitemap_urls(args)
    robots_status, _, robots = read("robots.txt", args)
    if robots_status != 200:
        raise AuditError(f"robots.txt returned HTTP {robots_status}")
    if f"Sitemap: {args.base_url.rstrip('/')}/sitemap.xml" not in robots:
        raise AuditError("robots.txt does not reference sitemap.xml")

    latest_featured_date, latest_featured = latest_featured_page()
    latest_date = dt.date.fromisoformat(latest_featured_date)
    today = dt.datetime.now(ZoneInfo("America/Los_Angeles")).date()
    overdue=[]
    if latest_date>today:raise AuditError("Future featured entry")
    # The long-form thread and daily posted wagers are distinct. Validate both.
    blog=require_page("blog.html",args,urls)
    rows=links(blog)
    home=read("index.html",args)[2]
    for d,(a,title) in rows.items():
        if d>today or (today-d).days>31:raise AuditError("Missing recent daily articles")
        for target in TARGETS:assert_linked(target,"blog.html#"+a,args)
    first=max(rows)
    if first!=next(iter(rows)) or (today-first).days>args.max_age_days:
        raise AuditError("Daily analysis stale or out of order")
    if "blog.html#"+rows[first][0] not in home:raise AuditError("Missing current homepage pick")
    if (today-latest_date).days>args.max_age_days and not in_place_coverage(TARGETS[0],args,today):
        overdue.append("Featured Game")
        print(f"::warning::Long-form Game of the Day stopped at {latest_date}. Daily analysis is current through {first}.")
    print(f"Latest daily analysis: {first} {rows[first][0]}")
    require_page(latest_featured.split("#")[0], args, urls)
    assert_surfaces_latest("featured-game-of-the-day.html", latest_featured, args)
    assert_linked("featured-game-calendar.html", latest_featured, args)

    recent_featured = [
        date for date, _ in featured_entries()
        if 0 <= (today - dt.date.fromisoformat(date)).days <= 31
    ]
    if len(recent_featured) < 2 and not args.daily_only:
        raise AuditError(f"Featured calendar data does not expose recent entries: {recent_featured}")

    for sport, index_rel in SPORT_INDEXES.items():
        status, _, index_content = read(index_rel, args)
        if status != 200:
            raise AuditError(f"{index_rel} returned HTTP {status}")
        # Hubs are JS-driven: the live archive calendar always exposes the current
        # month (sync_calendars always adds today's month). Verify the calendar is
        # present rather than grepping a brittle hardcoded month-name string.
        if "-calendar.js" not in index_content or 'id="month-select"' not in index_content:
            raise AuditError(f"{index_rel} is missing the live archive calendar")
        require_page(index_rel,args,urls)
        assert_linked("index.html", index_rel,args)
        slate=re.search(r'<section [^>]*id="current-slate" data-sport="'+sport+r'" data-updated="(\d{4}-\d{2}-\d{2})"[^>]*>(.*?)</section>',index_content,re.S)
        if not slate:raise AuditError("Missing dated schedule for "+sport)
        age=(today-dt.date.fromisoformat(slate[1])).days
        if age<0 or age>min(1,args.max_age_days):raise AuditError("Stale schedule for "+sport)
        if not in_offseason(sport,today) and ('<tbody>' not in slate[2] or '<td>' not in slate[2] or 'ESPN' not in slate[2]):raise AuditError("Missing sourced matchups for "+sport)
        page_date, page_rel = latest_sport_page(sport)
        # Freshness window, not calendar month: survives month rollovers and
        # tolerates legitimate playoff off-days/offseason gaps, while still
        # catching a sport that has genuinely gone stale.
        stale = (today - dt.date.fromisoformat(page_date)).days > args.max_age_days
        if stale and not in_offseason(sport, today) and not in_place_coverage(index_rel,args,today):
            overdue.append(sport)
            print(f"::warning::Last long-form {sport.upper()} preview {page_date}. Current schedule {slate[1]}.")
        require_page(page_rel, args, urls, allow_canonical_target=True)
        assert_reachable_from_hub(index_rel, page_rel, sport, args)

    if overdue and not args.daily_only:
        raise AuditError("Missing current long-form coverage: "+", ".join(overdue))
    print("Daily discovery passed." if args.daily_only else "Discovery audit passed.")
    print(f"Last standalone featured archive entry: {latest_featured_date} {latest_featured}")
    for sport in SPORT_INDEXES:
        page_date, page_rel = latest_sport_page(sport)
        print(f"Last standalone {sport.upper()} archive entry: {page_date} {page_rel}")


def main() -> int:
    args = parse_args()
    try:
        audit(args)
    except AuditError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
