from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

from scripts.refresh_stats import get_public_profile, summarize, render_stats, render_languages, refresh, write_cards

USER = "AkashDev04"
NOW = datetime(2026, 12, 18, tzinfo=timezone.utc)
PROFILE = {"login": USER, "followers": 7}

def repo(ident, name, language="TypeScript", private=False, fork=False, owner=USER, stars=0, forks=0, pushed="2026-12-01T00:00:00Z"):
    return {"id": ident, "name": name, "language": language, "private": private, "fork": fork,
            "owner": {"login": owner}, "stargazers_count": stars, "forks_count": forks, "pushed_at": pushed}

class TestRefresh(unittest.TestCase):
    def test_visibility_and_summary(self):
        records = [repo(1, USER), repo(2, "RoadSight", stars=3, forks=1),
                   repo(3, "Vaani-AI", "Python", stars=2, pushed="2025-01-01T00:00:00Z"),
                   repo(4, "Forked", fork=True, stars=8000),
                   repo(5, "PrivateName", private=True, stars=9000),
                   repo(6, "OtherOwner", owner="not-me"),
                   repo(7, "TextOnly", language=None)]
        def fetch(path):
            return records if "/repos?" in path else PROFILE
        profile, public = get_public_profile(USER, fetch)
        stats, languages = summarize(USER, profile, public, NOW)
        self.assertEqual(dict(stats), {"Public repositories": 5, "Original projects": 3,
            "Stars on projects": 5, "Forks of projects": 1, "Followers": 7, "Pushed in 90 days": 2})
        self.assertEqual(languages, Counter({"TypeScript": 1, "Python": 1}))
        self.assertNotIn("PrivateName", render_stats(stats))

    def test_pagination_and_deduplication(self):
        first = [repo(i, f"repo-{i}") for i in range(100)]
        calls = []
        def fetch(path):
            calls.append(path)
            if "page=1&" in path:
                return first
            if "page=2&" in path:
                return [first[99], repo(100, "last")]
            return PROFILE
        _, public = get_public_profile(USER, fetch)
        self.assertEqual(len(public), 101)
        self.assertEqual(len(calls), 3)

    def test_svg_escapes_labels(self):
        svg = render_languages(Counter({"C++": 5, "A & B <test>": 2}))
        self.assertIn("A &amp; B &lt;test&gt;", svg)
        self.assertEqual(ET.fromstring(svg).tag, "{http://www.w3.org/2000/svg}svg")

    def test_empty_languages(self):
        svg = render_languages(Counter())
        self.assertIn("No public projects", svg)
        ET.fromstring(svg)

    def test_other_languages_group(self):
        counts = Counter({f"Language {i}": 1 for i in range(8)})
        svg = render_languages(counts)
        self.assertIn("Other", svg)
        self.assertIn("3  •  38%", svg)
        ET.fromstring(svg)

    def test_failure_keeps_previous_cards(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory/"stats.svg").write_text("last valid stats")
            (directory/"languages.svg").write_text("last valid languages")
            def fetch(path):
                if "/repos?" in path:
                    raise RuntimeError("API unavailable")
                return PROFILE
            with self.assertRaises(RuntimeError):
                refresh(USER, directory, fetch, NOW)
            self.assertEqual((directory/"stats.svg").read_text(), "last valid stats")
            self.assertEqual((directory/"languages.svg").read_text(), "last valid languages")

    def test_successful_refresh(self):
        with tempfile.TemporaryDirectory() as tmp:
            def fetch(path):
                return [repo(1, "public")] if "/repos?" in path else PROFILE
            directory = Path(tmp)
            refresh(USER, directory, fetch, NOW)
            for name in ("stats.svg", "languages.svg"):
                ET.parse(directory/name)
            self.assertIn("Original projects: 1", (directory/"stats.svg").read_text())

    def test_unexpected_profile_rejected(self):
        with self.assertRaises(ValueError):
            get_public_profile(USER, lambda _: {"login": "incorrect", "followers": 1})

    def test_invalid_svg_keeps_existing_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory/"stats.svg").write_text("existing")
            with self.assertRaises(ET.ParseError):
                write_cards(directory, render_stats([("Public projects",1)]), "bad XML")
            self.assertEqual((directory/"stats.svg").read_text(), "existing")


if __name__ == "__main__":
    unittest.main()
