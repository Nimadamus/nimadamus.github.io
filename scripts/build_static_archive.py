#!/usr/bin/env python3
"""
Build complete-archive.html: a STATIC, fully-crawlable index linking EVERY
daily content page (picks, featured games, sport previews) as real <a href>,
grouped by sport, newest-first. Linked from the homepage so Googlebot has a
crawl path to all historical pages - the months of pages that were only ever
reachable via client-side JS and so never got discovered/indexed.

Sources: homepage-picks-data.js + featured-games-data.js + scripts/*-calendar.js
for dated titles, then a disk scan of every content .html to catch anything the
data files miss (title + FORCED_PAGE_DATE read from the file).

Regenerated on every publish by sync_homepage_crawl_links.py so it stays current.
"""
import re, os, glob, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "complete-archive.html")
SCRIPTS = os.path.join(ROOT, "scripts")

SUFFIXES = ("-mlb-pick.html", "-nhl-pick.html", "-nba-pick.html", "-ncaab-pick.html",
            "-mlb.html", "-nhl.html", "-nba.html", "-soccer.html", "-ncaab.html",
            "-ncaaf.html", "-nfl.html", "-analysis-stats-preview.html", "-stats-preview.html",
            "-card-mlb-pick.html", "-soccer-analysis-stats-preview.html")

SPORT_OF = [("mlb", "MLB"), ("nhl", "NHL"), ("nba", "NBA"), ("ncaab", "NCAAB"),
            ("ncaaf", "NCAAF"), ("nfl", "NFL"), ("soccer", "Soccer"),
            ("world-cup", "Soccer"), ("analysis-stats-preview", "Featured Games")]


def esc(s):
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def read(p):
    return open(p, "r", encoding="utf-8", errors="ignore").read()


def sport_for(page):
    p = page.lower()
    for key, label in SPORT_OF:
        if key in p:
            return label
    return "Other"


def from_data():
    pages = {}
    pd = os.path.join(ROOT, "homepage-picks-data.js")
    if os.path.exists(pd):
        t = read(pd); t = t[t.index("HOMEPAGE_PICKS"):]
        for blk in re.findall(r"\{[^{}]*\}", t):
            u = re.search(r'url:\s*"([^"]+\.html)"', blk)
            d = re.search(r'date:\s*"([^"]+)"', blk)
            ti = re.search(r'title:\s*"((?:[^"\\]|\\.)*)"', blk)
            if u:
                pages[u.group(1)] = {"title": (ti.group(1) if ti else u.group(1)).replace('\\"', '"'),
                                     "date": norm(d.group(1)) if d else ""}
    for src in [os.path.join(ROOT, "featured-games-data.js")] + glob.glob(os.path.join(SCRIPTS, "*-calendar.js")):
        if not os.path.exists(src):
            continue
        for m in re.finditer(r'date:\s*"([0-9]{4}-[0-9]{2}-[0-9]{2})"\s*,\s*page:\s*"([^"]+\.html)"\s*,\s*title:\s*"((?:[^"\\]|\\.)*)"', read(src)):
            d, pg, tt = m.group(1), m.group(2), m.group(3).replace('\\"', '"')
            pages.setdefault(pg, {"title": tt, "date": d})
    return pages


MONTHS = {m: i for i, m in enumerate(
    ["january","february","march","april","may","june","july","august",
     "september","october","november","december"], 1)}


def norm(s):
    s = (s or "").strip()
    if re.match(r"^\d{4}-\d{2}-\d{2}$", s):
        return s
    m = re.match(r"^([A-Za-z]+)\s+(\d{1,2}),\s*(\d{4})$", s)
    if m and m.group(1).lower() in MONTHS:
        return f"{m.group(3)}-{MONTHS[m.group(1).lower()]:02d}-{int(m.group(2)):02d}"
    return ""


