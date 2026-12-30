"""Verify the static collection and its publication files before deployment."""

from html.parser import HTMLParser
from pathlib import Path
import posixpath
import unicodedata
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET
from zipfile import BadZipFile, ZIP_STORED, ZipFile
from .packages import members


TEI = "{http://www.tei-c.org/ns/1.0}"
WORD = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
CONTAINER = "{urn:oasis:names:tc:opendocument:xmlns:container}"
OPF = "{http://www.idpf.org/2007/opf}"
DC = "{http://purl.org/dc/elements/1.1/}"
XHTML = "{http://www.w3.org/1999/xhtml}"
EPUB = "{http://www.idpf.org/2007/ops}"
DOWNLOADS = ("edition.docx", "edition.pdf", "edition.md", "edition.epub")


def normalized(value):
    return " ".join(unicodedata.normalize("NFC", value).split())


def element_text(element):
    return normalized("".join(element.itertext())) if element is not None else ""


def require(condition, path, message):
    if not condition:
        raise ValueError(f"{path}: {message}")


class Page(HTMLParser):
    """Collect the title, IDs and actual links as parsed by an HTML reader."""

    def __init__(self, path):
        super().__init__(convert_charrefs=True)
        self.path = path
        self.ids = set()
        self.urls = []
        self.destinations = set()
        self.title = []
        self.in_title = False
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            value = attrs["id"]
            require(value not in self.ids, self.path, f"duplicate HTML id {value!r}")
            self.ids.add(value)
        if tag == "a" and attrs.get("name"):
            self.ids.add(attrs["name"])
        if tag == "title":
            self.in_title = True
        if tag in {"a", "area", "link", "use"} and attrs.get("href") is not None:
            self.urls.append((tag, attrs["href"]))
        if tag in {"img", "script", "source", "audio", "video", "iframe"} and attrs.get("src"):
            self.urls.append((tag, attrs["src"]))

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title.append(data)


def check_pages(output):
    pages = {p: Page(p) for p in sorted(output.rglob("*.html"))}
    for path, page in pages.items():
        for tag, value in page.urls:
            url = urlsplit(value.strip())
            if url.scheme or url.netloc:
                continue
            ref = unquote(url.path)
            if ref.startswith("/"):
                target = output / ref.lstrip("/")
            elif ref:
                target = path.parent / ref
            else:
                target = path
            target = target.resolve()
            require(target.is_relative_to(output), path, f"URL escapes the site: {value!r}")
            if target.is_dir():
                target = target / "index.html"
            require(target.is_file(), path, f"missing link or asset {value!r}")
            if tag in {"a", "area"}:
                page.destinations.add(target)
            fragment = unquote(url.fragment.partition(":~:")[0])
            if fragment and target in pages and fragment.lower() != "top":
                require(fragment in pages[target].ids, path, f"missing HTML anchor in {value!r}")
    return pages


def xml_file(archive, name):
    try:
        return ET.fromstring(archive.read(name))
    except (KeyError, ET.ParseError) as exc:
        raise ValueError(f"{archive.filename}, member {name}: {exc}") from exc


def verify_word(path, title):
    with ZipFile(path) as docx:
        document = xml_file(docx, "word/document.xml")
        styles = xml_file(docx, "word/styles.xml")
        body = document.find(WORD + "body")
        require(body is not None, path, "Word document has no main body")
        paragraphs = [
            normalized("".join(t.text or "" for t in p.iter(WORD + "t")))
            for p in body.iter(WORD + "p")
        ]
        require(normalized(title) in paragraphs, path, "edition title missing from Word text")
        paragraph_styles = [
            s for s in styles.findall(WORD + "style") if s.get(WORD + "type") == "paragraph"
        ]
        style_names = {
            s.find(WORD + "name").get(WORD + "val", "").casefold().replace(" ", "")
            for s in paragraph_styles if s.find(WORD + "name") is not None
        }
        require({"title", "heading1"} <= style_names, path, "Word needs named Title and Heading 1 paragraph styles")


def packaged_path(base_file, href):
    """Resolve an EPUB URL against its containing ZIP member."""
    url = urlsplit(href)
    if url.scheme or url.netloc or url.path.startswith("/"):
        return None
    path = base_file
    if url.path:
        path = posixpath.normpath(posixpath.join(posixpath.dirname(base_file), unquote(url.path)))
    if path == ".." or path.startswith("../"):
        return None
    return path


