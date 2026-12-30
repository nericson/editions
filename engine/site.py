"""Generate the static catalogue and edition records from released editions."""
from __future__ import annotations

from datetime import date
from html import escape
import json
from pathlib import Path
from urllib.parse import urlsplit
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = "https://github.com/nericson/editions"
DOWNLOADS = (
    ("PDF", "Print edition", "edition.pdf"),
    ("EPUB", "Reflowable ebook", "edition.epub"),
    ("Word", "Editable document", "edition.docx"),
    ("Markdown", "Plain-text edition", "edition.md"),
    ("TEI XML", "Encoded source", "source.xml"),
)
SAFE_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")


def load_theme(name: str) -> dict:
    if not SAFE_ID.fullmatch(name):
        raise ValueError(f"Invalid template name {name!r}")
    path = ROOT / "themes" / f"{name}.json"
    if not path.is_file():
        choices = ", ".join(sorted(p.stem for p in path.parent.glob("*.json")))
        raise ValueError(f"Unknown template {name!r}. Available templates: {choices}")
    theme = json.loads(path.read_text(encoding="utf-8"))
    if theme.get("id") != name:
        raise ValueError(f"Template ID must match filename in {path}")
    colors = ("ink", "accent", "paper", "rule", "heading_color")
    for key in colors:
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", str(theme.get(key, ""))):
            raise ValueError(f"{path}: {key} needs a six-digit hex color")
    for key in ("name", "body_font", "heading_font", "body_fallback", "heading_fallback"):
        if not isinstance(theme.get(key), str) or not theme[key].strip():
            raise ValueError(f"{path}: provide {key}")
    for key in ("body_pt", "line_height", "measure_ch", "margin_in", "heading_weight"):
        value = theme.get(key)
        if type(value) not in (float, int) or not (0 < value < float("inf")):
            raise ValueError(f"{path}: {key} must be a positive finite number")
    for key, choices in (("page_size", ("letter", "a5", "trade-6x9")), ("paragraph_style", ("spaced", "indented"))):
        if theme.get(key) not in choices:
            raise ValueError(f"{path}: {key} must be one of {', '.join(choices)}")
    return theme


def esc(value: object) -> str:
    return escape(str(value), quote=True)


def display_date(value: str) -> str:
    try:
        part = date.fromisoformat(value)
        return f"{part.day} {part:%B %Y}"
    except ValueError:
        return value


def shell(title: str, body: str, base: str, description: str) -> str:
    readers = ""
    if (ROOT / "assets/readers/index.html").exists():
        readers = f'<a href="{base}readers/index.html">Parallel readers <span aria-hidden="true">→</span></a>'
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} · Editions</title><meta name="description" content="{esc(description)}">
<link rel="stylesheet" href="{base}assets/fonts/folio/folio.css">
<link rel="stylesheet" href="{base}assets/site.css?v=3"></head><body>
<a class="skip" href="#main">Skip to content</a>
<header><nav class="wrap" aria-label="Editions">
<a class="brand" href="{base}index.html"><svg viewBox="0 0 32 28" aria-hidden="true"><path d="M16 25C12 22 7 21 1 21V4q9 0 15 4 6-4 15-4v17c-6 0-11 1-15 4ZM16 8v17M5 1q6 0 11 4 5-4 11-4"/></svg>Editions</a>
{readers}</nav></header>
{body}
<footer class="wrap resources"><a href="{REPOSITORY}#publishing">Publishing guide</a><a href="{REPOSITORY}">Project &amp; specifications</a></footer>
</body></html>
"""


def _original(edition: dict) -> str:
    if not edition.get("original_title"):
        return ""
    return f'<p class="original" lang="{esc(edition["original_language"])}">{esc(edition["original_title"])}</p>'


def _book(edition: dict, base: str = "") -> str:
    """Use the print cover in both catalogues when the edition has one."""
    slug = esc(edition["slug"])
    title, author = esc(edition["title"]), esc(edition["author"])
    if edition.get("catalogue_cover"):
        directory = f"{base}editions/{slug}/"
        return f"""<div class="book illustrated" data-work="{slug}">
<a href="{directory}{esc(edition['edition_pdf'])}">
<img src="{directory}{esc(edition['catalogue_cover'])}" width="432" height="648"
 alt="Open {title} by {author} (illustrated English PDF)"></a></div>"""
    language = esc(edition["language"])
    year = esc(edition["date"].split("-")[0])
    return f"""<div class="book" aria-hidden="true" data-work="{slug}">
