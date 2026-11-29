#!/usr/bin/env python3
"""All sport data gap check (Nov 29 2026, Nima: "make sure there's no data gaps in any sport at all").

For MLB, NBA, NHL and NFL, every completed regular season and playoff game on ESPN's scoreboard since
2016 is matched against the Bet Legend game database (same day or one day either side, both teams).
Reports, per sport and season: ESPN games, database games, games MISSING from the database, database
rows ESPN does not know (possible duplicates or bad rows), score mismatches, and matched games missing a
closing spread, total or moneyline (or carrying an estimated line). Writes JSON + a text summary.

    python scripts/data_gap_check.py --db games.sqlite --out gap_report [--from 2016] [--sports MLB,NBA]
Exit code 1 when any game is missing or any score disagrees.
"""
import argparse
import collections
import concurrent.futures as cf
import datetime as dt
import json
import os
import pickle
import re
import sqlite3
import sys
import time
import urllib.request

PATH = {"MLB": "baseball/mlb", "NBA": "basketball/nba", "NHL": "hockey/nhl", "NFL": "football/nfl"}
# months with games (regular + playoffs); NFL season year starts in September
MONTHS = {"MLB": range(3, 12), "NBA": [10, 11, 12, 1, 2, 3, 4, 5, 6, 7, 8, 9], "NHL": [10, 11, 12, 1, 2, 3, 4, 5, 6, 7, 8, 9],
          "NFL": [9, 10, 11, 12, 1, 2]}
UA = "Mozilla/5.0 (data check)"
THREADS = 8
UNPARSED = []
ALLSTAR = re.compile(r"all[- ]?stars?|^(afc|nfc|team .*|east|west|eastern|western|metro|metropolitan|central|atlantic|pacific|usa|canada|sweden|finland|"
                     r"world|europe|north america|american league|national league|rising stars?)$", re.I)
# franchise renames: words ESPN may use -> words the database may use
SAME = [{"raiders"}, {"chargers"}, {"rams"}, {"commanders", "redskins", "football team", "washington"},
        {"guardians", "indians"}, {"athletics", "a's"}, {"coyotes", "utah", "mammoth", "hockey club"},
        {"supersonics", "sonics", "thunder"}, {"expos", "nationals"}, {"thrashers", "jets"}, {"oilers", "titans"},
        {"devil rays", "rays"}, {"bobcats", "hornets"}, {"pelicans", "hornets"}, {"ducks"}, {"colts"}, {"cardinals"},
        {"patriots"}, {"nets"}, {"angels"}, {"marlins"}, {"grizzlies"}, {"clippers"}, {"kings"}]


def get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=40) as r:
                return json.load(r)
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(2 + 3 * i)


def norm(s):
    return re.sub(r"[^a-z0-9' ]", "", s.lower().replace("é", "e")).strip()


def same_team(espn_name, espn_mascot, db_name):
    d = norm(db_name)
    if norm(espn_name) == d or (espn_mascot and norm(espn_mascot) in d):
        return True
    for grp in SAME:
        if any(w in norm(espn_name) for w in grp) and any(w in d for w in grp):
            return True
    return False


def season_of(sport, date):
    y, mo = int(date[:4]), int(date[5:7])
    if sport == "MLB":
        return str(y)
    if sport == "NFL":
        return str(y if mo >= 8 else y - 1)
    s = y if mo >= 9 else y - 1
    if date.startswith(("2020-08", "2020-09", "2020-10-0", "2020-10-1")):  # 2019-20 NBA/NHL bubble playoffs
        s = 2019
    return f"{s}-{str(s + 1)[2:]}"


def days(sport, first, today):
    d = dt.date(first, 1, 1)
    while d <= today:
        if d.month in MONTHS[sport]:
            yield d
        d += dt.timedelta(days=1)


def regular_day(sport, d):
    """MLB spring training games sometimes carry ESPN season type 2; openers abroad started Mar 18 2025 and Mar 20 2019/2024."""
    return not (sport == "MLB" and d.month == 3 and d.day < (18 if d.year == 2025 else 20))


