#!/usr/bin/env python3
"""NFL division rivalry betting history pages (Nov 29 2026): /<team>-vs-<team>-nfl-betting-history.html for all 48
division pairs. Every regular season meeting since 2016 from the Bet Legend game database: straight up (ties kept),
against the spread at the closing line, moneyline units for both sides, totals, home team splits and the last 15
meetings with closing lines. Hub: nfl-rivalry-betting-history.html.

The dataset stores the closing spread from the away side: home margin minus Spread grades the game, which agrees
with the dataset's own _calc_ATS on 2,929 of 2,929 games since 2016 (checked 2026-11-29). The build aborts if any
graded game disagrees, if a season is short of games, or if a team name is unknown.

    python scripts/nfl_rivalry_pages.py --db DATASET.sqlite [--dry-run]
"""
import argparse
import collections
import datetime as dt
import itertools
import os
import pickle
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mlb_team_pages as m  # noqa: E402
import situational_pages as sit  # noqa: E402

e, fu, fdate, cls = m.e, m.fu, m.fdate, m.cls
INDEX = "nfl-rivalry-betting-history.html"
FIRST_SEASON = 2016
# full name: (nickname, conference, division)
TEAMS = {
    "Buffalo Bills": ("Bills", "AFC", "East"), "Miami Dolphins": ("Dolphins", "AFC", "East"),
    "New England Patriots": ("Patriots", "AFC", "East"), "New York Jets": ("Jets", "AFC", "East"),
    "Baltimore Ravens": ("Ravens", "AFC", "North"), "Cincinnati Bengals": ("Bengals", "AFC", "North"),
    "Cleveland Browns": ("Browns", "AFC", "North"), "Pittsburgh Steelers": ("Steelers", "AFC", "North"),
    "Houston Texans": ("Texans", "AFC", "South"), "Indianapolis Colts": ("Colts", "AFC", "South"),
    "Jacksonville Jaguars": ("Jaguars", "AFC", "South"), "Tennessee Titans": ("Titans", "AFC", "South"),
    "Denver Broncos": ("Broncos", "AFC", "West"), "Kansas City Chiefs": ("Chiefs", "AFC", "West"),
    "Las Vegas Raiders": ("Raiders", "AFC", "West"), "Los Angeles Chargers": ("Chargers", "AFC", "West"),
    "Dallas Cowboys": ("Cowboys", "NFC", "East"), "New York Giants": ("Giants", "NFC", "East"),
    "Philadelphia Eagles": ("Eagles", "NFC", "East"), "Washington Commanders": ("Commanders", "NFC", "East"),
    "Chicago Bears": ("Bears", "NFC", "North"), "Detroit Lions": ("Lions", "NFC", "North"),
    "Green Bay Packers": ("Packers", "NFC", "North"), "Minnesota Vikings": ("Vikings", "NFC", "North"),
    "Atlanta Falcons": ("Falcons", "NFC", "South"), "Carolina Panthers": ("Panthers", "NFC", "South"),
    "New Orleans Saints": ("Saints", "NFC", "South"), "Tampa Bay Buccaneers": ("Buccaneers", "NFC", "South"),
    "Arizona Cardinals": ("Cardinals", "NFC", "West"), "Los Angeles Rams": ("Rams", "NFC", "West"),
    "San Francisco 49ers": ("49ers", "NFC", "West"), "Seattle Seahawks": ("Seahawks", "NFC", "West"),
}
ALIASES = {"Oakland Raiders": "Las Vegas Raiders", "San Diego Chargers": "Los Angeles Chargers",
           "St. Louis Rams": "Los Angeles Rams", "Washington Redskins": "Washington Commanders",
           "Washington Football Team": "Washington Commanders", "Washington": "Washington Commanders"}
# regular season games per season: 256 through 2020, 272 from 2021 (2022 Bills at Bengals was cancelled)
EXPECTED = {s: (256 if s <= 2020 else 272) for s in range(FIRST_SEASON, 2026)}
EXPECTED[2022] = 271


def nick(t):
    return TEAMS[t][0]


