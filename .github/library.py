"""Merge the existing directories without editing source articles or assigning guessed dates."""
import editorial
import re,json,collections,html
from datetime import date as calendar
from archive_cards import get,date,art,clean,esc,sport_hint
from pathlib import Path
def classify(key,title,group,hint):
    text=key.split('#')[-1].replace('-',' ')+' '+title
    sport={'college football':'NCAAF','college basketball':'NCAAB','soccer':'Soccer','world cup':'Soccer','cfp':'NCAAF'}
    explicit=get(r'\b(ncaab|ncaaf|mlb|nhl|nfl|nba|college basketball|college football|soccer|world cup|cfp)\b',text).lower()
    league=sport.get(explicit,explicit.upper())
    if not league and group in ('NFL','NBA','NHL','MLB','NCAAF','NCAAB','Soccer'):league=group
    if 'handicapping-hub' in key:league='Multi-sport'
    if not league and hint in ('NBA','NHL','MLB','NCAAB','NFL','NCAAF'):league=hint
    media=art('Soccer '+title,'',key) if league=='Soccer' else art((league+' '+title).strip(),'',key)
    league=league or get('data-sport="([^"]+)',media) or 'Other'
    kind=next((label for pattern,label in [(r'news','News'),(r'featured.game','Featured games'),(r'hub|tool|calculator|guide|history|record|odds.converter','Research'),(r'preview|prediction','Previews'),(r'pick|moneyline|team.total|run.line|puck.line|player.prop','Picks')] if re.search(pattern,text,re.I)),'Analysis')
    if group=='Daily picks':kind='Picks'
    if group=='Featured Games':kind=group
    return league,kind,media

def detail(key,day):
    rule=editorial.portfolio.dates.get(key)
    return ' · '+rule[1].split(' · ')[1] if rule and rule[0]==day and ' · ' in rule[1] else ''

def build(root):
    f=root/'archive.html'
    s=f.read_bytes().decode()
    if 'id="bl-filters"' in s:return
    ca=(root/'complete-archive.html').read_bytes().decode()
    # A schedule endpoint is not a publication date on the rolling football page.
    def dated(m):
        key=html.unescape(m[2]).lstrip('/')
        day=m[3]
        label=editorial.date_label(key,day)
        event=editorial.events.get(key)
        if event and event!=day and label=='Published':label+=' · Game '+event
        return m[1]+day+'</span>' if not day else m[1]+day+'</span><span class="bl-date-kind">'+label+detail(key,day)+'</span>'
    ca=re.sub(r'(<li><a href="ncaaf.html">[^\n]*?class="ca-date">)[^<]*',r'\g<1>',ca)
    ca=re.sub(r'(<li><a href="([^"]+)">(?:(?!</li>).)*?class="ca-date">)([0-9-]*)</span>',dated,ca,flags=re.S)
    (root/'complete-archive.html').write_bytes(ca.encode())
    hints={}
    entries={}
    for group,body in re.findall(r'<h2>([^<]+)<span class="ca-count">.*?</h2>\s*<ul class="ca-list">(.*?)</ul>',ca,re.S):
        for link,row in re.findall(r'<li><a href="([^"]+)">(.*?)</li>',body,re.S):
            key=html.unescape(link).lstrip('/')
            hints[key]=get('data-sport="([^"]+)',row)
            entries[key]=(clean(get('class="bl-label">(.*?)</span>',row)),get('class="ca-date">([0-9-]+)',row),group.strip(),get('(<span class="bl-desc">.*?</span>)',row))
    source=get(r'<ul class="ar">(.*?)</ul>',s)
    rows=re.findall(r'<li class="ar-row">(.*?)</li>',source,re.S)
    if not rows or len(rows)!=s.count('class="ar-row"') or not entries:raise ValueError('Directory structure changed')
    for row in rows:
        key=html.unescape(get('href="([^"]+)',row)).lstrip('/')
        t,d,g,desc=entries.get(key,('','','',''))
        entries[key]=(t or clean(get('class="ar-title">(.*?)</span>',row)),d or date(get('class="ar-date">(.*?)</span>',row)),g,desc or get('(<span class="bl-desc">.*?</span>)',row))
    options=[set() for _ in range(4)]
    cards=[]
    cache={}
    for key,(title,d,g,desc) in entries.items():
        path,_,anchor=key.partition('#')
        if path not in cache:
            target=(root/path).resolve()
            if not target.is_relative_to(root) or not target.is_file():raise ValueError('Archive destination missing '+path)
            doc=target.read_bytes().decode()
            cache[path]=('<bl-mast>' in doc,set(re.findall(r'\bid="([^"]+)"',doc)),clean(get('<title>(.*?)</title>',doc)))
        active,ids,name=cache[path]
        if not active:continue
        if anchor and anchor not in ids:raise ValueError('Missing article '+key)
        if not title or title.lower().startswith('page moved'):title=name
        if path=='ncaaf.html':d=''
        if d:calendar.fromisoformat(d)
        league,kind,media=classify(key,title,g,hints.get(key))
        values=[d[:4] or 'Undated',d[:7] or 'Undated',league,kind]
        for bucket,value in zip(options,values):bucket.add(value)
        label=esc(league+' · '+kind)
        stamp='<time class="ar-date" datetime="'+d+'">'+d+'</time>' if d else ''
        if stamp:stamp='<span class="bl-stamp">'+editorial.date_label(key,d)+' '+stamp+detail(key,d)+'</span>'
        cards.append((d,'<li class="ar-row" data-filter="'+esc('|'.join(values))+'"><a class="ar-link" href="'+esc(key)+'">'+media+'<span class="bl-copy"><span class="ar-tag">'+label+'</span><span class="ar-title">'+esc(title)+'</span>'+stamp+desc+'</span></a></li>'))
    cards.sort(key=lambda pair:pair[0],reverse=True)
    controls='<form id="bl-filters" role="search">'
    for i,(label,bucket) in enumerate(zip(['Year','Month','Sport','Category'],options)):
        choices=sorted(bucket-{'Undated'},reverse=i<2)+(['Undated'] if 'Undated' in bucket else [])
        controls+='<label>'+label+'<select><option value="">All</option>'+''.join('<option>'+esc(x)+'</option>' for x in choices)+'</select></label>'
    controls+='<button type="reset">Clear</button><output aria-live="polite">'+str(len(cards))+' entries</output></form>'
    s=s.replace('<ul class="ar">'+source+'</ul>',controls+'<ul class="ar">'+''.join(row for d,row in cards)+'</ul>')
    s=re.sub(r'\d+ archived pages\.',str(len(cards))+' entries, newest first. Undated entries follow.',s)
    s=s.replace('Every <span>published page</span>','Browse <span>the archive</span>')
    f.write_bytes(s.encode())
    print('Directory',len(cards),'dated',sum(bool(d) for d,_ in cards))

