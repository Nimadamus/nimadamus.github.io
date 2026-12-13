#!/usr/bin/env python3
"""
sync_featured_game_preview.py
==============================
Reads the current featured game page and updates the
index.html homepage preview section to match.

MUST be run every time a new featured game page is created or updated.

Usage:
  python C:\\Users\\Nima\\nimadamus.github.io\\scripts\\sync_featured_game_preview.py
"""

import re
import os
import sys

# Auto-detect repo path (works on Windows locally and in GitHub Actions)
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX_PATH = os.path.join(REPO, 'index.html')

# Sport to ESPN logo path
SPORT_LOGO_PATH = {
    'NBA': 'nba', 'NFL': 'nfl', 'NHL': 'nhl', 'MLB': 'mlb',
    'NCAAB': 'ncaa', 'NCAAF': 'ncaa', 'Soccer': 'soccer',
}

# Team colors: (sport, abbreviation) -> (primary_color, accent_color)
TEAM_COLORS = {
    # NBA
    ('NBA', 'ATL'): ('#E03A3E', '#C1D32F'), ('NBA', 'BOS'): ('#007A33', '#BA9653'),
    ('NBA', 'BKN'): ('#000000', '#FFFFFF'), ('NBA', 'CHA'): ('#1D1160', '#00788C'),
    ('NBA', 'CHI'): ('#CE1141', '#000000'), ('NBA', 'CLE'): ('#860038', '#FDBB30'),
    ('NBA', 'DAL'): ('#00538C', '#002B5E'), ('NBA', 'DEN'): ('#0E2240', '#FEC524'),
    ('NBA', 'DET'): ('#C8102E', '#1D428A'), ('NBA', 'GS'): ('#1D428A', '#FFC72C'),
    ('NBA', 'GSW'): ('#1D428A', '#FFC72C'), ('NBA', 'HOU'): ('#CE1141', '#C4CED4'),
    ('NBA', 'IND'): ('#002D62', '#FDBB30'), ('NBA', 'LAC'): ('#C8102E', '#1D428A'),
    ('NBA', 'LAL'): ('#552583', '#FDB927'), ('NBA', 'MEM'): ('#5D76A9', '#12173F'),
    ('NBA', 'MIA'): ('#98002E', '#F9A01B'), ('NBA', 'MIL'): ('#00471B', '#EEE1C6'),
    ('NBA', 'MIN'): ('#0C2340', '#78BE20'), ('NBA', 'NOP'): ('#0C2340', '#C8102E'),
    ('NBA', 'NO'): ('#0C2340', '#C8102E'), ('NBA', 'NY'): ('#006BB6', '#F58426'),
    ('NBA', 'NYK'): ('#006BB6', '#F58426'), ('NBA', 'OKC'): ('#007AC1', '#EF6100'),
    ('NBA', 'ORL'): ('#0077C0', '#C4CED4'), ('NBA', 'PHI'): ('#006BB6', '#ED174C'),
    ('NBA', 'PHX'): ('#1D1160', '#E56020'), ('NBA', 'POR'): ('#E03A3E', '#000000'),
    ('NBA', 'SAC'): ('#5A2D81', '#63727A'), ('NBA', 'SA'): ('#C4CED4', '#000000'),
    ('NBA', 'SAS'): ('#C4CED4', '#000000'), ('NBA', 'TOR'): ('#CE1141', '#000000'),
    ('NBA', 'UTA'): ('#002B5C', '#00471B'), ('NBA', 'WAS'): ('#002B5C', '#E31837'),
    # NFL
    ('NFL', 'ARI'): ('#97233F', '#000000'), ('NFL', 'ATL'): ('#A71930', '#000000'),
    ('NFL', 'BAL'): ('#241773', '#9E7C0C'), ('NFL', 'BUF'): ('#00338D', '#C60C30'),
    ('NFL', 'CAR'): ('#0085CA', '#101820'), ('NFL', 'CHI'): ('#0B162A', '#C83803'),
    ('NFL', 'CIN'): ('#FB4F14', '#000000'), ('NFL', 'CLE'): ('#311D00', '#FF3C00'),
    ('NFL', 'DAL'): ('#003594', '#869397'), ('NFL', 'DEN'): ('#FB4F14', '#002244'),
    ('NFL', 'DET'): ('#0076B6', '#B0B7BC'), ('NFL', 'GB'): ('#203731', '#FFB612'),
    ('NFL', 'HOU'): ('#03202F', '#A71930'), ('NFL', 'IND'): ('#002C5F', '#A2AAAD'),
    ('NFL', 'JAX'): ('#006778', '#9F792C'), ('NFL', 'KC'): ('#E31837', '#FFB81C'),
    ('NFL', 'LAC'): ('#0080C6', '#FFC20E'), ('NFL', 'LAR'): ('#003594', '#FFA300'),
    ('NFL', 'LV'): ('#A5ACAF', '#000000'), ('NFL', 'MIA'): ('#008E97', '#FC4C02'),
    ('NFL', 'MIN'): ('#4F2683', '#FFC62F'), ('NFL', 'NE'): ('#002244', '#C60C30'),
    ('NFL', 'NO'): ('#D3BC8D', '#101820'), ('NFL', 'NYG'): ('#0B2265', '#A71930'),
    ('NFL', 'NYJ'): ('#125740', '#000000'), ('NFL', 'PHI'): ('#004C54', '#A5ACAF'),
    ('NFL', 'PIT'): ('#FFB612', '#101820'), ('NFL', 'SF'): ('#AA0000', '#B3995D'),
    ('NFL', 'SEA'): ('#002244', '#69BE28'), ('NFL', 'TB'): ('#D50A0A', '#34302B'),
    ('NFL', 'TEN'): ('#0C2340', '#4B92DB'), ('NFL', 'WSH'): ('#5A1414', '#FFB612'),
    # NHL
    ('NHL', 'ANA'): ('#F47A38', '#B9975B'), ('NHL', 'BOS'): ('#FFB81C', '#000000'),
    ('NHL', 'BUF'): ('#002654', '#FCB514'), ('NHL', 'CAR'): ('#CC0000', '#000000'),
    ('NHL', 'CBJ'): ('#002654', '#CE1141'), ('NHL', 'CGY'): ('#D2001C', '#F1BE48'),
    ('NHL', 'CHI'): ('#CF0A2C', '#000000'), ('NHL', 'COL'): ('#6F263D', '#236192'),
    ('NHL', 'DAL'): ('#006847', '#8F8F8C'), ('NHL', 'DET'): ('#CE1141', '#FFFFFF'),
    ('NHL', 'EDM'): ('#041E42', '#FF4C00'), ('NHL', 'FLA'): ('#041E42', '#C8102E'),
    ('NHL', 'LA'): ('#111111', '#A2AAAD'), ('NHL', 'MIN'): ('#154734', '#A6192E'),
    ('NHL', 'MTL'): ('#AF1E2D', '#192168'), ('NHL', 'NJ'): ('#CE1141', '#000000'),
    ('NHL', 'NJD'): ('#CE1141', '#000000'), ('NHL', 'NSH'): ('#FFB81C', '#041E42'),
    ('NHL', 'NYI'): ('#00539B', '#F47D30'), ('NHL', 'NYR'): ('#0038A8', '#CE1141'),
    ('NHL', 'OTT'): ('#C52032', '#C2912C'), ('NHL', 'PHI'): ('#F74902', '#000000'),
    ('NHL', 'PIT'): ('#FFB81C', '#000000'), ('NHL', 'SEA'): ('#001628', '#99D9D9'),
    ('NHL', 'SJ'): ('#006D75', '#EA7200'), ('NHL', 'STL'): ('#002F87', '#FCB514'),
    ('NHL', 'TB'): ('#002868', '#FFFFFF'), ('NHL', 'TOR'): ('#00205B', '#FFFFFF'),
    ('NHL', 'UTA'): ('#6CACE4', '#010101'), ('NHL', 'VAN'): ('#00205B', '#00843D'),
    ('NHL', 'VGK'): ('#B4975A', '#333F42'), ('NHL', 'WPG'): ('#041E42', '#004C97'),
    ('NHL', 'WSH'): ('#C8102E', '#041E42'),
    # NCAAB (common teams)
    ('NCAAB', 'MICH'): ('#00274C', '#FFCB05'), ('NCAAB', 'MSU'): ('#18453B', '#FFFFFF'),
    ('NCAAB', 'ILL'): ('#E84A27', '#13294B'), ('NCAAB', 'PUR'): ('#CEB888', '#000000'),
    ('NCAAB', 'ISU'): ('#C8102E', '#F1BE48'), ('NCAAB', 'IOWA'): ('#FFCD00', '#000000'),
    ('NCAAB', 'WISC'): ('#C5050C', '#FFFFFF'), ('NCAAB', 'OSU'): ('#BB0000', '#666666'),
    ('NCAAB', 'IND'): ('#990000', '#EEEDEB'), ('NCAAB', 'KU'): ('#0051BA', '#E8000D'),
    ('NCAAB', 'DUKE'): ('#003087', '#FFFFFF'), ('NCAAB', 'UNC'): ('#7BAFD4', '#FFFFFF'),
    ('NCAAB', 'UK'): ('#0033A0', '#FFFFFF'), ('NCAAB', 'AUB'): ('#0C2340', '#E87722'),
    ('NCAAB', 'ALA'): ('#9E1B32', '#FFFFFF'), ('NCAAB', 'TENN'): ('#FF8200', '#FFFFFF'),
    ('NCAAB', 'UF'): ('#0021A5', '#FA4616'), ('NCAAB', 'GONZ'): ('#002967', '#C8102E'),
    ('NCAAB', 'HOU'): ('#C8102E', '#FFFFFF'), ('NCAAB', 'MARQ'): ('#003366', '#FFCC00'),
    ('NCAAB', 'UCONN'): ('#000E2F', '#FFFFFF'), ('NCAAB', 'TEX'): ('#BF5700', '#FFFFFF'),
    ('NCAAB', 'TTU'): ('#CC0000', '#000000'), ('NCAAB', 'BAY'): ('#003015', '#FFB81C'),
}

