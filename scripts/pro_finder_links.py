#!/usr/bin/env python3
"""Research this matchup links (Nov 29 2026, Nima: get BetLegend Pro discovered).

Every pick post in blog.html, every standalone pick/preview page and every rivalry betting
history page that is about exactly one NFL, NBA, NHL or MLB matchup gets one small block that
opens the free BetLegend Pro matchup finder with both teams already filled in:
    /pro/app/?sport=NFL&team=Bengals&opp=Saints
Preview pages get the BetLegend Pro call to action right before their FAQ.
Idempotent (the block sits between PRO-FINDER markers and is rebuilt on every run), so it is
safe to run after the weekly data page rebuild and after new posts. Pages it cannot read with
confidence (slates, three or more teams, unknown sport) are left alone.

    python scripts/pro_finder_links.py [--dry-run] [files...]
"""
import html
import os
import re
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mlb_team_pages as mlb  # noqa: E402
import nba_data_pages as nba  # noqa: E402
import nhl_data_pages as nhl  # noqa: E402

NFL = ["49ers", "Bears", "Bengals", "Bills", "Broncos", "Browns", "Buccaneers", "Cardinals", "Chargers", "Chiefs",
       "Colts", "Commanders", "Cowboys", "Dolphins", "Eagles", "Falcons", "Giants", "Jaguars", "Jets", "Lions",
       "Packers", "Panthers", "Patriots", "Raiders", "Rams", "Ravens", "Saints", "Seahawks", "Steelers", "Texans",
       "Titans", "Vikings"]
NICKS = {"NFL": NFL, "NBA": [v[0] for v in nba.TEAMS.values()], "NHL": [v[0] for v in nhl.TEAMS.values()],
         "MLB": [v[0] for v in mlb.TEAMS.values()]}
SPORT_TOKEN = re.compile(r"(?<![a-z])(nfl|nba|nhl|mlb)(?![a-z])", re.I)
START, END = "<!-- PRO-FINDER-START (scripts/pro_finder_links.py) -->", "<!-- PRO-FINDER-END -->"
BLOCK_RE = re.compile(r"<!-- PRO-FINDER-START.*?<!-- PRO-FINDER-END -->\r?\n?", re.S)
SEP = re.compile(r"^\s*(vs\.?|versus|at|@)\s*$", re.I)
STYLE = ("display:block;box-sizing:border-box;max-width:760px;margin:18px auto;padding:14px 18px;border:1px solid rgba(212,175,55,.45);"
         "border-radius:10px;background:rgba(212,175,55,.08);text-align:center;font-size:.95rem;line-height:1.45;color:#e8ecf2")


def teams_in(text, sport):
    """Nicknames of `sport` in `text`, in order, only when the text is one 'A vs/at B' matchup."""
    hits = []
    for n in sorted(NICKS[sport], key=len, reverse=True):
        for mt in re.finditer(r"(?<![A-Za-z0-9])" + re.escape(n) + r"(?![A-Za-z0-9])", text):
            if not any(a <= mt.start() < b for _, a, b in hits):
                hits.append((n, mt.start(), mt.end()))
    hits.sort(key=lambda h: h[1])
    names = list(dict.fromkeys(h[0] for h in hits))
    if len(names) != 2 or len(hits) != 2:
        return None
    if not SEP.match(text[hits[0][2]:hits[1][1]]):
        return None
    return names


def matchup(text, sport_hint):
    sports = [sport_hint] if sport_hint else list(NICKS)
    found = [(s, t) for s in sports if (t := teams_in(text, s))]
    return found[0] if len(found) == 1 else None


PREVIEW_CTA = "Check 10-Year Historical Matchup Trends Free on BetLegend Pro"


def block(sport, a, b, preview=False):
    q = urllib.parse.urlencode({"sport": sport, "team": a, "opp": b})
    if preview:
        return (f'{START}<p class="pro-finder-link" style="{STYLE}"><strong style="color:#d4af37">{html.escape(a)} vs {html.escape(b)} history:</strong> '
                f'straight up, against the spread and over/under records from past meetings, with no account needed. '
                f'<a href="/pro/app/?{html.escape(q)}" style="color:#f3d77a;font-weight:700">{PREVIEW_CTA} &rarr;</a></p>{END}\n')
    return (f'{START}<p class="pro-finder-link" style="{STYLE}"><strong style="color:#d4af37">Research this matchup:</strong> '
            f'every past {html.escape(a)} vs {html.escape(b)} game with straight up, ATS and over/under results, filtered your way. '
            f'<a href="/pro/app/?{html.escape(q)}" style="color:#f3d77a;font-weight:700">Open it free in BetLegend Pro</a></p>{END}\n')


