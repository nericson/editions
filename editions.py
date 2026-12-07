#!/usr/bin/env python3
"""Create, validate and publish TEI editions from the command line."""
import argparse
from datetime import date
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

from engine.metadata import SLUG, load_edition

ROOT = Path(__file__).resolve().parent
COLLECTION = ROOT / "editions"
SITE = ROOT / "_site"

def templates():
    return sorted(p.stem for p in (ROOT / "themes").glob("*.json"))

def scaffold(slug, title, style):
    if not SLUG.fullmatch(slug):
        raise ValueError("Use a lowercase slug such as letters-from-mequon.")
    if not title.strip():
        raise ValueError("Provide a title.")
    target = COLLECTION / slug
    if target.exists():
        raise ValueError(f"{target} already exists. Choose a new slug.")
    today = date.today().isoformat()
    xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<TEI xmlns="http://www.tei-c.org/ns/1.0" xml:id="{slug if slug[0].isalpha() else 'ed-' + slug}" xml:lang="en">
  <teiHeader>
    <fileDesc>
      <titleStmt><title>{escape(title)}</title><author>REPLACE: author or editor</author></titleStmt>
      <editionStmt><edition n="1.0">First edition</edition></editionStmt>
      <publicationStmt>
        <publisher>REPLACE: publisher</publisher><date when="{today}">{today}</date>
        <availability><p>REPLACE: state publication rights and terms</p></availability>
      </publicationStmt>
      <sourceDesc><p>REPLACE: identify the source or describe original authorship</p></sourceDesc>
    </fileDesc>
  </teiHeader>
  <text><body><div xml:id="opening"><head>Introduction</head><p>REPLACE: edition text</p></div></body></text>
</TEI>
'''
    with TemporaryDirectory(dir=COLLECTION, prefix=".init-") as scratch:
        folder = Path(scratch) / slug
        folder.mkdir()
        (folder / "source.xml").write_text(xml, encoding="utf-8")
        (folder / "edition.toml").write_text(
            f'theme = "{style}"\ndescription = "REPLACE: catalogue summary"\ngenre = "Edition"\npublish = false\n',
            encoding="utf-8")
        folder.rename(target)
    print(f"Created editions/{slug}/. Edit source.xml and edition.toml; preview with build --include-drafts.")

def catalogue():
    from engine.site import load_theme
    entries = []
    for directory in sorted(COLLECTION.iterdir()):
        if directory.is_dir() and not directory.name.startswith("."):
            try:
                entry = load_edition(directory)
                load_theme(entry["theme"])
            except (OSError, ValueError, ET.ParseError) as exc:
                raise ValueError(f"editions/{directory.name}: {exc}") from exc
            entries.append(entry)
    return entries

def build(entries):
    from engine.render import render
    from engine.packages import write_packages
    from engine.site import load_theme, write_site
    from engine.verify import verify
    from filelock import FileLock
    backup = ROOT / ".editions-backup"
    lock = FileLock(ROOT / ".editions-publish.lock")
    with lock:
        if backup.exists() and not SITE.exists():
            backup.rename(SITE)
    with TemporaryDirectory(dir=ROOT, prefix=".editions-build-") as tmp:
        out = Path(tmp) / "public"
        out.mkdir()
        for entry in entries:
            slug = entry["slug"]
            dest = out / "editions" / slug
            dest.mkdir(parents=True)
            source = COLLECTION / slug / "source.xml"
            if entry["logo"]:
                shutil.copy2(source.parent / entry["logo"], dest / entry["logo"])
            print(f"Rendering {slug} ({entry['theme']})", flush=True)
            render(source, dest, load_theme(entry["theme"]), entry)
            shutil.copy2(source, dest / "source.xml")
            write_packages(dest, source.parent / "edition.toml", entry)
        write_site(out, entries)
        verify(out, entries)
        with lock:
            if backup.exists():
                shutil.rmtree(backup)
            if SITE.exists():
                SITE.rename(backup)
            try:
                out.rename(SITE)
            except OSError:
                if backup.exists() and not SITE.exists():
                    backup.rename(SITE)
                raise
            if backup.exists():
                shutil.rmtree(backup)
    print(f"Built and verified {len(entries)} edition(s) in _site/.")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init", help="start an unpublished edition")
    init.add_argument("slug")
    init.add_argument("--title", required=True)
    init.add_argument("--template", choices=templates(), default="wls-modern")
    commands.add_parser("templates", help="list installed style templates")
    commands.add_parser("check", help="validate all edition manifests and TEI header requirements")
    for name in ("build", "verify"):
        sub = commands.add_parser(name, help=f"{name} the complete static site")
        sub.add_argument("--include-drafts", action="store_true", help="also include drafts for local review")
    serve = commands.add_parser("serve", help="preview an existing build on this computer")
    serve.add_argument("--port", type=int, default=8000)
    args = p.parse_args()
    if args.command == "templates":
        print("\n".join(templates()))
    elif args.command == "init":
        scaffold(args.slug, args.title, args.template)
    elif args.command == "serve":
        if not (SITE / "index.html").is_file():
            raise ValueError("Build the site before previewing it.")
        with ThreadingHTTPServer(("127.0.0.1", args.port), partial(SimpleHTTPRequestHandler, directory=SITE)) as server:
            print(f"Preview at http://127.0.0.1:{server.server_port}/", flush=True)
            server.serve_forever()
    else:
        entries = catalogue()
        if args.command == "check":
            print(f"Checked {len(entries)} edition(s).")
            return
        selected = [e for e in entries if args.include_drafts or e["publish"]]
        if args.command == "build":
            build(selected)
        else:
            from engine.verify import verify
            verify(SITE, selected)
            print(f"Verified {len(selected)} edition(s).")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except (OSError, ValueError, ET.ParseError) as exc:
        sys.exit(str(exc))
