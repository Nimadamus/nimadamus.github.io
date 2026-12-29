#!/usr/bin/env python3
"""Build the four /pro/<sport>-trends/ pages from saved, real lookup results.

    python scripts/build_pro_trend_pages.py

Every number comes from scripts/data/pro_trend_samples.json, which holds answers of the
public matchup finder (blp-api.trustmyrecord.com) and the date they were pulled. Nothing is
typed in by hand. The look (CSS) is read from pro/index.html so the pages stay in step.
"""
import datetime as dt
import html
import json
import re
from pathlib import Path
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://www.betlegendpicks.com"
APP = SITE + "/pro/app/"
DATA = json.loads((ROOT / "scripts/data/pro_trend_samples.json").read_text(encoding="utf-8"))
PULLED = dt.date.fromisoformat(DATA["pulled"])
COVERAGE = DATA["coverage"]

SPORTS = {
    "NFL": dict(
        h1="NFL Historical ATS & Situational Betting Trends Database",
        desc="Look up any two NFL teams and see the straight up, against the spread and over/under record by venue, favorite, spread size and season type. Free to start.",
        intro="Pick two NFL teams and a situation. You get every meeting that fits, with the straight up record, the record against the spread and the over/under record, and the number of games behind each one.",
        line="Against the spread", titles=[
            "Chiefs vs Raiders, every meeting on file", "Cowboys at home vs Eagles, last 10 years",
            "49ers as the favorite vs Seahawks, last 10 years", "Steelers vs Ravens when the spread is 3 or less, all years"],
        filters=[("Home or away", "Only the games one team hosted, or only its road games."),
                 ("Favorite or underdog", "Split a rivalry by who was laying the points."),
                 ("Spread size", "Within 3, from 3 to 7, or 7 and up."),
                 ("Regular season or playoffs", "Keep January games in, or look at them alone."),
                 ("Off a win or off a loss", "Set last game's result for either team."),
                 ("How far back", "Last 3, 5 or 10 years, or everything on file.")],
        pairs=[("cowboys-vs-eagles-nfl", "Dallas Cowboys", "Philadelphia Eagles"), ("chiefs-vs-raiders-nfl", "Kansas City Chiefs", "Las Vegas Raiders"),
               ("ravens-vs-steelers-nfl", "Baltimore Ravens", "Pittsburgh Steelers"), ("49ers-vs-seahawks-nfl", "San Francisco 49ers", "Seattle Seahawks"),
               ("broncos-vs-chiefs-nfl", "Denver Broncos", "Kansas City Chiefs"), ("cowboys-vs-giants-nfl", "Dallas Cowboys", "New York Giants")],
        extra=("Are there any gaps in the NFL data?", "One. The 42 games played with replacement players in weeks 4 to 6 of the 1987 season are not in the database, so 1987 team records cover 12 regular season games.")),
    "NBA": dict(
        h1="NBA Historical Spread, Back-to-Back & Totals Database",
        desc="Look up any two NBA teams and see the straight up, against the spread and over/under record by venue, favorite, spread size and rest. Free to start.",
        intro="Pick two NBA teams and a situation, including the second night of a back to back. You get every meeting that fits, with the straight up, spread and totals records and the number of games behind each one.",
        line="Against the spread", titles=[
            "Lakers vs Celtics, every meeting on file", "Warriors at home vs Suns, last 10 years",
            "Bucks as the favorite vs Heat, last 10 years", "Nuggets on a back to back vs Timberwolves, all years"],
        filters=[("Back to back", "Only games where one team also played the night before."),
                 ("Home or away", "Only the games one team hosted, or only its road games."),
                 ("Favorite or underdog", "Split a matchup by who was laying the points."),
                 ("Spread size", "Within 3, from 3 to 7, or 7 and up."),
                 ("Regular season or playoffs", "Playoff series can look very different."),
                 ("Off a win or off a loss", "Set last game's result for either team.")],
        pairs=[("nuggets-vs-timberwolves-nba", "Denver Nuggets", "Minnesota Timberwolves"), ("lakers-vs-warriors-nba", "Los Angeles Lakers", "Golden State Warriors"),
               ("76ers-vs-celtics-nba", "Philadelphia 76ers", "Boston Celtics"), ("suns-vs-warriors-nba", "Phoenix Suns", "Golden State Warriors"),
               ("clippers-vs-lakers-nba", "Los Angeles Clippers", "Los Angeles Lakers"), ("hawks-vs-heat-nba", "Atlanta Hawks", "Miami Heat")],
        extra=("How do I look up NBA teams on a back to back?", "Choose the two teams, then set the back to back option to the team that played the night before. The report counts only the games that fit.")),
    "MLB": dict(
        h1="MLB Historical Moneyline, Run Line & Matchup Database",
        desc="Look up any two MLB teams and see the straight up, run line and over/under record by venue, favorite and last result. Free to start.",
        intro="Pick two MLB teams and a situation. You get every meeting that fits, with the straight up record, the run line record and the over/under record, and the number of games behind each one.",
        line="Run line", titles=[
            "Yankees at home vs Red Sox, last 10 years", "Dodgers as the favorite vs Giants, last 10 years",
            "Cubs vs Cardinals, every meeting on file", "Astros off a loss vs Rangers, last 10 years"],
        filters=[("Home or away", "Only the games one team hosted, or only its road games."),
                 ("Favorite or underdog", "Split a rivalry by who the moneyline favored."),
                 ("Off a win or off a loss", "Set last game's result for either team."),
                 ("Regular season or postseason", "Keep October in, or look at it alone."),
                 ("How far back", "Last 3, 5 or 10 years, or everything on file."),
                 ("Both teams at once", "Set a condition for each side and see what is left.")],
        pairs=[("yankees-vs-red-sox", "New York Yankees", "Boston Red Sox"), ("dodgers-vs-giants", "Los Angeles Dodgers", "San Francisco Giants"),
               ("astros-vs-rangers", "Houston Astros", "Texas Rangers"), ("brewers-vs-cardinals", "Milwaukee Brewers", "St. Louis Cardinals"),
               ("blue-jays-vs-yankees", "Toronto Blue Jays", "New York Yankees"), ("orioles-vs-red-sox", "Baltimore Orioles", "Boston Red Sox")],
        extra=("Why is the run line sample smaller than the game count?", "Older games do not all have a stored run line or total. The report counts them in the straight up record, leaves them out of the others, and shows the number graded for each.")),
    "NHL": dict(
        h1="NHL Historical Puck Line & Situational Trends Database",
        desc="Look up any two NHL teams and see the straight up, puck line and over/under record by venue, favorite and back to back rest. Free to start.",
        intro="Pick two NHL teams and a situation. You get every meeting that fits, with the straight up record, the puck line record and the over/under record, and the number of games behind each one.",
        line="Puck line", titles=[
            "Bruins vs Maple Leafs, every meeting on file", "Avalanche at home vs Golden Knights, last 10 years",
            "Rangers on a back to back vs Islanders, all years", "Oilers as the favorite vs Flames, last 10 years"],
        filters=[("Back to back", "Only games where one team also played the night before."),
                 ("Home or away", "Only the games one team hosted, or only its road games."),
                 ("Favorite or underdog", "Split a rivalry by who the moneyline favored."),
                 ("Regular season or playoffs", "Keep the playoffs in, or look at them alone."),
                 ("Off a win or off a loss", "Set last game's result for either team."),
                 ("How far back", "Last 3, 5 or 10 years, or everything on file.")],
        pairs=[("bruins-vs-maple-leafs-nhl", "Boston Bruins", "Toronto Maple Leafs"), ("islanders-vs-rangers-nhl", "New York Islanders", "New York Rangers"),
               ("flames-vs-oilers-nhl", "Calgary Flames", "Edmonton Oilers"), ("canadiens-vs-maple-leafs-nhl", "Montreal Canadiens", "Toronto Maple Leafs"),
               ("golden-knights-vs-oilers-nhl", "Vegas Golden Knights", "Edmonton Oilers"), ("penguins-vs-rangers-nhl", "Pittsburgh Penguins", "New York Rangers")],
        extra=("Why is the puck line sample smaller than the game count?", "Older games do not all have a stored puck line or total. The report counts them in the straight up record, leaves them out of the others, and shows the number graded for each.")),
}