DEFAULT_COLORS = ('#1a365d', '#FFD700')

# NCAAB ESPN numeric IDs to team names/abbreviations
# The ESPN CDN uses numeric IDs for college logos (e.g., ncaa/500/2305.png)
NCAAB_TEAM_MAP = {
    # Big Ten
    '130': ('Michigan', 'MICH'),
    '127': ('Michigan State', 'MSU'),
    '356': ('Illinois', 'ILL'),
    '2509': ('Purdue', 'PUR'),
    '84': ('Iowa State', 'ISU'),
    '120': ('Iowa', 'IOWA'),
    '275': ('Wisconsin', 'WISC'),
    '135': ('Minnesota', 'MINN'),
    '158': ('Northwestern', 'NW'),
    '194': ('Ohio State', 'OSU'),
    '213': ('Penn State', 'PSU'),
    '77': ('Indiana', 'IND'),
    '164': ('Rutgers', 'RUT'),
    '219': ('Maryland', 'MD'),
    '276': ('Nebraska', 'NEB'),
    '26': ('USC', 'USC'),
    '2483': ('UCLA', 'UCLA'),
    '2630': ('Washington', 'WASH'),
    '264': ('Washington', 'WASH'),
    '2294': ('Iowa', 'IOWA'),
    # SEC
    '2': ('Auburn', 'AUB'),
    '333': ('Alabama', 'ALA'),
    '61': ('Georgia', 'UGA'),
    '57': ('Florida', 'UF'),
    '97': ('Kentucky', 'UK'),
    '328': ('Tennessee', 'TENN'),
    '238': ('Ole Miss', 'MISS'),
    '8': ('Arkansas', 'ARK'),
    '2633': ('Vanderbilt', 'VAN'),
    '2579': ('South Carolina', 'SC'),
    '142': ('Missouri', 'MIZ'),
    '99': ('LSU', 'LSU'),
    '2032': ('Mississippi State', 'MSST'),
    '251': ('Texas', 'TEX'),
    '239': ('Texas A&M', 'TAMU'),
    '201': ('Oklahoma', 'OU'),
    # Big 12
    '2305': ('Kansas', 'KU'),
    '2306': ('Kansas State', 'KSU'),
    '2641': ('Texas Tech', 'TTU'),
    '248': ('TCU', 'TCU'),
    '66': ('Baylor', 'BAY'),
    '156': ('Houston', 'HOU'),
    '2116': ('Cincinnati', 'CIN'),
    '252': ('BYU', 'BYU'),
    '254': ('Utah', 'UTAH'),
    '38': ('Colorado', 'COL'),
    '12': ('Arizona', 'ARIZ'),
    '9': ('Arizona State', 'ASU'),
    '197': ('Oklahoma State', 'OKST'),
    '277': ('West Virginia', 'WVU'),
    '2636': ('UCF', 'UCF'),
    # ACC
    '150': ('Duke', 'DUKE'),
    '152': ('NC State', 'NCST'),
    '153': ('North Carolina', 'UNC'),
    '228': ('Clemson', 'CLEM'),
    '96': ('Louisville', 'LOU'),
    '52': ('Florida State', 'FSU'),
    '259': ('Virginia', 'UVA'),
    '258': ('Virginia Tech', 'VT'),
    '2579': ('Syracuse', 'SYR'),
    '2507': ('Pittsburgh', 'PITT'),
    # Big East
    '41': ('UConn', 'UCONN'),
    '261': ('Villanova', 'NOVA'),
    '269': ('Marquette', 'MARQ'),
    '2566': ('St. Johns', 'SJU'),
    '2250': ('Creighton', 'CREI'),
    '2086': ('Butler', 'BUT'),
    '2550': ('Seton Hall', 'HALL'),
    '2184': ('Xavier', 'XAV'),
    '2229': ('DePaul', 'DEP'),
    # WCC
    '2250': ('Gonzaga', 'GONZ'),
    '2541': ('Santa Clara', 'SCU'),
    # Other
    '30': ('Stanford', 'STAN'),
    '235': ('Memphis', 'MEM'),
    '2599': ('San Diego State', 'SDSU'),
    '68': ('Boise State', 'BSU'),
    '2440': ('Nevada', 'NEV'),
    '2348': ('New Mexico', 'UNM'),
    '2439': ('UNLV', 'UNLV'),
    '2390': ('Miami OH', 'MIAOH'),
    '2084': ('Buffalo', 'BUFF'),
    '2006': ('Akron', 'AKR'),
    '2199': ('Eastern Michigan', 'EMU'),
    '2181': ('Canisius', 'CAN'),
    '2430': ('Niagara', 'NIAG'),
    '2229': ('Dayton', 'DAY'),
}


def get_ncaab_team_info(espn_id):
    """Get (name, abbreviation) for NCAAB team from ESPN numeric ID."""
    return NCAAB_TEAM_MAP.get(str(espn_id), (str(espn_id), str(espn_id)))


def get_team_colors(sport, abbr):
    """Get (primary, accent) colors for a team."""
    return TEAM_COLORS.get((sport, abbr.upper()), DEFAULT_COLORS)


def read_featured(page_filename):
    """Page text for a featured entry. A thread entry (featured-game-of-the-day.html#id,
    Nima 2026-10-01) returns only that post, under its original article title."""
    path = os.path.join(REPO, page_filename.split('#')[0])
    if not os.path.exists(path):
        return None
    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()
    if '#' not in page_filename:
        return content
    pid = page_filename.split('#', 1)[1]
    m = re.search(r'<article class="fg-post" id="%s" data-title="([^"]*)">(.*?)</article>' % re.escape(pid),
                  content, re.S)
    if not m:
        return None
    title = m.group(1).replace('&amp;', '&').replace('&#x27;', "'").replace('&quot;', '"')
    return '<title>%s</title>\n%s' % (title, m.group(2))


def get_current_featured_page(index_content):
    """Find which featured game page to sync from.

    Primary source of truth: featured-games-data.js — returns the entry with
    the latest date (the most recently added featured game). Falls back to
    scanning index.html only if the data file can't be read.
    """
    # PRIMARY: read featured-games-data.js and pick the latest-dated entry
    try:
        data_path = os.path.join(REPO, 'featured-games-data.js')
        with open(data_path, 'r', encoding='utf-8', errors='ignore') as f:
            data_content = f.read()
        entries = re.findall(
            r'\{\s*date:\s*"(\d{4}-\d{2}-\d{2})"\s*,\s*page:\s*"([^"]+\.html(?:#[^"]*)?)"',
            data_content
        )
        if entries:
            entries.sort(key=lambda e: e[0])
            latest_page = entries[-1][1]
            page_path = os.path.join(REPO, latest_page.split('#')[0])
            if os.path.exists(page_path):
                return latest_page
            print(f"  WARNING: Latest featured game in data file not found on disk: {latest_page}")
    except Exception as e:
        print(f"  WARNING: Could not read featured-games-data.js: {e}")

    # FALLBACK: try old format in index.html
    match = re.search(r'href="(featured-game-of-the-day-page\d+\.html)"', index_content)
    if match:
        return match.group(1)
    # Try new keyword-rich format (link near "View Full Breakdown")
    match = re.search(r'href="([^"]+-analysis-stats-preview[^"]+\.html)"[^>]*>\s*<span[^>]*>\s*View Full Breakdown', index_content)
    if match:
        return match.group(1)
    # Last resort: any link right before "View Full Breakdown"
    match = re.search(r'href="([^"]+\.html)"[^>]*>\s*<span[^>]*>\s*View Full Breakdown', index_content)
    return match.group(1) if match else None


