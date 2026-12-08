# Command-line edition specification

**Version 1.1 · 7 December 2026**

Every release built from the command line must produce a complete HTML reading text, an editable Word document, a PDF, Markdown, a reflowable EPUB and a static publication site. The five reading formats must represent the same identified edition. The site supplies its public address, credits and download links. A change to the source must flow through a fresh build of all six deliverables.

## Source and editorial responsibility

Use one UTF-8 TEI P5 document as the text of record for each edition. Keep the source, edition settings, style selection and any local assets under version control. Give the edition a durable, lower-case URL slug. Preserve the slug and established section identifiers through a revision so a published citation continues to resolve. Record changes to readings, attribution and editorial policy in the version history.

| Record | Minimum information |
| --- | --- |
| Identification | Supply a title, a responsible author or editor, the publisher, a publication date, an edition designation, and a primary language. Identify a historical work's author and its modern editor or translator separately when known. |
| Textual source | Describe the witness, publication, dataset or original composition in `teiHeader/fileDesc/sourceDesc`. For a transcription, give enough detail to locate its source, such as a shelfmark and folio range or an edition and page range. |
| Rights | Identify the publication's rights in `publicationStmt/availability`, including the license URI when one exists. Record separate terms and credits for translations, photographs and other third-party assets where applicable. Publication requires the rights to distribute the material in each requested format. |
| Editorial policy | State what readers are seeing when spelling, abbreviations, punctuation, corrections, translations, missing text or conjecture affect interpretation. `encodingDesc/editorialDecl` is the place for this in TEI. Make the policy available to readers of editions where these interventions occur. |
| Structure | Encode headings as `div/head`, paragraphs as `p`, editorial notes as `note` and references as `ref`. Give each citable division an `xml:id`. Mark the document language with `xml:lang` and mark language changes when known. |

The edition manifest selects its theme, provides its catalogue description and controls publication status. It can also identify a genre. Derive the bibliographic data and rights displayed in the catalogue and downloads from the TEI header. Never use a visual template to assign a publisher, grant rights or infer institutional approval.

## Processing model and house design