def slug(t):
    return nick(t).lower().replace(" ", "-")


def pairs():
    return [tuple(sorted((a, b), key=nick)) for a, b in itertools.combinations(sorted(TEAMS), 2) if TEAMS[a][1:] == TEAMS[b][1:]]


def file_for(a, b):
    return f"{slug(a)}-vs-{slug(b)}-nfl-betting-history.html"


def load(db):
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    games, per, bad = [], collections.Counter(), []
    for blob, in con.execute("SELECT blob FROM games WHERE sport='NFL' AND date >= ?", (f"{FIRST_SEASON}-08-01",)):
        g = pickle.loads(blob)
        if g.get("_nfl_game_type") != "REG" or g.get("HomeScore") is None or g.get("AwayScore") is None:
            continue
        h, a = ALIASES.get(g["HomeTeam"], g["HomeTeam"]), ALIASES.get(g["AwayTeam"], g["AwayTeam"])
        if h not in TEAMS or a not in TEAMS:
            bad.append(f"unknown team {g['HomeTeam']} / {g['AwayTeam']} {g['Date']}")
            continue
        hs, as_ = int(g["HomeScore"]), int(g["AwayScore"])
        sp = g.get("Spread")
        hl = None if sp is None else -float(sp)
        if hl is not None and g.get("_calc_ATS"):
            mm = hs - as_ + hl
            mine = "home_cover" if mm > 0 else ("away_cover" if mm < 0 else "push")
            if mine != g["_calc_ATS"]:
                bad.append(f"ATS disagrees {g['GameID']}")
        season = int(g["_nfl_season"])
        per[season] += 1
        games.append({"season": season, "date": g["Date"], "home": h, "away": a, "hs": hs, "as": as_, "hl": hl,
                      "hml": g.get("HomeMoneyline"), "aml": g.get("AwayMoneyline"), "total": g.get("Total"),
                      "neutral": bool(g.get("_neutral_site"))})
    for s, n in EXPECTED.items():
        if per[s] != n:
            bad.append(f"season {s}: {per[s]} regular season games, expected {n}")
    if bad:
        sys.exit("ABORT NFL: " + "; ".join(bad[:10]))
    games.sort(key=lambda g: g["date"])
    return games


def rows_for(games, team):
    out = []
    for g in games:
        if team not in (g["home"], g["away"]):
            continue
        home = g["home"] == team
        rf, ra = (g["hs"], g["as"]) if home else (g["as"], g["hs"])
        ml = g["hml"] if home else g["aml"]
        line = None if g["hl"] is None else (g["hl"] if home else -g["hl"])
        r = {"season": g["season"], "date": g["date"], "home": home, "neutral": g["neutral"], "rf": rf, "ra": ra,
             "res": "W" if rf > ra else ("L" if rf < ra else "T"), "ml": ml, "line": line, "total": g["total"]}
        r["units"] = None if not ml else (0.0 if r["res"] == "T" else m.ml_profit(ml, r["res"] == "W"))
        r["ats"] = None if line is None else ("W" if rf - ra + line > 0 else ("L" if rf - ra + line < 0 else "P"))
        r["ou"] = None if g["total"] is None else ("O" if rf + ra > g["total"] else ("U" if rf + ra < g["total"] else "P"))
        out.append(r)
    return out


def agg(rs):
    c = collections.Counter
    res, ats, ou = c(r["res"] for r in rs), c(r["ats"] for r in rs), c(r["ou"] for r in rs)
    tots = [r["total"] for r in rs if r["total"] is not None]
    return {"n": len(rs), "w": res["W"], "l": res["L"], "t": res["T"], "aw": ats["W"], "al": ats["L"], "ap": ats["P"],
            "o": ou["O"], "u": ou["U"], "p": ou["P"], "units": sum(r["units"] for r in rs if r["units"] is not None),
            "avg_total": sum(tots) / len(tots) if tots else 0.0, "ppg": sum(r["rf"] + r["ra"] for r in rs) / len(rs) if rs else 0.0}


