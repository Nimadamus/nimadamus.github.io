#!/usr/bin/env python3
"""
BLOCKING guard: fail if index.html's STATIC html is missing the newest
published pages as real <a href> links. This is the piece that was missing
every prior time this "got fixed" and then silently went stale -- without a
guard, the static crawl block froze and Googlebot stopped discovering daily
pages. Runs in pre-commit and in ATLAS Phase 12.

Checks the newest entry from each live data source is present in index.html:
  - newest homepage-picks-data.js pick url
  - newest featured-games-data.js page
  - newest entry of each IN-SEASON sport calendar (>=1 entry in last 10 days)
Exit 0 = all present. Exit 1 = stale (lists what is missing).
"""
import os, re, sys, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, "index.html")
PICKS = os.path.join(ROOT, "homepage-picks-data.js")
FEATURED = os.path.join(ROOT, "featured-games-data.js")
SCRIPTS = os.path.join(ROOT, "scripts")
RECENT_DAYS = 10


def read(p):
    with open(p, "r", encoding="utf-8") as f:
        return f.read()


def newest_pick_url():
    body = read(PICKS)
    body = body[body.index("HOMEPAGE_PICKS"):]
    for blk in re.findall(r"\{[^{}]*\}", body):
        m = re.search(r'url\s*:\s*"([^"]+\.html)"', blk)
        if m:
            d = re.search(r'date\s*:\s*"([A-Za-z]+ [0-9]{1,2}, [0-9]{4})"', blk)
            iso = datetime.datetime.strptime(d.group(1), "%B %d, %Y").date().isoformat() if d else None
            return ("homepage-picks-data.js (newest pick)", m.group(1), iso)
    return None


def newest_dated(path, label):
    if not os.path.exists(path):
        return None
    rows = re.findall(r'date:\s*"([0-9]{4}-[0-9]{2}-[0-9]{2})"\s*,\s*page:\s*"([^"]+\.html)"', read(path))
    if not rows:
        return None
    rows.sort(key=lambda r: r[0], reverse=True)
    date, page = rows[0]
    return (label, page, date)


def main():
    html = read(INDEX)
    from sync_homepage_crawl_links import stamp_head
    try:
        if stamp_head(html) != html:
            print("[FAILED] Homepage metadata differs from the evergreen publishing template.")
            return 1
    except ValueError as exc:
        print("[FAILED]", exc)
        return 1
    today = datetime.date.today()
    cutoff = (today - datetime.timedelta(days=RECENT_DAYS)).isoformat()
    required = []

    p = newest_pick_url()
    # homepage-picks-data.js froze Sep 25 2026 (picks post to blog.html now), so its newest pick is
    # only required while it is recent; after that newer pages rightly push it out of the crawl list.
    if p and (p[2] is None or p[2] >= cutoff):
        required.append((p[0], p[1]))

    f = newest_dated(FEATURED, "featured-games-data.js (newest featured)")
    if f and f[2] >= cutoff:
        required.append((f[0], f[1]))

    for fn in sorted(os.listdir(SCRIPTS)):
        if fn.endswith("-calendar.js") and fn != "featured-games-calendar.js":
            r = newest_dated(os.path.join(SCRIPTS, fn), f"{fn} (newest in-season preview)")
            if r and r[2] >= cutoff:   # only enforce sports active in the last 10 days
                required.append((r[0], r[1]))

    missing = [(label, page) for (label, page) in required if f'href="{page}"' not in html]
    if missing:
        print("[FAILED] index.html static HTML is STALE - Googlebot cannot discover these daily pages:")
        for label, page in missing:
            print(f"   MISSING <a href>: {page}   <- {label}")
        print("\nFix: python scripts/sync_homepage_crawl_links.py  (then re-stage index.html)")
        return 1

    months = {m: i for i, m in enumerate(
        ["January","February","March","April","May","June","July","August",
         "September","October","November","December"], 1)}

    def parse_label(s):
        m = re.match(r"([A-Za-z]+)\s+(\d{1,2}),\s*(\d{4})$", (s or "").strip())
        if not m or m.group(1) not in months:
            return None
        return datetime.date(int(m.group(3)), months[m.group(1)], int(m.group(2)))

    stamp = re.search(r"Browse game previews and analysis by publication date. Updated ([A-Za-z]+ \d{1,2}, \d{4})", html)
    if not stamp:
        print("[FAILED] index.html missing 'Browse game previews and analysis by publication date. Updated' stamp.")
        print("Fix: python scripts/sync_homepage_crawl_links.py")
        return 1
    stamp_d = parse_label(stamp.group(1))
    if not stamp_d or (today - stamp_d).days > 3:
        print(f"[FAILED] Static crawl links stamp is stale: {stamp.group(1)}")
        print("Fix: python scripts/sync_homepage_crawl_links.py")
        return 1

    grid = ""
    gs = html.find("<!--ANALYSIS_GRID_START-->")
    ge = html.find("<!--ANALYSIS_GRID_END-->")
    if gs != -1 and ge > gs:
        grid = html[gs:ge]
    times = [parse_label(t) for t in re.findall(r"<time>([^<]+)</time>", grid)]
    times = [t for t in times if t]
    if not times:
        print("[FAILED] Latest Analysis grid has no dated cards.")
        print("Fix: python scripts/sync_homepage_crawl_links.py")
        return 1
    newest = max(times)
    # The daily analysis has posted to blog.html since Sep 2026, so the newest post there counts too. Without this the
    # frozen homepage cards blocked every new article once the last card was 10 days old (Dec 24 2026).
    for d in re.findall(r'id="post-(\d{8})-', read(os.path.join(ROOT, "blog.html"))):
        try:
            posted = datetime.datetime.strptime(d, "%Y%m%d").date()
        except ValueError:
            continue
        if newest < posted <= today:
            newest = posted
    if (today - newest).days > 10:
        print(f"[FAILED] Newest analysis (homepage cards and blog.html) is {newest.isoformat()} (>{10} days old).")
        print("Fix: python scripts/sync_homepage_crawl_links.py")
        return 1

    print(f"[PASSED] index.html static HTML carries all {len(required)} newest pages as crawlable links.")
    print(f"[PASSED] crawl stamp {stamp.group(1)}; newest analysis {newest.isoformat()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
