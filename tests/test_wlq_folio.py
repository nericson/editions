"""Protect the Folio design's type, script handling and native scholarly outputs."""
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory
import unittest
from uuid import UUID
from zipfile import ZipFile

from docx import Document
from docx.oxml.ns import qn
from lxml import etree, html

from engine import folio
from engine.metadata import load_edition
from engine.render import TEI, render
from engine.site import ROOT, load_theme


class FolioTests(unittest.TestCase):
    def test_folio_critical_edition(self):
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / "article"
            copytree(ROOT / "editions" / "the-library-key", source)
            xml = etree.parse(source / "source.xml")
            p = etree.SubElement(xml.find(f".//{TEI}body/{TEI}div"), TEI + "p")
            for language, text in (("grc", "Ἐν ἀρχῇ"), ("he", "בְּרֵאשִׁית")):
                foreign = etree.SubElement(p, TEI + "foreign", {qn("xml:lang"): language})
                foreign.text, foreign.tail = text, " "
            xml.write(source / "source.xml", encoding="utf-8")
            edition = load_edition(source)
            output = Path(tmp) / "output"
            citation = "Quarterly, Vol. 12 (2026), 64–70."
            render(source / "source.xml", output, load_theme("wlq-folio"),
                   {**edition, "first_page": 64, "journal_citation": citation})

            reader = html.parse(output / "reading.html")
            self.assertEqual(reader.xpath('string(//header[@class="title"]/p[1])'), citation)
            self.assertEqual(reader.xpath('string(//*[@lang="he"])'), "בְּרֵאשִׁית")
            css = reader.xpath('string(//head/style)')
            self.assertIn("data:font/woff2;base64,", css)
            self.assertNotIn("url('fonts/", css)
            self.assertIn("SIL OPEN FONT LICENSE", css)
            self.assertTrue(reader.xpath('//img[starts-with(@src,"data:image/")]'))
            md = (output / "edition.md").read_text()
            self.assertIn(citation + "\n\n---\n\n", md)
            self.assertIn("Ἐν ἀρχῇ", md)
            self.assertIn("בְּרֵאשִׁית", md)
            self.assertRegex((output / "edition.pdf").read_bytes(), rb"/MediaBox\s*\[\s*0 0 432 648\s*\]")

            doc = Document(output / "edition.docx")
            section = doc.sections[0]
            self.assertEqual((section.left_margin.pt, section.right_margin.pt), (54, 44))
            self.assertEqual(section._sectPr.find(qn("w:pgNumType")).get(qn("w:start")), "64")
            self.assertEqual(str(doc.styles["Title"].font.color.rgb), folio.NAVY)
            self.assertTrue(any(p.style.name == "Folio Citation" and p.text == citation for p in doc.paragraphs))
            self.assertTrue(doc.element.xpath('//w:r[w:t="בְּרֵאשִׁית"]/w:rPr/w:rtl'))
            with ZipFile(output / "edition.docx") as z:
                table = etree.fromstring(z.read("word/fontTable.xml"))
                key = table.find(f'{qn("w:font")}[@{qn("w:name")}="Spectral"]/{qn("w:embedRegular")}')
                mask = UUID(key.get(qn("w:fontKey"))).bytes[::-1]
                data = z.read("word/fonts/Spectral-Regular.odttf")
                clear = bytes(b ^ mask[i % 16] for i, b in enumerate(data[:32])) + data[32:]
                self.assertEqual(clear, (folio.FONTS / "Spectral-Regular.ttf").read_bytes())
                self.assertIn("word/fonts/spectral-OFL.txt", z.namelist())

            with ZipFile(output / "edition.epub") as z:
                self.assertIn(citation, z.read("OEBPS/title.xhtml").decode())
                sheet = z.read("OEBPS/stylesheet.css").decode()
                self.assertIn("SIL OPEN FONT LICENSE", sheet)
                for path in folio.WEB_FONTS:
                    self.assertIn("fonts/" + path.name, sheet)
                    self.assertIn("fonts/" + path.name, z.read("OEBPS/content.opf").decode())
                    self.assertIn("OEBPS/fonts/" + path.name, z.namelist())
