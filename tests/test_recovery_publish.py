"""Offline publishing tests. Stage all writes in a temporary copy."""
import contextlib
import copy
import io
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import sync_homepage_crawl_links as home
import sync_nhl_data as hockey


class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.page = (ROOT / "index.html").read_text(encoding="utf-8")
        self.snapshot = json.loads((ROOT / "nhl-standings-data.json").read_text(encoding="utf-8"))

    def test_retired_pick_cannot_set_metadata(self):
        self.assertEqual(home.stamp_head(self.page, {"title": "Retired pick"}), self.page)

    def test_head_fails_closed(self):
        for broken in (self.page.replace("<title>", "<missing>"),
                       self.page.replace("</head>", "<title>Duplicate</title></head>")):
            with self.assertRaises(ValueError):
                home.stamp_head(broken)

    def test_current_homepage_assets(self):
        images = re.findall(r'<img\b[^>]*\bsrc="(images/[^"]+)"', self.page, re.I)
        self.assertTrue(images)
        for image in images:
            self.assertTrue((ROOT / image.split("?")[0]).is_file(), image)

    def test_implausible_snapshot_rejected(self):
        teams = self.snapshot["teams"]
        self.assertFalse(hockey.validate(teams))
        for field, value in [("abbrev", teams[1]["abbrev"]), ("division", "Unknown"),
                             ("gp", 0), ("hw", -1), ("gf", -1), ("pts", 1.5), ("ga", 999)]:
            modified = copy.deepcopy(teams)
            modified[0][field] = value
            self.assertTrue(hockey.validate(modified))

    def test_stale_feed_rejected(self):
        current = self.snapshot
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "nhl-standings-data.json"
            prior = copy.deepcopy(current)
            prior["teams"][0]["gp"] += 1
            target.write_text(json.dumps(prior))
            with patch.object(hockey, "JSON_PATH", str(target)), patch.object(hockey, "REPO_ROOT", tmp):
                for label, reason in [(current["season"], "games-played"), ("2000-01", "earlier season")]:
                    with patch.object(hockey, "SEASON", {"label": label}), self.assertRaisesRegex(ValueError, reason):
                        hockey.publish_snapshot(current["teams"], current["league_summary"], "test")
            self.assertEqual(json.loads(target.read_text()), prior)

    def staged_publish(self, mode):
        files = ["nhl-home-away-splits.html", "nhl-totals-trends.html",
                 "nhl-team-trends.html", "nhl-betting-hub.html", "nhl-standings-data.json"]
        data = self.snapshot
        season = {"label": data["season"], "final_through": data["final_through"]}
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            base = Path(tmp)
            for name in files:
                shutil.copy2(ROOT / name, base / name)
            if mode == "broken":
                page = base / files[0]
                page.write_bytes(page.read_bytes().replace(b"<!-- VENUE-NOTES -->", b""))
            def snapshot():
                return {name: (base / name).read_bytes() for name in files}
            old = snapshot()
            replace = os.replace
            def interrupt(src, dest):
                if mode == "interrupted" and Path(dest).name == files[-1]:
                    raise OSError("simulated write failure before JSON replacement")
                return replace(src, dest)
            with patch.object(hockey, "REPO_ROOT", tmp), \
                 patch.object(hockey, "JSON_PATH", str(base / files[-1])), \
                 patch.object(hockey, "SEASON", season, create=True), \
                 patch.object(hockey.os, "replace", side_effect=interrupt):
                def run():
                    hockey.publish_snapshot(data["teams"], data["league_summary"], "December 1, 2099")
                if mode == "success":
                    run()
                    new = snapshot()
                    self.assertIn(b"December 1, 2099", new[files[0]])
                    self.assertIn(b"December 1, 2099", new[files[-1]])
                    marker = b"<!-- Team O/U Records Table -->"
                    self.assertIn(marker, new[files[1]])
                    self.assertEqual(old[files[1]].split(marker)[1].splitlines(),
                                     new[files[1]].split(marker)[1].splitlines())
                    self.assertEqual(old[files[2]], new[files[2]])
                else:
                    with self.assertRaises(OSError if mode == "interrupted" else ValueError):
                        run()
                    self.assertEqual(old, snapshot())

    def test_snapshot_published(self):
        self.staged_publish("success")

    def test_no_write_on_bad_template(self):
        self.staged_publish("broken")

    def test_rollback_on_interrupted_write(self):
        self.staged_publish("interrupted")


if __name__ == "__main__":
    unittest.main()