def detect_sport(page_content):
    """Detect the sport from the page content using multiple strategies."""
    # Strategy 1: Title format "SPORT: Team @ Team - ..."
    title_match = re.search(r'<title>\s*(NBA|NFL|NHL|MLB|NCAAB|NCAAF|Soccer)\s*:', page_content)
    if title_match:
        return title_match.group(1)

    # Strategy 2: "SPORT Regular Season" or "SPORT Playoffs" in post-date or content
    season_match = re.search(r'(NBA|NFL|NHL|MLB|NCAAB|NCAAF|Soccer)\s+(?:Regular Season|Playoffs|Postseason|Bowl|Tournament)', page_content)
    if season_match:
        return season_match.group(1)

    # Strategy 3: Detect from logo URLs in <img> tags (most reliable)
    # Check which sport path appears in teamlogos URLs
    sport_counts = {}
    for sport, path in SPORT_LOGO_PATH.items():
        count = len(re.findall(rf'<img[^>]+teamlogos/{re.escape(path)}/500/', page_content, re.IGNORECASE))
        if count > 0:
            sport_counts[sport] = count
    if sport_counts:
        # ncaa path matches both NCAAB and NCAAF - check content for which one
        best_sport = max(sport_counts, key=sport_counts.get)
        if best_sport in ('NCAAB', 'NCAAF'):
            # Disambiguate: check for basketball vs football keywords
            if re.search(r'basketball|KenPom|Big Ten|ACC|SEC|Big 12|Big East|March Madness|NCAA Tournament|conference play', page_content, re.IGNORECASE):
                return 'NCAAB'
            elif re.search(r'football|CFP|College Football|bowl game|touchdown|quarterback', page_content, re.IGNORECASE):
                return 'NCAAF'
            return 'NCAAB'  # Default for ncaa logos
        return best_sport

    # Strategy 4: Check filename in the page URL/canonical
    canonical = re.search(r'rel="canonical"\s+href="[^"]*?(nba|nhl|nfl|mlb|ncaab|ncaaf|soccer|college-basketball|college-football)', page_content, re.IGNORECASE)
    if canonical:
        sport_map = {'nba': 'NBA', 'nhl': 'NHL', 'nfl': 'NFL', 'mlb': 'MLB',
                     'ncaab': 'NCAAB', 'ncaaf': 'NCAAF', 'soccer': 'Soccer',
                     'college-basketball': 'NCAAB', 'college-football': 'NCAAF'}
        return sport_map.get(canonical.group(1).lower(), 'NBA')

    return 'NBA'  # Last resort fallback