def rec(a):
    return f"{a['w']}-{a['l']}" + (f"-{a['t']}" if a["t"] else "")


def atsr(a):
    return f"{a['aw']}-{a['al']}" + (f"-{a['ap']}" if a["ap"] else "")


def table(head, rows):
    return '<div class="tr-wrap"><table><thead><tr>' + "".join(f"<th>{h}</th>" for h in head) + "</tr></thead><tbody>" + "".join(rows) + "</tbody></table></div>"


def method():
    return ("<section id=\"method\"><h2>Methodology</h2><p>Final scores, closing point spreads, closing moneylines and closing totals for every "
            "regular season game since 2016 come from the Bet Legend game database; 2026 games are taken from ESPN's scoreboard with DraftKings "
            "closing lines. Playoff games are excluded. A team covers when its final margin plus its closing spread is above zero; landing exactly on "
            "the number is a push. Moneyline units risk 1 unit at the closing price, and a tie returns the stake. Franchise history under earlier "
            "names and cities (Oakland Raiders, San Diego Chargers, Washington Redskins and Football Team) is counted with the current team. "
            "Home splits use the designated home team, which includes a few international neutral site games. These are market results, not "
            "BetLegend picks; our own picks are on the <a href=\"nfl-records.html\">NFL betting record page</a>.</p></section>")


