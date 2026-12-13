#!/usr/bin/env python3
"""
sync_nhl_data.py - Single source of truth for all NHL data pages.

Pulls from NHL API (api-web.nhle.com), updates nhl-standings-data.json,
then regenerates all NHL data page HTML tables from that JSON.

Pages updated:
  - nhl-home-away-splits.html
  - nhl-totals-trends.html
  - nhl-team-trends.html
  - nhl-betting-hub.html (date reference only)

Usage:
  python scripts/sync_nhl_data.py
"""

import json
import os
import re
import sys
import urllib.request
import shutil
import tempfile
from pathlib import Path
from html import escape
from datetime import datetime

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JSON_PATH = os.path.join(REPO_ROOT, "nhl-standings-data.json")
API_URL = "https://api-web.nhle.com/v1/standings/now"

TEAM_NAME_MAP = {
    "Utah Hockey Club": "Utah Mammoth",
    "NY Rangers Rangers": "New York Rangers",
    "NY Islanders Islanders": "New York Islanders",
    "Arizona Coyotes": "Utah Mammoth",
}


MIN_GP = 5  # a new season replaces the last one only once every team has played this many games
SEASONS_URL = "https://api-web.nhle.com/v1/standings-season"


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "BetLegend-Sync/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def season_label(season_id):
    s = str(season_id)
    return f"{s[:4]}-{s[6:8]}" if len(s) == 8 else s


def fetch_season_data():
    """SEASON ROLLOVER (Oct 1 2026). Returns (api_data, label, final_through) where
    final_through is a date string when the data are a finished season's final
    standings. The current season is used once every team has MIN_GP games; until
    then the pages keep the previous season's final standings, clearly labeled.
    (At the 2026-27 opener some teams had 0 games and the old code divided by zero.)"""
    now = fetch_api()
    if now is None:
        return None, None, None
    sid = now["standings"][0].get("seasonId")
    min_gp = min(t.get("gamesPlayed", 0) for t in now["standings"])
    if min_gp >= MIN_GP:
        return now, season_label(sid), None
    try:
        seasons = _get(SEASONS_URL).get("seasons", [])
        prev = [x for x in seasons if x.get("id") and x["id"] < sid]
        end = max(prev, key=lambda x: x["id"])["standingsEnd"]
        final = _get(f"https://api-web.nhle.com/v1/standings/{end}")
    except Exception as e:
        print(f"ERROR: could not load the previous season's final standings: {e}")
        return None, None, None
    print(f"{season_label(sid)} has started but the fewest games played is {min_gp} (< {MIN_GP}); "
          f"keeping {season_label(final['standings'][0].get('seasonId'))} final standings through {end}.")
    d = datetime.strptime(end, "%Y-%m-%d")
    return final, season_label(final["standings"][0].get("seasonId")), d.strftime("%B %d, %Y").replace(" 0", " ")