def one_day(sport, d):
    url = f"https://site.api.espn.com/apis/site/v2/sports/{PATH[sport]}/scoreboard?limit=1000&dates={d:%Y%m%d}"
    out = []
    for ev in get(url).get("events", []):
        st = ev.get("season", {}).get("type")
        if not ev.get("competitions"):  # some old ESPN events carry no box; record so nothing is silently dropped
            UNPARSED.append({"sport": sport, "date": d.isoformat(), "id": ev.get("id"), "name": ev.get("name"), "type": st})
            continue
        comp = ev["competitions"][0]
        stt = comp["status"]["type"]
        if st not in ((2, 3, 5) if sport == "NBA" else (2, 3)) or not stt.get("completed") or stt.get("name") in ("STATUS_CANCELED", "STATUS_POSTPONED", "STATUS_FORFEIT"):
            continue
        t = {c["homeAway"]: c for c in comp["competitors"]}
        if "home" not in t or "away" not in t or any(ALLSTAR.search(t[k]["team"].get("displayName", "")) for k in ("home", "away")) or not regular_day(sport, d):
            continue
        out.append({"id": ev["id"], "date": d.isoformat(), "type": st, "neutral": bool(comp.get("neutralSite")),
                    "home": t["home"]["team"].get("displayName", ""), "home_m": t["home"]["team"].get("name", ""),
                    "away": t["away"]["team"].get("displayName", ""), "away_m": t["away"]["team"].get("name", ""),
                    "hs": int(float(t["home"].get("score") or 0)), "as": int(float(t["away"].get("score") or 0))})
    return out


def espn_games(sport, first, today):
    """Completed regular season and playoff games, one scoreboard call per day (ESPN no longer accepts date ranges)."""
    out = {}
    with cf.ThreadPoolExecutor(THREADS) as ex:
        for evs in ex.map(lambda d: one_day(sport, d), list(days(sport, first, today))):
            for g in evs:
                out.setdefault(g["id"], g)
    return list(out.values())


def db_games(con, sport, first):
    rows = []
    for pos, blob in con.execute("SELECT pos, blob FROM games WHERE sport=? AND date>=?", (sport, f"{first}-01-01")):
        g = pickle.loads(blob)
        rows.append({"pos": pos, "date": str(g.get("Date"))[:10], "home": g.get("HomeTeam") or "", "away": g.get("AwayTeam") or "",
                     "hs": g.get("HomeScore"), "as": g.get("AwayScore"), "spread": g.get("Spread"), "total": g.get("Total"),
                     "hml": g.get("HomeMoneyline"), "aml": g.get("AwayMoneyline"), "id": str(g.get("GameID")),
                     "est": any(g.get(k) for k in ("_spread_estimated", "_total_estimated", "_ml_estimated")),
                     "type": g.get("_nfl_game_type")})
    return rows


def check(sport, espn, db):
    by_day = collections.defaultdict(list)
    for r in db:
        by_day[r["date"]].append(r)
    used, hits = set(), {}

    def scored(g, r, flipped):
        hs, as_ = (r["as"], r["hs"]) if flipped else (r["hs"], r["as"])
        return hs is not None and as_ is not None and int(hs) == g["hs"] and int(as_) == g["as"]

    # pass order: same day + same score, one day off + same score, same day, one day off (series games on back to back days)
    for need_score, offs in ((True, (0,)), (True, (-1, 1)), (False, (0,)), (False, (-1, 1))):
        for g in sorted(espn, key=lambda x: x["date"]):
            if g["id"] in hits:
                continue
            d0 = dt.date.fromisoformat(g["date"])
            for off in offs:
                for r in by_day[(d0 + dt.timedelta(days=off)).isoformat()]:
                    if r["pos"] in used:
                        continue
                    straight = same_team(g["home"], g["home_m"], r["home"]) and same_team(g["away"], g["away_m"], r["away"])
                    flipped = same_team(g["home"], g["home_m"], r["away"]) and same_team(g["away"], g["away_m"], r["home"])
                    if (straight or flipped) and (not need_score or scored(g, r, flipped)):
                        hits[g["id"]] = (r, flipped)
                        used.add(r["pos"])
                        break
                if g["id"] in hits:
                    break
    missing, score_bad, matched = [], [], []
    for g in sorted(espn, key=lambda x: x["date"]):
        if g["id"] not in hits:
            missing.append(g)
            continue
        r, flipped = hits[g["id"]]
        if not scored(g, r, flipped):
            score_bad.append({"espn": g, "db": {k: r[k] for k in ("date", "home", "away", "hs", "as", "id")}})
        matched.append((g, r))
    extra = [r for r in db if r["pos"] not in used and not (sport == "NFL" and r["type"] == "PRE")]
    return matched, missing, score_bad, extra


