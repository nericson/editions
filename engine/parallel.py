"""Build a local, page-aligned reader alongside an unpaginated OPM edition."""
from pathlib import Path
from html import escape
import json
import re
import shutil
import zipfile
from collections import defaultdict
from lxml import etree
ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "engine" / "parallel"
T = "{http://www.tei-c.org/ns/1.0}"
ID = "{http://www.w3.org/XML/1998/namespace}id"

def styled(node):
    text = escape(node.text or "")
    for part in node:
        if part.tag != T+"hi" or part.get("rend") != "italic":
            raise ValueError("Unsupported parallel-reader inline element")
        text += "<em>" + styled(part) + "</em>" + escape(part.tail or "")
    return text

def export_text(doc, target):
    title = doc.find(f".//{T}title").text
    author = doc.find(f".//{T}author").text
    chunks = [title,author]
    for node in doc.find(T+"text").iter():
        if node.tag in (T+"head",T+"p"):
            text = "".join(node.itertext()).strip()
            if text != title:
                chunks.append(text)
    target.write_text("\n\n".join(chunks)+"\n",encoding="utf-8")

def build(dest, source, pdf="edition.pdf"):
    load = lambda name: etree.parse(str(source/name),etree.XMLParser(resolve_entities=False,no_network=True)).getroot()
    en,de = load("source.xml"),load("german.xml")
    pages = defaultdict(list)
    matches = {n.get(ID):n for n in en.find(T+"text").iter() if n.get("n")}
    extra = defaultdict(list)
    for key,part in list(matches.items()):
        if part.get("type") == "division":
            extra[part.get("corresp").lstrip("#")].append(matches.pop(key))
    for node in de.find(T+"text").iter():
        n = node.get("n")
        if not n: continue
        num=int(n)
        ident=node.get(ID)[3:]
        kind=node.get("type","h" if node.getparent().get(ID,'').count('-')==1 else "s")
        if node.getparent().get(ID)=="opening" and node.tag==T+"head":
            kind="title"
            translated=escape(en.find(".//"+T+"title").text)
        else:
            other=matches.pop("en-"+ident)
            if other.get("n")!=n or other.tag!=node.tag or other.get("type")!=node.get("type"):
                raise ValueError("Unaligned passage "+ident)
            translated=styled(other)
            for continuation in extra.pop(other.get(ID), []):
                if continuation.get("n") != n:
                    raise ValueError("Paragraph continuation on wrong page")
                translated += '<span class="break"></span>' + styled(continuation)
        if not translated or not styled(node): raise ValueError("Missing text for "+ident)
        pages[num].append(dict(id=ident,k=kind,de=styled(node),en=translated))
    leaves = {int(s.get('n')):s.find(T+'graphic').get('url') for s in de.findall(f"./{T}facsimile/{T}surface")}
    if extra or matches or sorted(pages)!=sorted(leaves) or sorted(leaves)!=list(range(15,61)):
        raise ValueError("Incomplete bilingual set or missing facsimiles")
    (dest/"facsimiles").mkdir(exist_ok=True)
    for n,file in leaves.items():
        if file!=f"facsimiles/p{n}.webp" or (source/file).read_bytes()[8:12]!=b'WEBP':
            raise ValueError("Invalid image for "+str(n))
        shutil.copyfile(source/file,dest/file)
    shutil.copyfile(source/"german.xml",dest/"german.xml")
    export_text(en,dest/"english.txt")
    export_text(de,dest/"german.txt")
    data = dict(pages=pages,subjects=json.loads((source/"subjects.json").read_text()))
    page = (ASSETS/"reader.html").read_text()
    page = page.replace("@PDF@", escape(pdf))
    page = page.replace("<!--DATA-->",json.dumps(data,ensure_ascii=False,separators=(',',':')).replace("</","<\\/"))
    (dest/"parallel.html").write_text(page)
    for name in ("reader.css","reader.js"):
        shutil.copyfile(ASSETS/name,dest/name)
    with zipfile.ZipFile(dest/"parallel-source.zip","w",zipfile.ZIP_DEFLATED) as z:
        for f in ("german.xml","source.xml","english.txt","german.txt",*leaves.values()):
            z.write(dest/f,f)
        for f in ("edition.toml","subjects.json","cover.jpg"):
            if f == "cover.jpg" and not (source/f).is_file(): continue
            z.write(source/f,f)
