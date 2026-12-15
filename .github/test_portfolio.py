"""Exercise the actual artifact guard on independent small fixtures."""
import tempfile, hashlib, unittest
from unittest.mock import patch
from pathlib import Path
import portfolio as p

class Guard(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.src='/arena/editorial/game.svg'
        self.f=self.root/self.src[1:]
        self.f.parent.mkdir(parents=True)
        self.f.write_bytes(b'<svg/>')
        self.row=dict(src=self.src,sha256=hashlib.sha256(self.f.read_bytes()).hexdigest())
        self.reg={'game.html':self.row}
        change=patch.object(p,'registry',self.reg)
        change.start()
        self.addCleanup(change.stop)
        self.page=self.root/'archive.html'
        self.card='<a class="ar-link" href="game.html"><span class="bl-art" data-story="game.html"><img class="bl-photo" src="'+self.src+'"></span></a>'
        self.page.write_text(self.card)
    def test_license(self):
        record=dict(credit=['Example','CC BY-SA 4.0','https://creativecommons.org/licenses/by-sa/4.0','https://commons.wikimedia.org/wiki/File:Example.jpg'])
        self.assertTrue(p.cleared(record))
        for i,value in enumerate(['Unknown author','CC BY 4.0','https://creativecommons.org/licenses/by-nc/4.0','https://example.org/story']):
            trial=dict(credit=record['credit'].copy())
            trial['credit'][i]=value
            self.assertFalse(p.cleared(trial))
    def test_clean(self):
        p.verify(self.root)
    def test_regressions(self):
        for bad in [self.card.replace(self.src,'/arena/play-football.webp'),
                    self.card.replace('href="game','href="different'),
                    self.card.replace('data-story','data-missing'),
                    self.card.replace(self.src,'https://example.org/team.jpg'),
                    '<a class="ar-link" href="game.html">Game</a>']:
            self.page.write_text(bad)
            with self.assertRaises(ValueError):p.verify(self.root)
    def test_duplicate(self):
        self.reg['other.html']=self.row
        with self.assertRaisesRegex(ValueError,'Reused'):p.verify(self.root)
    def test_change(self):
        self.f.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'Asset changed'):p.verify(self.root)
        self.f.unlink()
        with self.assertRaisesRegex(ValueError,'Missing'):p.verify(self.root)

if __name__=='__main__':unittest.main()
