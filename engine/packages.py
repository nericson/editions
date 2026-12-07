"""Portable downloads for editions whose Markdown and TEI reference images."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

MARKDOWN_BUNDLE = "edition-markdown.zip"
SOURCE_BUNDLE = "edition-source.zip"


def members(edition):
    """List archive members as paths relative to the extracted edition directory."""
    images = list(edition.get("facsimile_images", ()))
    if not images:
        return {}
    if edition.get("logo") and edition["logo"] not in images:
        images.append(edition["logo"])
    return {
        MARKDOWN_BUNDLE: ["edition.md", *images],
        SOURCE_BUNDLE: ["source.xml", "edition.toml", *images],
    }


def write_packages(folder: Path, manifest: Path, edition: dict):
    for name, paths in members(edition).items():
        with ZipFile(folder / name, "w", compression=ZIP_DEFLATED) as archive:
            for path in paths:
                archive.write(manifest if path == "edition.toml" else folder / path, path)
