import tempfile,re
from pathlib import Path
from archive_cards import build,legacy,month,date

def replay():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        shell='<head></head><body><bl-mast></bl-mast>'
        article='<div class="blog-post" id="post-20260401-sample"><h2>Free MLB Pick: Milwaukee Brewers at Chicago White Sox</h2><div class="post-time">Posted March 31, 2026</div><p>Original sheet entry</p></div>'
        article=article.replace('<p>Original','<img src="images/own.jpg"><p>Photo: Example, <a href="https://commons.wikimedia.org/wiki/File:Example.jpg">Example</a>, <a href="https://creativecommons.org/licenses/by/4.0">CC BY 4.0</a></p><p>Research this matchup: every past result for these teams is available in BetLegend Pro. Open it free.</p><p>Original')
        (root/'images').mkdir()
        (root/'images/own.jpg').write_bytes(b'\xff\xd8\xfffixture')
        following='<div class="blog-post" id="post-20260402-sample"><h2>Free NHL Pick: Boston Bruins at Buffalo Sabres</h2><p>Original sheet entry</p></div>'
        (root/'blog.html').write_text(shell+following+article+'</body>')
        archive=root/'complete-archive.html'
        archive.write_text(shell+'<h2>Daily</h2><ul class="ca-list"></ul></body>')
        page=root/month
        page.write_text(shell+'<!--BL-MONTH--><!--/BL-MONTH--></body>')
        build(root)
        assert '20260401-sample' in page.read_text() and '20260402-sample' not in page.read_text()
        assert '2026-03-31' in page.read_text() and '2026-04-02' in archive.read_text()
        assert article in (root/'blog.html').read_text() and following in (root/'blog.html').read_text()
        assert archive.read_text().count('href="blog.html#post-20260402-sample"')==1
        assert '/arena/play-' not in page.read_text()
        assert 'src="/images/own.jpg"' in page.read_text()
        assert 'Research this matchup' not in archive.read_text()
        prior=archive.read_bytes()
        build(root)
        assert archive.read_bytes()==prior

def verify(root):
    s=(root/month).read_text('utf8')
    dates=re.findall(r'<time>[^<]*?(\d{4}-\d\d-\d\d)</time>',s)
    assert dates and all(d.startswith('2026-03-') for d in dates)
    assert dates==sorted(dates,reverse=True)
    complete=(root/'complete-archive.html').read_text('utf8')
    for key,_,d,_ in legacy:
        row=re.search('href="/?'+re.escape(key)+'">.*?class="ca-date">([^<]+)',complete,re.S)
        assert row and row[1]==date(d),(key,d,row and row[1])
    assert 'Related Picks &amp; Resources</span>' not in complete
    from library import classify
    assert classify('nba-college-basketball.html#post-20260309-kings-bluejackets-under','Kings vs Blue Jackets','Daily picks','NHL')[0]=='NHL'
    assert 'Research this matchup:' not in complete
    assert '@context' not in ''.join(re.findall(r'class="bl-label">(.*?)</span>',complete,re.S))
    count=0
    for name in ('archive.html','complete-archive.html',month,'blog.html'):
        s=(root/name).read_text('utf8')
        cards=re.findall('<span class="bl-art"[^>]*>(.*?)</span>',s)
        assert cards and all('src="/arena/play-' not in c and '<img ' in c for c in cards),name
    for f in root.glob('*.html'):
        page=f.read_text('utf8',errors='ignore')
        for url in re.findall('class="bl-story" href="([^"]+)"',page):
            path,_,anchor=url.partition('#')
            dest=root/path
            assert dest.exists() and (not anchor or 'id="'+anchor+'"' in dest.read_text('utf8')),url
            count+=1
    print(len(dates),'March stories,',len(legacy),'legacy links,',count,'card destinations verified')

if __name__=='__main__':
    import sys
    replay()
    if len(sys.argv)>1:verify(Path(sys.argv[1]))