esc = lambda s: html.escape(s, quote=True)
day = lambda iso: (lambda d: f"{d:%B} {d.day}, {d.year}")(dt.date.fromisoformat(iso))


def rec(a, b, p):
    return f"{a}-{b}" + (f"-{p}" if p else "")


def link(params):
    return esc(APP + "?" + urlencode(params))


def metric(name, a, b, p, graded, word):
    pct = 100 * a / (a + b)
    return (f'<div class="tm"><div class="tr"><span>{name}</span><b>{rec(a, b, p)}</b></div>'
            f'<div class="bar"><i style="width:{pct:.1f}%"></i></div>'
            f'<div class="pct"><b>{pct:.1f}%</b> {word} &middot; {graded} games</div></div>')


def card(sport, title, s, line):
    su, a, o = s["su"], s["ats"], s["ou"]
    assert su["wins"] + su["losses"] + su["pushes"] == s["games"], title
    for k, x, y in ((a, "wins", "losses"), (o, "overs", "unders")):
        assert k[x] + k[y] + k["pushes"] == k["eligible_games"] <= s["games"], title
    team = s["params"]["team"].split()[-1]
    team = {"Leafs": "Maple Leafs", "Sox": "Red Sox"}.get(team, team)
    return (f'<article class="cc tc"><h3>{esc(title)}</h3><div class="for">{s["games"]} games, {day(s["first"])} to {day(s["last"])}</div>'
            + metric("Straight up", su["wins"], su["losses"], su["pushes"], s["games"], f"{esc(team)} won")
            + metric(line, a["wins"], a["losses"], a["pushes"], a["eligible_games"], f"{esc(team)} covered")
            + metric("Over/under", o["overs"], o["unders"], o["pushes"], o["eligible_games"], "went over")
            + f'<a class="btn btn-ghost" href="{link(s["params"])}" data-track="sample_free">Open this lookup</a></article>')


