"""Resolve credited story images and date evidence without editing source articles."""
import html, json, re
from pathlib import Path
import portfolio

HERE=Path(__file__).parent
sources=json.loads((HERE/'editorial_sources.json').read_bytes())
summaries={}
events={}
published={}
esc=html.escape

def begin(root):
    summaries.clear()
    events.clear()
    published.clear()
    portfolio.automatic.clear()

def collect(root,key,body):
    from archive_cards import synopsis
    if '#' in key or 'archive' in key or 'hub' in key:
        summaries[key]=synopsis(body[:35000])
    if '#' not in key:
        stamp=re.search(r'"datePublished"\s*:\s*"(\d{4}-\d\d-\d\d)',body)
        game=re.search(r'FORCED_PAGE_DATE\s*=\s*["\x27](\d{4}-\d\d-\d\d)',body)
        if stamp:published[key]=stamp[1]
        if game:events[key]=game[1]
    if not portfolio.lookup(key) and ('#' in key or '-post"' not in body):
        portfolio.inherit(root,key,body)

def media(key,title,league):
    key=html.unescape(key).lstrip('/')
    attr=portfolio.image(key)
    if not attr:return ''
    badge='<small>'+esc(league)+'</small>' if league else ''
    return ('<span class="bl-art" data-story="'+esc(key)+'" data-sport="'+esc(league)+'">'
            '<img class="bl-photo" loading="lazy" decoding="async" alt="" width="760" height="400" '+attr+'>'+badge+'</span>')

def home(root):
    f=root/'index.html'
    if not f.exists():return
    def swap(m):
        prefix,k,u=m.groups()
        attr=portfolio.image(k)
        if not attr:raise ValueError('Homepage artwork missing '+k)
        return prefix[:-5]+attr
    s=f.read_bytes().decode()
    s=re.sub(r'(<a class="article-card[^"]*"[^>]*href="([^"]+)"[^>]*>\s*<img data-card-image src=")([^"]+)"',swap,s)
    f.write_bytes(s.encode())

def date_label(key,day):
    if not day:return ''
    rule=portfolio.dates.get(key)
    if rule and day==rule[0]:return rule[1].split(' · ')[0]
    if events.get(key)==day and published.get(key)!=day:return 'Game date'
    if published.get(key)==day:return 'Published'
    return 'Archive date'
