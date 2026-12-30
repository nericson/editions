"""Check the generated catalogue independently of client-side filtering."""
import unittest

from lxml import html

from editions import SITE, catalogue


def page(path):
    return html.parse(str(SITE / path), parser=html.HTMLParser(encoding="utf-8"))


class CatalogueTests(unittest.TestCase):
    def test_publications_and_links(self):
        home = page("index.html")
        publications = {entry["slug"]: entry for entry in catalogue() if entry["publish"]}
        articles = home.xpath("//main/article")
        self.assertEqual(len(articles), len(publications))
        genres = home.xpath('//select[@name="genre"]/option/@value')
        for item in articles:
            slug = item.xpath('./div[@class="book"]/@data-work')[0]
            edition = publications.pop(slug)
            self.assertEqual(item.xpath("string(.//h2)"), edition["title"])
            self.assertIn(item.get("data-genre"), genres)
            self.assertIsNone(item.get("hidden"))
            base = f"editions/{slug}/"
            links = set(item.xpath(".//a/@href"))
            reader = "parallel.html" if (SITE / base / "parallel.html").is_file() else "reading.html"
            for filename in ("index.html", "edition.pdf", reader):
                self.assertIn(base + filename, links)
            if edition.get("original_title"):
                self.assertEqual(item.xpath('string(.//p[@class="original"])'), edition["original_title"])
        self.assertFalse(publications)

    def test_shared_design(self):
        home = page("index.html")
        readers = page("readers/index.html")
        self.assertIn("readers/index.html", home.xpath("//nav/a/@href"))
        self.assertIn("../index.html", readers.xpath("//nav/a/@href"))
        for path in [SITE / "index.html", SITE / "readers/index.html", *SITE.glob("editions/*/index.html")]:
            styles = page(path).xpath('//link[@rel="stylesheet"]/@href')
            files = {(path.parent / url.split("?")[0]).resolve() for url in styles}
            self.assertIn(SITE / "assets/site.css", files)
            self.assertIn(SITE / "assets/fonts/folio/folio.css", files)