def verify_epub(path, metadata):
    with ZipFile(path) as book:
        entries = book.infolist()
        require(entries and entries[0].filename == "mimetype", path, "mimetype must be the first EPUB member")
        require(entries[0].compress_type == ZIP_STORED, path, "mimetype must be uncompressed")
        require(book.read("mimetype") == b"application/epub+zip", path, "incorrect EPUB mimetype")
        container = xml_file(book, "META-INF/container.xml")
        rootfile = container.find(f"{CONTAINER}rootfiles/{CONTAINER}rootfile[@media-type='application/oebps-package+xml']")
        require(rootfile is not None and rootfile.get("full-path"), path, "EPUB container lists no package document")
        package_path = rootfile.get("full-path")
        package = xml_file(book, package_path)
        require(package.tag == OPF + "package" and package.get("version", "").split(".")[0] == "3", path, "expected an EPUB 3 package")
        titles = {element_text(e) for e in package.findall(f"{OPF}metadata/{DC}title")}
        languages = {element_text(e).lower() for e in package.findall(f"{OPF}metadata/{DC}language")}
        require(normalized(metadata["title"]) in titles, path, "title does not match EPUB metadata")
        require(metadata["language"].lower() in languages, path, "language does not match EPUB metadata")
        identifier_id = package.get("unique-identifier")
        identifiers = package.findall(f"{OPF}metadata/{DC}identifier")
        require(identifier_id and any(e.get("id") == identifier_id and element_text(e) for e in identifiers),
                path, "EPUB unique-identifier does not select an identifier")

        items = package.findall(f"{OPF}manifest/{OPF}item")
        manifest = {}
        nav = []
        for item in items:
            item_id = item.get("id")
            href = item.get("href", "")
            require(item_id and href and item_id not in manifest, path, "invalid or duplicate manifest entry")
            manifest[item_id] = item
            if "nav" in item.get("properties", "").split():
                nav.append(item)
        sections = package.findall(f"{OPF}spine/{OPF}itemref")
        require(sections, path, "EPUB spine is empty")
        for section in sections:
            identifier = section.get("idref")
            require(identifier in manifest, path, f"missing manifest ID for spine entry {identifier!r}")
            item = manifest[identifier]
            target = packaged_path(package_path, item.get("href"))
            require(target in book.namelist(), path, f"missing spine document for {identifier!r}")
        require(len(nav) == 1, path, "expected one EPUB navigation document")
        nav_path = packaged_path(package_path, nav[0].get("href"))
        require(nav_path in book.namelist(), path, "missing EPUB navigation document")
        navigation = xml_file(book, nav_path)
        toc_links = []
        for element in navigation.iter(XHTML + "nav"):
            if "toc" in element.get(EPUB + "type", "").split():
                toc_links.extend(element.iter(XHTML + "a"))
        require(toc_links, path, "EPUB table of contents has no links")
        for link in toc_links:
            href = link.get("href", "")
            target = packaged_path(nav_path, href)
            require(href and target in book.namelist(), path, f"missing table-of-contents target {href!r}")
            fragment = unquote(urlsplit(href).fragment)
            if fragment:
                section = xml_file(book, target)
                require(any(el.get("id") == fragment for el in section.iter()), path, f"missing table-of-contents anchor {href!r}")


def verify(output: Path, editions: list[dict]) -> None:
    """Raise ValueError if the compiled catalogue or an edition is incomplete."""
    output = Path(output).resolve()
    path = output
    try:
        pages = check_pages(output)
        catalogue = output / "index.html"
        require(catalogue in pages, catalogue, "catalogue page is missing")
        for edition in editions:
            folder = output / "editions" / edition["slug"]
            landing = folder / "index.html"
            reader = folder / "reading.html"
            require(landing in pages, landing, "edition landing page is missing")
            require(reader in pages, reader, "HTML reading edition is missing")
            require(landing in pages[catalogue].destinations, catalogue, f"missing link to {edition['slug']}")
            for path in (landing, reader):
                require(normalized(edition["title"]) in normalized("".join(pages[path].title)), path, "edition title missing from HTML title")
            for name in ("reading.html", "source.xml", *DOWNLOADS):
                path = folder / name
                require(path.is_file(), path, "required publication file is missing")
                target = folder / edition.get("edition_pdf", name) if name == "edition.pdf" else path
                require(target in pages[landing].destinations, landing, f"missing link to {target.name}")
                if target != path:
                    require(target.read_bytes() == path.read_bytes(), target, "versioned PDF differs from edition.pdf")
            for bundle_name, paths in members(edition).items():
                path = folder / bundle_name
                require(path in pages[landing].destinations, landing, f"missing link to {bundle_name}")
                with ZipFile(path) as archive:
                    require(sorted(archive.namelist()) == sorted(paths), path, "unexpected or missing bundle members")
                    require(archive.testzip() is None, path, "corrupt download")
                    for member in paths:
                        if member != "edition.toml":
                            require(archive.read(member) == (folder / member).read_bytes(),
                                    path, f"bundle member differs from published file {member}")

            path = folder / "source.xml"
            source = ET.parse(path).getroot()
            require(source.tag == TEI + "TEI", path, "expected a TEI P5 document")
            tei_titles = source.findall(f"{TEI}teiHeader/{TEI}fileDesc/{TEI}titleStmt/{TEI}title")
            require(normalized(edition["title"]) in {element_text(t) for t in tei_titles}, path,
                    "edition title missing from the TEI header")
            require(source.find(TEI + "text") is not None, path, "TEI source lacks its text")

            path = folder / "edition.md"
            require(path.read_text(encoding="utf-8").strip(), path, "Markdown is empty")
            path = folder / "edition.pdf"
            pdf = path.read_bytes()
            require(pdf.startswith(b"%PDF-") and pdf.rstrip().endswith(b"%%EOF"), path, "invalid or incomplete PDF")
            path = folder / "edition.docx"
            verify_word(path, edition["title"])
            path = folder / "edition.epub"
            verify_epub(path, edition)
    except (ET.ParseError, BadZipFile, OSError, KeyError, UnicodeError) as exc:
        raise ValueError(f"{path}: {exc}") from exc
