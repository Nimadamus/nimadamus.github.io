"""Check assembled output before upload. No scheduler, source writes, network, or publishing permissions."""
from pathlib import Path
import sys,json,re,html
from zoneinfo import ZoneInfo
from datetime import datetime
from archive_cards import get,date,clean

def require(result,why):
    if not result:raise ValueError(why)

def verify(root,assets):
    import portfolio
    portfolio.verify(assets)
    read=lambda name:(root/name).read_bytes().decode()
    blog=read('blog.html')
    listing=read('archive.html')
    full=read('complete-archive.html')
    home=read('index.html')
    rows=re.findall(r'<li class="ar-row" data-filter="([^"]+)"><a class="ar-link" href="([^"]+)">(.*?)</li>',listing,re.S)
    require(rows and len(rows)==listing.count('class="ar-row"'),'Archive markup or filters missing')
    seen={}
    original={}
    days=[]
    for tags,key,content in rows:
        require(key not in seen,'Repeated destination '+key)
        seen[key]=(tags,content)
        require('/arena/play-' not in content and 'Research this matchup:' not in content,'Generic card '+key)
        for src in re.findall(r'<img [^>]*src="([^"]+)"',content):
            if src.startswith('/'):require((assets/src[1:]).is_file(),'Thumbnail missing '+key)
        stamp=get('datetime="([^"]+)',content)
        if stamp:days.append(stamp)
        require(tags.split('|')[:2]==[stamp[:4] or 'Undated',stamp[:7] or 'Undated'],'Archive date mismatch '+key)
    require(days==sorted(days,reverse=True),'Archive order changed')
    records=list(re.finditer(r'<div class="blog-post" id="(post-(\d{8})-[a-z0-9-]+)">',blog))
    require(len(records)>=4,'Latest picks unavailable')
    graph=[]
    origin='https://www.betlegendpicks.com/'
    today=datetime.now(ZoneInfo('America/Los_Angeles')).date()
    for i,match in enumerate(records[:4]):
        anchor,ymd=match.groups()
        key='blog.html#'+anchor
        body=blog[match.end():records[i+1].start() if i+1<len(records) else len(blog)]
        stamp=date(clean(get('class="post-time">(.*?)</div>',body)))
        require(stamp,'Missing posting date '+anchor)
        day=datetime.fromisoformat(stamp).date()
        require(day<=today and (not graph or day.isoformat()<=graph[-1]['datePublished']),'Future or unordered day '+anchor)
        title=clean(get(r'<h2\b[^>]*>(.*?)</h2>',body))
        require(title and day.isoformat()==date(clean(get('class="post-time">(.*?)</div>',body))),'Unverified display date '+anchor)
        require(blog.count('id="'+anchor+'"')==1 and key in seen and 'href="'+key+'"' in full and 'href="'+key+'"' in home,'Missing or duplicated latest pick '+anchor)
        tags,card=seen[key]
        league=get(r'^(?:Free )?(NFL|NBA|NHL|MLB|NCAAB|NCAAF|Soccer) Picks?:',title)
        require(league and tags.lower().endswith('|'+league.lower()+'|picks') and 'datetime="'+day.isoformat()+'"' in card,'Wrong archive or sport '+key)
        image=get(r'class="bl-photo"[^>]*src="([^"]+)"',card)
        if image:
            require(image not in original and (image.lstrip('/') in body or portfolio.lookup(key)['src']==image),'Repeated or unrelated latest article image '+anchor)
            original[image]=key
        else:
            require('class="bl-team"' in card and not re.search(r'<img[^>]+src="/?images/',body),'Missing latest article image '+anchor)
        # Keep the pre-existing structured share image independent of the visible thumbnail.
        image='arena/play-'+{'NFL':'football','NCAAF':'football','NBA':'basketball','NCAAB':'basketball','MLB':'baseball','NHL':'hockey','Soccer':'soccer'}[league]+'.webp'
        graph.append({'@type':'BlogPosting','@id':origin+key,'url':origin+key,'headline':title,'datePublished':day.isoformat(),'image':origin+image,'articleSection':league})
    for f in root.rglob('*.html'):
        b=f.read_bytes()
        if b'/arena/interior.css' not in b or f.name=='kelly-widget.html':continue
        require(all(x in b for x in (b'<bl-mast>',b'class="bl-end"',b'/arena/home.css',b'class="brand"',b'id="navigation"',b'/arena/interior.js')),str(f)+' missing shared brand')
        head=b.lower().split(b'</head>',1)[0]
        require(re.search(rb'<title>\s*[^<\s]',head) and head.count(b'name="description"')==1,str(f)+' missing metadata')
    for href in re.findall('href="/([^"?#]+\\.html)',get(r'<bl-mast>(.*?)</bl-mast>',blog)+get(r'(<div class="bl-end".*?</div>)',blog)):
        require((root/href).is_file(),'Missing navigation link '+href)
    payload=json.dumps({'@context':'https://schema.org','@graph':graph},ensure_ascii=False).replace('<',r'\u003c')
    tag='<script id="bl-latest" type="application/ld+json">'+payload+'</script>'
    if 'id="bl-latest"' in blog:require(tag in blog,'Stale structured data')
    else:(root/'blog.html').write_bytes(blog.replace('</head>',tag+'</head>',1).encode())
    print('Release checks passed',len(rows),'entries',len(graph),'latest picks')
if __name__=='__main__':
    root=Path(sys.argv[1]).resolve()
    require(root.name=='_site' and not (root/'.git').exists(),'Expected disposable artifact')
    verify(root,root)
