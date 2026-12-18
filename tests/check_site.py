"""Offline validation for both GitHub Pages entry points."""

from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit
import unittest

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://zou-zhongyuan.github.io/"


class Page(HTMLParser):
    def __init__(self, name):
        super().__init__()
        self.ids = []
        self.links = []
        self.filters = set()
        self.categories = set()
        self.controls = []
        self.feed((ROOT / name).read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if tag == "a" and "href" in attrs:
            self.links.append(attrs["href"])
        if "data-filter" in attrs:
            self.filters.add(attrs["data-filter"])
        if "data-category" in attrs:
            self.categories.add(attrs["data-category"])
        for key in ("aria-controls", "aria-labelledby", "aria-describedby", "for"):
            self.controls.extend(attrs.get(key, "").split())


class SiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = {name: Page(name) for name in (
            "index.html", "projects.html", "labs/checkout/index.html", "labs/boundary/index.html"
        )}

    def test_unique_ids_and_control_targets(self):
        for name, page in self.pages.items():
            with self.subTest(page=name):
                self.assertEqual([key for key, n in Counter(page.ids).items() if n > 1], [])
                self.assertEqual(set(page.controls) - set(page.ids), set())

    def test_internal_links(self):
        for name, page in self.pages.items():
            for href in page.links:
                link = urlsplit(urljoin(SITE + name, href))
                if link.netloc != urlsplit(SITE).netloc or link.scheme != "https":
                    continue
                path = link.path.lstrip("/") or "index.html"
                if path.startswith("labs/"):
                    if path.endswith("/"):
                        path += "index.html"
                    if path.endswith(".json"):
                        self.assertTrue((ROOT / path).is_file(), path)
                        continue
                elif "/" in path:  # independent GitHub Pages projects
                    continue
                with self.subTest(page=name, href=href):
                    self.assertIn(path, self.pages)
                    if link.fragment:
                        self.assertIn(link.fragment, self.pages[path].ids)

    def test_studies_have_entry_points_and_old_anchors(self):
        for name in ("index.html", "projects.html"):
            for lab in ("checkout", "boundary"):
                self.assertIn(f"labs/{lab}/index.html", self.pages[name].links)
        home = self.pages["index.html"]
        for anchor in ("article-payment-acceptance", "article-bva-49-50-51",
                       "campus-checkout", "boundary-atlas"):
            self.assertIn(anchor, home.ids)

    def test_downloads_match_on_both_pages(self):
        def archives(page):
            return [url for url in page.links if "/releases/download/" in url]

        for name in ("index.html", "projects.html"):
            with self.subTest(page=name):
                self.assertIn(SITE + "Campus-Rush/", self.pages[name].links)
                self.assertIn(SITE + "AirTrackpad/#quickstart", self.pages[name].links)
        urls = archives(self.pages["index.html"])
        self.assertCountEqual(urls, archives(self.pages["projects.html"]))
        self.assertEqual(len(urls), len(set(urls)))
        by_repo = Counter()
        for url in urls:
            parsed = urlsplit(url)
            self.assertEqual((parsed.scheme, parsed.netloc), ("https", "github.com"))
            _, owner, repo, releases, download, tag, filename = parsed.path.split("/")
            self.assertEqual((owner, releases, download), ("Zou-Zhongyuan", "releases", "download"))
            self.assertRegex(tag, r"^v[0-9]+[.][0-9]+[.][0-9]+$")
            self.assertIn(tag, filename)
            self.assertTrue(filename.endswith(".dmg" if repo == "AirTrackpad" else ".zip"))
            by_repo[repo] += 1
        self.assertEqual(by_repo, {"AirTrackpad": 1, "Campus-Rush": 2, "preCoach": 1,
                                   "antigravity-doc-preview": 1, "antigravity-toolkit": 1})
        for platform in ("_macOS.zip", "_Windows_x64.zip"):
            self.assertTrue(any("/Campus-Rush/" in url and url.endswith(platform) for url in urls))

    def test_filters_and_public_repository_links(self):
        home = self.pages["index.html"]
        self.assertEqual(home.categories | {"all"}, home.filters)
        for name in ("index.html", "projects.html"):
            page = self.pages[name]
            for repo in ("AirTrackpad", "Campus-Rush", "preCoach", "antigravity-toolkit",
                         "antigravity-doc-preview", "campus-checkout-workflow"):
                with self.subTest(page=name, repo=repo):
                    self.assertIn("https://github.com/Zou-Zhongyuan/" + repo, page.links)


if __name__ == "__main__":
    unittest.main()
