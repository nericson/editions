"""Map local TEI facsimile surfaces to citable, portable plates."""
from __future__ import annotations

import base64
from dataclasses import dataclass, replace
import json
from pathlib import Path
import re
import shutil

from docx.image.image import Image
from docx.image.exceptions import InvalidImageStreamError, UnexpectedEndOfFileError, UnrecognizedImageError
from docx.oxml.ns import qn
from docx.shared import Inches
from docx.text.paragraph import Paragraph
from lxml import etree

TEI = "{http://www.tei-c.org/ns/1.0}"
XML_ID = "{http://www.w3.org/XML/1998/namespace}id"
IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
FILE_SEGMENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")
REFERENCE_ELEMENTS = {"p", "ab", "div", "pb", "seg", "l", "head"}


@dataclass(frozen=True)
class Plate:
    id: str
    number: int
    label: str
    caption: str
    alt: str
    href: str
    path: Path
    width: int
    height: int
    witnesses: tuple[str, ...] = ()

    @property
    def title(self):
        return f"Plate {self.number} · {self.label}"


def _description(node):
    return " ".join("".join(node.itertext()).split()) if node is not None else ""


def _image_path(directory, href):
    parts = href.split("/")
    if not all(FILE_SEGMENT.fullmatch(part) and part not in {".", ".."} for part in parts):
        raise ValueError(f"Invalid facsimile file name {href!r}. Supply a relative path to a local PNG or JPEG, using letters, digits, dots, hyphens or underscores.")
    path = directory.joinpath(*parts)
    if path.suffix.lower() not in IMAGE_TYPES:
        raise ValueError(f"Unsupported facsimile image {href!r}. Supply a PNG or JPEG.")
    if not path.resolve().is_relative_to(directory.resolve()) or not path.is_file():
        raise ValueError(f"Missing or out-of-directory facsimile image {href!r}")
    return path


def read_facsimiles(root, directory: Path) -> list[Plate]:
    """Validate TEI surfaces, their distributable images and the source pointers."""
    directory = Path(directory)
    plates = []
    surfaces = root.findall(TEI + "facsimile")
    if list(root.iter(TEI + "facsimile")) != surfaces:
        raise ValueError("Place each facsimile directly inside TEI.")
    for collection in surfaces:
        if not any(node.tag == TEI + "surface" for node in collection):
            raise ValueError("An encoded facsimile needs at least one surface.")
        for surface in collection:
            if not isinstance(surface.tag, str):
                continue
            if surface.tag != TEI + "surface":
                raise ValueError("This facsimile profile supports surface children directly inside facsimile.")
            sid = surface.get(XML_ID)
            if not sid:
                raise ValueError("Each facsimile surface requires xml:id.")
            if any(p.id == sid for p in plates):
                raise ValueError(f"Duplicate facsimile surface xml:id {sid!r}")
            for child in surface:
                if isinstance(child.tag, str) and child.tag not in {TEI + "desc", TEI + "graphic"}:
                    raise ValueError(f"Surface {sid}: unsupported child {etree.QName(child).localname}. This profile publishes whole surfaces.")
            graphics = surface.findall(TEI + "graphic")
            if len(graphics) != 1:
                raise ValueError(f"Surface {sid} needs exactly one graphic.")
            graphic = graphics[0]
            href = graphic.get("url", "")
            path = _image_path(directory, href)
            caption = _description(surface.find(TEI + "desc"))
            alt = _description(graphic.find(TEI + "desc")) or caption
            if not alt:
                raise ValueError(f"Surface {sid}: describe the image in graphic/desc or surface/desc.")
            try:
                image = Image.from_file(str(path))
            except (InvalidImageStreamError, UnexpectedEndOfFileError, UnrecognizedImageError, ValueError) as err:
                raise ValueError(f"Surface {sid}: invalid image file {href!r}") from err
            if image.content_type != IMAGE_TYPES[path.suffix.lower()] or min(image.px_width, image.px_height) < 1:
                raise ValueError(f"Surface {sid}: image dimensions or media type disagree with {href!r}.")
            plates.append(Plate(sid, len(plates) + 1, surface.get("n") or sid, caption, alt,
                                href, path, image.px_width, image.px_height))
    ids = {plate.id for plate in plates}
    witnesses = {plate.id: [] for plate in plates}
    for element in root.xpath("//*[@facs]"):
        attr = element.get("facs")
        witness = element.tag == TEI + "witness" and any(p.tag == TEI + "listWit" for p in element.iterancestors())
        text_ref = element.tag.removeprefix(TEI) in REFERENCE_ELEMENTS and any(p.tag == TEI + "text" for p in element.iterancestors())
        if not (witness or text_ref):
            raise ValueError(f"Unsupported @facs on {etree.QName(element).localname}; use a text division, head, paragraph, line, segment or page break.")
        tokens = attr.split()
        if not tokens or any(not token.startswith("#") or token[1:] not in ids for token in tokens):
            raise ValueError(f"Unresolved facsimile reference {attr!r}; reference a declared local surface by #xml-id.")
        if witness:
            for token in dict.fromkeys(tokens):
                witnesses[token[1:]].append(element.get(XML_ID, ""))
    return [replace(plate, witnesses=tuple(witnesses[plate.id])) for plate in plates]


def _refs(node, values, plates, page=""):
    """Append a textual plate reference while preserving inline mixed content."""
    previous = node[-1] if len(node) else None
    leading = " [" if _description(node) else "["
    if previous is not None:
        previous.tail = (previous.tail or "") + leading
    else:
        node.text = (node.text or "") + leading
    for i, value in enumerate(values):
        plate = plates[value[1:]]
        ref = etree.SubElement(node, TEI + "ref", target=value)
        ref.text = (f"{page} · " if page and i == 0 else "") + f"Plate {plate.number}"
        ref.tail = ", " if i + 1 < len(values) else "]"


