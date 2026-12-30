"""Check the generated catalogue independently of client-side filtering."""
import filecmp
import unittest
from urllib.parse import urlsplit

from lxml import html

from editions import SITE, catalogue

PIEPER = "pieper-reconstruction"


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
            cover, = item.xpath('./div[@data-work]')
            slug = cover.get("data-work")
            self.assertIn("book", cover.classes)
            edition = publications.pop(slug)
            self.assertEqual(item.xpath("string(.//h2)"), edition["title"])
            self.assertIn(item.get("data-genre"), genres)
            self.assertIsNone(item.get("hidden"))
            base = f"editions/{slug}/"
            links = set(item.xpath(".//a/@href"))
            reader = "parallel.html" if (SITE / base / "parallel.html").is_file() else "reading.html"
            for filename in ("index.html", reader):
                self.assertIn(base + filename, links)
            if slug != PIEPER:
                self.assertIn(base + "edition.pdf", links)
                self.assertNotIn("illustrated", cover.classes)
                self.assertTrue(cover.xpath("./i"))
            if edition.get("original_title"):
                self.assertEqual(item.xpath('string(.//p[@class="original"])'), edition["original_title"])
        self.assertFalse(publications)

    def test_pieper_illustrated_edition(self):
        edition = SITE / "editions" / PIEPER
        version = next(entry["version"] for entry in catalogue() if entry["slug"] == PIEPER)
        pdf = edition / f"{PIEPER}-{version}.pdf"
        self.assertTrue(pdf.is_file(), pdf)
        self.assertTrue(filecmp.cmp(pdf, edition / "edition.pdf", shallow=False))
        covers = set()
        for path in (SITE / "index.html", SITE / "readers/index.html",
                     edition / "index.html", edition / "parallel.html"):
            with self.subTest(path=path):
                doc = page(path)
                if path.parent == edition:
                    scope = doc
                    if path.name == "index.html":
                        self.assertIn(pdf.name, doc.xpath("//a[@download]/@href"))
                else:
                    cover, = doc.xpath('//article/div[@data-work=$slug]', slug=PIEPER)
                    self.assertIn("illustrated", cover.classes)
                    link, = cover.xpath(".//a[.//img]")
                    self.assertEqual((path.parent / urlsplit(link.get("href")).path).resolve(), pdf)
                    src, = link.xpath(".//img/@src")
                    image = (path.parent / urlsplit(src).path).resolve()
                    self.assertTrue(image.is_file())
                    self.assertGreater(image.stat().st_size, 0)
                    covers.add(image)
                    scope = cover.getparent()
                targets = [(path.parent / urlsplit(url).path).resolve()
                           for url in scope.xpath(".//a/@href") if urlsplit(url).path.endswith(".pdf")]
                self.assertEqual(set(targets), {pdf})
                if path.name != "parallel.html":
                    self.assertGreaterEqual(len(targets), 2)
        self.assertEqual(len(covers), 1)

    def test_calov_reader_links_and_cloth_cover(self):
        calov, = page("readers/index.html").xpath('//article[@data-language="Latin"]')
        self.assertTrue(calov.xpath('./div[@class="book"]/i'))
        links = calov.xpath('.//div[@class="links"]/a/@href')
        base = "https://wls-calov.library-3f3.workers.dev/"
        self.assertEqual(links, [base, base + "v02/", base + "v03/"])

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
