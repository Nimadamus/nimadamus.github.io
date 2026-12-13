"""Static home card. No page-load requests to score or price providers."""
import datetime as dt
from html import escape
import re,requests
import current_slate as cs

def esc(x):
    return escape(str(x or "—"))

def mark(key,t):
    src=(t.get("logo") or "").replace("/scoreboard/","/")
    if re.fullmatch(r"https://a[.]espncdn[.]com/i/teamlogos/[a-z0-9_-]+/500/[a-zA-Z0-9_-]+[.]png",src):
        return src
    return ""

def injuries(key,g):
    if len(cs.SPORTS[key]["feeds"])!=1:return {}
    path=cs.SPORTS[key]["feeds"][0][0]
    try:
        r=requests.get(cs.ESPN.format(path=path).replace("/scoreboard","/summary"),params={"event":g["id"]},timeout=6)
        r.raise_for_status()
        data=r.json()
        if str(data["header"]["id"])!=str(g["id"]):return {}
        return {str(x["team"]["id"]):[(p["athlete"]["displayName"],p["status"]) for p in x["injuries"] if p.get("status") and p.get("athlete",{}).get("displayName")] for x in data.get("injuries",[])}
    except (requests.RequestException,ValueError,KeyError,TypeError,AttributeError):
        return {}

def render(key,g,now,article=None,logos=mark,report=None):
    cfg=cs.SPORTS[key]
    label=esc(cfg.get("short",cfg["label"]))
    start=g["start"].astimezone(cs.ET)
    day="Today's" if start.astimezone(cs.PT).date()==now.astimezone(cs.PT).date() else "Upcoming"
    if report is None:report=injuries(key,g)
    o=g.get("odds") or {}
    def team(side):
        t=g[side]
        src=logos(key,t)
        badge=f'<img width="136" height="136" loading="lazy" alt="" src="{esc(src)}">' if src else ''
        rec=esc(t.get("season_record") or "Record unavailable")
        return f'<div>{badge}<strong>{esc(t["name"])}</strong><span>{rec}</span></div>'
    def color(side):
        c=g[side].get("color") or ""
        return "#"+c if re.fullmatch("[a-fA-F0-9]{6}",c) else "#006acc"
    def price(x):
        if not re.fullmatch(r"[+-]?\d+",str(x)) or abs(int(x))<100:return ""
        return f'{int(x):+d}'.replace("-","−")
    def odd(side):
        line=o.get(side+"_spread")
        spread=esc(line).replace("-","−") if line is not None else "—"
        juice=price(o.get(side+"_spread_odds")) if line else ""
        return f'<strong>{spread} <small>{juice}</small></strong>',f'<strong>{price(o.get(side+"_ml")) or "—"}</strong>'
    a,h=odd("away"),odd("home")
    total=esc(o.get("total"))
    fields=[(a[0],"Spread",h[0]),(a[1],"Moneyline",h[1]),(f"<strong>Over {total}</strong>" if o.get("total") else "—","Total",f"<strong>Under {total}</strong>" if o.get("total") else "—")]
    rows="".join(f'<div>{l}<span>{m}</span>{r}</div>' for l,m,r in fields)
    stamp=now.astimezone(cs.PT).strftime("%b %d at %I:%M %p PT").replace("at 0","at ")
    provider=esc(o.get("provider"))+" via ESPN" if o.get("provider") else "ESPN scoreboard"
    details=""
    for side in ("away","home"):
        t=g[side]
        names=report.get(t['team_id'],[])
        if names:
            details+=f'<b>{esc(t["name"])}</b>'+"".join(f'<div>{esc(n)} <em>{esc(s)}</em></div>' for n,s in names)
    injury=f'<details><summary>Selected injuries <span>View list</span></summary>{details}</details>' if details else ""
    where=" · ".join(filter(None,[g.get("venue"),g.get("city")]))
    link=article or cfg["hub"]+"#current-slate"
    action="Read the game breakdown" if article else f"Explore the {label} slate"
    return f"""<!-- FEATURED-GAME-PREVIEW-START (auto-synced by scripts/sync_featured_game_preview.py) -->
<div class="broadcast" data-start="{start.isoformat()}" data-event="{esc(g['id'])}" style="--away:{color('away')};--home:{color('home')}">
<div class="cast-head"><h2>{day} Featured Game</h2><b>{label}</b></div>
<div class="field">
<div class="kick">{start:%a, %b %d} &nbsp; / &nbsp; {start.strftime('%I:%M %p').lstrip('0')} ET &nbsp; / &nbsp; {esc(g.get('tv') or 'TV pending')}</div>
<div class="duel">{team('away')}<i>VS</i>{team('home')}</div>
<div class="place">{esc(where or 'Venue pending')}</div>
</div>
<div class="markets">{rows}</div>
<div class="source">{provider} · Refreshed <time datetime="{now.isoformat(timespec='minutes')}">{stamp}</time></div>
<div class="health">{injury}<a href="injury-report.html">Full injury report ↗</a><a href="live-odds.html">Compare odds ↗</a></div>
<a class="game-action" href="{esc(link)}">{action} &nbsp; →</a>
</div>
<!-- FEATURED-GAME-PREVIEW-END -->"""

def article_card(data,filename):
    key=data['sport'].lower()
    now=dt.datetime.now(cs.PT)
    candidates=[g for g in cs.fetch_sport(key,now)['events'] if g['state']=='pre' and g['start']>now and g['start'].astimezone(cs.PT).date()==now.date() and all(g[s]['abbr'].upper()==data[s+'_abbr'].upper() for s in ('away','home')) and g.get("scheduled")]
    if len(candidates)!=1:raise ValueError("Article matchup is not uniquely confirmed on today's slate")
    return render(key,candidates[0],now,filename)
