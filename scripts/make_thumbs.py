"""Per-page thumbnail builder: text-free black/gold matchup graphics from team logos (ESPN data).
Usage: python scripts/make_thumbs.py [--apply] [--limit N]. Writes images/og/<slug>.jpg and (with --apply) sets og:image/twitter:image."""
import os, re, sys, json, io, hashlib, csv, urllib.request
from PIL import Image, ImageDraw, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TM = os.environ.get("TM_DIR", os.path.join(ROOT, "..", "tm"))
CACHE = os.path.join(TM, "logos"); os.makedirs(CACHE, exist_ok=True)
OUT = os.path.join(ROOT, "images", "og"); os.makedirs(OUT, exist_ok=True)
LEAGUES = {"nfl": "football_nfl", "nba": "basketball_nba", "nhl": "hockey_nhl", "mlb": "baseball_mlb",
           "ncaab": "basketball_mens-college-basketball", "ncaaf": "football_college-football", "epl": "soccer_eng.1"}
ACCENT = {"nfl": (30, 90, 200), "nba": (210, 60, 40), "nhl": (40, 140, 210), "mlb": (190, 30, 50),
          "ncaab": (230, 120, 30), "ncaaf": (60, 140, 70), "epl": (110, 50, 160), None: (212, 175, 55)}
def slugify(s): return re.sub(r"[^a-z0-9]+", "-", s.lower().replace("&", " and ").replace("'", "")).strip("-")
def load():
    d = {}
    for k, f in LEAGUES.items():
        p = os.path.join(TM, f + ".json")
        if not os.path.isfile(p): continue
        teams = json.load(open(p, encoding="utf-8"))["sports"][0]["leagues"][0]["teams"]
        out = []
        for t in (x["team"] for x in teams):
            logo = (t.get("logos") or [{}])[0].get("href")
            if not logo: continue
            names = {slugify(t["displayName"])}
            if k in ("nfl", "nba", "nhl", "mlb", "epl"):
                names |= {slugify(t.get("name", "")), slugify(t.get("location", ""))}
            else:
                names |= {slugify(t.get("location", ""))}
            if k == "epl": names.add(slugify(t.get("shortDisplayName", "")))
            out.append(dict(id=t["id"], names={n for n in names if len(n) > 2}, logo=logo, color=t.get("color") or "888888", n=t["displayName"]))
        d[k] = out
    return d
def find(slug, teams, minlen=0):
    s = "-" + slug + "-"; hits = []
    cands = sorted(((n, t) for t in teams for n in t["names"]), key=lambda x: -len(x[0]))
    # location names shared by several teams (new-york, los-angeles) are ambiguous: skip
    from collections import Counter
    cnt = Counter(n for n, t in cands)
    for n, t in cands:
        if cnt[n] > 1: continue
        i = s.find("-" + n + "-")
        if i >= 0 and not any(t is h[1] for h in hits):
            hits.append((i, t)); s = s[:i] + "-" + "#" * len(n) + s[i + len(n) + 1:]
    return [t for i, t in sorted(hits, key=lambda x: x[0])]
def logo_img(t):
    p = os.path.join(CACHE, hashlib.md5(t["logo"].encode()).hexdigest() + ".png")
    if not os.path.isfile(p):
        req = urllib.request.Request(t["logo"], headers={"User-Agent": "Mozilla/5.0"})
        open(p, "wb").write(urllib.request.urlopen(req, timeout=20).read())
    return Image.open(p).convert("RGBA")
def glow(canvas, cx, cy, r, col, a):
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col + (a,))
    canvas.alpha_composite(layer.filter(ImageFilter.GaussianBlur(r * 0.55)))
