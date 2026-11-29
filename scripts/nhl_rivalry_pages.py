#!/usr/bin/env python3
"""NHL division rivalry betting history pages (Nov 29 2026): /<team>-vs-<team>-nhl-betting-history.html for every
division pair, from the same ESPN verified regular season game set as scripts/nhl_data_pages.py. Every meeting since
2016-17: straight up, puck line, moneyline units for both sides, totals, venue and season splits, and the last 15
meetings with closing lines. Hub: nhl-rivalry-betting-history.html.

    python scripts/nhl_rivalry_pages.py --db DATASET.sqlite [--dry-run]
"""
import argparse
import datetime as dt
import itertools
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import espn_verify  # noqa: E402
import mlb_team_pages as m  # noqa: E402
import nhl_data_pages as nhl  # noqa: E402
import situational_pages as sit  # noqa: E402

e, fu, fdate, cls = m.e, m.fu, m.fdate, m.cls
INDEX = "nhl-rivalry-betting-history.html"


def nick(t):
    return nhl.TEAMS[t][0]


def slug(t):
    return nick(t).lower().replace(" ", "-")


def pairs():
    out = []
    for a, b in itertools.combinations(sorted(nhl.TEAMS), 2):
        if nhl.TEAMS[a][2] == nhl.TEAMS[b][2]:
            out.append(tuple(sorted((a, b), key=nick)))
    return out


def file_for(a, b):
    return f"{slug(a)}-vs-{slug(b)}-nhl-betting-history.html"


def table(head, rows):
    return '<div class="tr-wrap"><table><thead><tr>' + "".join(f"<th>{h}</th>" for h in head) + "</tr></thead><tbody>" + "".join(rows) + "</tbody></table></div>"


def pl(a, rs):
    p = sum(bool(r.get("push_ats")) for r in rs)
    return f"{a['cov']}-{a['ncov']}" + (f"-{p}" if p else "")


def load(db):
    raw = [g for g in nhl.load_games(db) if g["home"] in nhl.TEAMS and g["away"] in nhl.TEAMS]
    cur = nhl.current_season(raw)
    games, _, _, bad, _ = espn_verify.verify(raw, "nhl", {t: nhl.TEAMS[t][3] for t in nhl.TEAMS}, nhl.ALIASES, lambda s: s + 1, cur, nhl.TEAMS)
    if bad:
        sys.exit(f"ABORT NHL: {bad}")
    return games


def method():
    return ("<section id=\"method\"><h2>Methodology</h2><p>Final scores, closing moneylines, the closing 1.5 puck line and closing totals for every "
            "regular season game since 2016-17 come from the Bet Legend game database, and every game is checked against ESPN's official final score; "
            "playoff games are excluded. Results include overtime and shootouts, as sportsbooks grade them. A team covers the puck line when its final "
            "margin plus its closing puck line is above zero. Moneyline units risk 1 unit at the closing price. These are market results, not BetLegend "
            "picks; our own picks are on the <a href=\"nhl-records.html\">NHL betting record page</a>.</p></section>")


