"""Approved archive assets. No network or dependency on a mutable image host."""
import hashlib, html, json, re
from pathlib import Path


here = Path(__file__).parent
registry = json.loads((here/'portfolio.json').read_bytes())
dates = json.loads((here/'archive_dates.json').read_bytes())
redirects = {'bestbook.html','odds.html','smartbets.html'}
posts = {k.partition('#')[2]:r for k,r in registry.items() if '#post-' in k}

automatic={}

def lookup(key):
    key = html.unescape(key).lstrip('/')
    return registry.get(key) or posts.get(key.partition('#')[2]) or automatic.get(key)

def cleared(r):
    values=r.get('credit') or []
    if len(values)!=4 or not all(values):return False
    author,label,url,source=values
    if not author.strip() or 'unknown' in author.lower():return False
    if not re.fullmatch(r'https://commons\.wikimedia\.org/wiki/File:\S+',source):return False
    if label=='CC0':
        return url.rstrip('/') in ('https://creativecommons.org/publicdomain/zero/1.0','https://creativecommons.org/publicdomain/zero/1.0/deed.en')
    if not re.fullmatch(r'CC BY(-SA)? [234]\.0',label):return False
    return url.rstrip('/')=='https://creativecommons.org/licenses/'+label[3:].lower().replace(' ','/')

def credit(r):
    if not r.get('credit'):
        return ''
    author, license_name, license_url, source = r['credit']
    return ' Â· '.join([author, license_name, license_url, source, 'Resized or cropped under the indicated license'])

def image(key):
    row = lookup(key)
    if not row:
        return ''
    detail = credit(row)
    return 'src="'+html.escape(row['src'])+'"'+(' title="'+html.escape(detail)+'"' if detail else '')

def credits(root):
    for f in root.glob('*.html'):
        raw = f.read_bytes()
        if f.name.startswith('homepage-preview-'):continue
        if b'class="bl-art"' not in raw and b'data-card-image' not in raw:
            continue
        if b'class="bl-credits"' in raw:continue
        s = raw.decode()
        items = dict.fromkeys(re.findall(r'<img (?:class="bl-photo"|data-card-image)[^>]*?src="([^"]+)" title="([^"]+)"',s))
        if not items:
            continue
        body = ''.join('<li style="display:flex;gap:14px;margin:14px 0"><img loading="lazy" alt="" width="96" height="55" style="object-fit:cover;flex:none" src="'+src+'"><span>'+detail+'</span></li>' for src,detail in items)
        block = '<details class="bl-credits" style="background:#07182b;color:#ddebf9;overflow-wrap:anywhere;padding:16px 5%;font:14px/1.5 system-ui"><summary style="cursor:pointer">Photography credits and licenses</summary><ul style="padding:0">'+body+'</ul></details>'
        f.write_bytes(s.replace('</body>',block+'</body>',1).encode())

def inherit(root,key,body):
    """A new local photo may inherit its immediately adjacent article credit."""
    if lookup(key) or 'commons.wikimedia.org/wiki/File:' not in body:return
    match=re.search(r'<img\b[^>]*\ssrc="/?(images/[\w.-]+\.(?:jpg|jpeg|webp|png))"[^>]*>\s*<p[^>]*>\s*Photo:\s*([^<\r\n]+?),\s*<a href="(https://commons.wikimedia.org/wiki/File:[^"]+)"[^>]*>[^<]+</a>,\s*<a href="(https?://creativecommons.org/(?:licenses/by(?:-sa)?/[234]\.0|publicdomain/zero/1\.0)(?:/deed\.en|/)?)"[^>]*>([^<]+)</a>',body)
    if not match:return
    src,author,source,license_url,label=map(html.unescape,match.groups())
    license_url=license_url.replace('http://','https://')
    expected='CC0' if '/zero/' in license_url else 'CC '+license_url.split('/licenses/')[1].strip('/').replace('/',' ').upper()
    if label.strip()!=expected:return
    f=root/src
    if not f.is_file() or not f.resolve().is_relative_to(root.resolve()):return
    data=f.read_bytes()
    if not data.startswith((b'\xff\xd8\xff',b'\x89PNG\r\n\x1a\n')) and data[8:12]!=b'WEBP':return
    automatic[key]=dict(src='/'+src,sha256=hashlib.sha256(data).hexdigest(),kind='credited-local',
                        credit=[author.strip(),expected,license_url,source])

def verify(root):
    automatic.clear()
    # Reconstruct automatic assignments from the source portion of the assembled page.
    from archive_cards import post
    for f in root.glob('*.html'):
        data=f.read_bytes()
        if b'commons.wikimedia.org/wiki/File:' not in data:continue
        doc=data.decode(errors='replace')
        parts=list(post.finditer(doc))
        if not parts:inherit(root,f.name,doc)
        for i,m in enumerate(parts):
            anchor=re.search(r'\bid="([^"]+)',m[0])
            if anchor:
                inherit(root,f.name+'#'+anchor[1],doc[m.end():min(m.end()+18000,parts[i+1].start() if i+1<len(parts) else len(doc))])

    seen = {}
    files = {}
    for key,r in (registry|automatic).items():
        src = r['src']
        file = (root/src.lstrip('/')).resolve()
        if not src.startswith(('/arena/editorial/','/arena/portfolio/','/images/')) or not file.is_relative_to(root) or not file.is_file():
            raise ValueError('Missing or external artwork '+key)
        if file not in files:
            files[file] = hashlib.sha256(file.read_bytes()).hexdigest()
        if files[file]!=r['sha256']:
            raise ValueError('Asset changed '+key)
        if file.suffix!='.svg' and not cleared(r):
            raise ValueError('Missing license '+key)
        if file.suffix=='.svg' and re.search(rb'<(?:image|script|foreignObject)\b|(?:href|src)\s*=|url\(\s*[^#]',file.read_bytes(),re.I):
            raise ValueError('Unreviewed SVG dependency '+key)
        if r['sha256'] in seen:
            raise ValueError('Reused image '+key)
        seen.setdefault(r['sha256'],key)
    count=0
    for f in root.glob('*.html'):
        b=f.read_bytes()
        if f.name.startswith('homepage-preview-'):continue
        if b'class="bl-art"' not in b and b'data-card-image' not in b and b'class="bl-story"' not in b and f.name not in ('archive.html','complete-archive.html','index.html'):
            continue
        s=b.decode()
        cards=re.findall(r'<span class="bl-art" data-story="([^"]+)"[^>]*>(.*?)</span>',s,re.S)
        if len(cards)!=s.count('class="bl-art"'):
            raise ValueError('Unassigned thumbnail '+f.name)
        if f.name=='complete-archive.html':
            import covers, press
            press.validate(root)
            covers.render(root,s,check=True)
            if any(' title="' in body for _,body in cards) and 'class="bl-credits"' not in s:
                raise ValueError('Missing archive photo credits')
            count+=len(cards)
            continue
        for key,body in cards:
            if not image(key) or image(key) not in body or body.count('<img ')!=1 or 'srcset=' in body:
                raise ValueError('Unexpected thumbnail '+key)
            if ' title="' in body and 'class="bl-credits"' not in s:
                raise ValueError('Missing photography credits '+key)
        count+=len(cards)
        for key,body in re.findall(r'<a class="(?:ar-link|bl-story|article-card[^"]*)"[^>]*href="([^"]+)"[^>]*>(.*?)</a>',s,re.S):
            if key.lstrip('/') not in redirects and (not image(key) or image(key) not in body):
                raise ValueError('Image and destination disagree '+key)
    if not count:
        raise ValueError('Archive artwork missing')
    print(count,'assigned card images verified')
