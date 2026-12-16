import tempfile
import unittest
from pathlib import Path
import covers


class CoverTests(unittest.TestCase):
    def test_new_story_and_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            row = ('<li><a href="new.html"><span class="bl-copy">'
                   '<span class="bl-label">NCAAB Pick: Yale at Brown, Yale Moneyline</span>'
                   '</span></a><span class="ca-date">2026-12-13</span></li>')
            result = covers.render(root, row)
            self.assertIn('loading="lazy"', result)
            self.assertEqual(result, covers.render(root, result, check=True))
            asset = next((root/'arena/covers').glob('*.svg'))
            self.assertIn('YALE ML', asset.read_text('utf8'))
            with self.assertRaises(ValueError):
                covers.render(root, result.replace('lazy','eager'), check=True)
            asset.write_bytes(b'<svg/>')
            with self.assertRaises(ValueError):
                covers.render(root, result, check=True)

    def test_bowl(self):
        self.assertEqual(covers.identify('Pinstripe Bowl: Clemson Tigers', 'MLB'), 'NCAAF')


if __name__ == '__main__':
    unittest.main()
