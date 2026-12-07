"""Project inline TEI parallel segmentation and editorial choices onto OPM reading channels.

The archival document stays intact. The projected tree carries ordinary TEI segments,
native notes and a witness key, so each output uses its own note and link mechanisms.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from xml.etree import ElementTree

from lxml import etree

T = "{http://www.tei-c.org/ns/1.0}"
XML = "{http://www.w3.org/XML/1998/namespace}"
ID = XML + "id"
# First is the source form; second is the default editorial reading.
PAIRS = (
    ("orig", "reg", "Original", "Regularized"),
    ("sic", "corr", "Source", "Corrected"),
    ("abbr", "expan", "Abbreviated", "Expanded"),
)


@dataclass(frozen=True)
class Witness:
    id: str
    siglum: str
    description: str
    facs: str = ""


@dataclass(frozen=True)
class Reading:
    text: str
    original_text: str
    witnesses: tuple[str, ...]
    group: str
    kind: str = ""
    responsibility: str = ""
    certainty: str = ""


@dataclass(frozen=True)
class Variant:
    id: str
    label: str
    lemma: Reading
    readings: tuple[Reading, ...]
    note_id: str


@dataclass(frozen=True)
class Choice:
    id: str
    label: str
    original: str
    regularized: str
    original_label: str
    regularized_label: str
    note_id: str


@dataclass(frozen=True)
class ScholarlyData:
    variants: tuple[Variant, ...]
    choices: tuple[Choice, ...]
    witnesses: tuple[Witness, ...]


def _name(node):
    return etree.QName(node).localname


def _location(node):
    return node.get(ID) or f"line {node.sourceline or '?'}"


def _children(node):
    return [child for child in node if isinstance(child.tag, str)]


def _branches(node):
    parts = _children(node)
    tags = {part.tag for part in parts}
    for source, edited, source_name, edited_name in PAIRS:
        if len(parts) == 2 and tags == {T + source, T + edited}:
            return node.find(T + source), node.find(T + edited), source_name, edited_name
    raise ValueError(f"choice {_location(node)}: supply exactly one orig/reg, sic/corr or abbr/expan pair")


def _words(value):
    return " ".join(value.split())


def metadata_text(node):
    """Extract header text while selecting one edited form at a bibliographic choice."""
    if node is None:
        return ""

    def flatten(part):
        if part.tag == T + "choice":
            return flatten(_branches(part)[1])
        return (part.text or "") + "".join(
            (flatten(child) if isinstance(child.tag, str) else "") + (child.tail or "")
            for child in part)

    return _words(flatten(node))


def _gap_label(node):
    size = " ".join(t for t in (node.get("quantity") or node.get("extent"), node.get("unit")) if t)
    description = node.find(T + "desc")
    details = ", ".join(t for t in (node.get("reason"), size, metadata_text(description)) if t)
    return f"[gap ({details})]" if details else "[gap]"


def _reading_text(node, original=False):
    """Read mixed content in order, choosing a single branch at every editorial choice."""
    if node.tag == T + "choice":
        branches = _branches(node)
        return _reading_text(branches[0 if original else 1], original)
    if node.tag == T + "lb":
        return "" if node.get("break") == "no" else " "
    if node.tag == T + "note":
        return ""
    if node.tag == T + "gap":
        return _gap_label(node)
    text = [node.text or ""]
    for child in node:
        if isinstance(child.tag, str):
            text.append(_reading_text(child, original))
        text.append(child.tail or "")
    return "".join(text)


def _key(root):
    key = {}
    for item in root.findall(f"{T}teiHeader//{T}listWit//{T}witness"):
        identifier = item.get(ID)
        if not identifier:
            raise ValueError(f"witness {_location(item)}: assign xml:id to the witness")
        if identifier in key:
            raise ValueError(f"duplicate witness xml:id {identifier!r}")
        siglum = item.get("n")
        abbr = item.find(f"{T}abbr[@type='siglum']")
        if not siglum and abbr is not None:
            siglum = _words(_reading_text(abbr))
        siglum = siglum or identifier
        description = deepcopy(item)
        if abbr is not None:
            copy_abbr = description.find(f"{T}abbr[@type='siglum']")
            previous = copy_abbr.getprevious()
            if previous is None:
                description.text = (description.text or "") + (copy_abbr.tail or "")
            else:
                previous.tail = (previous.tail or "") + (copy_abbr.tail or "")
            description.remove(copy_abbr)
        key[identifier] = Witness(identifier, siglum, _words(_reading_text(description)), item.get("facs", ""))
    return key


def _unmarked_text(node):
    """Inter-element indentation is harmless; unencoded reading text is ambiguous."""
    return (node.text or "").strip() or any((c.tail or "").strip() for c in node)


def _app_parts(node, witnesses):
    if node.get("from") or node.get("to"):
        raise ValueError(f"app {_location(node)}: use an inline parallel-segmentation apparatus")
    if node.find(f".//{T}app") is not None:
        raise ValueError(f"app {_location(node)}: nesting an apparatus inside a reading requires a separate locus")
    entries = []
    notes = []

    def unpack(parent, groups=()):
        if _unmarked_text(parent):
            raise ValueError(f"app {_location(node)}: put each reading in lem or rdg")
        for child in _children(parent):
            if child.tag == T + "rdgGrp":
                if child.get("wit"):
                    raise ValueError(f"app {_location(node)}: assign @wit to each reading in rdgGrp")
                group = child.get("n") or child.get("type") or ""
                unpack(child, (*groups, group) if group else groups)
            elif child.tag == T + "note":
                notes.append(child)
            elif child.tag in {T + "lem", T + "rdg"}:
                refs = (child.get("wit") or "").split()
                ids = []
                for ref in refs:
                    if not ref.startswith("#") or ref[1:] not in witnesses:
                        raise ValueError(f"app {_location(node)}: witness {ref!r} must reference a local listWit/witness")
                    if ref[1:] not in ids:
                        ids.append(ref[1:])
                for marker in child.iter(T + "lacunaStart", T + "lacunaEnd", T + "witStart", T + "witEnd"):
                    raise ValueError(f"app {_location(node)}: <{_name(marker)}> needs a witness-coverage model")
                reading = Reading(_words(_reading_text(child)), _words(_reading_text(child, True)),
                                  tuple(ids), " / ".join(groups), child.get("type", ""),
                                  child.get("resp", ""), child.get("cert", ""))
                if not reading.text and reading.kind and reading.kind.lower() not in {"om", "om.", "omit", "omission"}:
                    raise ValueError(f"app {_location(node)}: an empty reading signifies omission; encode missing "
                                     f"or unreadable evidence with <gap reason=\"{reading.kind}\"/>")
                entries.append((child, reading))
            else:
                raise ValueError(f"app {_location(node)}: unsupported <{_name(child)}> in parallel segmentation")

    unpack(node)
    lemmas = [r for r in entries if r[0].tag == T + "lem"]
    readings = [r for r in entries if r[0].tag == T + "rdg"]
    if len(lemmas) != 1 or not readings:
        raise ValueError(f"app {_location(node)}: supply exactly one lemma and at least one variant reading")
    return lemmas[0], readings, notes


def _form(text):
    return f"“{text}”" if text else "omission"


def _entry_text(role, reading, key):
    sigla = ", ".join(key[w].siglum for w in reading.witnesses)
    text = f"{role} {_form(reading.text)}"
    if sigla:
        text += f" ({sigla})"
    if reading.group:
        text += f" [group {reading.group}]"
    if reading.kind:
        text += f" [type {reading.kind}]"
    if reading.responsibility:
        text += f" [responsibility {reading.responsibility}]"
    if reading.certainty:
        text += f" [certainty {reading.certainty}]"
    if reading.original_text != reading.text:
        text += f", source form {_form(reading.original_text)}"
    return text + "."


def _project(root):
    text = root.find(T + "text")
    header = root.find(T + "teiHeader")
    candidates = []
    for node in root.iter(T + "app", T + "choice"):
        if node.tag == T + "choice" and header is not None and header in node.iterancestors():
            _branches(node)
        else:
            candidates.append(node)
    if not candidates:
        return ScholarlyData((), (), ())
    if any(node.tag == T + "app" for node in candidates):
        for declaration in root.findall(f"{T}teiHeader/{T}encodingDesc/{T}variantEncoding"):
            if (declaration.get("method", "parallel-segmentation") != "parallel-segmentation"
                    or declaration.get("location", "internal") != "internal"):
                raise ValueError("This reading profile supports variantEncoding method='parallel-segmentation' "
                                 "and location='internal'.")
    key = _key(root)
    used = {n.get(ID).replace("-", "_") for n in root.iter() if n.get(ID)}

    def new_id(stem):
        identifier = stem
        n = 1
        while identifier.replace("-", "_") in used:
            n += 1
            identifier = f"{stem}-{n}"
        used.add(identifier.replace("-", "_"))
        return identifier

    # Compute readings and reject unsupported structures before any node is changed.
    parts = {}
    for node in candidates:
        if text is None or text not in node.iterancestors():
            raise ValueError(f"{_name(node)} {_location(node)}: the reading profile expects an inline locus within text")
        if any(p.tag in {T + "note", T + "listApp"} for p in node.iterancestors()):
            raise ValueError(f"{_name(node)} {_location(node)}: encode each locus inline in the reading text")
        if node.tag == T + "app":
            if any(p.tag == T + "choice" for p in node.iterancestors()):
                raise ValueError(f"app {_location(node)}: encode an apparatus around the choice or use separate loci")
            parts[node] = _app_parts(node, key)
        else:
            if _unmarked_text(node):
                raise ValueError(f"choice {_location(node)}: put each form inside a reading branch")
            parts[node] = _branches(node)

    variants = []
    choices = []

    def replace(node):
        if node not in parts:
            for child in _children(node):
                replace(child)
            return
        is_app = node.tag == T + "app"
        lane = variants if is_app else choices
        label = ("A" if is_app else "C") + str(len(lane) + 1)
        identifier = node.get(ID) or new_id("editions-" + label)
        note_id = new_id("editions-note-" + label)
        if is_app:
            (selected, lemma), alternatives, comments = parts[node]
            readings = tuple(r for _, r in alternatives)
            lane.append(Variant(identifier, label, lemma, readings, note_id))
            phrases = [f"Apparatus {label}.", _entry_text("Lemma", lemma, key)]
            phrases.extend(_entry_text("Variant", r, key) for r in readings)
            phrases.extend(_words("".join(n.itertext())) for n in comments)
            # Explanatory notes inside unselected readings also belong to their reading.
            for alternative, reading in alternatives:
                for n in alternative.iter(T + "note"):
                    phrases.append(f"Note on {_form(reading.text)}. " + _words("".join(n.itertext())))
        else:
            source, selected, source_label, edited_label = parts[node]
            original = _words(_reading_text(source, True))
            edited = _words(_reading_text(selected))
            lane.append(Choice(identifier, label, original, edited, source_label, edited_label, note_id))
            phrases = [f"Editorial choice {label}.",
                       f"{source_label} {_form(original)} · {edited_label} {_form(edited)}"]
            for n in source.iter(T + "note"):
                phrases.append(_words("".join(n.itertext())))
        # Only the selected branch contributes running words and visible child loci.
        # The note for an unselected, internally normalized variant records its source form.
        for gap in list(selected.iter(T + "gap")):
            # A gap in the lemma belongs to the visible text. OPM's inherited
            # gap model can emit an empty string in some non-web channels.
            replacement = etree.Element(T + "seg", type="edition-gap")
            replacement.text = _gap_label(gap)
            replacement.tail = gap.tail
            if gap.get(ID):
                replacement.set(ID, gap.get(ID))
            gap.getparent().replace(gap, replacement)
        for child in _children(selected):
            replace(child)
        segment = etree.Element(T + "seg", type="edition-app" if is_app else "edition-choice")
        for attr in (XML + "lang", "rend", "rendition"):
            if node.get(attr):
                segment.set(attr, node.get(attr))
        segment.set(ID, identifier)
        destination = segment
        if any(selected.get(attr) for attr in (ID, XML + "lang", "rend", "rendition")):
            destination = etree.SubElement(segment, T + "seg")
            for attr in (ID, XML + "lang", "rend", "rendition"):
                if selected.get(attr):
                    destination.set(attr, selected.get(attr))
        destination.text = selected.text
        destination.extend(list(selected))
        note = etree.Element(T + "note", place="foot")
        note.set(ID, note_id)
        note.text = " ".join(p for p in phrases if p)
        note.tail = node.tail
        parent = node.getparent()
        parent.replace(node, segment)
        segment.addnext(note)

    replace(text)
    if variants and key:
        back = text.find(T + "back")
        if back is None:
            back = etree.SubElement(text, T + "back")
        register = etree.SubElement(back, T + "div", type="register")
        register.set(ID, new_id("editions-witnesses"))
        etree.SubElement(register, T + "head").text = "Witnesses"
        for witness in key.values():
            paragraph = etree.SubElement(register, T + "p")
            if witness.facs:
                paragraph.set("facs", witness.facs)
            name = etree.SubElement(paragraph, T + "hi", rend="bold")
            name.text = witness.siglum
            if witness.description:
                name.tail = " — " + witness.description

    return ScholarlyData(tuple(variants), tuple(choices), tuple(key.values()))


def prepare_scholarly(root):
    """Return a projected copy and the apparatus records for an interactive reader."""
    projected = deepcopy(root)
    data = _project(projected)
    return projected, data


def validate_scholarly(root):
    """Validate a source parsed with either ElementTree or lxml; leave the source intact."""
    if not any(node.tag in {T + "app", T + "choice"} for node in root.iter()):
        return
    if not isinstance(root, etree._Element):
        root = etree.fromstring(ElementTree.tostring(root, encoding="utf-8"))
    prepare_scholarly(root)
