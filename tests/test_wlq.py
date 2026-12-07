"""Regression checks for the Quarterly's cross-format article style."""
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from docx import Document
from docx.oxml.ns import qn
from lxml import etree

from engine.metadata import load_edition
from engine.render import TEI, render
from engine.site import ROOT, load_theme


class JournalArticleTests(unittest.TestCase):
    def test_trade_trim_citation_and_quotations(self):
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / "article"
            copytree(ROOT / "editions" / "reading-an-edition", source)
            xml = etree.parse(source / "source.xml")
            division = xml.find(f".//{TEI}body/{TEI}div")
            quote = etree.SubElement(division, TEI + "quote")
            etree.SubElement(quote, TEI + "p").text = "From the first leaf."
            etree.SubElement(quote, TEI + "p").text = "From the second leaf."
            xml.write(source / "source.xml", encoding="utf-8")
            entry = load_edition(source)
            citation = "Quarterly, Vol. 1, No. 1 (Winter 2026)"
            out = Path(tmp) / "output"
            render(source / "source.xml", out, load_theme("wlq"),
                   {**entry, "journal_citation": citation, "first_page": 64})
            doc = Document(out / "edition.docx")
            section = doc.sections[0]
            self.assertEqual((section.page_width.pt, section.page_height.pt), (432, 648))
            self.assertEqual(section._sectPr.find(qn("w:pgNumType")).get(qn("w:start")), "64")
            self.assertIn(citation, section.first_page_footer.paragraphs[0].text)
            self.assertEqual([p.text for p in doc.paragraphs if p.style.name == "Quote"],
                             ["From the first leaf.", "From the second leaf."])
            md = (out / "edition.md").read_text()
            self.assertIn("> From the first leaf.\n>\n> From the second leaf.", md)
            self.assertIn(citation, md)
            reader = (out / "reading.html").read_text()
            self.assertIn("data:font/otf;base64,", reader)
            self.assertIn(citation, reader)
            self.assertRegex((out / "edition.pdf").read_bytes(), rb"/MediaBox\s*\[\s*0 0 432 648\s*\]")
            with ZipFile(out / "edition.epub") as z:
                self.assertIn(citation, z.read("OEBPS/title.xhtml").decode())
                for face in ("regular", "italic", "bold", "bolditalic"):
                    url = f"fonts/texgyreschola-{face}.otf"
                    self.assertIn(url.encode(), z.read("OEBPS/content.opf"))
                    self.assertIn(url.encode(), z.read("OEBPS/stylesheet.css"))
                    self.assertIn("OEBPS/" + url, z.namelist())