def render(sport, teams, path):
    W, H = 1200, 630
    c = Image.new("RGBA", (W, H), (10, 10, 11, 255))
    acc = ACCENT.get(sport, ACCENT[None])
    glow(c, W // 2, H // 2, 420, acc, 70)
    pts = {1: [W // 2], 2: [W // 2 - 270, W // 2 + 270]}.get(len(teams), [])
    size = 330 if len(teams) == 2 else 400
    for x, t in zip(pts, teams):
        col = tuple(int(t["color"][i:i + 2], 16) for i in (0, 2, 4))
        lum = 0.3*col[0]+0.59*col[1]+0.11*col[2]
        glow(c, x, H // 2, size // 2 + 40, col, 120)
        if lum < 90: glow(c, x, H // 2, size // 2 + 10, (235, 235, 235), 70)
        lg = logo_img(t); lg.thumbnail((size, size), Image.LANCZOS)
        c.alpha_composite(lg, (x - lg.width // 2, H // 2 - lg.height // 2))
    d = ImageDraw.Draw(c)
    gold = (212, 175, 55, 255)
    d.rectangle([24, 24, W - 25, H - 25], outline=gold[:3] + (150,), width=2)
    d.rectangle([40, 40, W - 41, H - 41], outline=gold[:3] + (60,), width=1)
    if len(teams) == 2:
        cx, cy = W // 2, H // 2
        d.line([cx, cy - 140, cx, cy - 26], fill=gold, width=2); d.line([cx, cy + 26, cx, cy + 140], fill=gold, width=2)
        d.polygon([(cx, cy - 16), (cx + 16, cy), (cx, cy + 16), (cx - 16, cy)], fill=gold)
    c.convert("RGB").save(path, "JPEG", quality=68, optimize=True, subsampling=2)

GLOBALD = {}
LEAGUE = "https://a.espncdn.com/i/teamlogos/leagues/500/%s.png"
SOC = {"premier": 23, "bundesliga": 10, "la-liga": 15, "serie-a": 12, "ligue": 9, "champions": 2}
FAV = {"ncaab": ["duke", "kansas", "kentucky", "north carolina", "uconn", "gonzaga", "houston", "arizona"],
       "ncaaf": ["alabama", "ohio state", "georgia", "michigan", "texas", "notre dame", "oregon", "lsu"]}
def _fetch(url):
    p = os.path.join(CACHE, hashlib.md5(url.encode()).hexdigest() + ".png")
    if not os.path.isfile(p):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        open(p, "wb").write(urllib.request.urlopen(req, timeout=20).read())
    return Image.open(p).convert("RGBA")
def motif(sport, path, seed):
    """No team named: real league logos (or well known real team logos for college pages), never abstract art."""
    W, H = 1200, 630
    c = Image.new("RGBA", (W, H), (10, 10, 11, 255)); acc = ACCENT.get(sport, ACCENT[None])
    h = int(hashlib.md5(seed.encode()).hexdigest(), 16)
    imgs = []
    if sport in ("nfl", "nba", "nhl", "mlb"): imgs = [_fetch(LEAGUE % sport)]; size = 420
    elif sport in ("ncaab", "ncaaf") and sport in GLOBALD:
        pool = [t for n in FAV[sport] for t in GLOBALD[sport] if slugify(n) in t["names"]]
        pool = pool[h % len(pool):] + pool[:h % len(pool)]
        imgs = [logo_img(t) for t in pool[:3]]; size = 260
    elif sport == "epl":
        lid = next((v for k, v in SOC.items() if k in seed), 2)
        imgs = [_fetch("https://a.espncdn.com/i/leaguelogos/soccer/500/%d.png" % lid)]; size = 420
    else:
        imgs = [_fetch(LEAGUE % k) for k in ("nfl", "nba", "mlb", "nhl")]; size = 230
    n = len(imgs); gap = size + 70; x0 = W // 2 - gap * (n - 1) // 2
    glow(c, W // 2, H // 2, 430, acc, 70)
    for i, lg in enumerate(imgs):
        lg = lg.copy(); lg.thumbnail((size, size), Image.LANCZOS)
        cx = x0 + gap * i; glow(c, cx, H // 2, size // 2 + 30, (235, 235, 235), 55)
        if sport == 'epl': ImageDraw.Draw(c, 'RGBA').ellipse([cx - 235, H // 2 - 235, cx + 235, H // 2 + 235], fill=(240, 240, 240, 255))
        c.alpha_composite(lg, (cx - lg.width // 2, H // 2 - lg.height // 2))
    d = ImageDraw.Draw(c, "RGBA"); G = (212, 175, 55, 200)
    d.rectangle([14, 14, W - 15, H - 15], outline=G, width=2); d.rectangle([24, 24, W - 25, H - 25], outline=(212, 175, 55, 90), width=1)
    c.convert("RGB").save(path, "JPEG", quality=68, optimize=True, subsampling=2)
def sport_of(name, text):
    t = (name + " " + text).lower()
    for k, pats in [("nfl", ("nfl",)), ("nba", ("nba",)), ("nhl", ("nhl",)), ("mlb", ("mlb",)), ("ncaab", ("ncaab", "college-basketball", "college basketball")),
                    ("ncaaf", ("ncaaf", "college-football", "college football")), ("epl", ("premier league", "premier-league"))]:
        if any(p in t for p in pats): return k
    return None
def main():
    apply = "--apply" in sys.argv
    lim = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else 10**9
    D = load(); GLOBALD.update(D); rows = list(csv.DictReader(open(os.path.join(TM, "..", "out", "baseline.csv"), encoding="utf-8")))
    made = {"2": 0, "1": 0, "0": 0}; n = 0; log = []
    for r in rows:
        f = r["file"]
        if '--only' in sys.argv and not (sport_of(f[:-5], r['title']) == sys.argv[sys.argv.index('--only')+1]): continue
        if f in ("404.html",) or (r["og"] and "newlogo" not in r["og"]): continue
        if n >= lim: break
        slug = f[:-5]
        head = open(os.path.join(ROOT, f), encoding="utf-8", errors="ignore").read()[:6000]
        sp = sport_of(slug, r["title"] + " " + head[:3000])
        order = [sp] if sp else ["nfl", "nba", "nhl", "mlb", "ncaab", "ncaaf"]
        if sp is None:
            mo = int((r["date"] or "2026-01-01")[5:7]); order = ["nba", "nhl", "mlb", "nfl", "ncaab", "ncaaf"] if 1 <= mo <= 3 else order
        best, bs = [], None
        for lg in order:
            if lg in D:
                ts = find(slug, D[lg])[:2]
                if len(ts) > len(best): best, bs = ts, lg
        if sp == "nba" and not best and "ncaab" in D: pass
        outp = os.path.join(OUT, slug + ".jpg"); n += 1
        NOIMG = "--noimg" in sys.argv
        if len(best) == 0:
            sp2 = sp
            if sp2 is None:
                tl = (slug + " " + r["title"]).lower()
                sp2 = "epl" if "soccer" in tl else ("ncaab" if "college basketball" in tl else ("ncaaf" if "college football" in tl else None))
            if not NOIMG: motif(sp2, outp, slug)
            made["0"] += 0; made["0"] += 1; log.append((f, sp2 or "", 0)); bs = sp2; best = []
        else:
            if not NOIMG: render(bs, best, outp)
            made[str(len(best))] += 1; log.append((f, bs, len(best)))
        if apply:
            url = f"https://www.betlegendpicks.com/images/og/{slug}.jpg"
            s = open(os.path.join(ROOT, f), encoding="utf-8", newline="").read()
            for prop, attr in (("og:image", "property"), ("twitter:image", "name")):
                tag = f'<meta {attr}="{prop}" content="{url}">'
                pat = re.compile(r'<meta\s+' + attr + r'="' + prop + r'"\s+content="[^"]*"\s*/?>', re.I)
                if pat.search(s): s = pat.sub(tag, s, count=1)
                else: s = s.replace("</head>", tag + "\n</head>", 1)
            open(os.path.join(ROOT, f), "w", encoding="utf-8", newline="").write(s)
    print(made); json.dump(log, open(os.path.join(TM, "..", "out", "thumb_log.json"), "w"))
main()
