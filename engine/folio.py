"""Typography and native Word furniture for the WLQ Folio design."""
import base64
from functools import lru_cache
from pathlib import Path
import re
from unicodedata import bidirectional
from uuid import uuid5, NAMESPACE_URL

from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_UNDERLINE
from docx.opc.constants import CONTENT_TYPE as CT, RELATIONSHIP_TYPE as RT
from docx.opc.packuri import PackURI
from docx.opc.part import Part
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor
from lxml import etree

FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts" / "folio"
WEB_FONTS = tuple(sorted(FONTS.glob("*.woff2")))
NAVY, INK, RED, FAWN = "002140", "273739", "830B0D", "A88B69"


@lru_cache
def font_css(standalone):
    def source(match):
        path = FONTS / match[1]
        url = "fonts/" + path.name
        if standalone:
            url = "data:font/woff2;base64," + base64.b64encode(path.read_bytes()).decode()
        return f"url('{url}')"

    css = re.sub(r"url\('([^']+)'\)", source, (FONTS / "folio.css").read_text())
    licenses = [path.read_text().replace("*/", "* /") for path in sorted(FONTS.glob("*-OFL.txt"))]
    return "".join(f"/* {notice} */\n" for notice in licenses) + css


def embed_fonts(doc):
    """Embed licensed, editable faces using the ECMA-376 font-table representation."""
    package = doc.part.package
    table = doc.part.part_related_by(RT.FONT_TABLE)
    root = etree.fromstring(table.blob)
    faces = {
        "Spectral": {"Regular": "Spectral-Regular.ttf", "Bold": "Spectral-Bold.ttf",
                     "Italic": "Spectral-Italic.ttf", "BoldItalic": "Spectral-BoldItalic.ttf"},
        "Source Sans 3": {"Regular": "SourceSans3-Regular.otf", "Bold": "SourceSans3-Semibold.otf"},
        "Spectral SemiBold": {"Regular": "Spectral-SemiBold.ttf"},
    }
    for family, files in faces.items():
        font = etree.SubElement(root, qn("w:font"), {qn("w:name"): family})
        for variant, name in files.items():
            key = uuid5(NAMESPACE_URL, "editions/wlq-folio/fonts/" + name)
            mask = key.bytes[::-1]
            data = bytearray((FONTS / name).read_bytes())
            for i in range(32):
                data[i] ^= mask[i % 16]
            part = Part(PackURI(f"/word/fonts/{Path(name).stem}.odttf"),
                        "application/vnd.openxmlformats-officedocument.obfuscatedFont", bytes(data), package)
            relation = table.relate_to(part, RT.FONT)
            etree.SubElement(font, qn("w:embed" + variant),
                             {qn("r:id"): relation, qn("w:fontKey"): "{" + str(key).upper() + "}"})
    for path in sorted(FONTS.glob("*-OFL.txt")):
        notice = Part(PackURI("/word/fonts/" + path.name), "text/plain", path.read_bytes(), package)
        table.relate_to(notice, "urn:editions:font-license")
    table._blob = etree.tostring(root, encoding="UTF-8", xml_declaration=True, standalone=True)
    doc.settings.element.insert_element_before(OxmlElement("w:embedTrueTypeFonts"), "w:defaultTabStop", "w:compat")


def word_geometry(section, doc):
    section.left_margin, section.right_margin = Pt(54), Pt(44)
    section.top_margin, section.bottom_margin = Pt(58), Pt(54)
    section.header_distance, section.footer_distance = Pt(30), Pt(27)
    doc.settings.element.insert_element_before(OxmlElement("w:mirrorMargins"), "w:compat")
    doc.settings.odd_and_even_pages_header_footer = True
    section.different_first_page_header_footer = True


def _type(style, face, size, color, leading):
    style.font.name, style.font.size = face, Pt(size)
    style.font.color.rgb = RGBColor.from_string(color)
    fonts = style.element.get_or_add_rPr().rFonts
    for attr in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
        fonts.attrib.pop(qn("w:" + attr), None)
    fmt = style.paragraph_format
    fmt.first_line_indent, fmt.line_spacing = Pt(0), Pt(leading)
    fmt.space_after, fmt.space_before = Pt(0), Pt(0)
    fmt.alignment = WD_ALIGN_PARAGRAPH.LEFT
    return fmt


def _border(ppr, side, color, size, space):
    border = OxmlElement("w:pBdr")
    line = OxmlElement("w:" + side)
    for key, value in (("val", "single"), ("sz", size), ("space", space), ("color", color)):
        line.set(qn("w:" + key), str(value))
    border.append(line)
    ppr.insert_element_before(border, "w:tabs", "w:spacing", "w:ind", "w:jc", "w:rPr")


def _opening_rule(title):
    rule = title.insert_paragraph_before()
    fmt = rule.paragraph_format
    fmt.first_line_indent, fmt.space_after, fmt.line_spacing = Pt(0), Pt(8), Pt(6)
    fmt.keep_with_next, fmt.alignment = True, WD_ALIGN_PARAGRAPH.LEFT
    for stop, color, weight in ((25, RED, WD_UNDERLINE.THICK), (334, FAWN, WD_UNDERLINE.SINGLE)):
        fmt.tab_stops.add_tab_stop(Pt(stop))
        run = rule.add_run("\t")
        run.font.size, run.font.underline = Pt(6), weight
        run._r.get_or_add_rPr().find(qn("w:u")).set(qn("w:color"), color)