def project_facsimiles(root, plates):
    """Place gallery and surface links in a disposable rendering copy of the TEI."""
    if not plates:
        return
    by_id = {plate.id: plate for plate in plates}
    text = root.find(TEI + "text")
    for node in text.xpath(".//*[@facs]"):
        values = node.attrib.pop("facs").split()
        if node.tag == TEI + "pb":
            # A milestone can occur between divisions or inside a word/paragraph.
            parent = node.getparent()
            block = parent.tag in {TEI + "body", TEI + "div", TEI + "front", TEI + "back"}
            node.tag = TEI + ("p" if block else "seg")
            _refs(node, values, by_id, node.get("n", ""))
        elif node.tag == TEI + "div":
            p = etree.Element(TEI + "p")
            head = node.find(TEI + "head")
            node.insert(node.index(head) + 1 if head is not None else 0, p)
            _refs(p, values, by_id)
        else:
            _refs(node, values, by_id)
    for facsimile in root.findall(TEI + "facsimile"):
        root.remove(facsimile)
    back = text.find(TEI + "back")
    if back is None:
        back = etree.SubElement(text, TEI + "back")
    ids = {el.get(XML_ID) for el in root.iter()} | by_id.keys()
    gallery_id = "facsimile-plates"
    while gallery_id in ids:
        gallery_id += "-gallery"
    gallery = etree.SubElement(back, TEI + "div", {XML_ID: gallery_id, "type": "facsimiles"})
    etree.SubElement(gallery, TEI + "head").text = "Facsimiles"
    for plate in plates:
        div = etree.SubElement(gallery, TEI + "div", {XML_ID: plate.id, "type": "plate"})
        etree.SubElement(div, TEI + "head").text = plate.title
        p = etree.SubElement(div, TEI + "p")
        graphic = etree.SubElement(p, TEI + "graphic", url=plate.href)
        etree.SubElement(graphic, TEI + "desc").text = plate.alt
        if plate.caption:
            etree.SubElement(div, TEI + "p").text = plate.caption


def copy_facsimiles(plates, output: Path):
    """Retain the TEI's relative image addresses for source and Markdown downloads."""
    for plate in plates:
        destination = Path(output) / plate.href
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(plate.path, destination)


def embed_facsimiles(content, plates):
    """Make the HTML file self-contained and expose stable, optional viewer hooks."""
    for plate in plates:
        sections = content.xpath(".//*[@id=$value]", value=plate.id)
        if len(sections) != 1:
            raise ValueError(f"Missing HTML facsimile surface {plate.id}")
        section = sections[0]
        imgs = section.xpath(".//img[@src=$value]", value=plate.href)
        if len(imgs) != 1:
            raise ValueError(f"Missing HTML image for surface {plate.id}")
        img = imgs[0]
        data = base64.b64encode(plate.path.read_bytes()).decode("ascii")
        media = IMAGE_TYPES[plate.path.suffix.lower()]
        img.set("src", f"data:{media};base64,{data}")
        img.set("class", " ".join((img.get("class", ""), "facsimile-image")).strip())
        img.set("data-surface", plate.id)
        img.set("alt", plate.alt)
        img.set("width", str(plate.width))
        img.set("height", str(plate.height))
        img.set("style", "max-width:100%;height:auto")
        section.set("data-surface-id", plate.id)
        section.set("data-witnesses", " ".join(plate.witnesses))
        section.getparent().set("data-facsimiles", "")


def finish_pdf_facsimiles(content, plates, directory: Path):
    """Compile bounded images with native alternate text, preserving aspect ratios."""
    if not plates:
        return content
    copy_facsimiles(plates, directory)
    for plate in plates:
        old = f'#image("{plate.href}")'
        # The same source file can represent several labelled surfaces.
        start = content.find(old)
        if start < 0:
            raise ValueError(f"Missing Typst graphic for plate {plate.id}")
        ratio = plate.width / plate.height
        alt = json.dumps(plate.alt, ensure_ascii=False)
        new = (f'#layout(size => image("{plate.href}", '
               f'width: calc.min(size.width, {ratio:.12g} * 4.5in), alt: {alt}))')
        content = content[:start] + new + content[start + len(old):]
    return content


def finish_word_facsimiles(doc, plates):
    """Give native Word images their plate metadata and exact display aspect ratio."""
    if not plates:
        return
    page = doc.sections[0]
    max_width = page.page_width - page.left_margin - page.right_margin
    shapes = list(doc.inline_shapes)
    if len(shapes) < len(plates):
        raise ValueError("Word output is missing one or more facsimile images.")
    for shape, plate in zip(shapes, plates):
        # Upstream graphics are emitted in TEI order. Assert this before
        # assigning alt text so the user can trust the association.
        blip = next(shape._inline.iter(qn("a:blip")))
        part = doc.part.related_parts[blip.get(qn("r:embed"))]
        if part.blob != plate.path.read_bytes():
            raise ValueError(f"Word image does not match facsimile {plate.id}")
        width = min(max_width, int(Inches(4.5) * plate.width / plate.height))
        shape.width = width
        shape.height = round(width * plate.height / plate.width)
        # Keep the caption with its image on the same printed page.
        paragraph = next(shape._inline.iterancestors(qn("w:p")))
        Paragraph(paragraph, doc._body).paragraph_format.keep_with_next = bool(plate.caption)
        shape._inline.docPr.set("descr", plate.alt)
        shape._inline.docPr.set("name", plate.title)
    for index, prop in enumerate(doc.element.body.iter(qn("wp:docPr")), 1):
        prop.set("id", str(index))
