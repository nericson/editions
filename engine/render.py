"""Produce the five publication renditions through OPM's TEI channels."""
from __future__ import annotations

import base64
import json
from functools import lru_cache
from html import escape
from io import BytesIO
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from uuid import NAMESPACE_URL, uuid5
from zipfile import ZIP_DEFLATED, ZipFile

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from lxml import etree, html
from opm.config import ChunkingConfig
from opm.epub import build_epub, EpubMetadata
from opm.project import Project
from opm.transform import transform_node
import typst

from . import folio, wlq
from .critical_reader import enhance_reader
from .facsimile import (copy_facsimiles, embed_facsimiles, finish_pdf_facsimiles,
                        finish_word_facsimiles, project_facsimiles, read_facsimiles)
from .metadata import load_edition
from .scholarly import prepare_scholarly

ENGINE = Path(__file__).resolve().parent
FONTS = ENGINE.parent / "assets" / "fonts"
ODD = ENGINE / "edition.odd"
TEI = "{http://www.tei-c.org/ns/1.0}"
WEB_FONTS = {"Merriweather": "merriweather", "Raleway": "raleway"}


@lru_cache(maxsize=1)
def _project():
    return Project(root=ENGINE)


def _text(node):
    return " ".join("".join(node.itertext()).split()) if node is not None else ""


def _metadata(root, entry):
    desc = root.find(f"{TEI}teiHeader/{TEI}fileDesc")
    identifier = _text(desc.find(f"{TEI}publicationStmt/{TEI}idno"))
    urn = identifier or uuid5(NAMESPACE_URL, "editions/" + entry["slug"] + "/" + entry["version"]).urn
    return EpubMetadata(title=entry["title"], creator=entry["author"],
                        language=entry["language"], urn=urn)


def _imprint(entry):
    return " · ".join((entry["publisher"], entry["date"], "Version " + entry["version"]))


def _font_sources(face):
    """Return bundled normal/italic subsets in a stable order."""
    slug = WEB_FONTS[face]
    return sorted(FONTS.glob(f"{slug}-*latin.woff2"))


@lru_cache
def _face_css(face):
    licence = (FONTS / f"{WEB_FONTS[face]}-OFL.txt").read_text().replace("*/", "* /")
    rules = [f"/* {licence} */"]
    for path in _font_sources(face):
        src = base64.b64encode(path.read_bytes()).decode()
        style = "italic" if "-italic-" in path.name else "normal"
        rules.append(f"@font-face {{ font-family:'{face}'; font-style:{style}; font-weight:300 800; "
                     f"src:url(data:font/woff2;base64,{src}) format('woff2') }}")
    return "\n".join(rules)


def _font_css(theme):
    return "\n".join(_face_css(face) for face in dict.fromkeys((theme["body_font"], theme["heading_font"]))
                     if face in WEB_FONTS)


def _type_css(t):
    indent = "1.4em" if t["paragraph_style"] == "indented" else "0"
    spacing = ".2em" if t["paragraph_style"] == "indented" else ".8em"
    return f"""
body {{ font-family: '{t['body_font']}', {t['body_fallback']}; line-height:{t['line_height']}; }}
h1,h2,h3,h4,h5,h6 {{ font-family:'{t['heading_font']}', {t['heading_fallback']};
  font-weight:{t['heading_weight']}; line-height:1.18; color:{t['heading_color']}; }}
a {{ color:{t['accent']}; text-decoration: underline; }}
.tei-p {{ margin-block:0 {spacing}; }}
.tei-p + .tei-p {{ text-indent:{indent}; }}
.italic {{ font-style:italic; }} .bold {{ font-weight:bold; }}
"""