def extract_game_data(page_content):
    """Extract all game data from a featured game page."""
    data = {}

    # Detect sport using robust multi-strategy detection
    data['sport'] = detect_sport(page_content)
    data['sport_path'] = SPORT_LOGO_PATH.get(data['sport'], 'nba')

    # Team abbreviations from <img> tag logo URLs - try sport-specific path first
    logo_pattern = rf'<img[^>]+teamlogos/{re.escape(data["sport_path"])}/500/(\w+)\.png'
    logos_raw = re.findall(logo_pattern, page_content, re.IGNORECASE)
    # Deduplicate preserving order of first appearance
    seen = set()
    logos = []
    for logo in logos_raw:
        upper = logo.upper()
        if upper not in seen:
            seen.add(upper)
            logos.append(upper)
    if len(logos) >= 2:
        data['away_abbr'] = logos[0]
        data['home_abbr'] = logos[1]
    else:
        # Fallback: try any sport path in <img> tags
        all_logos_raw = re.findall(r'<img[^>]+teamlogos/(\w+)/500/(\w+)\.png', page_content, re.IGNORECASE)
        seen2 = set()
        all_logos = []
        detected_path = None
        for sport_path, logo in all_logos_raw:
            upper = logo.upper()
            if upper not in seen2:
                seen2.add(upper)
                all_logos.append(upper)
                if not detected_path:
                    detected_path = sport_path.lower()
        if len(all_logos) >= 2:
            data['away_abbr'] = all_logos[0]
            data['home_abbr'] = all_logos[1]
            # Update sport_path if we detected from fallback (critical for logo URLs)
            if detected_path:
                data['sport_path'] = detected_path
        else:
            print("ERROR: Could not extract team abbreviations from featured game page")
            return None

    # For NCAAB/NCAAF: ALWAYS check if abbreviations are numeric ESPN IDs and convert
    # This runs regardless of detected sport, because ncaa logos always use numeric IDs
    if data['away_abbr'].isdigit():
        away_name, away_abbr = get_ncaab_team_info(data['away_abbr'])
        data['away_name'] = away_name
        data['away_display_abbr'] = away_abbr  # Short abbr for tables
        # Keep the numeric ID for logo URLs
        data['away_logo_id'] = data['away_abbr']
        data['away_abbr'] = away_abbr
        # If we got a valid name, this is definitely college
        if data['sport'] not in ('NCAAB', 'NCAAF'):
            data['sport'] = 'NCAAB'
            data['sport_path'] = 'ncaa'
    else:
        data['away_name'] = data['away_abbr']
        data['away_logo_id'] = data['away_abbr'].lower()

    if data['home_abbr'].isdigit():
        home_name, home_abbr = get_ncaab_team_info(data['home_abbr'])
        data['home_name'] = home_name
        data['home_display_abbr'] = home_abbr
        data['home_logo_id'] = data['home_abbr']
        data['home_abbr'] = home_abbr
        if data['sport'] not in ('NCAAB', 'NCAAF'):
            data['sport'] = 'NCAAB'
            data['sport_path'] = 'ncaa'
    else:
        data['home_name'] = data['home_abbr']
        data['home_logo_id'] = data['home_abbr'].lower()

    # Team short names from title. Supported formats:
    #   "NBA: Lakers @ Bulls - ..."
    #   "Lakers at Bulls Analysis..."
    #   "Lakers vs Bulls Analysis..."
    #   "Suns vs Lakers NBA Preview April 10 2026 | BetLegend"
    # Try the subtitle pattern too: <p class="subtitle">NBA Regular Season - Phoenix Suns vs Los Angeles Lakers</p>
    matched = False
    name_match = re.search(r'<title>\s*\w+:\s*(.+?)\s*@\s*(.+?)\s*-', page_content)
    if name_match:
        data['away_name'] = name_match.group(1).strip()
        data['home_name'] = name_match.group(2).strip()
        matched = True
    if not matched:
        nm = re.search(r'<title>\s*(.+?)\s+(?:at|vs\.?|@)\s+(.+?)\s+(?:NBA|NHL|NFL|MLB|NCAAB|NCAAF|Soccer|Analysis|Preview|Prediction)', page_content, re.IGNORECASE)
        if nm:
            data['away_name'] = nm.group(1).strip()
            data['home_name'] = nm.group(2).strip()
            matched = True
    if not matched:
        nm = re.search(r'class="subtitle"[^>]*>\s*[^<]*?-\s*([^<]+?)\s+(?:vs\.?|at|@)\s+([^<]+?)\s*</', page_content, re.IGNORECASE)
        if nm:
            # Subtitle uses full city+team; keep just the last 1-2 words as short name
            data['away_name'] = nm.group(1).strip().split()[-1]
            data['home_name'] = nm.group(2).strip().split()[-1]
            matched = True
    if not matched and data.get('away_name') == data['away_abbr']:
        data['away_name'] = data['away_abbr']
        data['home_name'] = data['home_abbr']

    # Team records: look for (XX-XX) or (XX-XX-XX) patterns
    # None (not a placeholder string) when the article states no record -- the
    # widget then omits the record line. "Record TBD" on the site's most-crawled
    # page is a visible unfinished-content marker, and it is what the
    # pre-publish validator blocks on.
    records = re.findall(r'\((\d+-\d+(?:-\d+)?)\)', page_content)
    shared = re.search(r'(?:both teams (?:at|are)|two)\s+(\d+-\d+)(?:\s+teams)?', page_content, re.IGNORECASE)
    if len(records) >= 2:
        data['away_record'] = records[0]
        data['home_record'] = records[1]
    elif re.search(rf'second-seeded\s+{re.escape(data["away_name"])}', page_content, re.IGNORECASE) and re.search(rf'top-seeded\s+{re.escape(data["home_name"])}', page_content, re.IGNORECASE):
        data['away_record'] = 'No. 2 seed'
        data['home_record'] = 'No. 1 seed'
    elif shared:
        # "Two 62-48 Teams, One Tiebreaker Weekend" / "Both teams at 62-48":
        # stated once because it is the same record for both sides.
        data['away_record'] = shared.group(1)
        data['home_record'] = shared.group(1)
    else:
        data['away_record'] = None
        data['home_record'] = None

    # Spread (handles "Spread", "Puck Line", "Run Line")
    spread_match = re.search(
        r'(?:Spread|Puck Line|Run Line)</div>.{0,400}?class="line-value"[^>]*>\s*([^<]+?)\s*</div>',
        page_content, re.DOTALL | re.IGNORECASE
    )
    if spread_match:
        spread_full = spread_match.group(1).strip()
        data['away_spread'] = spread_full.split('/')[0].strip()
    else:
        home_market = re.search(
            rf'(?:{re.escape(data["home_name"])}|{re.escape(data["home_abbr"])})\s*([+-]\d+(?:\.\d+)?)\s+market\s+range',
            page_content,
            re.IGNORECASE,
        )
        away_market = re.search(
            rf'(?:{re.escape(data["away_name"])}|{re.escape(data["away_abbr"])})\s*([+-]\d+(?:\.\d+)?)\s+market\s+range',
            page_content,
            re.IGNORECASE,
        )
        if away_market:
            data['away_spread'] = f"{data['away_abbr']} {away_market.group(1)}"
        elif home_market:
            home_value = float(home_market.group(1))
            away_value = -home_value
            away_display = f"+{away_value:g}" if away_value > 0 else f"{away_value:g}"
            data['away_spread'] = f"{data['away_abbr']} {away_display}"
        else:
            data['away_spread'] = None

    # Total (O/U) — may be labelled "Total", "Over/Under", or "O/U"
    total_match = re.search(
        r'(?:Total|Over/Under|O/U)</div>.{0,400}?class="line-value"[^>]*>\s*([^<]+?)\s*</div>',
        page_content, re.DOTALL | re.IGNORECASE
    )
    data['total'] = total_match.group(1).strip() if total_match else None

    # Moneyline
    ml_match = re.search(
        r'Moneyline</div>.{0,400}?class="line-value"[^>]*>\s*([^<]+?)\s*</div>',
        page_content, re.DOTALL | re.IGNORECASE
    )
    if ml_match:
        data['moneyline'] = ml_match.group(1).strip().replace(' / ', ' | ')
    else:
        data['moneyline'] = None

    # Extract injuries from the featured game page.
    # The canonical pattern in our featured pages is:
    #   <div class="player-name"><span class="injury-alert">NAME - STATUS (Injury)</span></div>
    # These sit inside team-card blocks. Split on team-card boundaries so we can
    # attribute each injury to the right team. First team-card = away (post 2025
    # convention); second = home.
    def _clean_injury_text(txt, limit=90):
        txt = re.sub(r'\s+', ' ', txt).strip().rstrip(',')
        return txt[:limit]

    def _grab_injuries(section_html):
        items = re.findall(
            r'<span[^>]*class="injury-alert"[^>]*>\s*([^<]+?)\s*</span>',
            section_html, re.IGNORECASE
        )
        away_market = re.search(
            rf'(?:{re.escape(data["away_name"])}|{re.escape(data["away_abbr"])})\s*([+-]\d+(?:\.\d+)?)\s+market\s+range',
            page_content,
            re.IGNORECASE,
        )
        if away_market:
            data['away_spread'] = f"{data['away_abbr']} {away_market.group(1)}"
        elif home_market:
            home_value = float(home_market.group(1))
            away_value = -home_value
            away_display = f"+{away_value:g}" if away_value > 0 else f"{away_value:g}"
            data['away_spread'] = f"{data['away_abbr']} {away_display}"
        else:
            data['away_spread'] = f"{data['away_abbr']} PK"

    # Total (O/U) — may be labelled "Total", "Over/Under", or "O/U"
    total_match = re.search(
        r'(?:Total|Over/Under|O/U)</div>.{0,400}?class="line-value"[^>]*>\s*([^<]+?)\s*</div>',
        page_content, re.DOTALL | re.IGNORECASE
    )
    data['total'] = total_match.group(1).strip() if total_match else None

    # Moneyline
    ml_match = re.search(
        r'Moneyline</div>.{0,400}?class="line-value"[^>]*>\s*([^<]+?)\s*</div>',
        page_content, re.DOTALL | re.IGNORECASE
    )
    if ml_match:
        data['moneyline'] = ml_match.group(1).strip().replace(' / ', ' | ')
    else:
        data['moneyline'] = None

    # Extract injuries from the featured game page.
    # The canonical pattern in our featured pages is:
    #   <div class="player-name"><span class="injury-alert">NAME - STATUS (Injury)</span></div>
    # These sit inside team-card blocks. Split on team-card boundaries so we can
    # attribute each injury to the right team. First team-card = away (post 2025
    # convention); second = home.
    def _clean_injury_text(txt, limit=90):
        txt = re.sub(r'\s+', ' ', txt).strip().rstrip(',')
        return txt[:limit]

    def _grab_injuries(section_html):
        items = re.findall(
            r'<span[^>]*class="injury-alert"[^>]*>\s*([^<]+?)\s*</span>',
            section_html, re.IGNORECASE
        )
        # Filter to player-style items (contain a status token)
        players = [i for i in items if re.search(r'\b(OUT|GTD|DAY-TO-DAY|Questionable|Doubtful|Probable|Day to Day)\b', i, re.IGNORECASE)]
        if not players:
            return ''
        return _clean_injury_text(', '.join(players[:3]))

    away_inj = ''
    home_inj = ''

    # Split by team-card blocks. Each match is the content of one team section.
    card_blocks = re.findall(
        r'class="team-card[^"]*"[^>]*>(.*?)(?=class="team-card|</section>|</main>)',
        page_content, re.DOTALL | re.IGNORECASE
    )
    if len(card_blocks) >= 2:
        away_inj = _grab_injuries(card_blocks[0])
        home_inj = _grab_injuries(card_blocks[1])

    # Fallback: grab all injury-alert player rows on the page and split in half
    if not away_inj and not home_inj:
        all_items = re.findall(
            r'<span[^>]*class="injury-alert"[^>]*>\s*([^<]+?)\s*</span>',
            page_content, re.IGNORECASE
        )
        players = [i for i in all_items if re.search(r'\b(OUT|GTD|DAY-TO-DAY|Questionable|Doubtful|Probable)\b', i, re.IGNORECASE)]
        if players:
            mid = max(1, len(players) // 2)
            away_inj = _clean_injury_text(', '.join(players[:mid]))
            home_inj = _clean_injury_text(', '.join(players[mid:mid+3]))

    data['away_injuries'] = away_inj or 'Check injury report'
    data['home_injuries'] = home_inj or 'Check injury report'

    # Game details: pipe-separated. Order varies — detect each part by shape.
    # Examples seen:
    #   "Monday, January 26, 2026 | 8:00 PM ET | United Center, Chicago | ESPN"
    #   "Friday, April 10, 2026 | 10:30 PM ET | Crypto.com Arena, Los Angeles, CA"
    #   "8:00 PM ET | United Center | ESPN"
    details_match = re.search(r'class="game-details">\s*([^<]+?)\s*</div>', page_content)
    if not details_match:
        details_match = re.search(r'class="game-time">\s*([^<]+?)\s*</span>', page_content)
    data['time'] = '7:00 PM ET'
    data['venue'] = ''
    data['network'] = ''
    data['short_date'] = 'Today'
    forced_date = re.search(r"FORCED_PAGE_DATE\s*=\s*['\"](\d{4})-(\d{2})-(\d{2})['\"]", page_content)
    if forced_date:
        months = {
            '01': 'Jan', '02': 'Feb', '03': 'Mar', '04': 'Apr',
            '05': 'May', '06': 'Jun', '07': 'Jul', '08': 'Aug',
            '09': 'Sep', '10': 'Oct', '11': 'Nov', '12': 'Dec',
        }
        data['short_date'] = f"{months[forced_date.group(2)]} {int(forced_date.group(3))}"
    if details_match:
        details = details_match.group(1).strip()
        parts = [p.strip() for p in details.split('|') if p.strip()]
        month_re = r'(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d+'
        time_re = r'\b\d{1,2}:\d{2}\s*(?:AM|PM)\s*ET\b'
        network_tokens = (
            'ESPN', 'ABC', 'NBC', 'CBS', 'FOX', 'TBS', 'TNT', 'USA', 'MLB Network',
            'NBA TV', 'NHL Network', 'NFL Network', 'Peacock', 'Paramount', 'Prime',
            'Apple TV', 'Hulu', 'Max', 'ESPN+', 'FS1', 'FS2', 'BTN', 'SECN',
        )
        used = set()
        for i, p in enumerate(parts):
            # Date part
            m = re.search(month_re, p)
            if m and 'date' not in used:
                data['short_date'] = m.group(0)
                used.add('date')
                continue
            # Time part
            if re.search(time_re, p, re.IGNORECASE) and 'time' not in used:
                data['time'] = re.search(time_re, p, re.IGNORECASE).group(0)
                used.add('time')
                continue
            # Network part (exact token match, case-insensitive)
            if any(tok.lower() == p.lower() or p.lower().startswith(tok.lower() + ' ') for tok in network_tokens) and 'network' not in used:
                data['network'] = p
                used.add('network')
                continue
            # Otherwise treat as venue (keep first one)
            if 'venue' not in used:
                data['venue'] = p.split(',')[0].strip()
                used.add('venue')
    if not data.get('venue'):
        data['venue'] = 'TBD'
    if not data.get('network'):
        data['network'] = ''
    # Only a named postseason round counts. The previous test matched the bare
    # word "playoffs" anywhere on the page -- including this site's own nav copy
    # ("NFL Picks: spreads, totals, primetime games, and playoffs") -- so a
    # regular-season August MLB game went to the homepage labelled "MLB Playoffs".
    postseason = re.search(
        r'\b(?:world series|stanley cup|nba finals|super bowl'
        r'|(?:conference|division|league|championship|wild ?card) (?:series|final|finals|round)'
        r'|(?:mlb|nba|nfl|nhl|ncaab|ncaaf) (?:playoffs|postseason)'
        r'|game [1-7] of the)\b',
        page_content, re.IGNORECASE,
    )
    stage = 'Playoffs' if postseason else 'Regular Season'
    data['game_stage'] = f"{data['sport']} {stage}"

    # Team colors
    away_primary, away_accent = get_team_colors(data['sport'], data['away_abbr'])
    home_primary, _ = get_team_colors(data['sport'], data['home_abbr'])
    data['away_color'] = away_primary
    data['away_accent'] = away_accent
    data['home_color'] = home_primary

    return data


def generate_preview_html(data, page_filename):
    """Generate the Featured Game preview HTML for index.html.

    Emits the fg-* markup (matching the current homepage structure) that
    sits between <!-- FEATURED-GAME-PREVIEW-START --> and
    <!-- FEATURED-GAME-PREVIEW-END -->.
    """
    # Parse away spread. extract_game_data returns e.g. "PHX -2.5" or "-2.5".
    # NOTHING in this widget is allowed to be a placeholder. A number that was
    # not published is rendered as an em dash, never as "PK" (which asserts a
    # real pick'em line that no book posted) or "TBD" (which asserts a number
    # is coming). MLB previews frequently carry a moneyline and a total with no
    # run line at all, and that is a legitimate, truthful state to show.
    UNSET = '&mdash;'

    def _cls(value):
        # An em dash is neither a favourite nor a dog -- colouring it as one
        # implies a price that does not exist.
        if value == UNSET:
            return 'fg-unset'
        return 'fg-fav' if str(value).startswith('-') else 'fg-dog'
    away_spread_raw = data.get('away_spread') or ''
    spread_num = re.search(r'([+-]?\d+\.?\d*)', away_spread_raw)
    if spread_num and re.search(r'[+-]', away_spread_raw):
        away_spread_val = float(spread_num.group(1))
        home_spread_val = -away_spread_val
        home_spread = f"+{home_spread_val}" if home_spread_val > 0 else f"{home_spread_val}"
        away_spread_display = f"+{away_spread_val}" if away_spread_val > 0 else f"{away_spread_val}"
    else:
        away_spread_display = UNSET
        home_spread = UNSET

    # Parse moneyline — value like "PHX -142 | LAL +120" or "-142 | +120"
    # A price must land on the side it belongs to. The old code took the first
    # signed number in the string and put it on the away row regardless -- a
    # preview stating only "CHC -120" published the Cubs' price as the Yankees'
    # and inverted the favourite on the homepage. When a token names a team,
    # the price goes to that team and the other side stays unset; only an
    # explicit two-part "AWAY x | HOME y" fills both.
    def _price(token):
        m = re.search(r'([+-]\d+)', token or '')
        return m.group(1) if m else None

    def _side(token):
        token = (token or '').strip()
        if re.search(rf'\b{re.escape(data["home_abbr"])}\b', token, re.IGNORECASE):
            return 'home'
        if re.search(rf'\b{re.escape(data["away_abbr"])}\b', token, re.IGNORECASE):
            return 'away'
        return None

    ml_parts = [t for t in (data.get('moneyline') or '').split('|') if t.strip()]
    away_ml = home_ml = UNSET
    if len(ml_parts) >= 2:
        first, second = ml_parts[0], ml_parts[1]
        if _side(first) == 'home' or _side(second) == 'away':
            away_ml, home_ml = _price(second) or UNSET, _price(first) or UNSET
        else:
            away_ml, home_ml = _price(first) or UNSET, _price(second) or UNSET
    elif len(ml_parts) == 1:
        side, price = _side(ml_parts[0]), _price(ml_parts[0])
        if price and side == 'home':
            home_ml = price
        elif price and side == 'away':
            away_ml = price
        # An unattributed lone price is dropped: guessing its side is how the
        # favourite got inverted in the first place.

    # Parse total — "O/U 218.5" -> "218.5"
    total_raw = data.get('total') or ''
    total_num_match = re.search(r'(\d+\.?\d*)', total_raw)
    total_over = f"O {total_num_match.group(1)}" if total_num_match else UNSET
    total_under = f"U {total_num_match.group(1)}" if total_num_match else UNSET

    # Use logo IDs for ESPN URLs (numeric for college, abbreviation for pro)
    away_logo = data.get('away_logo_id', data['away_abbr'].lower())
    home_logo = data.get('home_logo_id', data['home_abbr'].lower())

    # Header badge time: prefer the ET time string, fall back
    time_badge = (data.get('time') or '').strip()

    # Venue line under matchup — "April 10 | Crypto.com Arena | NBA Regular Season"
    venue_bits = [data.get('short_date', '').strip()]
    if data.get('venue') and data['venue'] != 'TBD':
        venue_bits.append(data['venue'])
    venue_bits.append(data.get('game_stage', f"{data['sport']} Regular Season"))
    if data.get('network'):
        venue_bits.append(data['network'])
    venue_line = ' | '.join([b for b in venue_bits if b])

    away_inj = (data.get('away_injuries') or 'Check injury report').strip()
    home_inj = (data.get('home_injuries') or 'Check injury report').strip()
    # Records are omitted, not faked, when the article does not state them.
    away_rec, home_rec = data.get('away_record'), data.get('home_record')
    away_record_line = f"<div class=\"fg-team-record\">({away_rec})</div>" if away_rec else ''
    home_record_line = f"<div class=\"fg-team-record\">({home_rec})</div>" if home_rec else ''
    if away_rec or home_rec:
        away_suffix = ' SU' if re.match(r'^\d+-\d+', away_rec or '') else ''
        home_suffix = ' SU' if re.match(r'^\d+-\d+', home_rec or '') else ''
        records_bar = (
            '<div class="fg-records-bar">'
            '<div class="fg-records-label">Records</div>'
            '<div class="fg-records-row">'
            f'<div><span class="fg-team-tag">{data["away_abbr"]}:</span> {away_rec or UNSET}{away_suffix}</div>'
            f'<div><span class="fg-team-tag">{data["home_abbr"]}:</span> {home_rec or UNSET}{home_suffix}</div>'
            '</div></div>'
        )
    else:
        records_bar = ''

    return f'''<!-- FEATURED-GAME-PREVIEW-START (auto-synced by scripts/sync_featured_game_preview.py) -->
                    <!-- Header Banner -->
                    <div class="fg-header">
                        <div class="fg-header-top">
                            <span class="fg-header-label">Today's Featured Game</span>
                            <span class="fg-time-badge">{(data['sport'] + ' ' + time_badge).strip()}</span>
                        </div>
                        <div class="fg-matchup">
                            <div class="fg-team">
                                <img src="https://a.espncdn.com/i/teamlogos/{data['sport_path']}/500/{away_logo}.png" alt="{data['away_name']}">
                                <div class="fg-team-name">{data['away_name']}</div>
                                {away_record_line}
                            </div>
                            <div class="fg-vs">@</div>
                            <div class="fg-team">
                                <img src="https://a.espncdn.com/i/teamlogos/{data['sport_path']}/500/{home_logo}.png" alt="{data['home_name']}">
                                <div class="fg-team-name">{data['home_name']}</div>
                                {home_record_line}
                            </div>
                        </div>
                        <div class="fg-venue">{venue_line}</div>
                    </div>

                    <!-- Betting Lines Table -->
                    <div class="fg-lines">
                        <table>
                            <thead>
                                <tr style="border-bottom: 2px solid rgba(239,97,0,0.5);">
                                    <th style="text-align: left;">Team</th>
                                    <th>Spread</th>
                                    <th>ML</th>
                                    <th>O/U</th>
                                </tr>
                            </thead>
                            <tbody>
                                <tr style="border-bottom: 1px solid rgba(255,255,255,0.1);">
                                    <td class="fg-team-cell"><img src="https://a.espncdn.com/i/teamlogos/{data['sport_path']}/500/{away_logo}.png" alt="{data['away_abbr']}"><span>{data['away_abbr']}</span></td>
                                    <td class="{_cls(away_spread_display)}">{away_spread_display}</td>
                                    <td class="{_cls(away_ml)}">{away_ml}</td>
                                    <td style="color: #fff; font-weight: 600; font-size: 0.9rem;">{total_over}</td>
                                </tr>
                                <tr>
                                    <td class="fg-team-cell"><img src="https://a.espncdn.com/i/teamlogos/{data['sport_path']}/500/{home_logo}.png" alt="{data['home_abbr']}"><span>{data['home_abbr']}</span></td>
                                    <td class="{_cls(home_spread)}">{home_spread}</td>
                                    <td class="{_cls(home_ml)}">{home_ml}</td>
                                    <td style="color: #fff; font-weight: 600; font-size: 0.9rem;">{total_under}</td>
                                </tr>
                            </tbody>
                        </table>
                    </div>

                    <!-- Records (omitted entirely when the preview states none) -->
                    {records_bar}

                    <!-- Injuries -->
                    <div class="fg-injuries-bar">
                        <div class="fg-injuries-label">Key Injuries</div>
                        <div class="fg-injuries-list">
                            <div><span class="fg-team-tag">{data['away_abbr']}:</span> {away_inj}</div>
                            <div><span class="fg-team-tag">{data['home_abbr']}:</span> {home_inj}</div>
                        </div>
                    </div>

                    <!-- Link to Featured Game Page - NEVER DELETE -->
                    <a href="{page_filename}" class="fg-breakdown-btn">
                        <span>View Full Breakdown &rarr;</span>
                    </a>
                    <!-- FEATURED-GAME-PREVIEW-END -->'''


def _unused_legacy_preview(data, page_filename):
    away_logo = data.get('away_logo_id', data['away_abbr'].lower())
    home_logo = data.get('home_logo_id', data['home_abbr'].lower())
    away_spread_display = 'PK'
    home_spread = 'PK'
    away_ml = '-110'
    home_ml = '+100'
    total = 'TBD'
    return f'''<!-- Header Banner - Matchup Info -->
                <div style="background: linear-gradient(135deg, {data['away_color']} 0%, {data['home_color']} 100%); padding: 14px 20px; border-bottom: 3px solid {data['away_accent']};">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
                        <span style="font-family: var(--font-primary); font-size: 0.75rem; color: {data['away_accent']}; text-transform: uppercase; letter-spacing: 2px; font-weight: 700;">Tonight's Featured Game</span>
                        <span style="background: #39FF14; color: #000; font-family: var(--font-primary); font-size: 0.7rem; font-weight: 700; padding: 4px 12px; border-radius: 4px; text-transform: uppercase;">{data['sport']} {data['time']}</span>
                    </div>
                    <div style="display: flex; align-items: center; justify-content: center; gap: 20px;">
                        <div style="text-align: center;">
                            <img src="https://a.espncdn.com/i/teamlogos/{data['sport_path']}/500/{away_logo}.png" style="width: 55px; height: 55px; margin-bottom: 6px;">
                            <div style="font-family: var(--font-primary); font-size: 1rem; color: #fff; font-weight: 700;">{data['away_name']}</div>
                            <div style="font-size: 0.85rem; color: #aaa;">({data['away_record']})</div>
                        </div>
                        <div style="font-family: var(--font-primary); font-size: 1.5rem; color: {data['away_accent']}; font-weight: 900;">@</div>
                        <div style="text-align: center;">
                            <img src="https://a.espncdn.com/i/teamlogos/{data['sport_path']}/500/{home_logo}.png" style="width: 55px; height: 55px; margin-bottom: 6px;">
                            <div style="font-family: var(--font-primary); font-size: 1rem; color: #fff; font-weight: 700;">{data['home_name']}</div>
                            <div style="font-size: 0.85rem; color: #aaa;">({data['home_record']})</div>
                        </div>
                    </div>
                    <div style="text-align: center; margin-top: 10px; font-size: 0.8rem; color: #8ab4f8;">{data['short_date']} | {data['venue']} | {data['network']}</div>
                </div>

                <!-- Betting Lines Table -->
                <div style="padding: 10px 20px; background: rgba(0,0,0,0.3);">
                    <table style="width: 100%; border-collapse: collapse; font-family: var(--font-secondary);">
                        <thead>
                            <tr style="border-bottom: 2px solid rgba(239,97,0,0.5);">
                                <th style="text-align: left; padding: 6px 5px; font-size: 0.7rem; color: #888; text-transform: uppercase; font-weight: 600;">Team</th>
                                <th style="text-align: center; padding: 6px 5px; font-size: 0.7rem; color: #888; text-transform: uppercase; font-weight: 600;">Spread</th>
                                <th style="text-align: center; padding: 6px 5px; font-size: 0.7rem; color: #888; text-transform: uppercase; font-weight: 600;">ML</th>
                                <th style="text-align: center; padding: 6px 5px; font-size: 0.7rem; color: #888; text-transform: uppercase; font-weight: 600;">O/U</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr style="border-bottom: 1px solid rgba(255,255,255,0.1);">
                                <td style="padding: 8px 5px; display: flex; align-items: center; gap: 8px;">
                                    <img src="https://a.espncdn.com/i/teamlogos/{data['sport_path']}/500/{away_logo}.png" style="width: 22px; height: 22px;">
                                    <span style="font-weight: 600; color: #fff; font-size: 0.9rem;">{data['away_abbr']}</span>
                                </td>
                                <td style="text-align: center; padding: 8px 5px; font-weight: 700; color: #39FF14; font-size: 0.95rem;">{away_spread_display}</td>
                                <td style="text-align: center; padding: 8px 5px; font-weight: 700; color: #39FF14; font-size: 0.95rem;">{away_ml}</td>
                                <td style="text-align: center; padding: 8px 5px; font-weight: 600; color: #fff; font-size: 0.9rem;">O {total}</td>
                            </tr>
                            <tr>
                                <td style="padding: 8px 5px; display: flex; align-items: center; gap: 8px;">
                                    <img src="https://a.espncdn.com/i/teamlogos/{data['sport_path']}/500/{home_logo}.png" style="width: 22px; height: 22px;">
                                    <span style="font-weight: 600; color: #fff; font-size: 0.9rem;">{data['home_abbr']}</span>
                                </td>
                                <td style="text-align: center; padding: 8px 5px; font-weight: 700; color: #ff6b6b; font-size: 0.95rem;">{home_spread}</td>
                                <td style="text-align: center; padding: 8px 5px; font-weight: 700; color: #ff6b6b; font-size: 0.95rem;">{home_ml}</td>
                                <td style="text-align: center; padding: 8px 5px; font-weight: 600; color: #fff; font-size: 0.9rem;">U {total}</td>
                            </tr>
                        </tbody>
                    </table>
                </div>

                <!-- Betting Trends -->
                <div style="padding: 8px 20px; background: rgba(0,0,0,0.25);">
                    <div style="font-family: var(--font-primary); font-size: 0.7rem; color: #00f0ff; text-transform: uppercase; letter-spacing: 1.5px; margin-bottom: 8px; font-weight: 600;">Records</div>
                    <div style="display: flex; justify-content: space-between; font-size: 0.8rem; color: #ccc;">
                        <div><span style="color: {data['away_accent']}; font-weight: 600;">{data['away_abbr']}:</span> {data['away_record']} SU</div>
                        <div><span style="color: {data['away_accent']}; font-weight: 600;">{data['home_abbr']}:</span> {data['home_record']} SU</div>
                    </div>
                </div>

                <!-- Injuries -->
                <div style="padding: 8px 20px; background: linear-gradient(135deg, rgba(255,215,0,0.1), rgba(239,97,0,0.1)); border-top: 1px solid rgba(255,215,0,0.3);">
                    <div style="font-family: var(--font-primary); font-size: 0.7rem; color: #ffd700; text-transform: uppercase; letter-spacing: 1.5px; margin-bottom: 8px; font-weight: 600;">Injuries</div>
                    <div style="font-size: 0.8rem; color: #ddd; line-height: 1.5;">
                        <div style="margin-bottom: 4px;"><span style="color: {data['away_accent']}; font-weight: 600;">{data['away_abbr']}:</span> {data['away_injuries']}</div>
                        <div><span style="color: {data['away_accent']}; font-weight: 600;">{data['home_abbr']}:</span> {data['home_injuries']}</div>
                    </div>
                </div>

                <!-- Link to Featured Game Page - NEVER DELETE -->
                <a href="{page_filename}" style="display: block; padding: 12px 20px; background: linear-gradient(135deg, rgba(255, 215, 0, 0.2), rgba(239, 97, 0, 0.15)); text-align: center; text-decoration: none; border-top: 1px solid rgba(255, 215, 0, 0.3); transition: all 0.3s ease;">
                    <span style="font-family: var(--font-primary); font-size: 0.9rem; color: #FFD700; font-weight: 700; text-transform: uppercase; letter-spacing: 1px;">
                        View Full Breakdown →
                    </span>
                </a>

                <!-- Subscribe to Premium Button - NEVER DELETE -->
                <div style="padding: 12px 20px; background: linear-gradient(135deg, rgba(57, 255, 20, 0.15), rgba(0, 240, 255, 0.1)); border-top: 1px solid rgba(57, 255, 20, 0.3);">
                    <a href="premium.html" style="display: block; text-align: center; background: linear-gradient(135deg, #39FF14, #00f0ff); color: #000; font-family: var(--font-primary); font-size: 0.85rem; font-weight: 700; padding: 12px 20px; border-radius: 8px; text-decoration: none; text-transform: uppercase; letter-spacing: 1px; box-shadow: 0 0 20px rgba(57, 255, 20, 0.4); transition: all 0.3s ease;">
                        🔥 Subscribe to Premium Picks
                    </a>
                </div>

                <!-- Affiliate Banner - Moved here per user request Jan 30, 2026 -->
                <div class="affiliate-banner" style="padding: 20px; background: linear-gradient(135deg, rgba(0, 10, 30, 0.8), rgba(0, 30, 60, 0.8)); border-top: 2px solid rgba(0, 240, 255, 0.8); display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 15px;">
                    <div>
                        <h2 style="font-family: var(--font-primary); font-size: 1.1rem; color: var(--neon-gold); margin: 0 0 5px 0; text-transform: uppercase; letter-spacing: 1px;">Join YouWager — 350% Bonus!</h2>
                        <p style="font-size: 0.85rem; color: #ccc; margin: 0;">Trusted sportsbook with fast payouts • Our recommended book</p>
                    </div>
                    <a href="https://record.revmasters.com/_I-xl5bHAf88RxlNGag_0XWNd7ZgqdRLk/111/" target="_blank" rel="noopener" style="font-family: var(--font-primary); font-size: 0.85rem; font-weight: 700; color: #000; background: var(--neon-gold); padding: 12px 25px; border-radius: 8px; text-decoration: none; text-transform: uppercase; letter-spacing: 1px; box-shadow: 0 0 15px rgba(255, 215, 0, 0.4); transition: all 0.3s ease;">Claim Your Bonus</a>
                </div>
'''


def featured_article_is_current():
    """True when featured-games-data.js has an entry dated today (Pacific)."""
    import datetime as _dt
    from zoneinfo import ZoneInfo
    today = _dt.datetime.now(ZoneInfo('America/Los_Angeles')).strftime('%Y-%m-%d')
    try:
        with open(os.path.join(REPO, 'featured-games-data.js'), 'r', encoding='utf-8', errors='ignore') as f:
            dates = re.findall(r'date:\s*"(\d{4}-\d{2}-\d{2})"', f.read())
    except OSError:
        return False
    return bool(dates) and max(dates) >= today


def team_emblems(widget):
    """Use the team abbreviations in the published odds, without remote images."""
    teams = re.findall(r'class="fg-team-cell"[^>]*>.*?<span[^>]*>([^<]+)</span>', widget, re.S)
    if len(teams) != 2:
        raise ValueError("Expected two teams in the featured odds before publication")
    from html import escape, unescape
    labels = iter(teams * 2)
    def emblem(match):
        name = escape(unescape(next(labels).strip()))
        return f'<b aria-hidden="true" class="fg-emblem">{name}</b>'
    return re.sub(r'<img\b[^>]*>', emblem, widget)


def sync_live_widget(index_content, *, verify=False):
    """Replace the widget with today's marquee game from the live ESPN slate."""
    import datetime as _dt
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import current_slate
    now_pt = _dt.datetime.now(current_slate.PT)
    key, game = current_slate.pick_featured(now_pt)
    if not game:
        # Not a failure: some days (All-Star breaks, late at night) have no game left to start.
        print("  No upcoming game found in the ESPN feeds; homepage widget left unchanged.")
        return not verify
    print(f"  No featured article for today; live marquee game: {key.upper()} "
          f"{game['away']['name']} @ {game['home']['name']} ({game['start'].isoformat()})")
    new_preview = team_emblems(current_slate.featured_widget_html(key, game, now_pt))
    pattern = r'<!-- FEATURED-GAME-PREVIEW-START.*?<!-- FEATURED-GAME-PREVIEW-END -->'
    if not re.search(pattern, index_content, re.DOTALL):
        print("  ERROR: FEATURED-GAME-PREVIEW markers missing from index.html.")
        return False
    updated = re.sub(pattern, lambda m: new_preview, index_content, count=1, flags=re.DOTALL)
    strip = lambda s: re.sub(r'refreshed [A-Z][a-z]+ \d{1,2} at [0-9:]+ [AP]M PT', '', s)
    if strip(updated) == strip(index_content):
        print("  Already in sync - no changes needed.")
        return True
    if verify:
        print("  ERROR: published widget differs from the current live slate.")
        return False
    with open(INDEX_PATH, 'w', encoding='utf-8') as f:
        f.write(updated)
    print("  SUCCESS: homepage Featured Game widget updated from the live slate.")
    return True


def sync_preview():
    """Main sync function."""
    print("=" * 60)
    print("  FEATURED GAME PREVIEW SYNC")
    print("=" * 60)

    # Read index.html
    with open(INDEX_PATH, 'r', encoding='utf-8', errors='ignore') as f:
        index_content = f.read()

    # LIVE FALLBACK (Oct 1 2026): the widget used to mirror only the newest
    # hand-written Featured Game article, so when those stopped on Aug 29 the
    # homepage showed MIA @ WSH from Aug 29 for a month. When no article exists
    # for today (Pacific), show today's marquee game from the ESPN slate instead.
    if not featured_article_is_current():
        return sync_live_widget(index_content)

    # Find current featured game page
    page_filename = get_current_featured_page(index_content)
    if not page_filename:
        print("ERROR: Could not find featured game page link in index.html")
        return False

    print(f"\n  Featured game page: {page_filename}")

    # Read featured game page
    page_content = read_featured(page_filename)
    if page_content is None:
        print(f"  ERROR: File not found: {page_filename}")
        return False

    # Extract game data
    data = extract_game_data(page_content)
    if not data:
        print("  ERROR: Could not extract game data")
        return False

    print(f"  Game: {data['away_name']} ({data['away_abbr']}) @ {data['home_name']} ({data['home_abbr']})")
    print(f"  Sport: {data['sport']} | Time: {data['time']} | Network: {data['network']}")
    print(f"  Spread: {data['away_spread']} | Total: {data['total']}")
    print(f"  Moneyline: {data['moneyline']}")
    print(f"  Away Injuries: {data['away_injuries']}")
    print(f"  Home Injuries: {data['home_injuries']}")
    print(f"  Colors: {data['away_color']} -> {data['home_color']} (accent: {data['away_accent']})")

    # SAFETY GATE: Block sync if data looks broken
    # This prevents the homepage from ever showing numeric IDs, blank names, or wrong sport
    safety_errors = []
    if data['away_name'].isdigit():
        safety_errors.append(f"Away team name is a raw number '{data['away_name']}' - NCAAB team map is missing this ID")
    if data['home_name'].isdigit():
        safety_errors.append(f"Home team name is a raw number '{data['home_name']}' - NCAAB team map is missing this ID")
    if data['away_abbr'].isdigit():
        safety_errors.append(f"Away abbreviation is a raw number '{data['away_abbr']}' - not converted to team abbr")
    if data['home_abbr'].isdigit():
        safety_errors.append(f"Home abbreviation is a raw number '{data['home_abbr']}' - not converted to team abbr")
    if len(data['away_name']) <= 2 and not data['away_name'].isalpha():
        safety_errors.append(f"Away team name looks invalid: '{data['away_name']}'")
    if len(data['home_name']) <= 2 and not data['home_name'].isalpha():
        safety_errors.append(f"Home team name looks invalid: '{data['home_name']}'")

    if safety_errors:
        print(f"\n  BLOCKED: Preview would display broken data!")
        for err in safety_errors:
            print(f"    [BLOCKED] {err}")
        print(f"\n  FIX: Add the missing ESPN team ID to NCAAB_TEAM_MAP in this script.")
        print(f"  The homepage was NOT modified. No damage done.")
        return False

    # Generate new preview HTML
    new_preview = team_emblems(generate_preview_html(data, page_filename))

    # Replace between the stable markers when present. Older homepage builds
    # shipped the widget without these comments, so fall back to replacing the
    # body of the featured-game-widget aside instead of silently succeeding.
    pattern = r'<!-- FEATURED-GAME-PREVIEW-START.*?<!-- FEATURED-GAME-PREVIEW-END -->'

    if re.search(pattern, index_content, re.DOTALL):
        updated_content = re.sub(pattern, new_preview.rstrip(), index_content, flags=re.DOTALL)
    else:
        aside_pattern = r'(<aside\b(?=[^>]*\bfeatured-game-widget\b)[^>]*>)(.*?)(</aside>)'
        if not re.search(aside_pattern, index_content, re.DOTALL | re.IGNORECASE):
            print("\n  ERROR: No FEATURED-GAME-PREVIEW markers or featured-game-widget aside in index.html.")
            print("  The daily slate workflow requires a current homepage Featured Game widget.")
            return False
        replacement = r'\1' + "\n" + new_preview.rstrip() + "\n      " + r'\3'
        updated_content = re.sub(
            aside_pattern,
            replacement,
            index_content,
            count=1,
            flags=re.DOTALL | re.IGNORECASE,
        )

    if updated_content == index_content:
        print("\n  Already in sync - no changes needed.")
        return True

    with open(INDEX_PATH, 'w', encoding='utf-8') as f:
        f.write(updated_content)

    # Sanity checks on the new content
    missing = []
    if 'FEATURED-GAME-PREVIEW-END' not in updated_content:
        missing.append('End marker')
    if page_filename not in updated_content:
        missing.append(f'Link to {page_filename}')
    if 'fg-breakdown-btn' not in updated_content:
        missing.append('View Full Breakdown button')
    if missing:
        print(f"\n  ERROR: Required elements missing after sync!")
        for m in missing:
            print(f"    [MISSING] {m}")
        return False

    print(f"\n  SUCCESS: index.html preview updated to match {page_filename}")
    print("=" * 60)
    return True


def verify_sync():
    """Verify that index.html preview matches the featured game page (read-only check)."""
    print("=" * 60)
    print("  FEATURED GAME SYNC VERIFICATION")
    print("=" * 60)

    with open(INDEX_PATH, 'r', encoding='utf-8', errors='ignore') as f:
        index_content = f.read()

    # Match the publisher's source selection. Compare the entire generated
    # widget except for its refresh timestamp and never write in verify mode.
    if not featured_article_is_current():
        return sync_live_widget(index_content, verify=True)

    page_filename = get_current_featured_page(index_content)
    if not page_filename:
        print("  ERROR: No featured game link found")
        return False

    page_content = read_featured(page_filename)
    if page_content is None:
        print(f"  ERROR: {page_filename} not found")
        return False

    data = extract_game_data(page_content)
    if not data:
        print("  ERROR: Could not extract game data")
        return False

    # Check internal consistency of index.html. Prefer the current stable
    # markers, but support the homepage aside wrapper used by newer builds.
    section_match = re.search(
        r'<!-- FEATURED-GAME-PREVIEW-START.*?(.*?)<!-- FEATURED-GAME-PREVIEW-END -->',
        index_content,
        re.DOTALL,
    )
    if not section_match:
        section_match = re.search(
            r'<aside\b(?=[^>]*\bfeatured-game-widget\b)[^>]*>(.*?)</aside>',
            index_content,
            re.DOTALL | re.IGNORECASE,
        )
    if not section_match:
        print("  ERROR: No featured game section found in index.html")
        return False

    section = section_match.group(1)
    if page_filename not in section:
        print(f"  ERROR: Homepage Featured Game widget does not link to current page: {page_filename}")
        return False

    # Extract team logo IDs from the section (could be numeric for NCAA or abbreviations for pro)
    logos = re.findall(r'teamlogos/\w+/500/(\w+)\.png', section, re.IGNORECASE)
    if not logos:
        logos = re.findall(r'class="fg-emblem">([^<]+)</b>', section)
    if len(logos) < 2:
        print("  WARNING: Could not find team logos in preview section")
        return True

    header_away_logo = logos[0].upper()
    header_home_logo = logos[1].upper()

    # For NCAA teams, logo IDs are numeric (130, 356) but abbreviations are text (MICH, ILL)
    # Convert numeric logo IDs to abbreviations for comparison
    if header_away_logo.isdigit():
        _, header_away = get_ncaab_team_info(header_away_logo)
        header_away = header_away.upper()
    else:
        header_away = header_away_logo

    if header_home_logo.isdigit():
        _, header_home = get_ncaab_team_info(header_home_logo)
        header_home = header_home.upper()
    else:
        header_home = header_home_logo

    # Extract team abbrs from the betting lines table (look for team abbreviation spans)
    lines_abbrs = re.findall(r'class="fg-team-cell"[^>]*>.*?<span[^>]*>\s*(\w{2,5})\s*</span>', section, re.DOTALL)
    if len(lines_abbrs) < 2:
        lines_abbrs = re.findall(r'<span[^>]*font-weight: 600[^>]*>\s*(\w{2,5})\s*</span>', section)
    if len(lines_abbrs) >= 2:
        lines_away = lines_abbrs[0].upper()
        lines_home = lines_abbrs[1].upper()
    else:
        lines_away = header_away
        lines_home = header_home

    errors = []

    # Check header logos match betting lines (abbreviations should match)
    if header_away != lines_away:
        errors.append(f"Header team {header_away} but betting lines show {lines_away}")
    if header_home != lines_home:
        errors.append(f"Header team {header_home} but betting lines show {lines_home}")

    # Check index.html matches featured game page
    if header_away != data['away_abbr'].upper():
        errors.append(f"Index shows {header_away} but {page_filename} has {data['away_abbr']}")
    if header_home != data['home_abbr'].upper():
        errors.append(f"Index shows {header_home} but {page_filename} has {data['home_abbr']}")

    # CRITICAL: Check for raw numeric IDs displayed as team names (the bug that broke the homepage)
    team_name_spans = re.findall(r'font-weight: 700[^>]*>([^<]+)</div>', section)
    for name in team_name_spans:
        name = name.strip()
        if name.isdigit():
            errors.append(f"Team name is showing raw number '{name}' instead of a real team name - BROKEN!")

    if errors:
        print(f"\n  MISMATCH DETECTED:")
        for e in errors:
            print(f"    [ERROR] {e}")
        print(f"\n  FIX: Run this script without --verify to sync automatically")
        print("=" * 60)
        return False

    # Extract team logo IDs from the section (could be numeric for NCAA or abbreviations for pro)
    logos = re.findall(r'teamlogos/\w+/500/(\w+)\.png', section, re.IGNORECASE)
    if not logos:
        logos = re.findall(r'class="fg-emblem">([^<]+)</b>', section)
    if len(logos) < 2:
        print("  WARNING: Could not find team logos in preview section")
        return True

    header_away_logo = logos[0].upper()
    header_home_logo = logos[1].upper()

    # For NCAA teams, logo IDs are numeric (130, 356) but abbreviations are text (MICH, ILL)
    # Convert numeric logo IDs to abbreviations for comparison
    if header_away_logo.isdigit():
        _, header_away = get_ncaab_team_info(header_away_logo)
        header_away = header_away.upper()
    else:
        header_away = header_away_logo

    if header_home_logo.isdigit():
        _, header_home = get_ncaab_team_info(header_home_logo)
        header_home = header_home.upper()
    else:
        header_home = header_home_logo

    # Extract team abbrs from the betting lines table (look for team abbreviation spans)
    lines_abbrs = re.findall(r'class="fg-team-cell"[^>]*>.*?<span[^>]*>\s*(\w{2,5})\s*</span>', section, re.DOTALL)
    if len(lines_abbrs) < 2:
        lines_abbrs = re.findall(r'<span[^>]*font-weight: 600[^>]*>\s*(\w{2,5})\s*</span>', section)
    if len(lines_abbrs) >= 2:
        lines_away = lines_abbrs[0].upper()
        lines_home = lines_abbrs[1].upper()
    else:
        lines_away = header_away
        lines_home = header_home

    errors = []

    # Check header logos match betting lines (abbreviations should match)
    if header_away != lines_away:
        errors.append(f"Header team {header_away} but betting lines show {lines_away}")
    if header_home != lines_home:
        errors.append(f"Header team {header_home} but betting lines show {lines_home}")

    # Check index.html matches featured game page
    if header_away != data['away_abbr'].upper():
        errors.append(f"Index shows {header_away} but {page_filename} has {data['away_abbr']}")
    if header_home != data['home_abbr'].upper():
        errors.append(f"Index shows {header_home} but {page_filename} has {data['home_abbr']}")

    # CRITICAL: Check for raw numeric IDs displayed as team names (the bug that broke the homepage)
    team_name_spans = re.findall(r'font-weight: 700[^>]*>([^<]+)</div>', section)
    for name in team_name_spans:
        name = name.strip()
        if name.isdigit():
            errors.append(f"Team name is showing raw number '{name}' instead of a real team name - BROKEN!")

    if errors:
        print(f"\n  MISMATCH DETECTED:")
        for e in errors:
            print(f"    [ERROR] {e}")
        print(f"\n  FIX: Run this script without --verify to sync automatically")
        print("=" * 60)
        return False
    else:
        print(f"\n  SYNCED: index.html preview matches {page_filename}")
        print(f"  Game: {data['away_abbr']} @ {data['home_abbr']} ({data['sport']})")
        print("=" * 60)
        return True


if __name__ == '__main__':
    if '--verify' in sys.argv:
        success = verify_sync()
    else:
        success = sync_preview()
    sys.exit(0 if success else 1)