def build(a, b, games, now_pt):
    A, B = nick(a), nick(b)
    meet = [g for g in games if {g["home"], g["away"]} == {a, b}]
    ra, rb = nhl.rows_for(meet, a), nhl.rows_for(meet, b)
    seasons = sorted({r["season"] for r in ra}, reverse=True)
    lab = nhl.label
    aa, bb = m.agg(ra), m.agg(rb)
    span = f"{lab(seasons[-1])} to {lab(seasons[0])}"
    srows = []
    for s in seasons:
        xa = [r for r in ra if r["season"] == s]; xb = [r for r in rb if r["season"] == s]
        sa, sb = m.agg(xa), m.agg(xb)
        srows.append(f"<tr><td>{lab(s)}</td><td>{sa['n']}</td><td>{sa['w']}-{sa['l']}</td><td>{pl(sa, xa)}</td><td class=\"{cls(sa['units'])}\">{fu(sa['units'])}</td>"
                     f"<td class=\"{cls(sb['units'])}\">{fu(sb['units'])}</td><td>{sa['o']}-{sa['u']}-{sa['p']}</td><td>{sa['avg_total']:.1f}</td><td>{sa['rpg'] + sa['rapg']:.1f}</td></tr>")
    srows.append(f"<tr><td><strong>All</strong></td><td>{aa['n']}</td><td><strong>{aa['w']}-{aa['l']}</strong></td><td><strong>{pl(aa, ra)}</strong></td>"
                 f"<td class=\"{cls(aa['units'])}\">{fu(aa['units'])}</td><td class=\"{cls(bb['units'])}\">{fu(bb['units'])}</td><td>{aa['o']}-{aa['u']}-{aa['p']}</td>"
                 f"<td>{aa['avg_total']:.1f}</td><td>{aa['rpg'] + aa['rapg']:.1f}</td></tr>")
    t_season = table(["Season", "Games", f"{A} record", f"{A} puck line", f"{A} ML units", f"{B} ML units", "O/U/P", "Avg total", "Avg goals"], srows)
    vh = [r for r in ra if r["home"]]; vr = [r for r in ra if not r["home"]]
    vrows = [f"<tr><td class=\"t\">{e(n)}</td><td>{m.agg(x)['n']}</td><td>{m.agg(x)['w']}-{m.agg(x)['l']}</td><td>{pl(m.agg(x), x)}</td>"
             f"<td class=\"{cls(m.agg(x)['units'])}\">{fu(m.agg(x)['units'])}</td><td>{m.agg(x)['o']}-{m.agg(x)['u']}-{m.agg(x)['p']}</td></tr>"
             for n, x in ((f"At {A} home ice", vh), (f"At {B} home ice", vr)) if x]
    t_venue = table(["Venue", "Games", f"{A} record", f"{A} puck line", f"{A} ML units", "O/U/P"], vrows)
    priced = [r for r in ra if r.get("ml") is not None and r["ml"] != 0] if ra and "ml" in ra[0] else []
    fav_w = sum((r["won"]) if r["ml"] < 0 else (not r["won"]) for r in priced)
    rec = []
    for r in ra[-15:][::-1]:
        home_t, away_t = (a, b) if r["home"] else (b, a)
        hs, as_ = (r["rf"], r["ra"]) if r["home"] else (r["ra"], r["rf"])
        home_line = None if r["line"] is None else (r["line"] if r["home"] else -r["line"])
        sp = "no line" if home_line is None else (f"{nick(home_t)} {home_line:+.1f}" if home_line < 0 else f"{nick(away_t)} {-home_line:+.1f}")
        pl_txt = "no line" if r["cover"] is None else (f"{A} covered" if r["cover"] else f"{B} covered")
        tot = "no line" if r["total"] is None else f"{r['total']:g}"
        ou = {"O": "Over", "U": "Under", "P": "Push", None: "no line"}[r["ou"]]
        rec.append(f"<tr><td>{fdate(r['date'])}</td><td class=\"t\">{e(nick(away_t))} at {e(nick(home_t))}</td><td>{as_}-{hs}</td><td>{e(sp)}</td><td>{pl_txt}</td><td>{tot}</td><td>{ou}</td></tr>")
    t_rec = table(["Date", "Game", "Score", "Closing puck line", "Puck line", "Total", "O/U"], rec)
    leader = A if aa["w"] > aa["l"] else (B if aa["l"] > aa["w"] else None)
    lead = (f"The {A} and {B} have met {aa['n']} times in the regular season since {lab(seasons[-1])}"
            + (f", and the {leader} lead {max(aa['w'], aa['l'])}-{min(aa['w'], aa['l'])} straight up." if leader else f", split {aa['w']}-{aa['l']}.")
            + f" On the puck line the {A} are {pl(aa, ra)}, and the games went {aa['o']}-{aa['u']}-{aa['p']} against the closing total.")
    stats = (f'<div class="tr-stats"><div><b>{aa["w"]}-{aa["l"]}</b><span>{e(A)} vs {e(B)}, {span}</span></div><div><b>{pl(aa, ra)}</b><span>{e(A)} on the puck line</span></div>'
             f'<div><b>{pl(bb, rb)}</b><span>{e(B)} on the puck line</span></div><div><b>{aa["o"]}-{aa["u"]}-{aa["p"]}</b><span>over, under, push</span></div></div>')
    last = ra[-1]
    faq = [(f"Who leads the {A} vs {B} series since {lab(seasons[-1])}?", (f"The {leader}, {max(aa['w'], aa['l'])}-{min(aa['w'], aa['l'])} in regular season meetings." if leader else f"It is even at {aa['w']}-{aa['l']}.")),
           (f"What is the {A} puck line record against the {B}?", f"{pl(aa, ra)} on the closing puck line since {lab(seasons[-1])}; the {B} are {pl(bb, rb)}."),
           (f"Do {A} vs {B} games go over or under?", f"{aa['o']} overs, {aa['u']} unders and {aa['p']} pushes; the average closing total was {aa['avg_total']:.1f} and the games averaged {aa['rpg'] + aa['rapg']:.1f} goals."),
           (f"When did the {A} and {B} last play?", f"{fdate(last['date'])}: the {A if last['won'] else B} won {max(last['rf'], last['ra'])}-{min(last['rf'], last['ra'])}.")]
    if priced:
        faq.insert(2, (f"How do moneyline favorites do in {A} vs {B} games?", f"The closing moneyline favorite won {fav_w} of {len(priced)} meetings."))
    others = [(f"{nick(x)} vs {nick(y)} betting history", file_for(x, y)) for x, y in pairs() if (x, y) != (a, b) and {x, y} & {a, b}]
    rel = [(f"{a} betting record", nhl.page_file(a)), (f"{b} betting record", nhl.page_file(b))] + others + [
        ("All NHL rivalry betting history", INDEX), ("NHL team betting records", nhl.HUB), ("NHL puck line records", nhl.PL_HUB), ("NHL home and away records", nhl.HA_HUB)]
    body = (f"<p class=\"lead\">{e(lead)}</p><p class=\"upd\">Updated {{UPDATED}}. Closing lines, regular season meetings only, {span}.</p>"
            f"<section id=\"summary\"><h2>{e(A)} vs {e(B)} betting summary</h2>{stats}</section>"
            f"<section id=\"seasons\"><h2>{e(A)} vs {e(B)} by season</h2>{t_season}</section>"
            f"<section id=\"venue\"><h2>{e(A)} vs {e(B)} by home ice</h2>{t_venue}</section>"
            f"<section id=\"recent\"><h2>Last 15 {e(A)} vs {e(B)} games with closing lines</h2>{t_rec}</section>"
            + method()
            + "<section id=\"related\"><h2>Related</h2><ul class=\"links\">" + "".join(f'<li><a href="{h}">{e(n)}</a></li>' for n, h in rel) + "</ul></section>")
    desc = (f"{A} vs {B} betting history since {lab(seasons[-1])}: {aa['w']}-{aa['l']} head to head, {A} {pl(aa, ra)} on the puck line, "
            f"over/under {aa['o']}-{aa['u']}-{aa['p']} at closing lines.")
    return file_for(a, b), sit.page(file_for(a, b), f"{A} vs {B} Betting History: Puck Line, Odds and Results", desc, f"{A} vs {B} Betting History", body, faq,
                                    [("Home", "/"), ("NHL", "nhl.html"), ("NHL Team Betting Records", nhl.HUB), (f"{A} vs {B}", None)], now_pt), aa["n"]


