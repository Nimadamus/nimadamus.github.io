"""Static directories on disposable Pages output. Never move the original posts."""
import html,json,re
from datetime import datetime
from pathlib import Path
from functools import lru_cache


here=Path(__file__).parent
month='betlegend-picks-analysis-march-2026.html'
teams=json.loads((here/'team_marks.json').read_text())
legacy=json.loads((here/'legacy_cards.json').read_text())
esc=html.escape
post=re.compile(r'<(?:div|article)\b[^>]*\bclass="(blog-post|news-post|fg-post)"[^>]*>')
datepat=r'(?:January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}(?:st|nd|rd|th)?,? \d{4}'
def clean(s):
    return ' '.join(html.unescape(re.sub('<[^>]+>',' ',s)).split())
def get(pattern,s):
    m=re.search(pattern,s,re.I|re.S)
    return m[1] if m else ''
def date(s):
    d=get('('+datepat+')',s)
    if not d:return ''
    try:return datetime.strptime(re.sub(r'(?<=\d)(?:st|nd|rd|th)|,','',d),'%B %d %Y').date().isoformat()
    except ValueError:return ''
def synopsis(s):
    for p in re.findall(r'<p\b[^>]*>(.*?)</p>',s,re.I|re.S):
        a=clean(p)
        if len(a)>78 and not re.match(r'Posted|Photo|Share|Copyright|Follow |All picks|Subscribe',a,re.I):
            return a if len(a)<=165 else a[:162].rsplit(' ',1)[0].rstrip(',.')+'…'
    return ''
def sport_hint(text):
    return get(r'\b(NFL|NBA|MLB|NHL|NCAAF|NCAAB|college football|college basketball|soccer|baseball|basketball|football|hockey)\b',text)

@lru_cache(None)
def art(title,hint):
    title=title+" "+hint
    league=get(r'\b(NCAAF|NCAAB|NBA|NFL|MLB|NHL)\b',title).upper()
    if not league and re.search(r'\b(Red Wings|Canadiens|Maple Leafs|Kraken|Blue Jackets)\b',title,re.I):league='NHL'
    if not league and re.search('college football',title,re.I):league='NCAAF'
    if not league and re.search('college basketball',title,re.I):league='NCAAB'
    matches=[]
    for sport,clubs in teams.items():
        if league and league!=sport:continue
        for full,nick in clubs:
            match=re.search(r'\b(?:'+re.escape(full)+'|'+re.escape(nick)+r')\b',title,re.I)
            if match and (league or nick not in ('Heat','Magic','Wild','Stars','Jazz','Thunder','Athletics','Nationals','Browns','Reds','Blues') or re.search(re.escape(full),title,re.I)):matches.append((match.start(),sport,full,nick))
    if len({a[1] for a in matches})>1:
        unique={sport for pos,sport,_,_ in matches if sum(x[0]==pos for x in matches)==1}
        matches=[a for a in matches if a[1] in unique] if len(unique)==1 else []
    if matches:league=matches[0][1]
    kind={'MLB':'baseball','NHL':'hockey','NFL':'football','NCAAF':'football','NBA':'basketball','NCAAB':'basketball'}.get(league)
    kind=kind or get(r'\b(soccer|baseball|basketball|football|hockey)\b',title).lower() or 'stadium'
    media='<img class="bl-photo" loading="lazy" decoding="async" width="764" height="334" src="/arena/play-'+kind+'.webp" alt="">'
    if 0<len(matches)<=2:
        media+='<b aria-hidden="true">'+'<br>'.join(esc(a[3]) for a in sorted(matches))+'</b>'
    return '<span class="bl-art" data-sport="'+league+'">'+media+'<small>'+ (league or 'BetLegend')+'</small></span>'
def card(row):
    url,title,d,summary,hint=row
    return ('<a class="bl-story" href="'+esc(url)+'">'+art(title,hint)+'<span class="bl-copy"><time>'+esc(d)+'</time><strong>'+esc(title)+'</strong><span>'+esc(summary)+'</span></span></a>')