def _reader(module, root, metadata, entry, theme, plates):
    # OPM's body fragment also includes its collected footnotes and return links.
    text_node = root.find(f"{TEI}text")
    fragment = transform_node(module, text_node, apply_template=False,
                              parameters={"publication-heading-offset": "yes"})
    content = html.document_fromstring(fragment).find("body")
    if theme["id"] == "wlq":
        opening = content.xpath('(.//div[contains(concat(" ", @class, " "), " tei-body ")]//p[contains(concat(" ", @class, " "), " tei-p ")])[1]')
        if opening:
            opening[0].set("class", opening[0].get("class", "") + " wlq-opening")
    embed_facsimiles(content, plates)
    notes = content.xpath('.//dl[contains(concat(" ",normalize-space(@class)," "), " footnote ")]')
    if notes:
        label = etree.Element("h2")
        label.text = "Notes"
        notes[0].addprevious(label)
    body = "".join(html.tostring(child, encoding="unicode") for child in content)
    t = theme
    css = (f":root {{ --ink:{t['ink']}; --accent:{t['accent']}; --paper:{t['paper']}; "
           f"--rule:{t['rule']}; --measure:{t['measure_ch']}ch; "
           f"--heading:'{t['heading_font']}',{t['heading_fallback']}; }}\n"
           f"main {{font-size: max(1.05rem, {t['body_pt'] / 10:.2f}rem);}}\n"
           + _font_css(t) + module.ODD_GENERATED_CSS + _type_css(t) + (ENGINE / "read.css").read_text())
    if t["id"] == "wlq":
        css += wlq.font_css(standalone=True) + (ENGINE / "wlq.css").read_text()
    citation_line = ""
    if t["id"] == "wlq-folio":
        css += folio.font_css(standalone=True) + (ENGINE / "folio.css").read_text()
        citation = escape(entry["journal_citation"] or _imprint(entry))
        citation_line = f'<p class="folio-citation">{citation}</p>'
    byline = escape(metadata.creator)
    rights = escape(entry["rights"])
    if entry["rights_url"]:
        rights = f'<a href="{escape(entry["rights_url"], quote=True)}">{rights}</a>'
    imprint = escape(_imprint(entry))
    if entry.get("journal_citation"):
        imprint = escape(entry["journal_citation"]) + "<br>" + imprint
    logo = ""
    if entry.get("_logo_path"):
        src = base64.b64encode(entry["_logo_path"].read_bytes()).decode()
        alt = escape(entry["logo_alt"], quote=True)
        logo = f'<img class="publisher-logo" alt="{alt}" src="data:image/png;base64,{src}">'
    title = escape(metadata.title)
    return f"""<!doctype html>
<html lang="{escape(metadata.language, quote=True)}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>
<style>{css}</style></head><body>
<a href="#publication-text" class="skip">Skip to text</a>
<nav aria-label="Publication"><div class="shell"><a href="index.html">Edition details and downloads</a></div></nav>
<main class="shell" id="publication-text"><header class="title">{citation_line}<h1>{title}</h1><p>{byline}</p></header>
{body}
<footer class="colophon">{logo}<p>{imprint}<br>{rights}</p></footer>
</main></body></html>
"""


def _style_font(style, face, size, color):
    style.font.name = face
    style.font.size = Pt(size)
    style.font.color.rgb = RGBColor.from_string(color.lstrip("#"))
    fonts = style.element.get_or_add_rPr().rFonts
    for attr in ("asciiTheme", "hAnsiTheme", "cstheme", "eastAsiaTheme"):
        fonts.attrib.pop(qn("w:" + attr), None)


def _word_bookmarks(doc):
    # OPM emits an empty paragraph containing each point bookmark. Attach it
    # to the following paragraph so a section anchor adds no white space.
    aliases = {}
    for i, start in enumerate(doc.element.body.iter(qn("w:bookmarkStart")), 1):
        paragraph = start.getparent()
        end = start.getnext()
        if end is None or end.tag != qn("w:bookmarkEnd"):
            continue
        name = start.get(qn("w:name"))
        alias = "ed_" + uuid5(NAMESPACE_URL, name).hex
        aliases[name] = alias
        start.set(qn("w:name"), alias)
        start.set(qn("w:id"), str(i))
        end.set(qn("w:id"), str(i))
    for paragraph in list(doc.element.body.iter(qn("w:p"))):
        next_p = paragraph.getnext()
        if next_p is None or next_p.tag != qn("w:p"):
            continue
        contents = [child for child in paragraph if child.tag != qn("w:pPr")]
        if contents and all(child.tag in (qn("w:bookmarkStart"), qn("w:bookmarkEnd")) for child in contents):
            offset = int(next_p.find(qn("w:pPr")) is not None)
            for child in reversed(contents):
                next_p.insert(offset, child)
            paragraph.getparent().remove(paragraph)
    for link in doc.element.body.iter(qn("w:hyperlink")):
        target = link.get(qn("w:anchor"))
        if target in aliases:
            link.set(qn("w:anchor"), aliases[target])


