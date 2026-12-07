"""Exercise the released sample across the reader, print, and editable editions.

Run after `python editions.py build`. The PDF checks use Poppler's pdftotext
and pdfimages commands.
"""
import base64
from pathlib import Path
import posixpath
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest
from urllib.parse import unquote
from zipfile import ZipFile

from lxml import etree, html

from engine.metadata import load_edition
from engine.scholarly import prepare_scholarly


ROOT = Path(__file__).resolve().parents[1]
SLUG = "the-library-key"
SOURCE = ROOT / "editions" / SLUG
SITE = ROOT / "_site" / "editions" / SLUG
TEI = "http://www.tei-c.org/ns/1.0"
XML = "http://www.w3.org/XML/1998/namespace"
WORD = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
OPS = "http://www.idpf.org/2007/ops"
XHTML = "http://www.w3.org/1999/xhtml"


def normal(text):
    return " ".join(text.split())


def visible(element):
    return normal("".join(element.itertext()))


def run_poppler(tool, *args):
    return subprocess.run(
        [tool, *map(str, args)], capture_output=True, text=True, check=True
    ).stdout


class TEIValidationTests(unittest.TestCase):
    """Use the same manifest and source validation as the public CLI."""

    def reject_change(self, xpath, update):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp) / SLUG
            shutil.copytree(SOURCE, directory)
            source = directory / "source.xml"
            document = etree.parse(source)
            target = document.xpath(xpath, namespaces={"t": TEI})
            self.assertGreater(len(target), 0, xpath)
            update(target[0])
            document.write(source, encoding="utf-8", xml_declaration=True)
            with self.assertRaises(ValueError):
                load_edition(directory)

    def test_unknown_witness_is_reported(self):
        self.reject_change("//t:rdg", lambda el: el.set("wit", "#unlisted"))

    def test_ambiguous_choice_is_reported(self):
        self.reject_change("//t:choice/t:expan", lambda el: setattr(el, "tag", f"{{{TEI}}}sic"))

    def test_missing_local_image_and_escape_are_reported(self):
        for url in ("facsimiles/missing.png", "../outside.png", "https://example.org/leaf.png"):
            with self.subTest(url=url):
                self.reject_change("//t:surface/t:graphic", lambda el: el.set("url", url))

    def test_unknown_surface_pointer_is_reported(self):
        self.reject_change("//t:text//*[@facs]", lambda el: el.set("facs", "#unknown-surface"))

    def test_an_apparatus_inside_a_choice_is_reported(self):
        def add_locus(el):
            app = etree.SubElement(el, f"{{{TEI}}}app")
            etree.SubElement(app, f"{{{TEI}}}lem", wit="#A").text = "word"
            etree.SubElement(app, f"{{{TEI}}}rdg", wit="#B").text = "variant"

        self.reject_change("//t:choice/t:orig", add_locus)

    def test_alternative_preserves_its_source_form_and_group(self):
        source = etree.parse(SOURCE / "source.xml").getroot()
        rdg = source.find(f".//{{{TEI}}}rdg")
        app = rdg.getparent()
        group = etree.SubElement(app, f"{{{TEI}}}rdgGrp", n="Revised")
        group.append(rdg)
        rdg.text = None
        choice = etree.SubElement(rdg, f"{{{TEI}}}choice")
        etree.SubElement(choice, f"{{{TEI}}}sic").text = "oake box"
        etree.SubElement(choice, f"{{{TEI}}}corr").text = "oak box"
        prepared, evidence = prepare_scholarly(source)
        alternative = evidence.variants[0].readings[0]
        self.assertEqual(alternative.text, "oak box")
        self.assertEqual(alternative.original_text, "oake box")
        self.assertEqual(alternative.group, "Revised")
        note = prepared.xpath("//*[@xml:id=$id]", id=evidence.variants[0].note_id)[0]
        self.assertIn("oake box", visible(note))
        self.assertIn("Revised", visible(note))
        self.assertEqual(rdg[0].tag, f"{{{TEI}}}choice")