def fetch_api():
    """Fetch standings from NHL API. Returns parsed JSON or None on failure."""
    try:
        req = urllib.request.Request(API_URL, headers={"User-Agent": "BetLegend-Sync/1.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if "standings" not in data or len(data["standings"]) < 32:
            print(f"ERROR: API returned {len(data.get('standings', []))} teams, expected 32")
            return None
        return data
    except Exception as e:
        print(f"ERROR: NHL API fetch failed: {e}")
        return None


def parse_standings(api_data):
    """Parse API response into our standardized team list."""
    teams = []
    for s in api_data["standings"]:
        name = s.get("teamName", {})
        if isinstance(name, dict):
            full_name = name.get("default", "")
        else:
            full_name = str(name)
        team_common = s.get("teamCommonName", {})
        if isinstance(team_common, dict):
            common = team_common.get("default", "")
        else:
            common = str(team_common)
        place = s.get("placeName", {})
        if isinstance(place, dict):
            place_name = place.get("default", "")
        else:
            place_name = str(place)

        display_name = f"{place_name} {common}".strip()
        display_name = TEAM_NAME_MAP.get(display_name, display_name)

        abbrev = s.get("teamAbbrev", {})
        if isinstance(abbrev, dict):
            abbrev = abbrev.get("default", "")

        div = s.get("divisionName", "")
        conf = s.get("conferenceName", "")

        teams.append({
            "name": display_name,
            "abbrev": abbrev,
            "division": div,
            "conference": conf,
            "gp": s.get("gamesPlayed", 0),
            "w": s.get("wins", 0),
            "l": s.get("losses", 0),
            "otl": s.get("otLosses", 0),
            "pts": s.get("points", 0),
            "hw": s.get("homeWins", 0),
            "hl": s.get("homeLosses", 0),
            "hotl": s.get("homeOtLosses", 0),
            "rw": s.get("roadWins", 0),
            "rl": s.get("roadLosses", 0),
            "rotl": s.get("roadOtLosses", 0),
            "gf": s.get("goalFor", 0),
            "ga": s.get("goalAgainst", 0),
        })

    if len(teams) != 32:
        print(f"WARNING: Parsed {len(teams)} teams, expected 32")
        return None
    return teams


def compute_league_summary(teams):
    """Compute league-wide aggregates from team data."""
    total_hw = sum(t["hw"] for t in teams)
    total_home_gp = sum(t["hw"] + t["hl"] + t["hotl"] for t in teams)
    total_rw = sum(t["rw"] for t in teams)
    total_road_gp = sum(t["rw"] + t["rl"] + t["rotl"] for t in teams)
    total_gf = sum(t["gf"] for t in teams)
    total_gp = sum(t["gp"] for t in teams)
    total_games = total_home_gp  # each game = 1 home GP + 1 road GP

    return {
        "total_home_wins": total_hw,
        "total_home_gp": total_home_gp,
        "home_win_pct": f"{total_hw / max(total_home_gp, 1) * 100:.1f}%",
        "total_road_wins": total_rw,
        "total_road_gp": total_road_gp,
        "road_win_pct": f"{total_rw / max(total_road_gp, 1) * 100:.1f}%",
        "avg_gf_per_team": round(total_gf / max(total_gp, 1), 2),
        "avg_combined_goals": round(total_gf / max(total_games, 1), 2),
    }


SEASON = {"label": "2025-26", "final_through": None}  # set by main()


def save_json(teams, summary, date_str, target=None):
    """Write the canonical JSON data file."""
    data = {
        "last_updated": date_str,
        "source": "NHL API (api-web.nhle.com/v1/standings)",
        "season": SEASON["label"],
        "final_through": SEASON["final_through"],
        "league_summary": summary,
        "teams": teams,
    }
    with open(target or JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    print(f"Updated {target or JSON_PATH}")


def relabel(html, date_str):
    """Season label, 'as of' wording and 'Last updated' date, all from the data in use."""
    lab = SEASON["label"]
    def season_sub(m):
        a, b = int(m.group(1)), int(m.group(2))
        return lab if (a + 1) % 100 == b else m.group(0)
    html = re.sub(r"(?<![\d/-])(20\d\d)-(\d\d)(?![\d-])", season_sub, html)
    as_of = (f"as of the end of the {lab} regular season ({SEASON['final_through']})"
             if SEASON["final_through"] else f"as of {date_str}")
    html = re.sub(r"as of (?:the end of the \d{4}-\d\d regular season \([A-Z][a-z]+ \d{1,2}, \d{4}\)|[A-Z][a-z]+ \d{1,2}, \d{4})", as_of, html)
    html = re.sub(r"Last updated: [^.]+\.", f"Last updated: {date_str}.", html)
    return html


def fmt_pct(numerator, denominator):
    """Format percentage to 1 decimal place."""
    if denominator == 0:
        return "0.0%"
    return f"{numerator / denominator * 100:.1f}%"


def display_team(team):
    return TEAM_NAME_MAP.get(team["name"], team["name"])


def scoring_rows(teams):
    rows = []
    for team in sorted(teams, key=display_team):
        gp, gf, ga = team["gp"], team["gf"], team["ga"]
        if gp <= 0:
            raise ValueError("A scoring average requires completed games")
        rows.append(f'<tr><td>{escape(display_team(team))}</td><td>{gp}</td>'
                    f'<td>{gf/gp:.2f}</td><td>{ga/gp:.2f}</td><td>{(gf+ga)/gp:.2f}</td></tr>')
    return "\n".join(rows)


def venue_notes(teams):
    """Compute observations from the same snapshot used for the division tables."""
    samples = []
    for team in teams:
        home = team["hw"] + team["hl"] + team["hotl"]
        road = team["rw"] + team["rl"] + team["rotl"]
        if home and road:
            samples.append((team, home, road, team["hw"]/home - team["rw"]/road))
    if not samples:
        return "<p>Venue comparisons need games both at home and on the road.</p>"
    rows = []
    for label, key in [("Largest home minus road difference", lambda x: x[3]),
                       ("Smallest home minus road difference", lambda x: -x[3])]:
        t, home, road, diff = max(samples, key=key)
        rows.append(
            f'<div class="observation"><h4>{label} · {escape(display_team(t))}</h4>'
            f'<p>Home wins {t["hw"]} of {home} ({fmt_pct(t["hw"], home)}). '
            f'Road wins {t["rw"]} of {road} ({fmt_pct(t["rw"], road)}). '
            f'The gap is {diff*100:+.1f} percentage points.</p></div>')
    return "\n".join(rows)


def update_splits_page(teams, summary, date_str, directory=None):
    """Update nhl-home-away-splits.html from JSON data."""
    path = os.path.join(directory or REPO_ROOT, "nhl-home-away-splits.html")
    with open(path, "r", encoding="utf-8") as f:
        html = f.read()

    # Update league-wide summary cards
    html = re.sub(
        r'(<h3>Home Win Rate</h3>\s*<div class="value">)[^<]+(</div>)',
        rf'\g<1>{summary["home_win_pct"]}\2', html)
    html = re.sub(
        r'(<h3>Road Win Rate</h3>\s*<div class="value">)[^<]+(</div>)',
        rf'\g<1>{summary["road_win_pct"]}\2', html)

    # Find best/worst home records
    best_home = max(teams, key=lambda t: t["hw"] / max(t["hw"] + t["hl"] + t["hotl"], 1))
    worst_home = min(teams, key=lambda t: t["hw"] / max(t["hw"] + t["hl"] + t["hotl"], 1))
    best_h_rec = f'{best_home["abbrev"]} {best_home["hw"]}-{best_home["hl"]}-{best_home["hotl"]}'
    best_h_pct = fmt_pct(best_home["hw"], best_home["hw"] + best_home["hl"] + best_home["hotl"])
    worst_h_rec = f'{worst_home["abbrev"]} {worst_home["hw"]}-{worst_home["hl"]}-{worst_home["hotl"]}'
    worst_h_pct = fmt_pct(worst_home["hw"], worst_home["hw"] + worst_home["hl"] + worst_home["hotl"])

    html = re.sub(
        r'(<h3>Best Home Record</h3>\s*<div class="value">)[^<]+(</div>\s*<div class="sub">)[^<]+(</div>)',
        rf'\g<1>{best_h_rec}\g<2>{best_h_pct} win rate\3', html)
    html = re.sub(
        r'(<h3>Worst Home Record</h3>\s*<div class="value">)[^<]+(</div>\s*<div class="sub">)[^<]+(</div>)',
        rf'\g<1>{worst_h_rec}\g<2>{worst_h_pct} win rate\3', html)

    # Update date references
    html = relabel(html, date_str)

    # Rebuild division tables
    for div_name in ["Atlantic", "Metropolitan", "Central", "Pacific"]:
        div_teams = [t for t in teams if t["division"] == div_name]
        div_teams.sort(key=lambda t: t["pts"], reverse=True)
        rows = []
        for t in div_teams:
            hgp = t["hw"] + t["hl"] + t["hotl"]
            agp = t["rw"] + t["rl"] + t["rotl"]
            h_wpct = fmt_pct(t["hw"], hgp)
            h_ptspct = fmt_pct(t["hw"] * 2 + t["hotl"], hgp * 2)
            a_wpct = fmt_pct(t["rw"], agp)
            a_ptspct = fmt_pct(t["rw"] * 2 + t["rotl"], agp * 2)
            overall = f'{t["w"]}-{t["l"]}-{t["otl"]}'
            home = f'{t["hw"]}-{t["hl"]}-{t["hotl"]}'
            away = f'{t["rw"]}-{t["rl"]}-{t["rotl"]}'

            hw_ratio = t["hw"] / max(hgp, 1)
            aw_ratio = t["rw"] / max(agp, 1)

            # CSS class logic
            h_cls = ' class="high-green"' if hw_ratio >= 0.62 else (' class="low-red"' if hw_ratio <= 0.30 else '')
            hwpct_cls = h_cls
            hptspct_cls = ' class="high-green"' if h_ptspct.replace('%', '') and float(h_ptspct.replace('%', '')) >= 75.0 else ''
            a_cls = ' class="high-green"' if aw_ratio >= 0.60 else (' class="low-red"' if aw_ratio <= 0.36 else '')
            awpct_cls = a_cls

            row = f' <tr><td>{escape(display_team(t))}</td><td>{overall}</td>'
            row += f'<td{h_cls}>{home}</td><td{hwpct_cls}>{h_wpct}</td><td{hptspct_cls}>{h_ptspct}</td>'
            row += f'<td{a_cls}>{away}</td><td{awpct_cls}>{a_wpct}</td><td>{a_ptspct}</td></tr>'
            rows.append(row)

        tbody_html = "\n".join(rows)
        pattern = rf'(division-label">{div_name} Division</div>.*?<tbody>\n)(.*?)(</tbody>)'
        html, count = re.subn(pattern, lambda match: match[1] + tbody_html + "\n " + match[3],
                              html, flags=re.DOTALL)
        if count != 1:
            raise ValueError(f"Expected one {div_name} table, found {count}")

    start, end = "<!-- VENUE-NOTES -->", "<!-- END-VENUE-NOTES -->"
    if html.count(start) != 1 or html.count(end) != 1 or html.index(end) < html.index(start):
        raise ValueError("Missing or duplicate venue notes markers")
    html = html[:html.index(start)+len(start)] + "\n" + venue_notes(teams) + "\n" + html[html.index(end):]

    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    print(f"Updated {path}")


def update_totals_page(teams, summary, date_str, directory=None):
    """Update nhl-totals-trends.html - summary cards and date only.
    O/U records come from Action Network, not NHL API, so we only update
    GF/GP, GA/GP, Combined, and league summary values."""
    path = os.path.join(directory or REPO_ROOT, "nhl-totals-trends.html")
    with open(path, "r", encoding="utf-8") as f:
        html = f.read()

    html = re.sub(
        r'(<h3>Avg Goals / Game</h3>\s*<div class="value">)[^<]+(</div>)',
        rf'\g<1>{summary["avg_combined_goals"]}\2', html)
    html = re.sub(
        r'(<h3>Avg GF / Team</h3>\s*<div class="value">)[^<]+(</div>)',
        rf'\g<1>{summary["avg_gf_per_team"]}\2', html)

    # Update highest/lowest scoring
    team_combined = [(t, round((t["gf"] + t["ga"]) / max(t["gp"], 1), 2)) for t in teams]
    highest = max(team_combined, key=lambda x: x[1])
    lowest = min(team_combined, key=lambda x: x[1])

    html = re.sub(
        r'(<h3>Highest Scoring</h3>\s*<div class="value">)[^<]+(</div>)',
        rf'\g<1>{highest[0]["abbrev"]} {highest[1]:.2f}\2', html)
    html = re.sub(
        r'(<h3>Lowest Scoring</h3>\s*<div class="value">)[^<]+(</div>)',
        rf'\g<1>{lowest[0]["abbrev"]} {lowest[1]:.2f}\2', html)

    # Refresh only the current section. Historical O/U decisions have a separate source.
    before, marker, archive = html.partition("<!-- Team O/U Records Table -->")
    if not marker or before.count('<tbody id="scoring-rows">') != 1:
        raise ValueError("Missing scoring or archive marker")
    before, count = re.subn(r'(<tbody id="scoring-rows">).*?(</tbody>)',
                            lambda m: m[1] + "\n" + scoring_rows(teams) + "\n" + m[2],
                            before, flags=re.S)
    if count != 1:
        raise ValueError("Scoring table did not render")
    html = relabel(before, date_str) + marker + archive

    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    print(f"Updated {path}")


def update_trends_page(teams, date_str, directory=None):
    """Update nhl-team-trends.html - overall records only (ATS data from Action Network)."""
    path = os.path.join(directory or REPO_ROOT, "nhl-team-trends.html")
    with open(path, "r", encoding="utf-8") as f:
        html = f.read()

    # Update each team's overall record in the table
    for t in teams:
        overall = f'{t["w"]}-{t["l"]}-{t["otl"]}'
        pattern = rf'(<td>{re.escape(display_team(t))}</td><td>)\d+-\d+-\d+(</td>)'
        html = re.sub(pattern, rf'\g<1>{overall}\2', html)

    html = relabel(html, date_str)

    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    print(f"Updated {path}")


def update_hub_page(date_str, directory=None):
    """Update nhl-betting-hub.html date reference."""
    path = os.path.join(directory or REPO_ROOT, "nhl-betting-hub.html")
    with open(path, "r", encoding="utf-8") as f:
        html = f.read()

    html = relabel(html, date_str)

    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    print(f"Updated {path}")


def validate(teams):
    """Validate internal consistency of parsed data."""
    errors = []
    if any(type(t.get(k)) is not int or t[k] < 0
           for t in teams for k in ("gf", "ga", "gp", "pts", "w", "l", "otl",
                                      "hw", "hl", "hotl", "rw", "rl", "rotl")):
        return ["Missing, negative or fractional NHL count"]
    if sum(t["gf"] - t["ga"] for t in teams):
        errors.append("League goals for and against do not balance")
    if any(t["pts"] != 2 * t["w"] + t["otl"] for t in teams):
        errors.append("Standings points do not match wins and overtime losses")
    if len(teams) != 32 or len({t["abbrev"] for t in teams}) != 32:
        errors.append("Expected 32 distinct NHL team abbreviations")
    for division in ("Atlantic", "Metropolitan", "Central", "Pacific"):
        if sum(t["division"] == division for t in teams) != 8:
            errors.append(f"Expected eight teams in {division}")
    if sum(t["w"] for t in teams) != sum(t["l"] + t["otl"] for t in teams):
        errors.append("League wins and losses do not balance")
    for t in teams:
        if any(t[k] < 0 for k in ("hw","hl","hotl","rw","rl","rotl")):
            errors.append(f'{t["name"]}: negative venue count')
        hgp = t["hw"] + t["hl"] + t["hotl"]
        agp = t["rw"] + t["rl"] + t["rotl"]
        if hgp + agp != t["gp"]:
            errors.append(f'{t["name"]}: home GP ({hgp}) + away GP ({agp}) != total GP ({t["gp"]})')
        if t["hw"] + t["rw"] != t["w"]:
            errors.append(f'{t["name"]}: home W ({t["hw"]}) + road W ({t["rw"]}) != total W ({t["w"]})')
        if t["hl"] + t["rl"] != t["l"]:
            errors.append(f'{t["name"]}: home L ({t["hl"]}) + road L ({t["rl"]}) != total L ({t["l"]})')
        if t["hotl"] + t["rotl"] != t["otl"]:
            errors.append(f'{t["name"]}: home OTL ({t["hotl"]}) + road OTL ({t["rotl"]}) != total OTL ({t["otl"]})')
    return errors


def post_write_validate(target=None):
    """Re-read the written JSON and verify integrity. Returns list of errors."""
    errors = []
    try:
        with open(target or JSON_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        return [f"Cannot read JSON after write: {e}"]

    teams = data.get("teams", [])

    # Check 1: Exactly 32 teams
    if len(teams) != 32:
        errors.append(f"Team count is {len(teams)}, expected 32")

    required_fields = ["name", "gp", "w", "l", "otl", "hw", "hl", "hotl", "rw", "rl", "rotl", "gf", "ga"]

    for t in teams:
        # Check 2: No null or missing values
        for field in required_fields:
            val = t.get(field)
            if val is None or val == "":
                errors.append(f'{t.get("name", "UNKNOWN")}: field "{field}" is null or missing')

        # Check 3: Home + Away = Overall
        hgp = t.get("hw", 0) + t.get("hl", 0) + t.get("hotl", 0)
        agp = t.get("rw", 0) + t.get("rl", 0) + t.get("rotl", 0)
        if hgp + agp != t.get("gp", 0):
            errors.append(f'{t["name"]}: home GP ({hgp}) + away GP ({agp}) != total GP ({t["gp"]})')
        if t.get("hw", 0) + t.get("rw", 0) != t.get("w", 0):
            errors.append(f'{t["name"]}: home W + road W != total W')
        if t.get("hl", 0) + t.get("rl", 0) != t.get("l", 0):
            errors.append(f'{t["name"]}: home L + road L != total L')
        if t.get("hotl", 0) + t.get("rotl", 0) != t.get("otl", 0):
            errors.append(f'{t["name"]}: home OTL + road OTL != total OTL')

    if errors:
        print(f"POST-WRITE VALIDATION: {len(errors)} error(s)")
    else:
        print("POST-WRITE VALIDATION: PASS (32 teams, no nulls, all records consistent)")

    return errors


def publish_snapshot(teams, summary, date_str):
    """Render off-site, then replace files from the same volume, JSON last."""
    errors = validate(teams)
    if errors:
        raise ValueError("; ".join(errors))
    # Reject an older feed even if its standings are internally consistent.
    if Path(JSON_PATH).exists():
        prior = json.loads(Path(JSON_PATH).read_text(encoding="utf-8"))
        season = prior.get("season")
        if season and season > SEASON["label"]:
            raise ValueError("Refusing to replace standings with an earlier season")
        if season == SEASON["label"]:
            previous_gp = {t["abbrev"]: t["gp"] for t in prior["teams"]}
            if any(t["gp"] < previous_gp.get(t["abbrev"], 0) for t in teams):
                raise ValueError("Refusing a same-season games-played rollback")
    directory = Path(REPO_ROOT)
    names = ["nhl-home-away-splits.html", "nhl-totals-trends.html", "nhl-betting-hub.html"]
    # Preserve the archived puck line sample until a matching season is available.
    trends = "nhl-team-trends.html"
    if f"NHL Team Trends {SEASON['label']}" in (directory / trends).read_text(encoding="utf-8"):
        names.append(trends)
    json_name = Path(JSON_PATH).name
    with tempfile.TemporaryDirectory(prefix=".nhl-stage-", dir=directory) as tmp:
        stage = Path(tmp)
        for name in names:
            shutil.copy2(directory / name, stage / name)
        update_splits_page(teams, summary, date_str, stage)
        update_totals_page(teams, summary, date_str, stage)
        if trends in names:
            update_trends_page(teams, date_str, stage)
        update_hub_page(date_str, stage)
        save_json(teams, summary, date_str, stage / json_name)
        errors = post_write_validate(stage / json_name)
        if errors:
            raise ValueError("; ".join(errors))

        # Back up original bytes before the first replacement. On a normal write
        # failure restore every replaced file, leaving the prior date retryable.
        names.append(json_name)
        previous = stage / "previous"
        previous.mkdir()
        for name in names:
            if (directory / name).exists():
                shutil.copy2(directory / name, previous / name)
        written = []
        try:
            for name in names:
                os.replace(stage / name, directory / name)
                written.append(name)
        except OSError:
            for name in reversed(written):
                os.replace(previous / name, directory / name)
            raise


def main():
    print("=" * 60)
    print("NHL Data Sync - Pulling from NHL API")
    print("=" * 60)

    # Step 1: Fetch from API
    api_data, label, final_through = fetch_season_data()
    if api_data is not None:
        SEASON["label"], SEASON["final_through"] = label, final_through
    if api_data is None:
        print("SAFEGUARD: API fetch failed. Existing data preserved. No changes made.")
        sys.exit(1)

    # Step 2: Parse
    teams = parse_standings(api_data)
    if teams is None:
        print("SAFEGUARD: Parsing failed. Existing data preserved. No changes made.")
        sys.exit(1)

    # Step 3: Validate
    errors = validate(teams)
    if errors:
        print("SAFEGUARD: Validation errors detected. No changes made.")
        for e in errors:
            print(f"  - {e}")
        sys.exit(1)

    # Step 3b: Only a real data change moves "Last updated" (it used to be restamped
    # every day while the standings sat unchanged since April).
    relabel_only = "--relabel" in sys.argv
    try:
        prev = json.load(open(JSON_PATH, encoding="utf-8"))
    except Exception:
        prev = {}
    if prev.get("teams") == teams and prev.get("season") == SEASON["label"] and not relabel_only:
        print(f"No change in {SEASON['label']} standings since {prev.get('last_updated')}. Nothing written.")
        return

    # Step 4: Compute league summary
    summary = compute_league_summary(teams)
    from zoneinfo import ZoneInfo
    date_str = datetime.now(ZoneInfo("America/Los_Angeles")).strftime("%B %d, %Y").replace(" 0", " ")

    print(f"\nDate: {date_str}")
    print(f"Teams: {len(teams)}")
    print(f"Home Win %: {summary['home_win_pct']}")
    print(f"Road Win %: {summary['road_win_pct']}")
    print(f"Avg Combined Goals: {summary['avg_combined_goals']}")

    publish_snapshot(teams, summary, date_str)

    print("\n" + "=" * 60)
    print("ALL NHL DATA PAGES SYNCED AND POST-VALIDATED SUCCESSFULLY")
    print("=" * 60)


if __name__ == "__main__":
    main()