def do_blog(text):
    out, n = [], 0
    parts = re.split(r'(?=<div class="blog-post" id=")', text)
    for p in parts:
        p = BLOCK_RE.sub("", p)
        h = re.search(r"<h2[^>]*>\s*(NFL|NBA|NHL|MLB) Pick:\s*([^,<]+)", p)
        t = re.search(r'<div class="post-time">.*?</div>\r?\n?', p, re.S)
        if p.startswith('<div class="blog-post"') and h and t:
            mu = matchup(html.unescape(h.group(2)), h.group(1).upper())
            if mu:
                p = p[:t.end()] + block(mu[0], *mu[1]) + p[t.end():]
                n += 1
        out.append(p)
    return "".join(out), n


def slug_matchup(fname, sport):
    """'knicks-vs-cavaliers-game-3-nba-preview.html' -> teams, for titles that do not name them.
    Only when the file name holds exactly two teams of the sport, joined by vs or at."""
    words = " " + re.sub(r"[-_.]+", " ", os.path.basename(fname)).lower() + " "
    found = []
    for s in [sport] if sport else list(NICKS):
        hits = []
        for n in sorted(NICKS[s], key=len, reverse=True):
            for mt in re.finditer(r"(?<= )" + re.escape(n.lower()) + r"(?= )", words):
                if not any(a <= mt.start() < b for _, a, b in hits):
                    hits.append((n, mt.start(), mt.end()))
        hits.sort(key=lambda h: h[1])
        if len(hits) == 2 and hits[0][0] != hits[1][0] and re.search(r" (vs|at|versus) ", words[hits[0][2]:hits[1][1]]):
            found.append((s, [hits[0][0], hits[1][0]]))
    return found[0] if len(found) == 1 else None


def do_page(fname, text):
    if 'http-equiv="refresh"' in text or "Page Moved" in text[:3000]:
        return None
    text = BLOCK_RE.sub("", text)
    tm = re.search(r"<title>(.*?)</title>", text, re.S)
    if not tm:
        return None
    title = html.unescape(tm.group(1)).split("|")[0]
    st = SPORT_TOKEN.search(fname) or SPORT_TOKEN.search(title)
    mu = matchup(re.split(r"[:,(]| - ", title)[0], st.group(1).upper() if st else None)
    preview = "preview" in os.path.basename(fname)
    if not mu and preview:
        mu = slug_matchup(fname, st.group(1).upper() if st else None)
    if not mu:
        return None
    b = block(mu[0], *mu[1], preview=preview)
    for pat in (r'<section class="pick-article-hero".*?</section>\n?', r'<p class="upd">.*?</p>', r"</h1>\n?"):
        mt = re.search(pat, text, re.S)
        if mt and (pat != r"</h1>\n?" or "<article" in text[:mt.start()]):
            return text[:mt.end()] + b + text[mt.end():]
    i = text.find("</article>")
    if i < 0 and preview:  # featured previews: after the write up, right before the FAQ
        for pat in (r'<h2[^>]*id="faq"', r'<div[^>]*class="related-links"'):
            mt = re.search(pat, text)
            if mt:
                i = mt.start()
                break
    return text[:i] + b + text[i:] if i > 0 else None


def main():
    dry = "--dry-run" in sys.argv
    files = [f for f in sys.argv[1:] if not f.startswith("--")] or sorted(
        f for f in os.listdir(ROOT) if f.endswith(".html"))
    changed = linked = 0
    for f in files:
        path = os.path.join(ROOT, os.path.basename(f))
        try:
            old = open(path, encoding="utf-8", newline="").read()
        except UnicodeDecodeError:
            continue
        if os.path.basename(f) == "blog.html":
            new, n = do_blog(old)
            linked += n
        else:
            skip = ("betting-record" in f or f.startswith(("index", "news")))
            new = None if skip else do_page(f, old)
            if new is None:
                new = BLOCK_RE.sub("", old)
            elif START in new:
                linked += 1
        if new != old:
            changed += 1
            if not dry:
                open(path, "w", encoding="utf-8", newline="").write(new)
    print(f"[pro_finder_links] {'would change' if dry else 'changed'} {changed} files; {linked} matchup links in place")


if __name__ == "__main__":
    main()