def _word(data, output, metadata, entry, t, plates):
    doc = Document(BytesIO(data))
    doc.core_properties.title = metadata.title[:255]
    doc.core_properties.author = metadata.creator[:255]
    _word_bookmarks(doc)
    section = doc.sections[0]
    width, height = {"letter": (8.5, 11), "a5": (5.83, 8.27), "trade-6x9": (6, 9)}[t["page_size"]]
    section.page_width, section.page_height = Inches(width), Inches(height)
    margin = Inches(t["margin_in"])
    section.left_margin = section.right_margin = section.top_margin = section.bottom_margin = margin
    if t["id"] == "wlq":
        wlq.word_geometry(section, doc)
    elif t["id"] == "wlq-folio":
        folio.word_geometry(section, doc)
    finish_word_facsimiles(doc, plates)
    normal = doc.styles["Normal"]
    _style_font(normal, t["body_font"], t["body_pt"], t["ink"])
    normal.paragraph_format.line_spacing = t["line_height"]
    indented = t["paragraph_style"] == "indented"
    normal.paragraph_format.first_line_indent = Inches(.20) if indented else Pt(0)
    normal.paragraph_format.space_after = Pt(2 if indented else 6)
    for name, size in [("Title", 28), *((f"Heading {i}", max(11, 18 - 2 * i)) for i in range(1, 10))]:
        style = doc.styles[name]
        _style_font(style, t["heading_font"], size, t["heading_color"])
        style.font.bold = t["heading_weight"] >= 600
        style.paragraph_format.first_line_indent = Pt(0)
        style.paragraph_format.keep_with_next = True
    for rule in doc.styles["Title"].element.iter(qn("w:bottom")):
        rule.attrib.pop(qn("w:themeColor"), None)
        rule.set(qn("w:color"), t["rule"].lstrip("#"))
    _style_font(doc.styles["footnote text"], t["body_font"], 9.5, t["ink"])
    if "Hyperlink" in doc.styles:
        doc.styles["Hyperlink"].font.color.rgb = RGBColor.from_string(t["accent"].lstrip("#"))
        doc.styles["Hyperlink"].font.underline = True
    marker = doc.paragraphs[0] if doc.paragraphs else doc.add_paragraph()
    marker.insert_paragraph_before(metadata.title, style="Title")
    byline = metadata.creator
    credit = None
    if byline:
        credit = marker.insert_paragraph_before(byline)
        credit.paragraph_format.keep_with_next = True
        credit.paragraph_format.first_line_indent = Pt(0)
    if entry.get("_logo_path"):
        shape = doc.add_picture(str(entry["_logo_path"]), width=Inches(1.65))
        if shape.height > Inches(.70):
            shape.width = round(shape.width * Inches(.70) / shape.height)
            shape.height = Inches(.70)
        shape._inline.docPr.set("descr", entry["logo_alt"])
    colophon = doc.add_paragraph()
    colophon.paragraph_format.space_before = Pt(12)
    colophon.paragraph_format.first_line_indent = Pt(0)
    colophon.add_run(_imprint(entry) + "\n").font.size = Pt(9.5)
    rights_run = colophon.add_run(entry["rights"])
    rights_run.font.size = Pt(9.5)
    if entry["rights_url"]:
        link = OxmlElement("w:hyperlink")
        target = doc.part.relate_to(entry["rights_url"], RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
        link.set(qn("r:id"), target)
        rights_run.style = "Hyperlink"
        link.append(rights_run._r)
        colophon._p.append(link)
    doc.core_properties.language = entry["language"]
    doc.core_properties.version = entry["version"][:255]
    if t["id"] == "wlq":
        wlq.word_article(doc, section, credit, entry, entry["journal_citation"] or _imprint(entry))
    elif t["id"] == "wlq-folio":
        folio.word_article(doc, section, credit, entry, entry["journal_citation"] or _imprint(entry))
    else:
        footer = section.footer.paragraphs[0]
        footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
        field = OxmlElement("w:fldSimple")
        field.set(qn("w:instr"), "PAGE")
        footer._p.append(field)
    doc.save(output)


@lru_cache
def _static_fonts(face):
    """Instantiate the web fonts at print weights with the original internal names."""
    result = []
    for path in _font_sources(face):
        for weight in (400, 700):
            with TTFont(path) as font:
                instance = instantiateVariableFont(font, {"wght": weight}, inplace=True)
                instance.flavor = None
                buffer = BytesIO()
                instance.save(buffer)
                result.append((path.stem + f"-{weight}.ttf", buffer.getvalue()))
    return result


def _pdf_fonts(directory, theme):
    faces = {}
    for role in ("body_font", "heading_font"):
        face = theme[role]
        # In the Google Fonts optical-size subset, this is the family Typst
        # discovers for both the upright and italic Merriweather instances.
        faces[role] = "Merriweather Light 18pt" if face == "Merriweather" else face
        if face in WEB_FONTS:
            for name, sfnt in _static_fonts(face):
                (directory / name).write_bytes(sfnt)
    return faces


def _octavo_notes(header):
    """Encode print front matter as inert data, with inline italics, notes and source links."""
    def parts(node):
        chunks = [node.text] if node.text else []
        for child in node:
            kind = etree.QName(child).localname
            target = child.get("target", "")
            if kind not in ("hi", "ref", "note") or (kind == "ref" and not target.startswith("https://")):
                raise ValueError("Unsupported front matter element or link")
            chunks.append(dict(kind=kind, body=parts(child), target=target))
            if child.tail:
                chunks.append(child.tail)
        return chunks

    return json.dumps([dict(kind=p.get("type"), title=p.get("n", ""), body=parts(p))
                       for p in header.findall(f".//{TEI}editorialDecl/{TEI}p")
                       if p.get("type") in ("history", "print", "art")], ensure_ascii=False)


def _pdf(module, root, output, meta, entry, theme, plates):
    parameters = {"wlq-folio": "yes"} if theme["id"] == "wlq-folio" else {}
    if theme["id"] == "scholarly-octavo":
        parameters["octavo"] = "yes"
    content = transform_node(module, root, apply_template=False, parameters=parameters)
    if parameters.get("octavo"):
        # Some XML transformations collapse whitespace. Keep ellipses and short
        # Scripture references on one line without changing the reading text.
        content = re.sub(r"(?<=\S)\s+\.\s+\.\s+\.", "\u00a0.\u00a0.\u00a0.", content)
        content = re.sub(r"\b(?:[123] )?(?:Kgs|Rom|Ps|Gal|Jer|Heb|Isa|Matt|Rev|Tim|Cor|Ezek|Pet|Sam|"
                         r"Phil|Jas|Lev|Eph|Deut|Col|John|Acts|Luke|Mark|Job) \d+(?::\d+(?:–\d+)?)?(?: ET\b)?",
                         lambda m: m[0].replace(" ", "\u00a0"), content)
    # OPM emits a newline after a point anchor. At an inline apparatus locus that
    # would insert a visible space even within a word. Terminate the expression.
    content = re.sub(r'(#metadata\(none\)#label\("[^"]+"\))\n', r"\1;", content)
    with TemporaryDirectory() as tmp:
        content = finish_pdf_facsimiles(content, plates, Path(tmp))
        fonts = _pdf_fonts(Path(tmp), theme)
        logo = entry.get("_logo_path")
        if logo:
            (Path(tmp) / "publisher.png").write_bytes(logo.read_bytes())
        settings = {**fonts, "logo": "publisher.png" if logo else "", "logo_alt": entry.get("logo_alt", ""), "paper": "us-letter" if theme["page_size"] == "letter" else "a5",
                    "margin": str(theme["margin_in"]), "weight": str(theme["heading_weight"]),
                    "indent": str(theme["paragraph_style"] == "indented").lower(),
                    "lang": meta.language.split("-")[0], "imprint": _imprint(entry),
                    "rights": entry["rights"], "rights_url": entry["rights_url"],
                    "title": meta.title, "author": meta.creator}
        settings["trim"] = theme["page_size"]
        for key in ("body_pt", "line_height", "ink", "accent", "rule", "heading_color"):
            settings[key] = str(theme[key])
        layout = "book-title.typ"
        if theme["id"] == "scholarly-octavo":
            layout = "octavo.typ"
            settings["octavo"] = "yes"
            hdr = root.find(f"{TEI}teiHeader")
            cover = entry.get("_cover_path")
            if cover:
                (Path(tmp) / "cover.jpg").write_bytes(cover.read_bytes())
            settings.update(
                cover="cover.jpg" if cover else "",
                cover_alt=_text(hdr.find(f".//{TEI}editorialDecl/{TEI}p[@type='cover']")),
                cover_lines="\n".join(_text(s) for s in hdr.findall(f".//{TEI}title[@type='cover']/{TEI}seg")),
                subtitle=_text(hdr.find(f".//{TEI}title[@type='sub']")),
                original=_text(hdr.find(f".//{TEI}title[@type='original']")),
                year=entry["date"][:4], publisher=entry["publisher"],
                role=_text(hdr.find(f".//{TEI}respStmt/{TEI}resp")),
                translator=_text(hdr.find(f".//{TEI}respStmt/{TEI}name")),
                front=_octavo_notes(hdr),
            )
        font_paths = [tmp]
        if theme["id"] in ("wlq", "wlq-folio"):
            layout = "wlq.typ" if theme["id"] == "wlq" else "folio.typ"
            font_paths.append(str(FONTS if theme["id"] == "wlq" else folio.FONTS))
            settings.update(running_title=entry["running_title"], first_page=str(entry["first_page"]),
                            citation=entry["journal_citation"] or _imprint(entry))
            if theme["id"] == "wlq-folio":
                content += "\n#folio-colophon()\n"
            else:
                content += """
#block(above: 12pt)[
  #set text(size: 8pt)
  #set par(first-line-indent: 0pt)
  #cfg.imprint #linebreak()
  #if cfg.rights_url == "" { cfg.rights } else { link(cfg.rights_url, cfg.rights) }
  #if cfg.logo != "" [#linebreak()#box(width: 1.65in, height: .55in)[#image(cfg.logo, width: 100%, height: 100%, fit: "contain", alt: cfg.logo_alt)]]
]
"""
        base = (ENGINE / "book.typ").read_text()
        book = "\n".join((base, (ENGINE / layout).read_text(),
                          module.ODD_GENERATED_TYPST, content))
        script = Path(tmp) / "edition.typ"
        script.write_text(book, encoding="utf-8")
        typst.compile(script, output=output, root=tmp, sys_inputs=settings, font_paths=font_paths)


def _epub_finish(data, meta, entry, plates, journal=None):
    """Supply edition fields and preserve plate descriptions in the packaged XHTML."""
    opf = "{http://www.idpf.org/2007/opf}"
    dc = "{http://purl.org/dc/elements/1.1/}"
    xhtml = "{http://www.w3.org/1999/xhtml}"
    result = BytesIO()
    fonts = {"wlq": wlq.FONT_FILES, "wlq-folio": folio.WEB_FONTS}.get(journal, ())
    descriptions = {plate.id: plate.alt for plate in plates}
    with ZipFile(BytesIO(data)) as src, ZipFile(result, "w") as dst:
        for item in src.infolist():
            payload = src.read(item)
            if item.filename == "OEBPS/content.opf":
                doc = etree.fromstring(payload)
                if entry.get("_logo_path"):
                    etree.SubElement(doc.find(opf + "manifest"), opf + "item", id="edition-publisher-logo",
                                     href="assets/publisher.png", attrib={"media-type": "image/png"})
                for path in fonts:
                    etree.SubElement(doc.find(opf + "manifest"), opf + "item", id=path.stem,
                                     href="fonts/" + path.name, attrib={"media-type": "font/" + path.suffix[1:]})
                md = doc.find(opf + "metadata")
                for key in ("publisher", "date", "rights"):
                    etree.SubElement(md, dc + key).text = entry[key]
                payload = etree.tostring(doc, encoding="utf-8", xml_declaration=True)
            elif item.filename == "OEBPS/title.xhtml":
                doc = etree.fromstring(payload)
                body = doc.find(xhtml + "body")
                body.clear()
                if journal == "wlq-folio":
                    label = etree.SubElement(body, xhtml + "p", {"class": "folio-citation"})
                    label.text = entry["journal_citation"] or _imprint(entry)
                etree.SubElement(body, xhtml + "h1").text = meta.title
                credit = etree.SubElement(body, xhtml + "p")
                credit.text = meta.creator
                if journal:
                    body.set("class", "wlq-title")
                    credit.set("class", "wlq-byline")
                    if journal == "wlq" and entry["journal_citation"]:
                        etree.SubElement(body, xhtml + "p").text = entry["journal_citation"]
                etree.SubElement(body, xhtml + "p").text = _imprint(entry)
                rights = etree.SubElement(body, xhtml + "p")
                if entry["rights_url"]:
                    rights = etree.SubElement(rights, xhtml + "a", href=entry["rights_url"])
                rights.text = entry["rights"]
                if entry.get("_logo_path"):
                    etree.SubElement(body, xhtml + "img", src="assets/publisher.png", alt=entry["logo_alt"],
                                     style="max-width: 40%; max-height: 4em; height: auto; width: auto")
                payload = etree.tostring(doc, encoding="utf-8", xml_declaration=True)
            elif descriptions and item.filename.endswith(".xhtml"):
                doc = etree.fromstring(payload)
                for image in doc.iter(xhtml + "img"):
                    # Two surfaces can use the same image with different descriptions.
                    for section in image.iterancestors():
                        if section.get("id") in descriptions:
                            image.set("alt", descriptions[section.get("id")])
                            break
                payload = etree.tostring(doc, encoding="utf-8", xml_declaration=True)
            dst.writestr(item, payload)
        for path in fonts:
            dst.write(path, "OEBPS/fonts/" + path.name, compress_type=ZIP_DEFLATED)
        if entry.get("_logo_path"):
            dst.writestr("OEBPS/assets/publisher.png", entry["_logo_path"].read_bytes(), compress_type=ZIP_DEFLATED)
    return result.getvalue()


def render(source: Path, output: Path, theme: dict, entry: dict | None = None):
    """Render an edition validated against the publication profile."""
    source, output = Path(source), Path(output)
    root = etree.parse(str(source), etree.XMLParser(resolve_entities=False, no_network=True)).getroot()
    entry = load_edition(source.parent) if entry is None else entry
    if theme["id"] == "scholarly-octavo" and (source.parent / "cover.jpg").is_file():
        entry = {**entry, "_cover_path": source.parent / "cover.jpg"}
    if entry.get("logo"):
        entry = {**entry, "_logo_path": source.parent / entry["logo"]}
    journal = theme["id"] if theme["id"] in ("wlq", "wlq-folio") else None
    if journal:
        source_fields = wlq.article_metadata(root, entry["title"])
        entry = {**entry, "running_title": entry.get("running_title") or source_fields["running_title"],
                 "journal_citation": entry.get("journal_citation") or source_fields["citation"],
                 "first_page": entry.get("first_page", 1)}
        if type(entry["first_page"]) is not int or entry["first_page"] < 1:
            raise ValueError("first_page must be a positive integer")
    meta = _metadata(root, entry)
    plates = read_facsimiles(root, source.parent)
    root, scholarly = prepare_scholarly(root)
    project_facsimiles(root, plates)
    output.mkdir(parents=True, exist_ok=True)
    copy_facsimiles(plates, output)
    project = _project()
    modules = {mode: project.module(mode, ODD) for mode in ("web", "docx", "typst", "markdown", "epub")}

    reader = _reader(modules["web"], root, meta, entry, theme, plates)
    (output / "reading.html").write_text(enhance_reader(reader, scholarly, plates), encoding="utf-8")
    word_params = {"input_path": str(source.resolve())}
    if journal:
        word_params["wlq"] = "yes"
    word = transform_node(modules["docx"], root, parameters=word_params)
    _word(word, output / "edition.docx", meta, entry, theme, plates)
    _pdf(modules["typst"], root, output / "edition.pdf", meta, entry, theme, plates)

    if journal:
        md = wlq.markdown(modules["markdown"], root)
    else:
        md = transform_node(modules["markdown"], root, parameters={"publication-heading-offset": "yes"})
    # Quote plain-text header metadata in Markdown syntactic positions.
    def md_literal(value):
        return re.sub(r"([\\\x60*_\[\]<>#!|])", r"\\\1", value)
    byline = md_literal(meta.creator)
    if journal:
        byline = "*" + byline + "*"
        if entry["journal_citation"]:
            byline += "\n\n" + md_literal(entry["journal_citation"])
    if journal == "wlq-folio":
        byline += "\n\n---"
    rights = md_literal(entry["rights"])
    if entry["rights_url"]:
        rights = f'[{rights}](<{entry["rights_url"]}>)'
    colophon = f'---\n\n{md_literal(_imprint(entry))}  \n{rights}'
    if entry.get("logo"):
        colophon += f'\n\n![{md_literal(entry["logo_alt"])}](<{entry["logo"]}>)'
    (output / "edition.md").write_text(f"# {md_literal(meta.title)}\n\n{byline}\n\n{md.strip()}\n\n{colophon}\n", encoding="utf-8")

    # Give the reading text, witness register, and plates their own TOC entries.
    # Keep matter with loose paragraphs or preliminaries intact and in order.
    matter = "/*/text/*[self::front or self::body or self::back]"
    divisions = f"{matter}[div and not(*[not(self::div)])]/div"
    chapters = f"{matter}[not(div) or *[not(self::div)]] | {divisions}"
    if plates:
        # Each plate gets its own TOC entry on an e-reader. Identify the generated
        # gallery by its first surface instead of matching any user-authored div.
        gallery = root.xpath("//*[@xml:id=$surface]/parent::*", surface=plates[0].id)[0]
        gallery_id = gallery.get("{http://www.w3.org/XML/1998/namespace}id")
        split = f"@xml:id='{gallery_id}'"
        chapters = f"{matter}[not(div) or *[not(self::div)]] | {divisions}[not({split})] | {divisions}[{split}]/div"
    epub_module = modules["epub"]
    epub_css = _type_css(theme) + "\nimg { max-width: 100%; height: auto; }"
    if journal == "wlq-folio":
        epub_css += folio.font_css(standalone=False) + (ENGINE / "folio.css").read_text().split("@media print")[0]
    elif journal == "wlq":
        epub_css += wlq.font_css(standalone=False) + (ENGINE / "wlq.css").read_text().split("@media print")[0]
    epub = build_epub(epub_module, root, chunking=ChunkingConfig(xpath=chapters),
                      odd_css=epub_module.ODD_GENERATED_CSS,
                      project_css=epub_css,
                      input_path=source.resolve(), metadata=meta)
    (output / "edition.epub").write_bytes(_epub_finish(epub, meta, entry, plates, journal))