def build(a, b, games, now_pt):
    A, B = nick(a), nick(b)
    meet = [g for g in games if {g["home"], g["away"]} == {a, b}]
    ra, rb = rows_for(meet, a), rows_for(meet, b)
    aa, bb = agg(ra), agg(rb)
    seasons = sorted({r["season"] for r in ra}, reverse=True)
    span = f"{seasons[-1]} to {seasons[0]}"
    srows = []
    for s in seasons:
        xa, xb = agg([r for r in ra if r["season"] == s]), agg([r for r in rb if r["season"] == s])
        srows.append(f"<tr><td>{s}</td><td>{xa['n']}</td><td>{rec(xa)}</td><td>{atsr(xa)}</td><td class=\"{cls(xa['units'])}\">{fu(xa['units'])}</td>"
                     f"<td class=\"{cls(xb['units'])}\">{fu(xb['units'])}</td><td>{xa['o']}-{xa['u']}-{xa['p']}</td><td>{xa['avg_total']:.1f}</td><td>{xa['ppg']:.1f}</td></tr>")
    srows.append(f"<tr><td><strong>All</strong></td><td>{aa['n']}</td><td><strong>{rec(aa)}</strong></td><td><strong>{atsr(aa)}</strong></td>"
                 f"<td class=\"{cls(aa['units'])}\">{fu(aa['units'])}</td><td class=\"{cls(bb['units'])}\">{fu(bb['units'])}</td>"
                 f"<td>{aa['o']}-{aa['u']}-{aa['p']}</td><td>{aa['avg_total']:.1f}</td><td>{aa['ppg']:.1f}</td></tr>")
    t_season = table(["Season", "Games", f"{A} record", f"{A} ATS", f"{A} ML units", f"{B} ML units", "O/U/P", "Avg total", "Avg points"], srows)
    vrows = []
    for n, x in ((f"{A} home games", [r for r in ra if r["home"]]), (f"{B} home games", [r for r in ra if not r["home"]])):
        if x:
            q = agg(x)
            vrows.append(f"<tr><td class=\"t\">{e(n)}</td><td>{q['n']}</td><td>{rec(q)}</td><td>{atsr(q)}</td>"
                         f"<td class=\"{cls(q['units'])}\">{fu(q['units'])}</td><td>{q['o']}-{q['u']}-{q['p']}</td></tr>")
    t_venue = table(["Venue", "Games", f"{A} record", f"{A} ATS", f"{A} ML units", "O/U/P"], vrows)
    priced = [r for r in ra if r["ml"] and r["res"] != "T" and r["ml"] != (rb[ra.index(r)]["ml"])]
    fav_w = sum((r["res"] == "W") == (r["ml"] < rb[ra.index(r)]["ml"]) for r in priced)
    rec_rows = []
    for i in range(len(ra) - 1, max(len(ra) - 16, -1), -1):
        r = ra[i]
        home_t, away_t = (a, b) if r["home"] else (b, a)
        hs, as_ = (r["rf"], r["ra"]) if r["home"] else (r["ra"], r["rf"])
        if r["line"] is None:
            sp = "no line"
        elif r["line"] == 0:
            sp = "Pick'em"
        else:
            fav, num = (A, r["line"]) if r["line"] < 0 else (B, -r["line"])
            sp = f"{fav} {num:+g}"
        ats = {"W": f"{A} covered", "L": f"{B} covered", "P": "Push", None: "no line"}[r["ats"]]
        tot = "no line" if r["total"] is None else f"{r['total']:g}"
        ou = {"O": "Over", "U": "Under", "P": "Push", None: "no line"}[r["ou"]]
        rec_rows.append(f"<tr><td>{fdate(r['date'])}</td><td class=\"t\">{e(nick(away_t))} at {e(nick(home_t))}</td><td>{as_}-{hs}</td>"
                        f"<td>{e(sp)}</td><td>{ats}</td><td>{tot}</td><td>{ou}</td></tr>")
    t_rec = table(["Date", "Game", "Score", "Closing spread", "ATS", "Total", "O/U"], rec_rows)
    leader = A if aa["w"] > aa["l"] else (B if aa["l"] > aa["w"] else None)
    hi, lo = max(aa["w"], aa["l"]), min(aa["w"], aa["l"])
    tie_txt = f"-{aa['t']}" if aa["t"] else ""
    lead = (f"The {A} and {B} have met {aa['n']} times in the regular season since {seasons[-1]}"
            + (f", and the {leader} lead {hi}-{lo}{tie_txt} straight up." if leader else f", an even {rec(aa)} straight up.")
            + f" Against the spread the {A} are {atsr(aa)}, and the games went {aa['o']}-{aa['u']}-{aa['p']} against the closing total.")
    stats = (f'<div class="tr-stats"><div><b>{rec(aa)}</b><span>{e(A)} vs {e(B)}, {span}</span></div><div><b>{atsr(aa)}</b><span>{e(A)} against the spread</span></div>'
             f'<div><b>{atsr(bb)}</b><span>{e(B)} against the spread</span></div><div><b>{aa["o"]}-{aa["u"]}-{aa["p"]}</b><span>over, under, push</span></div></div>')
    last = ra[-1]
    last_txt = (f"{fdate(last['date'])}: the {A if last['res'] == 'W' else B} won {max(last['rf'], last['ra'])}-{min(last['rf'], last['ra'])}."
                if last["res"] != "T" else f"{fdate(last['date'])}: a {last['rf']}-{last['ra']} tie.")
    faq = [(f"Who leads the {A} vs {B} series since {seasons[-1]}?", (f"The {leader}, {hi}-{lo}{tie_txt} in regular season meetings." if leader else f"It is even at {rec(aa)}.")),
           (f"What is the {A} ATS record against the {B}?", f"{atsr(aa)} against the closing spread since {seasons[-1]}; the {B} are {atsr(bb)}."),
           (f"Do {A} vs {B} games go over or under?", f"{aa['o']} overs, {aa['u']} unders and {aa['p']} pushes; the average closing total was {aa['avg_total']:.1f} and the games averaged {aa['ppg']:.1f} points."),
           (f"When did the {A} and {B} last play?", last_txt)]
    if priced:
        faq.insert(2, (f"How do moneyline favorites do in {A} vs {B} games?", f"The closing moneyline favorite won {fav_w} of {len(priced)} meetings that had a favorite and a winner."))
    others = [(f"{nick(x)} vs {nick(y)} betting history", file_for(x, y)) for x, y in pairs() if (x, y) != (a, b) and {x, y} & {a, b}]
    rel = others + [("All NFL rivalry betting history", INDEX), ("NFL slate, odds and analysis", "nfl.html"), ("BetLegend NFL picks record", "nfl-records.html")]
    body = (f"<p class=\"lead\">{e(lead)}</p><p class=\"upd\">Updated {{UPDATED}}. Closing lines, regular season meetings only, {span}.</p>"
            f"<section id=\"summary\"><h2>{e(A)} vs {e(B)} betting summary</h2>{stats}</section>"
            f"<section id=\"seasons\"><h2>{e(A)} vs {e(B)} by season</h2>{t_season}</section>"
            f"<section id=\"venue\"><h2>{e(A)} vs {e(B)} by home team</h2>{t_venue}</section>"
            f"<section id=\"recent\"><h2>Last 15 {e(A)} vs {e(B)} games with closing lines</h2>{t_rec}</section>"
            + method()
            + "<section id=\"related\"><h2>Related</h2><ul class=\"links\">" + "".join(f'<li><a href="{h}">{e(n)}</a></li>' for n, h in rel) + "</ul></section>")
    desc = (f"{A} vs {B} betting history since {seasons[-1]}: {rec(aa)} head to head, {A} {atsr(aa)} against the spread, "
            f"over/under {aa['o']}-{aa['u']}-{aa['p']} at closing lines.")
    return file_for(a, b), sit.page(file_for(a, b), f"{A} vs {B} Betting History: ATS, Odds and Results", desc, f"{A} vs {B} Betting History", body, faq,
                                    [("Home", "/"), ("NFL", "nfl.html"), ("NFL Rivalries", INDEX), (f"{A} vs {B}", None)], now_pt), aa["n"]