class CriticalEditionReleaseTests(unittest.TestCase):
    """Proofs against the two witness images and the four editorial decisions."""

    @classmethod
    def setUpClass(cls):
        if not SITE.is_dir():
            raise RuntimeError("Build the catalogue before running the release tests.")
        cls.xml = etree.parse(SOURCE / "source.xml")
        cls.assets = {}
        for surface in cls.xml.findall(f".//{{{TEI}}}surface"):
            graphic = surface.find(f"{{{TEI}}}graphic")
            cls.assets[graphic.get("url")] = (SOURCE / graphic.get("url")).read_bytes()

    def assert_has_evidence(self, text):
        for phrase in ("blue cup", "oak box", "red ribbon", "Thurs.", "Thursday", "shew", "show"):
            with self.subTest(reading=phrase):
                self.assertIn(phrase, normal(text))
        self.assertRegex(text.lower(), r"omission|omits?|omitted")

    def assert_apparatus_notes(self, notes):
        # The introduction also discusses all four loci. Match each reading to
        # its actual footnote, so editorial prose cannot mask lost evidence.
        expected = {
            "A1": ("blue cup", "oak box"),
            "A2": ("red ribbon", "omission"),
            "C1": ("Thurs.", "Thursday"),
            "C2": ("shew", "show"),
        }
        for label, readings in expected.items():
            with self.subTest(locus=label):
                matches = [normal(note) for note in notes if re.search(r"\b" + label + r"\b", note)]
                self.assertEqual(len(matches), 1, label)
                for reading in readings:
                    self.assertIn(reading, matches[0])
                if label.startswith("A"):
                    self.assertRegex(matches[0], r"\(A\)")
                    self.assertRegex(matches[0], r"\(B\)")

    def test_original_prose_sample_remains_available(self):
        original = SITE.parent / "reading-an-edition"
        page = html.parse(str(original / "reading.html"))
        self.assertIn("λόγος", page.xpath("string(//main)"))
        self.assertIn("Greek", (original / "edition.md").read_text())
        self.assertIn("λόγος", run_poppler("pdftotext", "-raw", original / "edition.pdf", "-"))
        for name in ("edition.docx", "edition.epub"):
            with ZipFile(original / name) as package:
                self.assertIsNone(package.testzip())

    def test_standalone_html_carries_text_and_both_images(self):
        page = html.parse(str(SITE / "reading.html"))
        self.assert_has_evidence(page.xpath("string(//main)"))
        notes = page.xpath("//dl[contains(concat(' ',normalize-space(@class),' '),' footnote ')]")
        self.assert_apparatus_notes([visible(note) for note in notes])
        images = page.xpath("//img[starts-with(@src,'data:image/') and normalize-space(@alt)]")
        embedded = {base64.b64decode(el.get("src").split(",", 1)[1]) for el in images}
        self.assertTrue(set(self.assets.values()) <= embedded)
        for surface in self.xml.findall(f".//{{{TEI}}}surface"):
            target = surface.get(f"{{{XML}}}id")
            self.assertTrue(page.xpath("//*[@id=$id]", id=target), target)
            self.assertTrue(page.xpath("//a[@href=$href]", href="#" + target), target)

    def test_word_has_native_notes_and_embedded_images(self):
        with ZipFile(SITE / "edition.docx") as package:
            document = etree.fromstring(package.read("word/document.xml"))
            notes = etree.fromstring(package.read("word/footnotes.xml"))
            calls = {el.get(f"{{{WORD}}}id") for el in document.iter(f"{{{WORD}}}footnoteReference")}
            texts = {
                el.get(f"{{{WORD}}}id"): visible(el) for el in notes.iter(f"{{{WORD}}}footnote")
            }
            self.assertGreaterEqual(len(calls), 4)
            self.assertTrue(calls <= texts.keys())
            evidence = [texts[item] for item in calls]
            self.assertTrue(any("blue cup" in note and "oak box" in note
                                and re.search(r"\bA\b", note) and re.search(r"\bB\b", note)
                                for note in evidence), evidence)
            self.assert_has_evidence(" ".join(evidence))
            self.assert_apparatus_notes(evidence)
            bookmarks = {e.get(f"{{{WORD}}}name") for e in document.iter(f"{{{WORD}}}bookmarkStart")}
            plate_links = [e for e in document.iter(f"{{{WORD}}}hyperlink") if visible(e).startswith("Plate ")]
            self.assertGreaterEqual(len(plate_links), len(self.assets))
            for link in plate_links:
                self.assertIn(link.get(f"{{{WORD}}}anchor"), bookmarks)
            images = {package.read(k) for k in package.namelist() if k.startswith("word/media/")}
            self.assertTrue(set(self.assets.values()) <= images)
            picture_alt = document.xpath("//*[local-name()='docPr' and normalize-space(@descr)]")
            self.assertGreaterEqual(len(picture_alt), len(self.assets))

    def test_pdf_has_searchable_readings_and_actual_plates(self):
        pdf = SITE / "edition.pdf"
        self.assert_has_evidence(run_poppler("pdftotext", "-raw", pdf, "-"))
        images = run_poppler("pdfimages", "-list", pdf)
        large_images = []
        for line in images.splitlines():
            row = line.split()
            if len(row) > 5 and row[0].isdigit() and row[2] == "image":
                if int(row[3]) >= 300 and int(row[4]) >= 300:
                    large_images.append(row)
        self.assertGreaterEqual(len(large_images), len(self.assets), images)

    def test_epub_spine_contains_notes_and_local_images(self):
        with ZipFile(SITE / "edition.epub") as epub:
            container = etree.fromstring(epub.read("META-INF/container.xml"))
            package_path = container.xpath("//*[local-name()='rootfile']/@full-path")[0]
            package = etree.fromstring(epub.read(package_path))
            items = {el.get("id"): el for el in package.xpath("//*[local-name()='manifest']/*")}
            paths = {}
            for ref in package.xpath("//*[local-name()='spine']/*/@idref"):
                p = posixpath.join(posixpath.dirname(package_path), items[ref].get("href"))
                paths[p] = etree.fromstring(epub.read(p))
            self.assert_has_evidence(" ".join(visible(section) for section in paths.values()))
            illustrated = set()
            evidence = []
            for path, section in paths.items():
                for el in section.iter(f"{{{XHTML}}}img"):
                    self.assertTrue(el.get("alt", "").strip(), path)
                    dst = posixpath.normpath(posixpath.join(posixpath.dirname(path), unquote(el.get("src"))))
                    illustrated.add(epub.read(dst))
                for el in section.iter(f"{{{XHTML}}}a"):
                    if visible(el).startswith("Plate ") and "#" in el.get("href", ""):
                        file, _, anchor = el.get("href").partition("#")
                        plate_path = posixpath.normpath(posixpath.join(posixpath.dirname(path), file)) if file else path
                        destination = paths[plate_path].xpath("//*[@id=$id]", id=unquote(anchor))
                        self.assertTrue(destination, el.get("href"))
                        self.assertTrue(list(destination[0].iter(f"{{{XHTML}}}img")), el.get("href"))
                    if "noteref" not in el.get(f"{{{OPS}}}type", "").split():
                        continue
                    file, _, anchor = el.get("href").partition("#")
                    target = posixpath.normpath(posixpath.join(posixpath.dirname(path), file)) if file else path
                    self.assertIn(target, paths)
                    note = paths[target].xpath("//*[@id=$id]", id=unquote(anchor))
                    self.assertTrue(note)
                    evidence.append(visible(note[0]))
            self.assert_apparatus_notes(evidence)
            self.assertTrue(set(self.assets.values()) <= illustrated)

    def test_markdown_and_source_travel_with_their_images(self):
        markdown = (SITE / "edition.md").read_text(encoding="utf-8")
        self.assert_has_evidence(markdown)
        notes = re.findall(r"^\[\^([^\]]+)\]:", markdown, flags=re.M)
        self.assertGreaterEqual(len(notes), 4)
        for ident in notes:
            self.assertGreaterEqual(markdown.count(f"[^{ident}]"), 2)
        definitions = re.findall(r"^\[\^[^\]]+\]:[^\n]*(?:\n[ \t]+[^\n]*)*", markdown, flags=re.M)
        self.assert_apparatus_notes(definitions)
        landing = html.parse(str(SITE / "index.html"))
        hrefs = set(landing.xpath("//a/@href"))
        for zip_name, names in (
            ("edition-markdown.zip", ("edition.md",)),
            ("edition-source.zip", ("source.xml", "edition.toml")),
        ):
            self.assertIn(zip_name, hrefs)
            with ZipFile(SITE / zip_name) as bundle:
                self.assertIsNone(bundle.testzip())
                for name in names:
                    expected = (SITE if name == "edition.md" else SOURCE) / name
                    self.assertEqual(bundle.read(name), expected.read_bytes())
                for name, content in self.assets.items():
                    self.assertEqual(bundle.read(name), content)
                    self.assertIn(name, markdown)
