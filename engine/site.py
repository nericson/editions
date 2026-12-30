"""Generate the static catalogue and edition records from released editions."""
from __future__ import annotations

from datetime import date
from html import escape
import json
from pathlib import Path
from urllib.parse import urlsplit
import re
import shutil
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = "https://github.com/nericson/editions"
DOWNLOADS = (
    ("PDF", "Print edition", "edition.pdf"),
    ("EPUB", "Reflowable ebook", "edition.epub"),
    ("Word", "Editable document", "edition.docx"),
    ("Markdown", "Plain-text edition", "edition.md"),
    ("TEI XML", "Encoded source", "source.xml"),
)
TEI = "{http://www.tei-c.org/ns/1.0}"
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
    readers = f'<a href="{base}readers/index.html">Parallel readers</a>' if (ROOT/"assets/readers/index.html").exists() else ""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} · Editions</title><meta name="description" content="{esc(description)}">
<link rel="stylesheet" href="{base}assets/site.css"></head><body>
<a class="skip" href="#main">Skip to content</a>
<header class="mast"><div class="wrap mast-inner"><a class="mast-name" href="{base}index.html">Editions</a>
<nav aria-label="Main navigation"><a href="{base}index.html">Catalogue</a>{readers}<a class="guide" href="{REPOSITORY}#publishing">Publishing guide</a></nav></div></header>
{body}
<footer><div class="wrap foot-inner"><a href="{base}index.html" class="foot-name">Editions</a><a href="{REPOSITORY}">Project &amp; specifications</a></div></footer>
</body></html>
"""


def _theme_style(name: str) -> str:
    theme = load_theme(name)
    variables = {
        "ed-ink": theme["ink"],
        "ed-heading": theme["heading_color"],
        "ed-accent": theme["accent"],
        "ed-paper": theme["paper"],
        "ed-rule": theme["rule"],
        "ed-body": f"'{theme['body_font']}', {theme['body_fallback']}",
        "ed-head": f"'{theme['heading_font']}', {theme['heading_fallback']}",
    }
    return esc(";".join(f"--{key}:{value}" for key, value in variables.items()))


def _visible_text(node: ET.Element) -> str:
    # Notes are not part of a paragraph excerpt. Retain text after an inline note.
    if node.tag == TEI + "app":
        lemma = node.find(TEI + "lem")
        return _visible_text(lemma) if lemma is not None else ""
    if node.tag == TEI + "choice":
        selected = next((child for child in node if child.tag in {TEI+"reg", TEI+"corr", TEI+"expan"}), None)
        return _visible_text(selected) if selected is not None else ""
    parts = [node.text or ""]
    for child in node:
        if child.tag != TEI + "note":
            parts.append(_visible_text(child))
        parts.append(child.tail or "")
    return "".join(parts)


def _preview(source: Path, edition: dict) -> str:
    """A typeset excerpt of the first section, with no external cover asset."""
    if edition.get("facsimile_images"):
        plate = f"editions/{edition['slug']}/{edition['facsimile_images'][0]}"
        return f'<div class="preview plate-preview" style="{_theme_style(edition["theme"])}"><img alt="" src="{esc(plate)}"></div>'
    root = ET.parse(source)
    body = root.find(".//" + TEI + "body")
    head = body.find(".//" + TEI + "head") if body is not None else None
    paragraph = body.find(".//" + TEI + "p") if body is not None else None
    words = _visible_text(paragraph).split() if paragraph is not None else []
    excerpt = " ".join(words[:34]) + (" …" if len(words) > 34 else "")
    section = " ".join(_visible_text(head).split()) if head is not None else ""
    return f"""<div class="preview" style="{_theme_style(edition['theme'])}" lang="{esc(edition['language'])}" aria-hidden="true">