def build(sport):
    c, cov, samples = SPORTS[sport], COVERAGE[sport], DATA["samples"][sport]
    slug = f"pro/{sport.lower()}-trends"
    url = f"{SITE}/{slug}/"
    games, first, through = f'{cov["games"]:,}', cov["earliest"][:4], day(cov["latest"])
    finder = link({"sport": sport})
    faqs = [
        (f"What is in the {sport} database?", f"{games} {sport} games from {day(cov['earliest'])} through {through}, counted on {day(DATA['pulled'])}, with final scores and, where one is on file, the {'spread' if sport in ('NFL', 'NBA') else c['line'].lower()} and total."),
        ("Is it free?", "Yes. The matchup finder opens without an account. A free account includes 25 standard lookups a day with no card. Paid plans add unlimited lookups and advanced analytics."),
        c["extra"],
        ("Do past trends predict the next game?", "No. A record shows what happened, not what will happen, and a small sample can swing a lot. Every result shows its number of games so you can judge how much weight it deserves."),
    ]
    ld = [
        {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": "BetLegend Pro", "url": url,
         "description": c["desc"], "applicationCategory": "SportsApplication", "operatingSystem": "Web",
         "image": SITE + "/pro/pro-social-card.png", "dateModified": DATA["pulled"],
         "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD", "description": "Free plan with 25 standard lookups a day"},
         "publisher": {"@type": "Organization", "name": "BetLegend", "url": SITE + "/"}},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "BetLegend Pro", "item": SITE + "/pro/"},
            {"@type": "ListItem", "position": 2, "name": f"{sport} trends", "item": url}]},
    ]
    ld_html = "\n".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in ld)
    css = re.search(r"<style>.*?</style>", (ROOT / "pro/index.html").read_text(encoding="utf-8"), re.S).group(0)
    cards = "\n".join(card(sport, t, s, c["line"]) for t, s in zip(c["titles"], samples, strict=True))
    pairs = ""
    for file, a, b in c["pairs"]:
        page = f"{file}-betting-history.html"
        assert (ROOT / page).is_file(), page
        short = lambda t: re.sub(r"^.*? (?=(Red Sox|White Sox|Maple Leafs|Golden Knights|Blue Jays|Red Wings|Blue Jackets|Trail Blazers|\S+)$)", "", t)
        pairs += (f'<li><b>{esc(short(a))} vs {esc(short(b))}</b><span><a href="{link({"sport": sport, "team": a, "opp": b})}" data-track="pair_free">Run the lookup</a>'
                  f'<a href="/{page}">Read the history</a></span></li>\n')
    others = "".join(f'<a class="btn btn-ghost" href="/pro/{s.lower()}-trends/">{s} trends</a>' for s in SPORTS if s != sport)
    title = f'{c["h1"]} | BetLegend Pro'
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<!-- Built by scripts/build_pro_trend_pages.py. Edit that script, not this file. -->
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(c['desc'])}">
<link rel="canonical" href="{url}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(c['desc'])}">
<meta property="og:type" content="website">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/pro/pro-social-card.png">
<meta name="twitter:card" content="summary_large_image">
{ld_html}
{css}
<style>
.crumb{{color:#bbc6d6;font-size:13px;padding-top:18px}}.crumb a{{color:#f8d17a;text-decoration:underline;text-underline-offset:3px}}
.hero h1{{font-size:clamp(28px,4.6vw,46px)}}
.grid2{{display:grid;grid-template-columns:repeat(2,1fr);gap:16px}}
.tc{{display:flex;flex-direction:column;gap:14px}}.tc h3{{margin:0;font-size:19px;line-height:1.3}}.tc .for{{margin:-8px 0 0;color:#bbc6d6}}.tc .btn{{margin-top:auto}}
.tr{{display:flex;justify-content:space-between;align-items:baseline;gap:12px;color:var(--tx2);font-size:15px}}.tr b{{color:var(--tx);font-size:22px}}
.tm .bar{{margin:6px 0 4px}}
.f6{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}}.f6 p{{color:var(--tx2);font-size:14.5px}}.f6 h3{{font-size:16px}}
.pairs{{list-style:none;display:grid;grid-template-columns:repeat(2,1fr);gap:10px}}
.pairs li{{background:var(--card);border:1px solid var(--bd);border-radius:12px;padding:12px 16px;display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}}
.pairs span{{display:flex;gap:16px}}.pairs a{{color:#f8d17a;font-size:14px;text-decoration:underline;text-underline-offset:3px;padding:10px 0}}
@media(max-width:760px){{.grid2,.f6,.pairs{{grid-template-columns:1fr}}.sticky .btn{{white-space:nowrap}}}}
</style>
<script async src="https://www.googletagmanager.com/gtag/js?id=G-QS8L5TDNLY"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag('js',new Date());gtag('config','G-QS8L5TDNLY');
document.addEventListener('click',function(e){{var a=e.target.closest('[data-track]');if(a)gtag('event','free_tool_click',{{where:a.getAttribute('data-track'),sport:'{sport}'}})}});</script>
</head>
<body>
<header class="nav"><div class="wrap">
 <a class="brand" href="/pro/">BetLegend <b>PRO</b></a>
 <a class="btn btn-gold navcta" href="{finder}" data-track="nav_free">Start free</a>
</div></header>
<main id="top">
<div class="wrap crumb"><a href="/pro/">BetLegend Pro</a> / {sport} trends</div>
<section class="hero"><div class="wrap">
 <span class="eyebrow">{sport} betting research</span>
 <h1>{esc(c['h1'])}</h1>
 <p class="sub">{esc(c['intro'])}</p>
 <div class="cta-row">
  <a class="btn btn-gold" href="{finder}" data-track="hero_free">Look up an {sport} matchup free</a>
  <a class="btn btn-ghost" href="#examples">See real examples</a>
 </div>
 <p class="fine">No card and no account needed to try the matchup finder.</p>
 <div class="stats">
  <div class="stat"><b>{games}</b><span>{sport} games</span></div>
  <div class="stat"><b>{first}</b><span>first year on file</span></div>
  <div class="stat"><b>{dt.date.fromisoformat(cov['latest']):%b} {dt.date.fromisoformat(cov['latest']).day}</b><span>latest game, {cov['latest'][:4]}</span></div>
 </div>
</div></section>
<section id="examples"><div class="wrap">
 <h2>Four real {sport} lookups</h2>
 <p class="lead">These came straight from the database on {day(DATA['pulled'])}. Open any of them and the teams and filters are already filled in, so you can rerun it with today's games included.</p>
 <div class="grid2">
{cards}
 </div>
 <p class="src">Percentages leave out ties and pushes. The number of games is how many had a result on file for that market. Historical results only, not a prediction.</p>
</div></section>
<section id="filters"><div class="wrap">
 <h2>What you can narrow it down to</h2>
 <p class="lead">Each filter shows how many games are left, so you know when a trend is resting on a handful of results.</p>
 <div class="f6">
{chr(10).join(f'  <div class="cc"><h3>{esc(a)}</h3><p>{esc(b)}</p></div>' for a, b in c['filters'])}
 </div>
</div></section>
<section id="matchups"><div class="wrap">
 <h2>Popular {sport} matchups</h2>
 <p class="lead">Start with one of these, or choose any two teams in the finder.</p>
 <ul class="pairs">
{pairs} </ul>
</div></section>
<section id="faq"><div class="wrap">
 <h2>Questions</h2>
 <div class="faq">
{chr(10).join(f'  <details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q, a in faqs)}
 </div>
</div></section>
<section><div class="wrap">
 <h2>Other sports</h2>
 <div class="cta-row" style="justify-content:flex-start;margin-top:16px">{others}<a class="btn btn-ghost" href="/pro/#android">Android beta</a></div>
</div></section>
</main>
<footer class="foot"><div class="wrap">&copy; 2026 BetLegend Pro &middot; <a href="/pro/">About</a> &middot; <a href="/terms.html">Terms</a> &middot; <a href="/privacy.html">Privacy</a> &middot; <a href="/contact.html">Support</a></div></footer>
<div class="sticky"><a class="btn btn-gold" href="{finder}" data-track="sticky_free">Start free</a><a class="btn btn-ghost" href="#examples">Examples</a></div>
</body>
</html>
"""
    out = ROOT / slug / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8", newline="\n")
    print(out.relative_to(ROOT))


if __name__ == "__main__":
    for sp in SPORTS:
        build(sp)