def disk_scan(pages):
    for f in os.listdir(ROOT):
        if not f.endswith(".html"):
            continue
        if not any(f.endswith(s) for s in SUFFIXES):
            continue
        if f in pages and pages[f].get("title") and pages[f].get("date"):
            continue
        try:
            t = read(os.path.join(ROOT, f))
        except Exception:
            continue
        if re.search(r'name="robots"[^>]*noindex', t):
            continue
        cur = pages.get(f, {})
        if not cur.get("title"):
            mt = re.search(r"<title>(.*?)</title>", t, re.S)
            cur["title"] = re.sub(r"\s*\|\s*BetLegend.*$", "", mt.group(1)).strip() if mt else f
        if not cur.get("date"):
            md = re.search(r"FORCED_PAGE_DATE\s*=\s*'([0-9]{4}-[0-9]{2}-[0-9]{2})'", t)
            cur["date"] = md.group(1) if md else ""
        pages[f] = cur
    # The game board date disagrees with both the Posted stamp and article schema.
    michigan = "michigan-at-illinois-analysis-stats-preview.html"
    if michigan in pages:
        pages[michigan]["date"] = "2026-02-27"
    return pages


ARCHIVE_CONTROLS = """<p class="intro">Search historical write-ups, game previews and matchup records. Dates on rolling research pages reflect updates. For old lines and injury reports, browse <a class="home" href="handicapping-hub-archive.html">daily boards</a>. For grades, check <a class="home" href="records.html">results by sport</a>.</p>
<form id="archive-filters" hidden>
 <label>Find a team or matchup<input type="search" aria-describedby="found-games" id="find-game" placeholder="e.g. Rangers" enterkeyhint="search" maxlength="100"></label>
 <label>Section<select id="find-sport"><option value="">All sections</option></select></label>
 <label>Month<select id="find-month"><option value="">Any month</option></select></label>
 <button type="reset">Clear</button>
</form>
<p role="status" id="found-games"></p>"""
ARCHIVE_CSS = """#denver-game-five summary{cursor:pointer;color:#ffcf74}
#denver-game-five p{line-height:1.6}
#archive-filters:not([hidden]){display:flex;gap:12px;align-items:end;flex-wrap:wrap}
#archive-filters label{flex:1 1 155px;color:#e6dccb;font-size:14px}
#archive-filters label:first-child{flex-grow:2}
#archive-filters :is(input,select,button){display:block;width:100%;box-sizing:border-box;margin-top:5px;min-height:46px;border:1px solid #786447;background:#171a20;color:#fff;padding:8px;border-radius:6px;font-size:16px}
.ca-list a:focus-visible,#archive-filters :focus-visible{outline:3px solid #ffe29a;outline-offset:2px}
#archive-filters button{width:auto;padding:8px 20px;background:#e8b85c;color:#18130b;cursor:pointer}
#found-games,.ca-count,.ca-list .ca-date{color:#cfbfaa}
.ca-list a{overflow-wrap:anywhere}
@media(max-width:680px){.ca-list a{display:block;padding:10px 0}h1{font-size:26px;overflow-wrap:anywhere}}"""
ARCHIVE_SCRIPT = r"""<script>
(() => {
 const form = document.querySelector('#archive-filters');
 const query = form.querySelector('#find-game');
 const sport = form.querySelector('#find-sport');
 const month = form.querySelector('#find-month');
 const months = new Set();
 const normalize = text => text.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
 const groups = Array.from(document.querySelectorAll('.ca-list'), list => {
   const heading = list.previousElementSibling;
   const name = heading.firstChild.textContent.trim();
   sport.add(new Option(name, name));
   const rows = Array.from(list.children, item => {
     const date = item.querySelector('.ca-date').textContent.slice(0,7);
     if (/^\d{4}-\d{2}$/.test(date)) months.add(date);
     const label = item.querySelector('summary, a').textContent;
     const slug = (item.querySelector('a')?.getAttribute('href') || '').split(/[?#]/)[0].split('/').pop().replace(/\.html$/i,'').replace(/[-_]+/g,' ');
     return {item, date, text:normalize(label+' '+slug)};
   });
   return {heading, name, list, rows};
 });
 [...months].sort().reverse().forEach(m => month.add(new Option(m,m)));
 function filter() {
   const terms = normalize(query.value.trim()).split(/\s+/);
   let total = 0;
   for (const group of groups) {
     let count = 0;
     const include = !sport.value || sport.value === group.name;
     for (const row of group.rows) {
       const match = include && (!month.value || month.value === row.date) && terms.every(term => row.text.includes(term));
       if (row.item.hidden === match) row.item.hidden = !match;
       if (match) count++;
     }
     group.list.hidden = group.heading.hidden = !count;
     group.heading.querySelector('.ca-count').textContent = count;
     total += count;
   }
   document.getElementById('found-games').textContent = total ? total.toLocaleString() + (total === 1 ? ' article' : ' articles') : 'No articles match. Clear a filter or try another team.';
 }
 // Keep search terms in this history entry, outside URLs, logs and referrers.
 function remember() {
   filter();
   try {
     history.replaceState({...history.state,archive:[query.value,sport.value,month.value]},'');
   } catch (_) { /* Restricted history must not disable filtering. */ }
 }
 function restore() {
   const saved = history.state?.archive;
   if (Array.isArray(saved)) {
     query.value = String(saved[0] || '').slice(0,100);
     for (const [node,value] of [[sport,saved[1]],[month,saved[2]]])
       node.value = [...node.options].some(o => o.value === value) ? value : '';
   }
   filter();
 }
 form.addEventListener('input', remember);
 form.addEventListener('submit', event => {
   event.preventDefault();
   remember();
   const first = document.querySelector('.ca-list:not([hidden]) li:not([hidden]) :is(summary,a)');
   if (first) first.focus();
   else query.focus();
 });
 form.addEventListener('reset', () => setTimeout(() => {remember();query.focus();}, 0));
 window.addEventListener('pageshow', restore);
 form.hidden = false;
 restore();
})();
</script>"""