def word_article(doc, section, credit, entry, citation):
    normal = doc.styles["Normal"]
    fmt = _type(normal, "Spectral", 11, INK, 14.75)
    fmt.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    fmt.first_line_indent, fmt.space_after = Pt(13), Pt(3)
    title = next(p for p in doc.paragraphs if p.style.name == "Title")
    size = 24 if len(title.text) > 92 else 26
    fmt = _type(title.style, "Spectral", size, NAVY, size + 3)
    title.style.font.bold, title.style.font.all_caps = False, False
    fmt.space_after = Pt(6)
    for border in list(title.style.element.iter(qn("w:pBdr"))):
        border.getparent().remove(border)
    _opening_rule(title)
    label = doc.styles.add_style("Folio Citation", WD_STYLE_TYPE.PARAGRAPH)
    fmt = _type(label, "Source Sans 3", 8, RED, 11)
    label.font.bold, fmt.keep_with_next, fmt.space_after = True, True, Pt(7)
    title.insert_paragraph_before(citation, style=label)
    if credit is not None:
        byline = doc.styles.add_style("Folio Byline", WD_STYLE_TYPE.PARAGRAPH)
        fmt = _type(byline, "Spectral", 11.5, INK, 15)
        byline.font.italic, fmt.space_after = True, Pt(19)
        credit.style = byline
    for level in range(1, 10):
        heading = doc.styles[f"Heading {level}"]
        size = 15 if level == 1 else 12 if level == 2 else 11
        fmt = _type(heading, "Spectral SemiBold", size, NAVY, size + 4)
        heading.font.bold, heading.font.italic = False, level > 2
        fmt.space_before, fmt.space_after = Pt(13), Pt(5)
    quote = doc.styles["Quote"]
    fmt = _type(quote, "Spectral", 10, INK, 14)
    quote.font.italic = False
    fmt.left_indent, fmt.right_indent = Pt(18), Pt(12)
    fmt.space_before, fmt.space_after = Pt(6), Pt(6)
    _border(quote.element.get_or_add_pPr(), "left", FAWN, 6, 7)
    _type(doc.styles["footnote text"], "Spectral", 8.75, INK, 11.75)
    previous = ""
    for p in doc.paragraphs:
        name = p.style.name
        if name == "Normal" and (previous in ("Title", "Folio Byline") or previous.startswith("Heading")):
            p.paragraph_format.first_line_indent = Pt(0)
        previous = name
    colophon = doc.paragraphs[-1]
    colophon.alignment = WD_ALIGN_PARAGRAPH.LEFT
    for run in colophon._p.iter(qn("w:r")):
        faces = run.get_or_add_rPr().get_or_add_rFonts()
        faces.set(qn("w:ascii"), "Source Sans 3")
        faces.set(qn("w:hAnsi"), "Source Sans 3")
    for name, size in (("Header", 8), ("Footer", 7.5)):
        style = doc.styles[name]
        fmt = _type(style, "Source Sans 3", size, INK, 10)
        fmt.tab_stops.clear_all()
    for header, even in ((section.header, False), (section.even_page_header, True)):
        p = header.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if even else WD_ALIGN_PARAGRAPH.LEFT
        p.add_run(entry["running_title"])
    _border(doc.styles["Footer"].element.get_or_add_pPr(), "top", FAWN, 4, 3)
    numbered = OxmlElement("w:pgNumType")
    numbered.set(qn("w:start"), str(entry["first_page"]))
    section._sectPr.insert_element_before(numbered, "w:cols", "w:formProt", "w:docGrid")
    for footer, even in ((section.footer, False), (section.even_page_footer, True),
                         (section.first_page_footer, entry["first_page"] % 2 == 0)):
        p = footer.paragraphs[0]
        p.paragraph_format.tab_stops.add_tab_stop(Pt(334), WD_TAB_ALIGNMENT.RIGHT)
        field = OxmlElement("w:fldSimple")
        field.set(qn("w:instr"), "PAGE")
        if even:
            p._p.append(field)
            p.add_run("\t" + citation)
        else:
            p.add_run(citation + "\t")
            p._p.append(field)
    _hebrew_runs(doc.element.body)
    for part in doc.part.package.parts:
        if part.content_type in (CT.WML_FOOTNOTES, CT.WML_ENDNOTES):
            notes = parse_xml(part.blob)
            if _hebrew_runs(notes):
                part._blob = etree.tostring(notes, encoding="UTF-8", xml_declaration=True, standalone=True)
    embed_fonts(doc)


def _hebrew_runs(root):
    # Word stores a run’s complex-script font, size and direction separately.
    # Apply them only to isolated Hebrew runs, preserving surrounding Latin text.
    changed = False
    for run in root.iter(qn("w:r")):
        value = "".join(run.itertext(qn("w:t")))
        if not re.search(r"[\u0590-\u05ff]", value):
            continue
        changed = True
        props = run.get_or_add_rPr()
        props.get_or_add_rFonts().set(qn("w:cs"), "Noto Serif Hebrew")
        if not any(bidirectional(char) == "L" for char in value):
            props.get_or_add_rtl().val = True
            lang = props.find(qn("w:lang"))
            if lang is None:
                lang = OxmlElement("w:lang")
                props.append(lang)
            lang.set(qn("w:bidi"), "he-IL")
    return changed