<span>{author}</span><i lang="{language}">{title}</i>
<svg viewBox="0 0 48 16"><path d="M1 8h16l7-7 7 7h16M17 8l7 7 7-7M24 4v8m-3-5h6"/></svg><small>{year}</small></div>"""


def _entry(edition: dict) -> str:
    slug = esc(edition["slug"])
    link = f"editions/{slug}/"
    title, author = esc(edition["title"]), esc(edition["author"])
    language = esc(edition["language"])
    genre = esc(edition.get("genre") or "Publication")
    day = esc(display_date(edition["date"]))
    reader = "parallel.html" if edition.get("parallel") else "reading.html"
    action = "Open parallel reader" if edition.get("parallel") else "Read edition"
    pdf = "English PDF" if edition.get("parallel") else "PDF"
    if edition.get("catalogue_cover"):
        pdf = "Illustrated English PDF"
    return f"""<article data-genre="{genre}" data-subjects="{esc(edition.get('language_label', ''))}">
{_book(edition)}
<div>
<p class="meta"><span>{author}</span> {genre} <time datetime="{esc(edition['date'])}">{day}</time></p>
<h2 lang="{language}"><a href="{link}index.html">{title}</a></h2>
{_original(edition)}
<p class="desc">{esc(edition['description'])}</p>
<div class="links"><a href="{link}{reader}">{action} <span aria-hidden="true">→</span></a>
<a href="{link}{esc(edition.get('edition_pdf', 'edition.pdf'))}">{pdf}</a><a href="{link}index.html">Details &amp; downloads</a></div>
</div></article>"""


def _catalogue(editions: list[dict]) -> str:
    intro = """<main id="main" class="wrap">
<h1>Publication catalogue</h1>
<p class="intro">Read scholarly editions online or download them for print, study, and editing.</p>"""
    if not editions:
        return intro + '<p>The first publication will appear here.</p></main>'
    genres = sorted({ed.get("genre") or "Publication" for ed in editions}, key=str.casefold)
    options = "".join(f'<option value="{esc(g)}">{esc(g)}</option>' for g in genres)
    items = "\n".join(_entry(ed) for ed in editions)
    return f"""{intro}
<form id="filters" class="tools" role="search" aria-label="Search the catalogue" hidden>
<label class="search"><svg viewBox="0 0 22 22" aria-hidden="true"><circle cx="9" cy="9" r="7"/><path d="m14 14 6 6"/></svg><input type="search" name="q" aria-label="Search titles, authors and descriptions" placeholder="Search the catalogue"></label>
<select name="genre" aria-label="Publication type"><option value="">All types</option>{options}</select>
<output id="count" aria-live="polite"></output>
</form>
{items}
<div id="empty" hidden><h2>No matching publications</h2><p>Try a different word or include all publication types.</p>
<button type="reset" form="filters">Clear filters</button></div>
</main>
<script src="assets/catalogue.js"></script>"""


def _record(edition: dict) -> str:
    fields = (
        ("Publisher", edition.get("publisher")),
        ("Publication type", edition.get("genre")),
        ("Published", display_date(edition.get("date", ""))),
        ("Version", edition.get("version")),
        ("Language", edition.get("language_label") or edition.get("language")),
        ("Rights", edition.get("rights")),
    )
    rows = []
    for key, value in fields:
        if not value:
            continue
        value_html = esc(value)
        if key == "Rights" and edition.get("rights_url"):
            rights_url = edition["rights_url"]
            if urlsplit(rights_url).scheme.lower() in ("https", "http"):
                value_html = f'<a href="{esc(rights_url)}">{value_html}</a>'
        rows.append(f"<div><dt>{key}</dt><dd>{value_html}</dd></div>")
    details = "".join(rows)
    source_note = edition.get("source_note")
    source = f'<div class="source-note"><h3>About the source</h3><p>{esc(source_note)}</p></div>' if source_note else ""
    publisher_mark = ""
    if edition.get("logo"):
        publisher_mark = (f'<div class="publisher-mark"><img src="{esc(edition["logo"])}" '
                          f'alt="{esc(edition["logo_alt"])}"></div>')
    downloads = []
    formats = list(DOWNLOADS)
    pdf = esc(edition.get("edition_pdf", "edition.pdf"))
    if edition.get("catalogue_cover"):
        formats[0] = ("English PDF", f"Illustrated edition · v{esc(edition['version'])}", pdf)
    if edition.get("has_facsimiles"):
        formats.extend([
            ("Markdown with images (ZIP)", "Markdown and local image files", "edition-markdown.zip"),
            ("TEI with images (ZIP)", "Source XML and local image files", "edition-source.zip"),
        ])
    for label, use, name in formats:
        downloads.append(f"""<li><a download href="{name}"><span><strong>{label}</strong><small>{use}</small></span>
