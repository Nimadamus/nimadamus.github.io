"""Original archive cover plates. Render only in the disposable Pages tree."""
import hashlib, html, json, re, textwrap
from pathlib import Path
import portfolio, press

json_teams=json.loads(Path(__file__).with_name("team_marks.json").read_bytes())
approved = json.loads(Path(__file__).with_name('cover_photos.json').read_bytes())
colors = {'NFL':'65e4c4','NCAAF':'ffbc54','NBA':'ff9561','NCAAB':'ffdf67',
          'NHL':'84dfff','MLB':'fb927f','Soccer':'b4ef68'}
def equipment(sport):
    if sport in ('NFL','NCAAF'):
        stitches = ''.join(f'<path d="M{x} -27v54"/>' for x in range(-72,73,24))
        return f'''<g transform="rotate(-48)"><path fill="url(#ball)" d="M-213 0Q0 -251 213 0Q0 251 -213 0"/>
        <path d="M-213 0H213M-180 -34Q0 55 180 -34" stroke="#331606" stroke-width="5" fill="none"/>
        <g fill="none" stroke="ivory" stroke-width="12" stroke-linecap="round"><path d="M-87 0H87"/>{stitches}
        <path stroke-width="23" d="M-145 -60q35 60 0 120M145 -60q-35 60 0 120"/></g></g>'''
    if sport == 'NHL':
        return '''<g transform="rotate(-32)"><path fill="#06101b" stroke="#659bbd" stroke-width="5" d="M-169 -40H169V44a169 88 0 0 1 -338 0Z"/>
        <path d="M-165 20a166 85 0 0 0 330 0" fill="none" stroke="#648399" stroke-width="32" stroke-dasharray="3 5"/>
        <ellipse cy="-40" rx="169" ry="91" fill="url(#ball)" stroke="#caeeff" stroke-width="5"/>
        <ellipse cy="-40" rx="140" ry="73" fill="none" stroke="#96bed7" stroke-width="4"/></g>'''
    if sport == 'MLB':
        seams = ''.join(f'<g transform="scale({i} 1)"><path d="M124 -133Q-9 0 124 133" stroke="#b52d29" stroke-width="5"/>'+
            ''.join(f'<path d="M{x-12} {y-9}l12 9 13 -6" stroke="#c02325" stroke-width="6"/>' for y in range(-120,121,14) for x in [58+y*y//270])+'</g>' for i in (-1,1))
    elif sport == 'Soccer':
        seams='<path fill="#0b182a" d="M0 -71L68 -21 42 58H-42L-68 -21Z"/>'+''.join(f'<path transform="rotate({i})" stroke="#13233a" stroke-width="6" fill="#13233a" d="M0 -70V-130L-44 -169Q0 -181 44 -169L0 -130Z"/>' for i in range(0,360,72))
    elif sport in ('NBA','NCAAB'):
        seams='<path stroke="#31170f" stroke-width="10" d="M-175 0H175M0 -175V175M-102 -143Q38 0 -102 143M102 -143Q-38 0 102 143"/>'
    else:
        return '<path fill="url(#ball)" d="M-124 -120H136L-30 40H110L-153 190L-54 60H-149L0 -55H-124Z"/>'
    return '<circle r="175" fill="url(#ball)"/><g transform="rotate(32)" fill="none">'+seams+'</g>'

def identify(title, hint):
    explicit=re.findall(r'\b(?:NFL|NCAAF|NBA|NCAAB|NHL|MLB|Soccer)\b',title,re.I)
    if len(set(explicit))>1:return ''
    if explicit:return 'Soccer' if explicit[0].lower()=='soccer' else explicit[0].upper()
    if re.search(r'college football|(?<!Super )\bBowl\b|CFP',title,re.I):return 'NCAAF'
    if re.search(r'college basketball|March Madness|NCAA Tournament',title,re.I):return 'NCAAB'
    if re.search(r'World Cup|Champions League|Premier League|La Liga|Bundesliga',title,re.I):return 'Soccer'
    if re.search(r'World Series|innings?|run line|strikeouts?',title,re.I):return 'MLB'
    if re.search(r'Stanley Cup|puck line',title,re.I):return 'NHL'
    if re.search(r'Super Bowl|AFC |NFC ',title,re.I):return 'NFL'
    hits={league:sum(bool(re.search(r'\b'+re.escape(n)+r'\b',title)) for _,n in clubs)
          for league,clubs in json_teams.items()}
    best=max(hits.values())
    winners=[k for k,v in hits.items() if v==best]
    if best and len(winners)==1 and hint not in ('NCAAB','NCAAF','Soccer'):return winners[0]
    if re.search(r'Green Bay|New England|San Francisco 49ers',title):return 'NFL'
    if best or hint in ('NCAAB','NCAAF','Soccer'):return hint
    return ''

def fixture(root,key):
    """Use an actual game heading on day-level pages, never another post."""
    if not re.fullmatch(r'[\w-]+\.html',key):return ''
    f=root/key
    if not f.is_file() or not f.resolve().is_relative_to(root.resolve()):return ''
    body=f.read_bytes().decode(errors='replace')
    for raw in re.findall(r'<h[234]\b[^>]*>(.*?)</h[234]>',body,re.I|re.S):
        heading=' '.join(html.unescape(re.sub('<[^>]*>',' ',raw)).split())
        heading=re.split(r' (?:-|\||–|—) ',heading)[0]
        heading=re.sub(r'#\d+ |\([^)]*\)','',heading).strip()
        if len(heading)<=60 and re.fullmatch(r"[A-Z0-9][\w .’'&-]+ (?:@|at|vs\.?|v) [A-Z0-9][\w .’'&-]+",heading):
            return heading.replace(' @ ',' at ')
    return ''

def focus(title,sport,summary):
    for full,nick in json_teams.get(sport,[]):
        title=title.replace(full,nick)
    title=re.sub(r' Betting History:.*',' / History',title)
    title=re.sub(r' (?:MLB |NHL |NBA |NFL )?Analysis, Stats, Preview.*','',title)
    if not re.match(r'^(?:NBA|MLB|NHL|NFL|NCAAB|NCAAF|Soccer) (?:Game Previews|Analysis|Preview)(?:$| -? ?(?:[A-Z][a-z]+ \d|20\d\d))',title):
        return title
    names=[]
    for full,n in json_teams.get(sport,[]):
        city=full.removesuffix(n).strip()
        for word in (n,city):
            if not word or word in ('Los Angeles','New York','Chicago'):continue
            m=re.search(r'\b'+re.escape(word)+r'\b',summary)
            if m:names.append((m.start(),n))
    clubs=list(dict.fromkeys(n for _,n in sorted(names)))
    if len(clubs)>=2:return ' / '.join(clubs[:2])
    if clubs:return clubs[0]+' / Daily slate'
    match=re.search(r"([A-Z][\w'-]+(?: [A-Z][\w'-]+)?) (?:at|vs\.?|hosts?|visit[s]?) ([A-Z][\w'-]+(?: [A-Z][\w'-]+)?)",summary)
    if match:return ' / '.join(match.groups())
    return title

def plate(title, sport, date):
    variant=int(hashlib.sha256(title.encode()).hexdigest()[:6],16)
    accent=[colors.get(sport,'ffd665'),'8ce4ff','ffcb69','7ee7c6','ffa489'][variant%5]
    backing=['142943','153847','37213e','113c36','342640'][variant%5]
    stripe=['M425 400L614 0H630L441 400ZM455 400L644 0H760V400Z',
            'M476 400L760 0V400ZM425 400L702 0H716L440 400Z',
            'M480 400Q680 218 490 0H760V400Z'][variant%3]
    position=[(672,210,-9),(683,137,12),(674,272,-22),(665,195,24)][variant%4]
    light,dark={'NFL':('ef9156','43150e'),'NCAAF':('ef9156','43150e'),
        'NBA':('ffb34d','8c2609'),'NCAAB':('ffb34d','8c2609'),'NHL':('597997','091124')}.get(sport,('ffffff','7993ab'))
    label=re.sub(r'^(?:Free )?(?:NFL|NBA|NHL|MLB|NCAAF|NCAAB|Soccer)(?: Free)?(?: Pick| Prop)?:\s*','',title,flags=re.I)
    label=re.sub(r',?\s*(?:(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),? )?[A-Z][a-z]+ \d{1,2},? 20\d\d$','',label) or title
    label=re.sub(r'^College (Football|Basketball) Pick: ','',label).rstrip(' -')
    market=re.search(r'(Team Total |First Half )?(Over|Under) [0-9.]+|Moneyline(?: [+-]\d+)?|[+-]\d+(?:\.\d+)?',label,re.I)
    stacked=None
    if ',' in label and ' at ' in label.split(',')[0] and market:
        matchup, selection=label.split(',',1)
        if market.start()>len(matchup):
            side=selection.strip().replace('Team Total','TT').replace('Moneyline','ML')
            away,home=matchup.split(' at ',1)
            if max(len(away),len(home),len(side))<=23:
                stacked=[away.upper()+' AT',home.upper(),side.upper()]
            label=matchup+' / '+selection.strip()
            if len(label)>38 and len(selection.strip())<=34:
                label=selection.strip()
    label=label.replace('Team Total','TT').replace('Moneyline','ML')
    lines=stacked or textwrap.wrap(label.upper(),width=15,max_lines=3,placeholder='…')
    def line(y,t,size,color):
        width=min(449,int(size*sum(.35 if c in "I1 .,'!:|" else .91 if c in 'WM' else .67 for c in t)))
        return f'<text x="38" y="{y}" font-size="{size}" fill="{color}" textLength="{width}" lengthAdjust="spacingAndGlyphs">{html.escape(t)}</text>'
    if lines and lines[-1].endswith('…'):
        lines[-1]=re.sub(r' (?:A|AT|THE|AND|IN|ON|OF|VS|TO|WITH|FOR|IS)$','',lines[-1][:-1]).rstrip(' :,|-/')
        if not lines[-1]:lines.pop()
    heading=''.join(line(227+(i-(len(lines)-1)/2)*71,t,68 if len(t)<11 else 56,'white') for i,t in enumerate(lines))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 400" width="760" height="400">
    <defs><radialGradient id="ball" cx=".32" cy=".23" r=".8"><stop stop-color="#{light}"/><stop offset=".55" stop-color="#{light}"/><stop offset="1" stop-color="#{dark}"/></radialGradient>
    <linearGradient id="field" x2="1" y2=".4"><stop stop-color="#071224"/><stop offset=".64" stop-color="#{backing}"/><stop offset="1" stop-color="#{accent}"/></linearGradient></defs>
    <rect width="760" height="400" fill="url(#field)"/>
    <path fill="#{accent}" opacity=".38" d="{stripe}"/>
    <g transform="translate({position[0]} {position[1]}) rotate({position[2]})">{equipment(sport)}</g>
    <g font-family="Arial,sans-serif" font-weight="900">{line(63,sport.upper() or 'BETLEGEND',37,'#'+accent)}{heading}{line(366,('ARCHIVE  /  '+date if date[:1].isdigit() else date or 'POSTSEASON'),30,'#'+accent)}</g></svg>'''.encode()

row=re.compile(r'<li><a href="([^"]+)">.*?</a><span class="ca-date">([^<]*)</span>',re.S)
def render(root, page, check=False):
    seen=set()
    desk=press.Desk()
    def replace(m):
        key,date=m.groups()
        raw=m[0]
        title=html.unescape(re.search(r'class="bl-label">([^<]+)</span>',raw)[1]).strip()
        tag=re.search(r'data-sport="([^"]*)"',raw)
        sport=tag[1] if tag else ''
        record=portfolio.lookup(key)
        desc=re.search(r'class="bl-desc">([^<]+)',raw)
        summary=html.unescape(desc[1]) if desc else ''
        sport=identify(title,sport)
        if sport=='SOCCER':sport='Soccer'
        sport,title=press.overrides.get(html.unescape(key),(sport,title))
        if re.search(r'Analysis|Previews|Picks -|Slate',title,re.I) and not re.search(r' (?:vs\.?|at|@) ',title):
            title=fixture(root,key) or title
        if not sport and re.search(r'\b(pitcher|ERA|innings?|WHIP|bullpen|baseball)\b',summary,re.I):sport='MLB'
        shot=desk.pick(key,title,sport,summary,date)
        if shot:
            if key in seen:raise ValueError('Duplicate story '+key)
            seen.add(key)
            return raw[:raw.index('">')+2]+shot+raw[raw.index('<span class="bl-copy">'):]
        if record and approved.get(key)==record['sha256'] and portfolio.cleared(record):
            attr=portfolio.image(key)
            digest=record['sha256']
        else:
            title=focus(title,sport,summary)
            data=plate(title,sport,date)
            if hashlib.sha256(data).hexdigest() in seen:
                data=plate(title,sport,date+'  /  '+('PICK' if '#' in key else 'PREVIEW'))
            digest=hashlib.sha256(data).hexdigest()
            src='/arena/covers/'+digest[:24]+'.svg'
            path=root/src[1:]
            if check:
                if path.read_bytes()!=data:raise ValueError('Changed cover '+key)
            else:
                path.parent.mkdir(exist_ok=True,parents=True)
                path.write_bytes(data)
            attr='src="'+src+'"'
        if digest in seen:raise ValueError('Repeated cover '+key)
        seen.add(digest)
        art=f'<span class="bl-art" data-story="{key}" data-sport="{sport}"><img class="bl-photo" loading="lazy" decoding="async" alt="" width="760" height="400" {attr}></span>'
        return raw[:raw.index('">')+2]+art+raw[raw.index('<span class="bl-copy">'):]
    result=row.sub(replace,page)
    excerpt='<details id="denver-game-five">'
    if excerpt in result:
        path=root/'arena/covers/denver-game-five.svg'
        data=plate('Timberwolves at Nuggets','NBA','GAME 5')
        if check:
            if path.read_bytes()!=data:raise ValueError('Changed excerpt')
        else:
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(data)
        image='<span class="bl-art bl-excerpt"><img class="bl-photo" loading="lazy" decoding="async" alt="" width="760" height="400" src="/arena/covers/denver-game-five.svg"></span>'
        if image not in result:result=result.replace(excerpt,image+excerpt)
    if check and (page!=result or len(seen)!=page.count('class="bl-art"') or len(seen)!=page.count('<li><a href="')):
        raise ValueError('Archive cover mismatch')
    return result