# These old routes lead to unrelated matchups. Leave the routes untouched.
# The dated board below is sourced from the page body at Git 748da93a8a.
DENVER_SLUG = "wolves-vs-nuggets-nba-analysis-stats-preview.html"
SOCCER_STUB = "arsenal-sporting-bayern-real-madrid-second-leg-soccer.html"
SOCCER_REVIEW = "bayern-real-madrid-classic-rivalry-arsenal-sporting-ucl-quarterfinals-soccer.html"
NHL_BOARD = "nhl-predictions-best-bets-tonight-v3.html"
DENVER_NOTE = """<li><details id="denver-game-five">
<summary>Timberwolves (Wolves) at Nuggets · Game 5 preview excerpt</summary>
<p>The April 27 preview listed Minnesota ahead 3–1 in the series. It quoted Denver at −11.5, Denver −550 and Minnesota +400 on the moneyline, and a total of 221.5.</p>
<p>At those prices, the implied probabilities were 84.62% and 20.00%. Their sum exceeds 100% by 4.62 percentage points. This illustrates the margin built into a two-sided market. These are archived quotes, not closing prices or graded picks.</p>
<a href="nuggets-vs-timberwolves-nba-betting-history.html">See regular-season matchup history</a>
</details><span class="ca-date">2026-04-27</span></li>"""


def archive_row(pg, meta):
    if pg == DENVER_SLUG:
        return "    " + DENVER_NOTE
    return (f'    <li><a href="{esc(pg)}">{esc(meta.get("title") or pg)}</a>'
            f'<span class="ca-date">{esc(meta.get("date") or "")}</span></li>')


def publish_archive(html, target):
    """Never replace an existing archive with a partial render."""
    import tempfile
    from html.parser import HTMLParser

    class Links(HTMLParser):
        def __init__(self):
            super().__init__()
            self.links = set()

        def handle_starttag(self, tag, attrs):
            if tag == "a":
                href = dict(attrs).get("href", "")
                if href:
                    self.links.add(href)

    def links(text):
        parser = Links()
        parser.feed(text)
        parser.close()
        return parser.links

    if not all(token in html for token in ('class="ca-list"', 'id="archive-filters"', 'id="denver-game-five"', '</html>')):
        raise ValueError("Incomplete archive render")
    if os.path.isfile(target):
        with open(target, encoding="utf-8") as previous:
            missing = links(previous.read()) - links(html)
        if missing:
            raise ValueError(f"Review {len(missing)} missing archive links before replacing the previous edition: {sorted(missing)[:5]}")
    staged = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=os.path.dirname(target), delete=False) as tmp:
            staged = tmp.name
            tmp.write(html)
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(staged, target)
    finally:
        if staged and os.path.exists(staged):
            os.unlink(staged)