def index_page(now_pt, n):
    by_div = {}
    for a, b in pairs():
        by_div.setdefault(f"{nhl.TEAMS[a][1]} Conference, {nhl.TEAMS[a][2]} Division", []).append((a, b))
    links = "".join(f"<h3>{e(d)}</h3><ul class=\"links\">" + "".join(f'<li><a href="{file_for(a, b)}">{e(nick(a))} vs {e(nick(b))} betting history</a></li>' for a, b in prs) + "</ul>"
                    for d, prs in sorted(by_div.items()))
    faq = [("What do the NHL rivalry pages show?", "Every regular season meeting between two division rivals since 2016-17 at closing lines: straight up and puck line records, moneyline units for both teams, totals, home ice splits and the last 15 games.")]
    related = ('<section id="related"><h2>Related NHL betting data</h2><ul class="links">'
               f'<li><a href="{nhl.HUB}">NHL team betting records</a></li><li><a href="{nhl.PL_HUB}">NHL puck line records</a></li>'
               f'<li><a href="{nhl.HA_HUB}">NHL home and away records</a></li><li><a href="nhl.html">NHL slate, odds and analysis</a></li>'
               '<li><a href="nhl-records.html">BetLegend NHL picks record</a></li><li><a href="/pro/app/?sport=NHL">BetLegend Pro matchup finder</a></li></ul></section>')
    body = (f"<p class=\"lead\">Head to head betting history for all {n} NHL division rivalries since 2016-17, from ESPN verified games and closing lines.</p>"
            "<p class=\"upd\">Updated {UPDATED}.</p><section id=\"rivalries\"><h2>NHL division rivalries</h2>" + links + "</section>" + related)
    return sit.page(INDEX, "NHL Rivalry Betting History: Head to Head Puck Line for Every Division Rival",
                    f"Head to head betting history for all {n} NHL division rivalries since 2016-17: puck line, moneyline, over/under and home ice splits.",
                    "NHL Rivalry Betting History", body, faq, [("Home", "/"), ("NHL", "nhl.html"), ("NHL Team Betting Records", nhl.HUB), ("Rivalries", None)], now_pt)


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
        meet = [g for g in games if {g["home"], g["away"]} == {x, y}]
        if len(meet) < 4:
            continue
        f, p, n = build(x, y, games, now_pt)
        out[f] = p; counts.append(n)
    out[INDEX] = index_page(now_pt, len(counts))
    if not a.dry_run:
        for f, p in out.items():
            open(os.path.join(m.ROOT, f), "w", encoding="utf-8", newline="\n").write(p)
    print(f"[nhl_rivalry_pages] {'would write' if a.dry_run else 'wrote'} {len(out)} pages; meetings per pair {min(counts)} to {max(counts)}")


if __name__ == "__main__":
    main()
