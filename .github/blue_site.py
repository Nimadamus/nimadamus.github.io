"""Apply BetLegend chrome only to a disposable assembled Pages tree."""
import hashlib,re,sys,os,json
from pathlib import Path
def source(root):
    s=(root/'index.html').read_text(encoding='utf8')
    hdr=s[s.index('<svg width="0"'):s.index('</header>')+9]
    hdr=re.sub(r'href="(?!/|#|https:)', 'href="/',hdr)
    assert 'id="navigation"' in hdr and 'class="brand"' in hdr
    return '''<link rel="stylesheet" href="/arena/interior.css">
<script defer src="/arena/interior.js"></script>''','''<bl-mast><template shadowrootmode="open"><link rel="stylesheet" href="/arena/home.css">
<style>:host{display:block;background:#010915}section{container-type:inline-size;max-width:1500px;margin:auto;font:16px Arial;color:white;text-align:left;letter-spacing:normal;text-transform:none}header{z-index:10}</style>
<section>'''+hdr+'''</section></template></bl-mast>
<a class="bl-skip" href="#bl-reading">Skip to content</a><span id="bl-reading" tabindex="-1"></span>'''
foot='''<div class="bl-end" role="contentinfo" aria-label="BetLegend directory">
<a href="/">BetLegend Picks</a><a href="/blog.html">Latest picks</a><a href="/complete-archive.html">Archive</a>
<a href="/records.html">Records</a><a href="/proofofpicks.html">Pick verification</a>
<a href="/sports-handicapping-hub-guide.html">Research guide</a><a href="/about.html">About</a><a href="/contact.html">Contact</a>
<a href="/privacy.html">Privacy</a></div>'''
redirect=re.compile(r'<meta\b[^>]*http-equiv\s*=\s*["\']?refresh',re.I)
def transform(p,s,parts):
    if p in ('index.html','404.html') or redirect.search(s) or (len(s.encode())<9000 and re.search(r'location\.(?:replace|href\s*=)',s)):return s
    if '</head>' not in s.lower() or '</body>' not in s.lower() or '/arena/interior.css' in s:return s
    if p.startswith('pro/app/'):
        return re.sub('</head>', '<link rel="stylesheet" href="/arena/app-colors.css"></head>',s,1,flags=re.I) if '/arena/app-colors.css' not in s else s
    head,brand=parts
    embedded=p=='kelly-widget.html'
    if embedded:brand=''
    s=re.sub('</head>',lambda m:head+'\n'+m[0],s,1,flags=re.I)
    s=re.sub(r'<body\b[^>]*>',lambda m:m[0]+'\n'+brand,s,1,flags=re.I)
    if not embedded:
        k=s.lower().rindex('</body>')
        s=s[:k]+foot+s[k:]
    return s
def reading_assets(s):
    # Duplicate tracking tags otherwise register a second listener and double count events.
    seen=set()
    def once(m):
        if m[0] in seen:return ''
        seen.add(m[0])
        return m[0]
    s=re.sub(r'<script src="blp-events\.js" defer></script>|<script async data-id="101485054" src="//static\.getclicky\.com/js"></script>',once,s)
    count=0
    def defer(m):
        nonlocal count
        tag=m[0]
        if not tag.startswith('<img '):return tag
        if not re.search(r'\bsrc="(?:/?images/|https://(?:a\.espncdn\.com/|upload\.wikimedia\.org/))',tag):return tag
        count+=1
        if count<=8 or re.search(r'loading=|fetchpriority=|onload=|srcset=|data-src',tag,re.I):return tag
        return '<img loading="lazy" decoding="async" '+tag[5:] if 'decoding=' not in tag else tag
    return re.sub(r'<script\b[^>]*>.*?</script>|<!--.*?-->|<img [^<>]*>',defer,s,flags=re.S|re.I)

def hub_navigation(root):
    pages=[]
    for f in sorted(root.glob("handicapping-hub-????-??-??.html")):
        s=f.read_text('utf8')
        if redirect.search(s) or re.search(r'<meta[^>]*noindex',s,re.I):continue
        if not re.search(r'<link[^>]*canonical[^>]*'+re.escape(f.name),s,re.I):continue
        pages.append(f.name)
    if not pages:return {}
    def link(f):return f'<a href="/{f}">{f[-15:-5]}</a>'
    months={}
    nav={}
    for i,f in enumerate(pages):
        months.setdefault(f[-15:-8],[]).append(link(f))
        prev=link(pages[i-1]) if i else ''
        nxt=link(pages[i+1]) if i+1<len(pages) else ''
        nav[f]=f'{prev}<a href="/handicapping-hub.html#editions">Browse all editions</a>{nxt}'
    nav['handicapping-hub.html']=''.join(f'<details><summary>{m} · {len(rows)} editions</summary>{" ".join(rows)}</details>' for m,rows in reversed(list(months.items())))
    print("Static hub navigation",len(pages))
    return nav

def main(root):
    assert root.name in ('_site','rendered') and not (root/'.git').exists()
    parts=source(root)
    nav=hub_navigation(root)
    count=0
    for f in root.rglob('*.html'):
        raw=f.read_bytes()
        try:s=raw.decode('utf8')
        except UnicodeError:
            print('Unchanged non-UTF8 document',f);continue
        p=f.relative_to(root).as_posix()
        out=transform(p,s,parts)
        if out==s:continue
        if not p.startswith('pro/app/'):
            out=reading_assets(out)
            if p in nav:
                directory='<nav id="editions" aria-label="Research editions">'+nav[p]+'</nav>'
                out=out.replace(foot,directory+foot,1)
        if transform(p,out,parts)!=out:raise ValueError(p)
        for token in ['<link rel="canonical"','<meta name="robots"','application/ld+json','<title>','<h1']:
            if s.lower().count(token.lower())!=out.lower().count(token.lower()):raise ValueError(p+' '+token)
        f.write_bytes(out.encode())
        count+=1
    import archive_cards
    archive_cards.build(root)
    import finish_pages
    finish_pages.finish(root)
    print('Styled',count,'documents')
if __name__=='__main__':main(Path(sys.argv[1]).resolve())

