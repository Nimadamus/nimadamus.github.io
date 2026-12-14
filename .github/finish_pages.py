"""Final pass over disposable HTML only. Leave scripts, records and signed picks alone."""
import re,colorsys,collections,html
from functools import lru_cache
from archive_cards import clean,get,esc
from datetime import date

@lru_cache(None)
def blue(token):
    v=token[1:]
    if len(v) in (3,4):v=''.join(c+c for c in v)
    h,l,s=colorsys.rgb_to_hls(*(int(v[i:i+2],16)/255 for i in (0,2,4)))
    if s<.20 or not (35<h*360<72 or 251<h*360<316 or 80<h*360<164):return token
    return '#'+''.join('%02x'%round(x*255) for x in colorsys.hls_to_rgb(.59-.065*l,l,max(s,.65)))+v[6:]

def palette(m):
    # Preserve semantic result and status colors.
    if re.search(r'win|positive|success|profit|verified|gain|status|loss|record|negative|correct|profit|roi|money|team-|\.green\b',m[1],re.I):return m[0]
    return m[1]+re.sub(r'(?<![\w-])#(?:[\da-fA-F]{8}|[\da-fA-F]{6}|[\da-fA-F]{3,4})\b',lambda a:blue(a[0]),m[2])

def style(m):
    return re.sub(r'((?:^|(?<=[{}]))[^{}]*\{)([^{}]+)(?=\})',palette,m[0])

def finish(root):
    titles=collections.Counter()
    pages={}
    descriptions=collections.Counter()
    description=re.compile(r'(<meta\b[^>]*name="description"[^>]*content=")([^"]*)(")',re.I)
    for f in root.rglob('*.html'):
        b=f.read_bytes()
        if b'/arena/interior.css' not in b:continue
        t=clean(get('<title>(.*?)</title>',b.decode()))
        tag=description.search(b.decode())
        if tag:descriptions[html.unescape(tag[2])]+=1
        pages[f]=t
        titles[t]+=1
    for f,t in pages.items():
        s=f.read_bytes().decode()
        if 'data-bl-finished' in s:continue
        if not t:raise ValueError('No title '+str(f))
        if titles[t]>1 and 'hub' in f.name:
            day=get(r'(\d{4}-\d\d-\d\d)',f.name)
            label='Archived edition' if f.parent!=root else 'Daily edition'
            if day:label+=' '+date.fromisoformat(day).strftime('%B %d, %Y')
            if day:
                t='Handicapping Hub | '+label+' | BetLegend'
                s=re.sub('<title>.*?</title>',lambda m:'<title>'+esc(t)+'</title>',s,count=1,flags=re.S|re.I)
        def summary(m):
            copy=html.unescape(m[2])
            if descriptions[copy]<2:return m[0]
            if 'hub' in f.name:
                copy=t.replace(' | BetLegend','')+'. Explore this edition’s matchups and compare other daily boards in the research archive.'
            else:
                prefix=t.split(' | ')[0]
                if prefix not in copy:copy=prefix+'. '+copy
            return m[1]+esc(copy)+m[3]
        s=description.sub(summary,s,count=1)
        related={'mlb.html':('/mlb-pitcher-model/','Starting pitcher model'),
                 'records.html':('/pro/h2h-totals-reconciliation-audit.html','Review totals reconciliation')}
        if f.name in related and f.parent==root:
            link,text=related[f.name]
            s=s.replace('<a href="/records.html">Records</a>\n<a href="/proofofpicks.html">', '<a href="/records.html">Records</a><a href="'+link+'">'+text+'</a>\n<a href="/proofofpicks.html">')
            if link not in s:s=s.replace('<a href="/privacy.html">Privacy</a></div>','<a href="'+link+'">'+text+'</a><a href="/privacy.html">Privacy</a></div>')
        count=[0]
        def patch(m):
            tag=m[0]
            if tag.lower().startswith('<style'):return style(m)
            if 'team-logo' in tag and tag.lower().startswith('<img') and not re.search(r'\salt\s*=',tag,re.I):
                return '<img alt="" '+tag[4:].lstrip()
            if re.match('</?h1\\b',tag,re.I):
                if tag[1]!='/':count[0]+=1
                if count[0]>1:return re.sub('h1','h2',tag,count=1,flags=re.I)
            return tag
        s=re.sub(r'<!--.*?-->|<script\b[^>]*>.*?</script>|<style\b[^>]*>.*?</style>|<img\b[^>]*>|</?h1\b[^>]*>',patch,s,flags=re.I|re.S)
        if not count[0] and f.name!='kelly-widget.html':
            s=s.replace('id="bl-reading" tabindex="-1"></span>','id="bl-reading" tabindex="-1"></span><h1 class="bl-edition">'+esc(t.split('|')[0].strip())+'</h1>',1)
        s=s.replace('class="bl-end" role="contentinfo"','class="bl-end" data-bl-finished role="contentinfo"',1).replace('<a href="/complete-archive.html">Archive</a>\n<a href="/records.html">','<a href="/complete-archive.html">All picks</a><a href="/archive.html">Browse by sport and date</a>\n<a href="/records.html">')
        f.write_bytes(s.encode())
    print('Finished',len(pages))