def main():
    pages = disk_scan(from_data())
    if SOCCER_REVIEW in pages:
        pages.pop(SOCCER_STUB, None)
        pages[SOCCER_REVIEW]["title"] = "Arsenal vs Sporting CP and Bayern Munich vs Real Madrid · Champions League second legs"
    if NHL_BOARD in pages:
        pages[NHL_BOARD]["title"] = "NHL · Blue Jackets at Devils, Maple Leafs at Oilers and five more matchups"
    if "ncaaf.html" in pages:
        pages["ncaaf.html"] = {"title": "College football slate, odds and analysis", "date": ""}
    if "soccer.html" in pages:
        pages["soccer.html"] = {"title": "Current soccer slate and odds", "date": ""}
    pages[DENVER_SLUG] = {"title": "Timberwolves at Nuggets", "date": "2026-04-27"}
    groups = {}
    for pg, meta in pages.items():
        groups.setdefault(sport_for(pg), []).append((pg, meta))
    total = len(pages)
    order = ["MLB", "Soccer", "Featured Games", "NBA", "NHL", "NCAAB", "NCAAF", "NFL", "Other"]
    sections = []
    for sport in order:
        items = groups.get(sport)
        if not items:
            continue
        items.sort(key=lambda x: x[1].get("date") or "", reverse=True)
        lis = "\n".join(archive_row(pg, meta) for pg, meta in items)
        sections.append(f'  <h2>{esc(sport)} <span class="ca-count">{len(items)}</span></h2>\n  <ul class="ca-list">\n{lis}\n  </ul>')
    body = "\n".join(sections)
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<link rel="canonical" href="https://www.betlegendpicks.com/complete-archive.html">
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Complete Pick and Preview Archive | BetLegend</title>
<meta name="description" content="Search BetLegend picks, game previews and matchup records by team, sport or month. Includes the historical daily research boards.">
<meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large">
<style>
body{{background:#0a0c10;color:#e6dccb;font-family:Inter,system-ui,sans-serif;line-height:1.6;margin:0;padding:0}}
.wrap{{max-width:1100px;margin:0 auto;padding:40px 22px 80px}}
h1{{font-family:Oswald,sans-serif;font-size:34px;text-transform:uppercase;letter-spacing:2px;color:#fbf7ed;margin:0 0 6px}}
.intro{{color:#aaa091;margin:0 0 30px}}
h2{{font-family:Oswald,sans-serif;font-size:22px;text-transform:uppercase;letter-spacing:1.5px;color:#e8b85c;margin:34px 0 12px;border-bottom:1px solid rgba(232,184,92,.25);padding-bottom:8px}}
.ca-count{{font-size:13px;color:#7c7468;margin-left:8px}}
.ca-list{{list-style:none;margin:0;padding:0;columns:2;column-gap:36px}}
.ca-list li{{break-inside:avoid;margin:0 0 7px;font-size:14px}}
.ca-list a{{color:#cdd6e4;text-decoration:none}}
.ca-list a:hover{{color:#00e5ff;text-decoration:underline}}
.ca-date{{color:#6b7280;font-size:12px;margin-left:8px}}
a.home{{color:#00e5ff;text-decoration:none;font-weight:700}}
@media(max-width:680px){{.ca-list{{columns:1}}}}
{ARCHIVE_CSS}
</style>
<meta property="og:title" content="BetLegend archive | Search historical picks and previews">
<meta property="og:description" content="Find a matchup by team, sport and month, or browse earlier daily research boards.">
<meta property="og:type" content="website">
<meta name="twitter:card" content="summary_large_image">
<meta property="og:image" content="https://www.betlegendpicks.com/images/og/complete-archive.jpg">
<meta name="twitter:image" content="https://www.betlegendpicks.com/images/og/complete-archive.jpg">
</head>
<body>
<div class="wrap" role="main">
<p><a class="home" href="index.html">&larr; BetLegend home</a></p>
<h1>Complete Pick &amp; Preview Archive</h1>
{ARCHIVE_CONTROLS}
{body}
</div>
{ARCHIVE_SCRIPT}
</body>
</html>
"""
    publish_archive(html, OUT)
    print(f"[build_static_archive] complete-archive.html written: {total} pages across {len([s for s in order if groups.get(s)])} sports")
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