<div class="sheet"><span class="sheet-author">{esc(edition['author'])}</span>
<span class="sheet-title">{esc(edition['title'])}</span><span class="sheet-rule"></span>
<span class="sheet-section">{esc(section)}</span><p>{esc(excerpt)}</p></div></div>"""


def _catalogue(editions: list[dict], output: Path) -> str:
    intro = '<div class="intro"><h1>Publication catalogue</h1><p>Scholarly texts in print, digital, and editable formats.</p></div>'
    if not editions:
        return '<main id="main" class="wrap">' + intro + '<p>The first publication will appear here.</p></main>'
    latest, *others = editions
    link = f"editions/{esc(latest['slug'])}/"
    reader = "parallel.html" if latest.get("parallel") else "reading.html"
    day = display_date(latest.get("date", ""))
    date_html = f' <span class="sep" aria-hidden="true">/</span> {esc(day)}' if day else ""
    content = f"""<article class="feature">
{_preview(output / 'editions' / latest['slug'] / 'source.xml', latest)}
<div class="feature-body"><p class="kicker">{esc(latest.get('genre') or 'Publication')}{date_html}</p>
<h2 lang="{esc(latest['language'])}"><a href="{link}index.html">{esc(latest['title'])}</a></h2><p class="byline">{esc(latest['author'])}</p>
<p class="summary">{esc(latest['description'])}</p>
<div class="actions"><a class="button" href="{link}{reader}">Read edition <span aria-hidden="true">→</span></a>
<a class="plain-action" href="{link}index.html">Details &amp; downloads</a></div></div></article>"""
    if others:
        items = []
        for edition in others:
            day = display_date(edition.get("date", ""))
            detail = f" <span aria-hidden=\"true\">·</span> {esc(day)}" if day else ""
            items.append(f"""<li><h3 lang="{esc(edition['language'])}"><a href="editions/{esc(edition['slug'])}/index.html">{esc(edition['title'])}</a></h3>
<p>{esc(edition['author'])}{detail}</p></li>""")
        content += '<section class="list"><h2>More publications</h2><ul>' + "".join(items) + "</ul></section>"
    return f'<main id="main" class="wrap">{intro}{content}</main>'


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
        reading_hint = '<p class="reading-hint"><a href="reading.html">Read continuous English</a> · <a href="edition.pdf">English PDF</a></p><p class="reading-hint">Transcription and translation by ChatGPT. This reading edition awaits scholarly review.</p>'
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
    return f"""<main id="main" class="wrap record" style="{_theme_style(edition['theme'])}"><a class="back" href="../../index.html">← Catalogue</a>
<div class="record-grid"><section class="record-main"><h1 lang="{esc(edition['language'])}">{esc(edition['title'])}</h1>
<p class="byline">{esc(edition['author'])}</p><p class="summary">{esc(edition['description'])}</p>
<a class="button" href="{primary}">{action} <span aria-hidden="true">→</span></a>{reading_hint}</section>
<aside class="downloads" aria-labelledby="downloads-heading"><h2 id="downloads-heading">Downloads</h2>
<ul>{"".join(downloads)}</ul><a class="html-link" href="reading.html" download>Download standalone HTML</a></aside>
<section class="record-info"><h2>Publication details</h2>{publisher_mark}<dl>{details}</dl>{source}</section></div></main>"""


def write_site(output: Path, editions: list[dict]) -> None:
    output.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT / "assets", output / "assets", dirs_exist_ok=True)
    readers = output/"assets"/"readers"
    if readers.exists():
        readers.rename(output/"readers")
    ordered = sorted(editions, key=lambda ed: (not ed.get("has_facsimiles"), ed["title"].casefold()))
    ordered.sort(key=lambda ed: ed.get("date", ""), reverse=True)
    for edition in ordered:
        if not SAFE_ID.fullmatch(edition["slug"]):
            raise ValueError(f"Invalid edition slug {edition['slug']!r}")
        directory = output / "editions" / edition["slug"]
        directory.mkdir(parents=True, exist_ok=True)
        source = ROOT / "editions" / edition["slug"]
        if (source/"german.xml").is_file():
            from .parallel import build
            build(directory, source)
            edition["parallel"] = True
        page = shell(edition["title"], _record(edition), "../../", edition["description"])
        (directory / "index.html").write_text(page, encoding="utf-8")
    catalogue = shell("Publication catalogue", _catalogue(ordered, output), "", "Browse and download scholarly editions.")
    (output / "index.html").write_text(catalogue, encoding="utf-8")
    (output / ".nojekyll").touch()
