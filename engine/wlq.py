"""WLQ article typography shared by the publication channels."""
import base64
from functools import lru_cache
from pathlib import Path

from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt
from opm.runtime.markdown_output_functions import MarkdownOutputFunctions
from opm.runtime.pm_runtime import inject_cached_footnotes, serialize

HERE = Path(__file__).resolve().parent
FONTS = HERE.parent / "assets" / "fonts"
FONT_FILES = tuple(sorted(FONTS.glob("texgyreschola-*.otf")))
TEI = "{http://www.tei-c.org/ns/1.0}"


def article_metadata(root, title):
    def words(node):
        return " ".join("".join(node.itertext()).split()) if node is not None else ""

    desc = root.find(f"{TEI}teiHeader/{TEI}fileDesc")
    running = words(desc.find(f'{TEI}titleStmt/{TEI}title[@type="short"]')) or title
    series = desc.find(f"{TEI}seriesStmt")
    if series is None or not words(series.find(TEI + "title")):
        return {"running_title": running, "citation": ""}
    citation = words(series.find(TEI + "title"))
    for unit, prefix in (("volume", "Vol."), ("issue", "No.")):
        scope = words(series.find(f'{TEI}biblScope[@unit="{unit}"]'))
        if scope:
            citation += f", {prefix} {scope}"
    date = words(desc.find(f"{TEI}publicationStmt/{TEI}date"))
    if date:
        citation += f" ({date})"
    return {"running_title": running, "citation": citation}


@lru_cache
def font_css(standalone):
    sheet = (FONTS / "schola.css").read_text(encoding="utf-8")
    for path in FONT_FILES:
        url = "fonts/" + path.name
        if standalone:
            url = "data:font/otf;base64," + base64.b64encode(path.read_bytes()).decode()
        sheet = sheet.replace(f"url('{path.name}')", f"url('{url}')")
    license_text = (FONTS / "GUST-FONT-LICENSE.txt").read_text(encoding="utf-8")
    return f"/* {license_text} */\n" + sheet


class ArticleMarkdown(MarkdownOutputFunctions):
    def block(self, config, node, cls, content):
        fragments = super().block(config, node, cls, content)
        if node.tag != TEI + "quote" or "block-quote" not in cls:
            return fragments
        quoted = self.finish(config, fragments)[0].strip()
        lines = ["> " + line if line else ">" for line in quoted.splitlines()]
        return ["\n\n" + "\n".join(lines) + "\n\n"]


def markdown(module, root):
    context = module.new_context(root, {"publication-heading-offset": "yes"}).derive(pmf=ArticleMarkdown())
    fragments = context.pmf.finish(context, module.apply(context, [root]))
    return serialize(inject_cached_footnotes(fragments, context))


def word_geometry(section, doc):
    section.left_margin, section.right_margin = Pt(58), Pt(48)
    section.top_margin, section.bottom_margin = Pt(56), Pt(60)
    section.header_distance, section.footer_distance = Pt(31), Pt(30)
    doc.settings.element.append(OxmlElement("w:mirrorMargins"))
    doc.settings.odd_and_even_pages_header_footer = True
    section.different_first_page_header_footer = True


def _folio(p):
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    p._p.append(field)


def word_article(doc, section, credit, entry, citation):
    normal = doc.styles["Normal"]
    fmt = normal.paragraph_format
    fmt.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    fmt.first_line_indent, fmt.space_after, fmt.line_spacing = Pt(18), Pt(3), Pt(12)
    title = doc.styles["Title"]
    title.font.size, title.font.all_caps = Pt(15), True
    tracking = OxmlElement("w:spacing")
    tracking.set(qn("w:val"), "5")
    title.element.get_or_add_rPr().append(tracking)
    title.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.line_spacing = Pt(16.5)
    title.paragraph_format.space_after = Pt(17)
    for border in list(title.element.iter(qn("w:pBdr"))):
        border.getparent().remove(border)
    if credit is not None:
        byline = doc.styles.add_style("WLQ Byline", WD_STYLE_TYPE.PARAGRAPH)
        byline.base_style = normal
        byline.font.italic = True
        byline.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        byline.paragraph_format.first_line_indent = Pt(0)
        byline.paragraph_format.space_after = Pt(26)
        credit.style = byline
    for level in range(1, 10):
        heading = doc.styles[f"Heading {level}"]
        heading.font.size = Pt(10)
        heading.font.bold = level == 1
        heading.font.italic = level > 1
        heading.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    quote = doc.styles["Quote"]
    quote.font.name, quote.font.size, quote.font.italic = normal.font.name, Pt(9), False
    quote.font.color.rgb = normal.font.color.rgb
    fmt = quote.paragraph_format
    fmt.left_indent, fmt.right_indent, fmt.first_line_indent = Pt(24), Pt(24), Pt(0)
    fmt.line_spacing, fmt.space_before, fmt.space_after = Pt(11), Pt(3), Pt(3)
    foot = doc.styles["footnote text"]
    foot.font.size = Pt(8)
    foot.paragraph_format.line_spacing = Pt(10)
    foot.paragraph_format.first_line_indent = Pt(0)
    # The first prose paragraph after a title or subhead starts flush.
    previous = None
    for para in doc.paragraphs:
        if para.style.name == "Normal" and (previous == "WLQ Byline" or (previous or "").startswith("Heading")):
            para.paragraph_format.first_line_indent = Pt(0)
        previous = para.style.name

    for name, size in (("Header", 10), ("Footer", 7)):
        style = doc.styles[name]
        style.font.name, style.font.size = normal.font.name, Pt(size)
        style.paragraph_format.tab_stops.clear_all()
        style.paragraph_format.first_line_indent = Pt(0)
        style.paragraph_format.space_after = Pt(0)
        style.paragraph_format.line_spacing = Pt(10)
    for header, even in ((section.header, False), (section.even_page_header, True)):
        p = header.paragraphs[0]
        p.paragraph_format.tab_stops.add_tab_stop(Pt(326), WD_TAB_ALIGNMENT.RIGHT)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        if even:
            _folio(p)
            label = p.add_run("\t" + entry["running_title"])
        else:
            label = p.add_run(entry["running_title"] + "\t")
            _folio(p)
        label.font.small_caps, label.font.size = True, Pt(8)
    start = section._sectPr
    numbered = OxmlElement("w:pgNumType")
    numbered.set(qn("w:start"), str(entry["first_page"]))
    start.insert_element_before(numbered, "w:cols", "w:formProt", "w:docGrid")
    first_even = entry["first_page"] % 2 == 0
    p = section.first_page_header.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT if first_even else WD_ALIGN_PARAGRAPH.RIGHT
    _folio(p)
    for footer, even in ((section.footer, False), (section.even_page_footer, True),
                         (section.first_page_footer, first_even)):
        p = footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if even else WD_ALIGN_PARAGRAPH.LEFT
        p.add_run(citation)
