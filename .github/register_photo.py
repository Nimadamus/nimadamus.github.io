"""Register a reviewed Commons photograph from an article before Pages assembly."""
import argparse, hashlib, json, re
from pathlib import Path
from portfolio import here, registry

def register(story,src,author,license_name,license_url,source):
    root=here.parent
    path,_,anchor=story.partition('#')
    if not re.fullmatch(r'[\w-]+\.html',path) or not re.fullmatch(r'/images/[\w.-]+\.(jpg|jpeg|webp|png)',src):
        raise ValueError('Expected local article and photograph')
    body=(root/path).read_text('utf8')
    if anchor:
        body=body.split('id="'+anchor+'"',1)[1]
        body=re.split(r'<(?:div|article)\b[^>]*class="(?:blog|news|fg)-post"',body,1)[0]
    if not re.search(r'<img\b[^>]*\ssrc="/?'+re.escape(src[1:])+'"',body):
        raise ValueError('Photo absent from this story')
    if not re.fullmatch(r'https://creativecommons.org/(licenses/by(-sa)?/[234]\.0|publicdomain/zero/1\.0)/?',license_url):
        raise ValueError('Unsupported license')
    if not source.startswith('https://commons.wikimedia.org/wiki/File:') or not author.strip():
        raise ValueError('Source and author required')
    digest=hashlib.sha256((root/src[1:]).read_bytes()).hexdigest()
    if story in registry or any(r['sha256']==digest for r in registry.values()):
        raise ValueError('Existing assignment or repeated image requires editorial review')
    registry[story]=dict(src=src,sha256=digest,kind='credited-local',credit=[author,license_name,license_url,source])
    (here/'portfolio.json').write_bytes((json.dumps(registry,ensure_ascii=False,indent=1)+'\n').encode())

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('story','src','author','license_name','license_url','source'):
        p.add_argument(arg)
    register(**vars(p.parse_args()))
