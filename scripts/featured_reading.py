"""Cross-link the published daily analyses. Never synthesize or redate archive articles."""
from pathlib import Path
from html import escape,unescape
import re,datetime
ROOT=Path(__file__).resolve().parents[1]
TARGETS=('featured-game-of-the-day.html','featured-game-calendar.html')
def links(blog):
    rows=re.findall(r'<div class="blog-post" id="(post-(\d{8})-[a-z0-9-]+)">\s*<h2[^>]*>(.*?)</h2>',blog,re.S)
    found={}
    for anchor,ymd,title in rows:
        day=datetime.datetime.strptime(ymd,'%Y%m%d').date()
        title=unescape(re.sub('<[^>]*>','',title)).strip()
        if title and day not in found: found[day]=(anchor,title)
        if len(found)==4:break
    if len(found)<2:raise ValueError('Daily analysis anchors are missing')
    if list(found)!=sorted(found,reverse=True):raise ValueError('Out of order published dates')
    return found
def sync(root=ROOT):
    rows=links((root/'blog.html').read_text('utf8'))
    items=''.join(f'<li><a href="blog.html#{a}"><time datetime="{d}">{d:%b %d}</time> {escape(t)}</a></li>' for d,(a,t) in rows.items())
    block=f'<!--DAILY-READING--><nav aria-label="Daily pick analysis" class="bl-reading-list"><h2>Daily pick analysis</h2><ul>{items}</ul><a href="complete-archive.html">Search all past picks</a></nav><!--END-DAILY-READING-->'
    path=root/'index.html'
    raw=path.read_bytes().decode()
    cards=[]
    for day,(a,title) in rows.items():
        m=re.match(r'^(?:Free )?(NFL|NHL|NBA|MLB|NCAAF|NCAAB|Soccer) Picks?: (.+?), (.+?)(?:,|$)',title,re.I)
        if not m:raise ValueError("Unrecognized post title "+a)
        sport=m[1].upper()
        market=escape(m[3].replace("Moneyline","ML"))
        cards.append(f'<a href="blog.html#{a}" title="{escape(title)}"><span data-sport="{sport}">{sport}</span><span>{escape(m[2])}</span><span>{market}</span><span>{day:%m/%d}</span><span>›</span></a>')
    if len(cards)!=4:raise ValueError('Expected four daily analysis cards')
    start=raw.index('<div id="picks">')+len('<div id="picks">')
    end=raw.index('</div></section>',start)
    if '<div' in raw[start:end] or raw[start:end].count('<a ')!=4:raise ValueError('Homepage structure changed')
    result=raw[:start]+''.join(cards)+raw[end:]
    if raw!=result:path.write_bytes(result.encode())
    for f in TARGETS:
        path=root/f
        raw=path.read_bytes().decode()
        if '<!--DAILY-READING-->' in raw:
            s=re.sub('<!--DAILY-READING-->.*?<!--END-DAILY-READING-->',lambda _:block,raw,flags=re.S)
        else:
            marker='<!--FG-LATEST:START-->' if f==TARGETS[0] else '<section id="featured-game-static-links"'
            if marker not in raw:raise ValueError(f)
            s=raw.replace(marker,block+'\n'+marker,1)
        if s.count(block)!=1:raise ValueError(f)
        if s!=raw:path.write_bytes(s.encode())
if __name__=='__main__':sync()