The Open Processing Model implements TEI processing-model rules written in ODD. Start a TEI project from an ODD inheriting `teipublisher.odd` through `schemaSpec/@source`. Use ODD models for decisions that affect meaning, such as which reading appears, where a note is attached and what gets omitted. Document any per-channel exception. A template supplies presentation decisions such as type, measure, paragraph spacing and treatment of headings. Changing a house template must preserve the source readings, contributors, section order and note relationships. [OPM overview](https://opm.e-editiones.org/) · [ODD files](https://opm.e-editiones.org/guide/odd-files/) · [Templates and CSS](https://opm.e-editiones.org/guide/templates-and-css/)

The base ODD and its stylesheet come from TEI Publisher, © 2017–2026 e-editiones and individual contributors, and are distributed under CC BY 4.0. The ODD builds on the TEI Consortium’s Simple Print work, which the upstream notice identifies as CC BY 3.0 / BSD-2-Clause. This project inherits those rules and adapts division anchors, heading levels and paragraph handling, then layers the edition’s own templates and type settings over the resulting structure. Keep these credits with redistributed processing models and CSS. Each publication carries its own rights statement for its editorial content. [Upstream ODD at the pinned release](https://raw.githubusercontent.com/eeditiones/open-processing-model/4e2dfe80d49275e875e821b4eed9392e32ba896a/src/opm/resources/odd/teipublisher.odd) · [Upstream stylesheet](https://raw.githubusercontent.com/eeditiones/open-processing-model/4e2dfe80d49275e875e821b4eed9392e32ba896a/src/opm/resources/odd/tp.css) · [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/) · [OPM licensing guide](https://opm.e-editiones.org/license/)

The default house template is `wls-modern`. Use `wlq-folio` for new *Wisconsin Lutheran Quarterly* contributions. The registry also provides the journal’s Schoolbook setting (`wlq`), `scholarly-classic` and `monochrome`. Record the template identifier in each edition's settings so the command-line build can reproduce the selection. A new template must specify the treatment of all six deliverables, including which visual decisions a plain-text or reader-controlled medium delegates to the reader. [Template specifications](templates.md) · [WLS editorial and visual sources](sources-and-style.md)

## Format contract

The middle column names the corresponding upstream OPM operation. A project wrapper may assemble the catalogue or apply style settings after transformation. The right-hand column defines what a reader must receive. [OPM output formats](https://opm.e-editiones.org/guide/output-formats/) · [Static websites](https://opm.e-editiones.org/tutorials/tei-website/)

| Deliverable | OPM operation | Reader-facing requirements |
| --- | --- | --- |
| HTML | `transform -t web` | Provide a single-document reading text with a descriptive title, language, logical headings, readable line length and addressable sections. Links and notes must be usable by keyboard. A downloadable HTML file must include or travel with the styles and assets it needs. |
| Word | `transform -t docx` | Deliver an editable `.docx` with a real title and named heading and paragraph styles. Preserve paragraphs, emphasis, Unicode characters and the connection between a note call and its text. The headings must be usable for document navigation. |
| PDF | `transform -t typst -o edition.pdf`; alternatively, render OPM `print` HTML with a paged-media engine | Set paper size, margins, type size, folios and note treatment for the chosen template. Deliver selectable, searchable text. Check page breaks, long headings, note numbering and legibility on a grayscale printout. Check for missing glyphs and cropped lines. |
| Markdown | `transform -t markdown` | Supply UTF-8 text with a title, heading hierarchy, paragraph breaks, meaningful emphasis and readable links. Pair each note marker with its note text. The current export uses Markdown footnote syntax, with a call such as `[^note_id]` and a definition beginning `[^note_id]:`. Use a Markdown reader with footnote support to render numbered links. Preserve reading order in a plain-text editor. |
| EPUB | `transform -t epub` | Deliver EPUB 3 with a title, language, identifier, navigation document and spine in reading order. The book must reflow at a larger user-selected font size. Include local images and styles needed for offline reading. Provide numbered notes with a traceable connection to their calls. |
| Static site | `chunk` or a static catalogue assembled from the web rendition | Publish a catalogue entry and a durable landing page for each edition. Identify the work and contributor, open the HTML reader, and link to each downloadable format. Use links that resolve from the site's deployment path. Readers must be able to open a work and retrieve its files using an ordinary static web host. |

## Critical editions and facsimiles

The supported profile includes inline apparatus entries (`app`, `lem`, `rdg`), editorial alternatives (`choice`), and whole-page images in `facsimile/surface/graphic`. Use `listWit` to identify the witnesses associated with a reading. Encode the editor’s interventions separately from differences among witnesses. A reader should be able to tell what the source says, which wording the editor printed, and what evidence supports a variant. [Encoding guide and boundaries](critical-editions.md) · [TEI critical apparatus](https://tei-c.org/release/doc/tei-p5-doc/en/html/TC.html) · [TEI digital facsimiles](https://tei-c.org/release/doc/tei-p5-doc/en/html/PH.html)

| Deliverable | Additional acceptance checks for a critical edition |
| --- | --- |
| HTML | Locate each variant in the text, compare its witnesses, inspect the source and edited forms, and open the corresponding images. The downloaded reader must carry its controls and plates offline. |
| Word and PDF | Keep the chosen reading in the text and its alternatives in a linked or numbered apparatus. Preserve meaningful omissions, witness sigla, image captions and readable embedded plates. |
| EPUB | Preserve the apparatus, witnesses and captions in reading order. Include the images in the package and verify the notes and navigation after reflow. |
| Markdown | Preserve the named witnesses, variant and choice notes, and local image references. Supply a ZIP containing the Markdown file and every required image at its relative path. |
| Static website and source | Show the critical edition in the catalogue and offer the original TEI alone and alongside its image files and manifest in a source ZIP. Readers should be able to inspect or reuse the recorded evidence. |

*The Library Key* uses two original teaching witnesses. Its passage lets an editor verify a change of wording, an omitted sentence, a spelling change and an abbreviation against the corresponding images. Use this source as a fixture when changing the model. Separate rendering decisions are still needed for stand-off apparatus, new layouts, or richer image structures. [Sample source and facsimiles](../editions/the-library-key/) · [Processing-model tests](../tests/)

## Release acceptance

1. Build into an empty output directory. Confirm that the five files and the static pages all derive from the same source revision and template choice.
2. Open one passage in all five renditions. Compare its sequence of words, heading hierarchy, emphasis and note calls with the TEI. In the supplied specimen, the three section headings, both editorial notes and the Greek word **λόγος** make a compact comparison.
3. Open the Word navigation pane, inspect the PDF at print size, open the EPUB in a reader and validate the EPUB package with EPUBCheck. Read the Markdown as plain text. Check the HTML reader at desktop and phone widths using a keyboard.
4. Serve the built directory over HTTP at the intended site path. Follow the catalogue entry, section links and each download. Open an edition by its direct address. Confirm that assets resolve after a fresh load. A later build must keep all other published editions accessible.
5. Check title, attribution, edition statement and rights against the source. For an editorial change, keep a record of the release and a means to restore the preceding public version.

The format checks above are the publication editor's acceptance criteria. The repository's automated build can verify a subset. Visual proofs, glyph coverage and the handling of a new textual feature still require inspection of the generated work.