<span class="down" aria-hidden="true">↓</span></a></li>""")
    reading_hint = ""
    if edition.get("parallel"):
        reading_hint = f'<p class="reading-hint"><a href="reading.html">Read continuous English</a> · <a href="{pdf}">English PDF</a></p>'
        if credit := edition.get("translation_credit"):
            reading_hint += f'<p class="reading-hint">{esc(credit)}.</p>'
        for label, use, name in (("German text","Continuous transcription","german.txt"),("German TEI","Transcription with page links","german.xml"),("Parallel sources","Both texts and 46 scans · ZIP","parallel-source.zip")):
            downloads.append(f'<li><a download href="{name}"><span><strong>{label}</strong><small>{use}</small></span><span class="down" aria-hidden="true">↓</span></a></li>')
    primary = "parallel.html" if edition.get("parallel") else "reading.html"
    action = "Open parallel reader" if edition.get("parallel") else "Read edition"
    if edition.get("has_apparatus") or edition.get("has_choices") or edition.get("has_facsimiles"):
        actions = []
        if edition.get("has_apparatus"):
            actions.append("Compare witness readings")
        if edition.get("has_choices"):
            actions.append("switch between edited and source forms")
        if edition.get("has_facsimiles"):
            actions.append("enlarge the facsimiles")
        if len(actions) == 1:
            hint = actions[0]
        else:
            hint = ", ".join(actions[:-1]) + " and " + actions[-1]
        reading_hint = f'<p class="reading-hint">{hint[:1].upper() + hint[1:]} in the HTML reader.</p>'
    return f"""<main id="main" class="wrap record"><a class="back" href="../../index.html">← Publication catalogue</a>
<div class="record-grid"><section class="record-main"><h1 lang="{esc(edition['language'])}">{esc(edition['title'])}</h1>
{_original(edition)}
<p class="meta"><span>{esc(edition['author'])}</span> {esc(edition.get('genre') or 'Publication')}</p>
<p class="summary">{esc(edition['description'])}</p>
<a class="button" href="{primary}">{action} <span aria-hidden="true">→</span></a>{reading_hint}</section>
<aside class="downloads" aria-labelledby="downloads-heading"><h2 id="downloads-heading">Downloads</h2>
<ul>{"".join(downloads)}</ul><a class="html-link" href="reading.html" download>Download standalone HTML</a></aside>
<section class="record-info"><h2>Publication details</h2>{publisher_mark}<dl>{details}</dl>{source}</section></div></main>"""


def _publish_cover(directory: Path, edition: dict) -> None:
    """Keep the original PDF address working while linking to a distinct release."""
    pdf = directory / edition["edition_pdf"]
    shutil.copyfile(directory / "edition.pdf", pdf)
    try:
        subprocess.run(["pdftocairo", "-jpeg", "-jpegopt", "quality=89,progressive=y",
                        "-f", "1", "-l", "1", "-singlefile", "-r", "72",
                        str(pdf), str((directory / edition["catalogue_cover"]).with_suffix(""))],
                       check=True)
    except FileNotFoundError as exc:
        raise ValueError("Install Poppler (pdftocairo) to render illustrated covers.") from exc
    except subprocess.CalledProcessError as exc:
        raise ValueError(f"Could not render the cover of {pdf.name}") from exc


def write_site(output: Path, editions: list[dict]) -> None:
    output.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT / "assets", output / "assets", dirs_exist_ok=True)
    readers = output/"assets"/"readers"
    if readers.exists():
        readers.rename(output/"readers")
    reader_index = output / "readers" / "index.html"
    shelf = reader_index.read_text(encoding="utf-8") if reader_index.exists() else ""
    ordered = sorted(editions, key=lambda ed: (not ed.get("has_facsimiles"), ed["title"].casefold()))
    ordered.sort(key=lambda ed: ed.get("date", ""), reverse=True)
    for edition in ordered:
        if not SAFE_ID.fullmatch(edition["slug"]):
            raise ValueError(f"Invalid edition slug {edition['slug']!r}")
        directory = output / "editions" / edition["slug"]
        directory.mkdir(parents=True, exist_ok=True)
        source = ROOT / "editions" / edition["slug"]
        if edition.get("catalogue_cover"):
            _publish_cover(directory, edition)
        if (source/"german.xml").is_file():
            from .parallel import build
            pdf = edition.get("edition_pdf", "edition.pdf")
            build(directory, source, pdf)
            edition["parallel"] = True
            shelf = shelf.replace(f"<!--BOOK:{edition['slug']}-->", _book(edition, "../"))
            shelf = shelf.replace(f"@PDF:{edition['slug']}@", f"../editions/{edition['slug']}/{pdf}")
        page = shell(edition["title"], _record(edition), "../../", edition["description"])
        (directory / "index.html").write_text(page, encoding="utf-8")
    if reader_index.exists():
        reader_index.write_text(shelf, encoding="utf-8")
    catalogue = shell("Publication catalogue", _catalogue(ordered), "", "Browse and download scholarly editions.")
    (output / "index.html").write_text(catalogue, encoding="utf-8")
    (output / ".nojekyll").touch()