def line_gaps(matched):
    c = collections.Counter()
    ex = collections.defaultdict(list)
    for g, r in matched:
        for k in ("spread", "total", "hml"):
            if r[k] is None:
                c[k] += 1
                if len(ex[k]) < 5:
                    ex[k].append(f"{r['date']} {r['away']} at {r['home']}")
        if r["est"]:
            c["estimated"] += 1
    return c, ex


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--from", dest="first", type=int, default=2016)
    ap.add_argument("--sports", default="MLB,NBA,NHL,NFL")
    ap.add_argument("--threads", type=int, default=8)
    a = ap.parse_args()
    global THREADS
    THREADS = a.threads
    os.makedirs(a.out, exist_ok=True)
    con = sqlite3.connect(f"file:{a.db}?mode=ro", uri=True)
    today = dt.date.today() - dt.timedelta(days=1)
    report, lines, bad = {}, [], 0
    for sport in a.sports.split(","):
        first_on_file = con.execute("SELECT MIN(date) FROM games WHERE sport=?", (sport,)).fetchone()[0][:10]
        espn = [g for g in espn_games(sport, max(a.first, int(first_on_file[:4])), today) if g["date"] >= first_on_file]
        db = [r for r in db_games(con, sport, a.first) if r["date"] <= today.isoformat()]
        matched, missing, score_bad, extra = check(sport, espn, db)
        per = collections.defaultdict(lambda: collections.Counter())
        for g in espn:
            per[season_of(sport, g["date"])]["espn"] += 1
        for g in missing:
            per[season_of(sport, g["date"])]["missing"] += 1
        for r in db:
            per[season_of(sport, r["date"])]["db"] += 1
        for r in extra:
            per[season_of(sport, r["date"])]["extra"] += 1
        for g, r in matched:
            if r["spread"] is None or r["total"] is None or r["hml"] is None:
                per[season_of(sport, r["date"])]["no_line"] += 1
        lg, lex = line_gaps(matched)
        bad += len(missing) + len(score_bad)
        report[sport] = {"espn": len(espn), "db": len(db), "matched": len(matched), "missing": missing, "score_mismatch": score_bad,
                         "extra_db_rows": [{k: r[k] for k in ("date", "home", "away", "hs", "as", "id")} for r in extra],
                         "line_gaps": dict(lg), "line_gap_examples": lex, "by_season": {s: dict(v) for s, v in sorted(per.items())}}
        lines.append(f"{sport}: ESPN {len(espn)} completed games, database {len(db)}, matched {len(matched)}, MISSING {len(missing)}, "
                     f"score mismatch {len(score_bad)}, extra rows {len(extra)}, no spread {lg['spread']}, no total {lg['total']}, "
                     f"no moneyline {lg['hml']}, estimated {lg['estimated']}")
        for s, v in sorted(per.items()):
            if v["missing"] or v["extra"] or v["no_line"]:
                lines.append(f"   {sport} {s}: espn {v['espn']} db {v['db']} missing {v['missing']} extra {v['extra']} no line {v['no_line']}")
        for g in missing[:15]:
            lines.append(f"   missing {g['date']} {g['away']} at {g['home']} {g['as']}-{g['hs']} (ESPN {g['id']}, type {g['type']})")
        for r in extra[:8]:
            lines.append(f"   extra {r['date']} {r['away']} at {r['home']} {r['as']}-{r['hs']} ({r['id']})")
        for x in score_bad[:10]:
            e, d = x["espn"], x["db"]
            lines.append(f"   score {e['date']} {e['away']} at {e['home']}: ESPN {e['as']}-{e['hs']} vs db {d['as']}-{d['hs']} ({d['id']})")
        print(lines[-1] if len(lines) == 1 else "\n".join(l for l in lines if l.startswith(sport)), flush=True)
    stamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    if UNPARSED:
        lines.append(f"ESPN events with no box score (not checked): {len(UNPARSED)}; " + "; ".join(f"{u['sport']} {u['date']} {u['name']}" for u in UNPARSED[:20]))
    json.dump({"generated": stamp, "through": today.isoformat(), "sports": report, "unparsed": UNPARSED}, open(os.path.join(a.out, "gap_report.json"), "w"), indent=1, default=str)
    open(os.path.join(a.out, "gap_summary.txt"), "w").write(f"Data gap check {stamp}, games through {today}\n" + "\n".join(lines) + "\n")
    print("\n".join(lines))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