def index_page(now_pt, n):
    by_div = collections.defaultdict(list)
    for a, b in pairs():
        by_div[f"{TEAMS[a][1]} {TEAMS[a][2]}"].append((a, b))
    links = "".join(f"<h3>{e(d)}</h3><ul class=\"links\">" + "".join(f'<li><a href="{file_for(a, b)}">{e(nick(a))} vs {e(nick(b))} betting history</a></li>' for a, b in prs) + "</ul>"
                    for d, prs in sorted(by_div.items()))
    faq = [("What do the NFL rivalry pages show?", "Every regular season meeting between two division rivals since 2016 at closing lines: straight up and against the spread records, moneyline units for both teams, totals, home team splits and the last 15 games.")]
    related = ('<section id="related"><h2>Related NFL betting data</h2><ul class="links">'
               '<li><a href="nfl.html">NFL slate, odds and analysis</a></li><li><a href="nfl-records.html">BetLegend NFL picks record</a></li>'
               '<li><a href="/pro/app/?sport=NFL">BetLegend Pro matchup finder</a></li></ul></section>')
    body = (f"<p class=\"lead\">Head to head betting history for all {n} NFL division rivalries since 2016, at closing spreads, moneylines and totals.</p>"
            "<p class=\"upd\">Updated {UPDATED}.</p><section id=\"rivalries\"><h2>NFL division rivalries</h2>" + links + "</section>" + related)
    return sit.page(INDEX, "NFL Rivalry Betting History: Head to Head ATS for Every Division Rival",
                    f"Head to head betting history for all {n} NFL division rivalries since 2016: against the spread, moneyline, over/under and home splits.",
                    "NFL Rivalry Betting History", body, faq, [("Home", "/"), ("NFL", "nfl.html"), ("Rivalries", None)], now_pt)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True)
    ap.add_argument("--prices")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    now_pt = dt.datetime.now(m.PT)
    games = load(a.db)
    out, counts = {}, []
    for x, y in pairs():
        if sum({g["home"], g["away"]} == {x, y} for g in games) < 4:
            continue
        f, p, n = build(x, y, games, now_pt)
        out[f] = p
        counts.append(n)
    out[INDEX] = index_page(now_pt, len(counts))
    if not a.dry_run:
        for f, p in out.items():
            open(os.path.join(m.ROOT, f), "w", encoding="utf-8", newline="\n").write(p)
    print(f"[nfl_rivalry_pages] {'would write' if a.dry_run else 'wrote'} {len(out)} pages; meetings per pair {min(counts)} to {max(counts)}; {len(games)} games")


if __name__ == "__main__":
    main()
