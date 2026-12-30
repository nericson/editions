"""Read bibliographic information from the TEI header and presentation choices from TOML."""
from pathlib import Path
import re
import tomllib

NS = "http://www.tei-c.org/ns/1.0"
XML = "{http://www.w3.org/XML/1998/namespace}"
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
T = {"t": NS}
# These need a project-specific reading policy, asset handling, or a layout model.
EXTENSIONS = {"figure", "group", "standOff", "table"}

def words(node):
    from .scholarly import metadata_text
    return metadata_text(node) if node is not None else ""

def load_edition(directory: Path) -> dict:
    from lxml import etree
    from .facsimile import read_facsimiles
    from .scholarly import validate_scholarly

    slug = directory.name
    if not SLUG.fullmatch(slug):
        raise ValueError(f"{slug}: use a lowercase, hyphen-separated directory name")
    with (directory / "edition.toml").open("rb") as f:
        settings = tomllib.load(f)
    keys = {"theme", "description", "genre", "publish", "publisher_logo", "logo_alt"}
    unknown = settings.keys() - keys
    if unknown:
        raise ValueError(f"{slug}: unrecognized manifest keys: {', '.join(sorted(unknown))}")
    if not isinstance(settings.get("publish"), bool):
        raise ValueError(f"{slug}: set publish to true or false in edition.toml")
    for key in ("theme", "description"):
        if not isinstance(settings.get(key), str) or not settings[key].strip():
            raise ValueError(f"{slug}: set {key} in edition.toml")
    if not isinstance(settings.get("genre", ""), str):
        raise ValueError(f"{slug}: genre must be text")
    if not SLUG.fullmatch(settings["theme"]):
        raise ValueError(f"{slug}: invalid template identifier")
    logo = settings.get("publisher_logo", "")
    alt = settings.get("logo_alt", "")
    if logo or alt:
        if not isinstance(logo, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*\.png", logo):
            raise ValueError(f"{slug}: publisher_logo must name a PNG in the edition directory")
        if not isinstance(alt, str) or not alt.strip():
            raise ValueError(f"{slug}: describe the publisher logo using logo_alt")
        with (directory / logo).open("rb") as f:
            if f.read(8) != bytes.fromhex("89504e470d0a1a0a"):
                raise ValueError(f"{slug}: {logo} is not a PNG")

    try:
        root = etree.parse(directory / "source.xml", etree.XMLParser(
            resolve_entities=False, no_network=True, collect_ids=False)).getroot()
    except etree.XMLSyntaxError as exc:
        raise ValueError(f"{slug}: invalid source.xml: {exc}") from exc
    if root.tag != f"{{{NS}}}TEI":
        raise ValueError(f"{slug}: expected a TEI P5 document")
    desc = root.find("t:teiHeader/t:fileDesc", T)
    if desc is None:
        raise ValueError(f"{slug}: missing teiHeader/fileDesc")
    title = desc.find('t:titleStmt/t:title[@type="main"]', T)
    if title is None:
        title = desc.find("t:titleStmt/t:title", T)
    contributors = desc.findall("t:titleStmt/t:author", T)
    if not contributors:
        contributors = desc.findall("t:titleStmt/t:editor", T)
    date = desc.find("t:publicationStmt/t:date", T)
    edition = desc.find("t:editionStmt/t:edition", T)
    availability = desc.find("t:publicationStmt/t:availability", T)
    licence = desc.find("t:publicationStmt/t:availability/t:licence", T)
    lang = root.get(XML + "lang", "")
    if not lang:
        lang_element = root.find(".//t:langUsage/t:language", T)
        lang = lang_element.get("ident", "") if lang_element is not None else ""
    entry = dict(settings, slug=slug, title=words(title), logo=logo, logo_alt=alt,
                 author=", ".join(words(person) for person in contributors if words(person)),
                 description=settings["description"].strip(), language=lang,
                 version=edition.get("n", words(edition)) if edition is not None else "",
                 date=date.get("when", words(date)) if date is not None else "",
                 rights=words(availability), publisher=words(desc.find("t:publicationStmt/t:publisher", T)),
                 rights_url=licence.get("target", "") if licence is not None else "",
                 source_note=words(desc.find("t:sourceDesc", T)))
    if settings["theme"] == "scholarly-octavo":
        entry["translation_credit"] = words(desc.find("t:titleStmt/t:respStmt", T))
        if (directory / "cover.jpg").is_file():
            # Use the same release name for the PDF and its first-page preview.
            revision = re.sub(r"[^A-Za-z0-9._-]+", "-", entry["version"]).strip(".-")
            if not revision:
                raise ValueError(f"{slug}: supply a version usable in the PDF filename")
            entry["edition_pdf"] = f"{slug}-{revision}.pdf"
            entry["catalogue_cover"] = f"{slug}-{revision}.jpg"
    original = desc.find('t:titleStmt/t:title[@type="original"]', T)
    if original is not None and original is not title:
        entry["original_title"] = words(original)
        entry["original_language"] = original.get(XML + "lang", "")
    # A witness register has its own place in the critical reader. When the
    # editor supplies a prose source description, use it for the catalogue.
    source_paragraphs = desc.findall("t:sourceDesc/t:p", T)
    if source_paragraphs:
        entry["source_note"] = " ".join(words(p) for p in source_paragraphs)
    languages = root.findall("t:teiHeader/t:profileDesc/t:langUsage/t:language", T)
    entry["language_label"] = next((words(el) for el in languages if el.get("ident") == lang), lang)
    for key in ("title", "author", "language", "version", "date", "rights", "publisher", "source_note"):
        if not entry[key]:
            raise ValueError(f"{slug}: provide {key} in the TEI header (or xml:lang on TEI)")
    if not re.fullmatch(r"[a-zA-Z]{2,8}(?:-[A-Za-z0-9]{1,8})*", lang):
        raise ValueError(f"{slug}: invalid language tag {lang!r}")
    body = root.find("t:text/t:body", T)
    if body is None or not words(body):
        raise ValueError(f"{slug}: the TEI text needs a body with content")
    unsupported = {el.tag.removeprefix(f"{{{NS}}}") for el in root.iter()
                   if isinstance(el.tag, str)} & EXTENSIONS
    if root.xpath("//t:graphic[not(parent::t:surface[parent::t:facsimile[parent::t:TEI]])]", namespaces=T):
        unsupported.add("graphic outside a facsimile surface")
    if unsupported:
        names = ", ".join(sorted(unsupported))
        raise ValueError(f"{slug}: {names} requires an extension of the base processing model. "
                         "See docs/critical-editions.md for the supported TEI structures.")
    ids = [el.get(XML + "id") for el in root.iter() if XML + "id" in el.attrib]
    if len(ids) != len(set(ids)):
        raise ValueError(f"{slug}: duplicate xml:id in source.xml")
    validate_scholarly(root)
    plates = read_facsimiles(root, directory)
    entry["facsimile_images"] = list(dict.fromkeys(plate.href for plate in plates))
    entry["has_facsimiles"] = bool(plates)
    entry["has_choices"] = root.find(".//t:text//t:choice", T) is not None
    entry["has_apparatus"] = root.find(".//t:text//t:app", T) is not None
    if settings["publish"] and ("REPLACE:" in (directory / "source.xml").read_text(encoding="utf-8")
                               or "REPLACE:" in entry["description"]):
        raise ValueError(f"{slug}: finish all REPLACE: fields before publication")
    return entry
