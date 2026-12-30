# Editions

Editions publishes a TEI source as **standalone HTML, Word, PDF, Markdown, and EPUB**, then places all five renditions and the source XML in a static catalogue. The default **WLS Modern** design pairs Merriweather reading text with Raleway headings, Midnight Blue titles, and Seminary Red accents. The journal’s **WLQ Folio** design pairs Spectral with Source Sans 3 for its site and new 6 × 9 inch article editions. Other templates cover traditional scholarly editions, grayscale proofs and the Quarterly’s earlier Schoolbook setting.

[Open the publication catalogue](https://nericson.github.io/editions/) · [Explore the critical edition, *The Library Key*](https://nericson.github.io/editions/editions/the-library-key/) · [Read the prose specimen](https://nericson.github.io/editions/editions/reading-an-edition/) · [Browse the separate WLQ journal site](https://nericson.github.io/wlq/)

## Specifications

| Document | Use it to |
| --- | --- |
| [Command-line edition specification](docs/edition-spec.md) | Determine what every edition must deliver and how to verify each format. |
| [Critical editions](docs/critical-editions.md) | Encode witnesses, variant readings, editorial alternatives, and linked facsimile plates. |
| [Templates and design tokens](docs/templates.md) | Choose a style or add a new one without changing the source text. |
| [WLQ Folio](docs/wlq-folio.md) | Apply the journal’s current design to new issues and articles. Compare [the five-format specimen](https://nericson.github.io/wlq/style/). |
| [WLQ Schoolbook setting](docs/wlq-style.md) | Reproduce the measured six-by-nine print layout with the original `wlq` template. |
| [Editorial and visual sources](docs/sources-and-style.md) | Distinguish WLS institutional requirements, academic editorial practice, and publication-design choices. |
| [Publishing guide](docs/publishing.md) | Add or revise an edition, review it locally, deploy it on GitHub Pages, or restore a previous release. |

Each edition lives in `editions/<slug>/`. Its `source.xml` holds the text, bibliographic description, responsibility, and rights. Its `edition.toml` selects a template, provides the catalogue description, and controls publication. For an official WLS publication, supply the approved tower-and-wordmark artwork using the publisher-logo settings in the template guide. The [sample source](editions/reading-an-edition/source.xml) and [manifest](editions/reading-an-edition/edition.toml) show a complete release.

## Publishing

From a local clone, use Python 3.12 and install the dependencies in a virtual environment.

```sh
git clone https://github.com/nericson/editions.git
cd editions
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python editions.py templates
python editions.py init parish-library --title "The Parish Library" --template wls-modern
```

1. Edit the two files created in `editions/parish-library/`. Replace the starter text and record the rights to publish the work.
2. Run `python editions.py build --include-drafts` and `python editions.py serve`. Open the local address printed by the server, follow the edition link, and inspect the five formats.
3. Set `publish = true` in the manifest when the edition is ready. Create a pull request with the source and manifest. Unpublished or embargoed sources can be kept in a local working copy until cleared for the public repository.
4. Merge the reviewed change into `main`. GitHub Actions rebuilds the catalogue, checks the files and links, validates the EPUBs with EPUBCheck, and publishes the site on GitHub Pages. Updates use the same slug and public address.

To rebuild just the public catalogue locally, run `python editions.py build`. The `_site/` directory contains the complete site and can be deployed on any conventional static web host.

## Implementation

[Open Processing Model](https://opm.e-editiones.org/) and the [project ODD](engine/edition.odd) transform the TEI source. The renderer applies the selected theme to the individual formats, and a small static generator assembles the catalogue. *Reading an Edition* demonstrates prose, notes, and accented Greek. *The Library Key* adds two collated witnesses, a lexical variant, an omission, an expanded abbreviation, a regularized spelling, and two facsimiles. The editor’s lemma and its alternatives use the same evidence in every format. The original TEI and its images are also downloadable together as a reusable source package. [Critical-edition source](editions/the-library-key/source.xml) · [Encoding and supported scope](docs/critical-editions.md)

This is an independent publishing project. A template selection does not assign an institutional imprint. Each edition identifies its publisher and rights in its own TEI header.

## Parallel readers

[Browse the collection](https://nericson.github.io/editions/readers/) or [open August Pieper’s 1919 essay](https://nericson.github.io/editions/editions/pieper-reconstruction/parallel.html). The index also links to the three Calov volumes at their existing host. The comparison workspace follows the pane, search, citation, and display conventions of the WLS Calov reader. It has no dependency on the Calov editorial service.

For Pieper, edit the continuous English in `editions/pieper-reconstruction/source.xml` and the historical German in `german.xml`. Each German segment has a corresponding English segment identified by the same printed page and block number. An English continuation paragraph within that block has type `division` and points back to the first English segment. The reader collects those paragraphs and shows them with one German counterpart. Keep the identifiers stable. Subject headings and printed page locations are in `subjects.json`. The 46 full-color WebP pages under `facsimiles/` were converted from the individual embedded images in the supplied scan without resizing or retouching.

The build checks alignment, exports plain text in both languages and bundles the two TEI files with their facsimiles. The separate reader index is maintained in `assets/readers/index.html` and published at `readers/`. The illustrated English PDF credits GPT-Astra 6.3 as translator and opens with a historical introduction. The About panel records uncertain readings and editorial interventions.