def directory(rows):
    return '<div class="bl-grid">'+''.join(map(card,rows))+'</div>'
def build(root):
    data={}
    picks={}
    pages={}
    for f in root.glob('*.html'):
        s=f.read_bytes().decode('utf8',errors='replace')
        if '<bl-mast' not in s or '/arena/archive.css' in s or '\ufffd' in s and b'\xef\xbf\xbd' not in f.read_bytes():continue
        name=f.name
        blocks=list(post.finditer(s))
        if blocks or 'Article"' in s or '<article' in s or 'datePublished' in s or 'archive' in name or name in (month,'blog.html') or re.search(r'class="(?:article|game|preview|news|story|post|pick)[- "_]',s):
            pages[name]=[]
        if name!='index.html':
            head=s[:16000]
            data[name]=(clean(get(r'<meta [^>]*name="description"[^>]*content="([^"]+)',head))[:175],sport_hint(name+' '+clean(get(r'<title>(.*?)</title>',head))))
        for i,m in enumerate(blocks):
            body=s[m.end():min(m.end()+18000,blocks[i+1].start() if i+1<len(blocks) else len(s))]
            if re.match(r'\s*</(?:div|article)>',body):continue
            anchor=get(r'\bid="([^"]+)',m[0])
            if not anchor:
                anchor='edition-'+str(i+1)
                pages[name].append((m.start(),m[0],anchor,None))
            title=clean(get(r'class="post-header"[^>]*>(.*?)</',body[:2000]) or get(r'<h[123]\b[^>]*>(.*?)</h[123]>',body) or get('data-title="([^"]+)',m[0]))
            if not title:
                if name=='blog.html' and anchor.startswith('post-'):raise ValueError('Missing headline for '+anchor)
                continue
            stamp=clean(get(r'class="post-time"[^>]*>(.*?)</(?:div|p|span)>',body[:3000]))
            d=date(stamp) or date(get(r'(Posted[^<]{0,100})',body[:1800]))
            digits=get(r'^post-(\d{8})',anchor)
            if not d and digits:
                try:d=datetime.strptime(digits,'%Y%m%d').date().isoformat()
                except ValueError:pass
            if not d and m[1]!='blog-post':d=date(clean(body[:900]))
            if name=='blog.html' and anchor.startswith('post-') and not d:raise ValueError('Missing date for '+anchor)
            key=name+'#'+anchor
            row=(key,title,d,synopsis(body),sport_hint(stamp+' '+clean(body[:850])))
            data[key]=row[3:]
            pages[name].append((m.start(),m[0],None,row))
            if m[1]=='blog-post' and d and (len(blocks)>1 or name=='blog.html'):picks[key]=row
    for key,title,stamp,summary in legacy:
        desc,hint=data.get(key,('',''))
        picks[key]=(key,title,date(stamp),summary or desc,hint)
        data[key]=picks[key][3:]
    # A visible posting date and article metadata agree on this featured game.
    michigan='michigan-at-illinois-analysis-stats-preview.html'
    if michigan in data:data[michigan]=(data[michigan][0],'NCAAB')
    ordered=sorted(picks.values(),key=lambda a:a[2],reverse=True)
    for name,items in pages.items():
        f=root/name
        s=f.read_bytes().decode()
        s=s.replace('</head>', '<link rel="stylesheet" href="/arena/archive.css"><script defer src="/arena/archive.js"></script></head>',1)
        if items:
            rows=[r for _,_,_,r in items if r]
            insertion=items[0][0]
            offset=s.index(items[0][1])-items[0][0]
            for pos,tag,anchor,_ in reversed(items):
                if anchor:
                    k=pos+offset+len(tag)-1
                    s=s[:k]+' id="'+anchor+'"'+s[k:]
            if len(rows)>1 or (name=='blog.html' and rows):
                label='Browse this edition'
                if name=='nba-college-basketball-picks-predictions-analysis-february-2026.html':
                    label='February 2026'
                    first=s.index('<div class="blog-post" id="post-20260420-')
                    last=s.index('<div class="blog-post" id="post-20260228-')
                    s=s[:first]+'<details class="bl-stored"><summary>Other dates stored here · March and April 2026</summary>'+s[first:last]+'</details>'+s[last:]
                    rows=[r for r in rows if r[2].startswith('2026-02')]
                block='<section class="bl-index"><h2>'+label+'</h2>'+directory(rows[:6])
                if len(rows)>6:block+='<details><summary>View '+str(len(rows)-6)+' more stories</summary>'+directory(rows[6:])+'</details>'
                k=insertion+offset
                s=s[:k]+block+'</section>'+s[k:]
        if '-previews-archive-' in name:
            def daily(match):
                opening,body=match.groups()
                if '<img ' in body or 'game-preview' in body:return match[0]
                key=get(r'href="([^"]+\.html)"',body).lstrip('/')
                if not key:return match[0]
                hint=data.get(key,('',''))[1]
                return opening+art(clean(body[:850]),hint)+body
            s=re.sub(r'(<div class="archive-day"[^>]*>)(.*?)(?=<div class="archive-day"|<!-- =+ ARCHIVE CONTENT END)',daily,s,flags=re.S)
        if name==month:
            assert s.count('<!--BL-MONTH-->')==1 and 'class="pick-card"' not in s and 'class="codex-latest-picks"' not in s
            s=re.sub('<!--BL-MONTH-->.*?<!--/BL-MONTH-->',lambda _:directory([r for r in ordered if r[2].startswith('2026-03') and not r[0].endswith('#post-20260307-kings-teamtotal-under')]),s,flags=re.S)
        if name=='complete-archive.html':
            s=re.sub(r'(<li><a href="'+re.escape(michigan)+r'">[^<]*</a><span class="ca-date">)2026-02-26',r'\g<1>2026-02-27',s)
            existing=set(re.findall(r'href="/?([^"]+)"',s))
            links=[r for r in ordered if r[0] not in existing]
            group='<h2>Daily picks <span class="ca-count">'+str(len(links))+'</span></h2><ul class="ca-list">'
            group+=''.join('<li><a href="'+esc(k)+'">'+esc(t)+'</a><span class="ca-date">'+d+'</span></li>' for k,t,d,_,_ in links)
            k=s.rfind('<h2',0,s.index('<ul class="ca-list">'))
            if k<0:raise ValueError('Missing section heading')
            s=s[:k]+group+'</ul>'+s[k:]
            if not all('href="'+esc(k)+'"' in s or 'href="/'+esc(k)+'"' in s for k in picks):
                raise ValueError('Unindexed daily article')
        if name in ('complete-archive.html','archive.html'):
            def enhance(m):
                a,key,title=m.groups()
                desc,hint=data.get(key.lstrip('/'),('',''))
                return a+art(clean(title),hint)+'<span class="bl-copy"><span class="bl-label">'+title+'</span>'+('<span class="bl-desc">'+esc(desc)+'</span>' if desc else '')+'</span></a>'
            pattern=r'(<a class="ar-link" href="([^"]+)">)(.*?)</a>' if name=='archive.html' else r'(?<=<li>)(<a href="([^"]+)">)(.*?)</a>'
            s=re.sub(pattern,enhance,s,flags=re.S)
            if name=='archive.html':
                s=re.sub(r'\d+ pages, newest first, latest [^<]+',str(s.count('class="ar-row"'))+' archived pages. <a href="/complete-archive.html">Search picks by month</a>',s)
            else:
                s=s.replace("item.querySelector('summary, a')","(item.querySelector('summary, .bl-label') || item.querySelector('a'))")
        s=re.sub(r'(<a href="/?)'+re.escape(month)+r'(">(?:Picks|picks archive|&larr; Back to All Picks|Recent BetLegend picks and analysis)</a>)',r'\g<1>complete-archive.html\2',s,flags=re.I)
        f.write_bytes(s.encode())
    import library
    library.build(root)
    print('Archive templates',len(pages),'dated picks',len(picks))
