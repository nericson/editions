"""Progressively enhance OPM's reading text, notes, and embedded plates."""
from __future__ import annotations

from dataclasses import asdict
import json
from pathlib import Path

from lxml import etree, html

HERE = Path(__file__).resolve().parent


def enhance_reader(document: str, scholarly, facsimiles) -> str:
    """Add offline reading tools while preserving the existing HTML for plain readers."""
    if not (scholarly.variants or scholarly.choices or facsimiles):
        return document
    dom = html.document_fromstring(document, parser=html.HTMLParser(huge_tree=True))
    main = dom.get_element_by_id("publication-text")
    header = main.find("header")
    main.set("class", main.get("class", "") + " critical-edition")
    # A generated footnote follows its reading span. Keep the native link as a
    # non-scripted route to the apparatus and as a stable link to the full note.
    for item in (*scholarly.variants, *scholarly.choices):
        locus = dom.get_element_by_id(item.id, None)
        if locus is None:
            continue  # A reading recorded off the running text has no visible lemma.
        locus.set("data-reading-locus", item.id)
        sibling = locus.getnext()
        if sibling is None:
            continue
        calls = sibling.xpath("descendant-or-self::a[@rel='footnote']")
        if calls:
            call = calls[0]
            call.set("data-reading-note", item.id)
            call.set("aria-label", f"{item.label}: reading evidence")
            call.text = item.label

    text = etree.Element("div", attrib={"class": "edition-transcription"})
    spread = etree.Element("div", attrib={"class": "edition-spread"})
    for child in list(main):
        if child is not header and child.tag != "footer":
            text.append(child)
    spread.append(text)
    header.addnext(spread)

    payload = {
        "variants": [asdict(v) for v in scholarly.variants],
        "choices": [asdict(c) for c in scholarly.choices],
        "witnesses": [asdict(w) for w in scholarly.witnesses],
    }
    # Script elements are raw text in HTML. Escape '<' even inside JSON
    # strings so source text cannot terminate the containing script element.
    data = etree.SubElement(dom.find("body"), "script", type="application/json",
                            attrib={"data-edition-evidence": ""})
    data.text = json.dumps(payload, ensure_ascii=True).replace("<", "\\u003c")
    css = etree.SubElement(dom.find("head"), "style")
    css.text = (HERE / "critical-reader.css").read_text(encoding="utf-8")
    js = etree.SubElement(dom.find("body"), "script")
    js.text = (HERE / "critical-reader.js").read_text(encoding="utf-8")
    return "<!doctype html>\n" + html.tostring(dom, encoding="unicode", method="html")
