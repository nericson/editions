# Publication templates

Choose the template when creating an edition. To restyle an existing edition, change `theme` in its `edition.toml` and rebuild. All renditions come from the same TEI text and ODD rules. A template is a project-level visual design, distinct from an OPM feature profile.

| Template ID | Reading type and headings | Print setting | Typical use |
| --- | --- | --- | --- |
| `wls-modern` (default) | Merriweather body, Raleway headings. Midnight Blue headings, Arctic Blue text, Seminary Red links and Fawn Brown rules. | US Letter, 11 pt body, 0.9 in margins, space between paragraphs | General WLS-oriented editions, essays, working publications |
| `scholarly-classic` | Liberation Serif for body and headings, warm dark brown titles, restrained dark red links | A5, 11 pt body, 0.72 in margins, indented paragraphs | Monographs and long-form historical reading |
| `scholarly-octavo` | Libertinus Serif with Georgia and Times fallbacks, ink text and muted red headings | 6 × 9 inches, 11 pt justified body, mirrored margins, title and contents leaves, running heads, independent folios | Historical essays with a continuous reading text |
| `monochrome` | Liberation Serif body, Liberation Sans headings. Black text, charcoal links, gray rules. | US Letter, 12 pt body, 1 in margins, space between paragraphs | Photocopying, grayscale printing, larger proof text |
| `wlq-folio` | Spectral reading text and display titles, Source Sans 3 for publication details, Midnight Blue headings and Seminary Red accents | 6 × 9 in, 11 pt body, 54 pt inside and 44 pt outside margins | New issues of *Wisconsin Lutheran Quarterly* and freshly typeset archival articles |
| `wlq` | TeX Gyre Schola, centered uppercase article titles, italic bylines, charcoal ink on white | 6 × 9 in, 10 pt text, 18 pt first-line indents, 58 pt inside and 48 pt outside margins | Quarterly articles requiring the earlier Schoolbook layout |

The modern palette comes from the seminary’s visual identity standards. The serif text setting, responsive reading measure and print dimensions are decisions for these published editions. The project pairs the seminary’s primary web family, Raleway, with Merriweather as a sustained-reading face. Documents submitted as WLS coursework follow the paper or thesis requirements in the [institutional guidance](sources-and-style.md).

The Quarterly publishes complete HTML articles and downloads through its own issue archive. WLQ Folio is the journal’s current publication design. The Schoolbook specification records measurements for the earlier setting. [WLQ Folio](wlq-folio.md) · [Schoolbook specification](wlq-style.md) · [Journal archive](https://nericson.github.io/wlq/) · [Current five-format specimen](https://nericson.github.io/wlq/style/)

## How the design travels

| Output | Application of the template |
| --- | --- |
| HTML | The standalone reader applies the template’s font stacks, paragraph treatment, line height, reading measure and semantic colors. The modern reader carries its Latin fonts in the file. Links are underlined. |
| Static website | The publication catalogue, parallel readers index, and edition records share a navy masthead, gold rule, and locally hosted Spectral and Source Sans 3 fonts. Both catalogues use a scaled reproduction of the first PDF page for illustrated books. The other covers use the author, title, and edition year from the TEI header. The selected publication template applies to the reading edition and its downloadable formats. |
| Word | Named, editable styles carry the font family, size and spacing. The section uses the template’s trim and margins. Word substitutes fonts when they are unavailable. Install the selected fonts on the editing machine for a closer match. |
| PDF | The typesetting template uses the chosen page size, margins, body size, heading weight, and paragraph treatment. The monochrome design uses solid black for text. Review embedded fonts, glyph coverage, page breaks and notes before release. |
| EPUB | Relative CSS settings for body, headings, links and paragraphs preserve reflow. Readers can override fonts and spacing. Latin and non-Latin text remain Unicode. |
| Markdown | Rendering applications supply the typography. The Markdown design uses an opening title, author/edition line, section headings, paragraphs, emphasis, and footnote references and definitions. All house templates share that semantic representation. |

For mixed scripts, let the system select a Unicode fallback where the primary face lacks a glyph. Verify polytonic Greek, Hebrew pointing and right-to-left order on the actual source in every delivery format that will carry them. The WLS Modern web subsets cover Latin text. The two journal settings pair their distributed reading fonts with editable Word styles. On an editing machine, install the typefaces named by the selected setting. Each license and its upstream distribution are recorded under [assets/fonts](../assets/fonts/SOURCES.md).

## Apparatus and plates

All themes apply their text, heading and note styles to critical editions. The reading text carries the lemma. Apparatus notes identify variant readings and their witnesses, and choice notes identify the forms the editor expanded, regularized or corrected. The print editions fit facsimile plates within the page. The standalone reader and EPUB carry the images for offline access. Use the Markdown-with-images download to keep its relative image links when moving a file. [Critical-edition design and encoding](critical-editions.md)

## Publisher identity

Supply an approved institutional artwork file for a publication carrying the WLS imprint. Keep the original proportions and clear space of the approved logo. Place the authorized PNG alongside the edition’s `source.xml`, then set the filename and its concise text alternative in `edition.toml`.

```toml
publisher_logo = "logo.png"
logo_alt = "Wisconsin Lutheran Seminary"
```

The catalogue record displays the supplied mark with the publication details. The independent specimen uses its own project attribution. Template selection alone does not assign a publisher or imply authorization to use an institutional logo.

## Adding a template

1. Copy [wls-modern.json](../themes/wls-modern.json) to `themes/<template-id>.json`. Use a lowercase, hyphenated filename and set the same `id` inside it. Give it a readable `name`.
2. Set `ink`, `accent`, `paper`, `rule` and `heading_color` with six-digit hex colors. Test links and text on the paper color. Aim for a contrast of at least 4.5:1 for normal text and 3:1 for large text. Decorative rules may be lighter.
3. Set `body_font` and `heading_font` to one family name each. List alternate families in the two CSS fallback fields. Set `heading_weight`, `body_pt`, `line_height` (a multiplier) and `measure_ch` (a nominal reading width). Use `spaced` or `indented` for `paragraph_style`.
4. Choose `letter`, `a5` or `trade-6x9` for `page_size` and supply a positive `margin_in`. Check small trim sizes with long headings, long words, notes, and non-Latin text. Additional page sizes or redistributable font families require corresponding renderer support.
5. Select the new ID in a sample manifest, then run `python editions.py build --include-drafts`. Inspect a narrow browser viewport, a Word editing session, the PDF at print size, the Markdown source, and an EPUB reader with different font settings. Follow the [release checks](edition-spec.md) and retain the same source identifiers when introducing a style.

The template controls presentation. Place structural choices such as alternate readings, page breaks, translations or apparatus markup in the edition’s TEI and processing model. Preserve those distinctions when a reader changes fonts or a publisher changes template.

## Scholarly Octavo

The PDF template uses the TEI main title, author, original title, subtitle, edition date, publisher, responsibility statement, and any paragraphs marked `type="print"` in the editorial declaration. An optional 3:2 landscape cover.jpg in the edition directory supplies the illustration. Use a paragraph of type “cover” for its description and segments in the cover title for line breaks. The website build uses Poppler’s pdftocairo to render the complete typeset cover as a 432 × 648 JPEG. The cover and PDF links use the TEI version in the filename. Increase the version when revising the book so readers receive a fresh copy. The original edition.pdf address remains available for bookmarks. The illustrated cover is followed by a blank verso, a title page with the translator credit, and linked contents. Paragraphs of type “history” in the editorial declaration form the historical introduction. Notes can include linked sources and italic titles. A paragraph of type “art” supplies an illustration credit. The preliminaries use roman numerals. The essay starts at 1 on a recto. For this PDF the processing model omits a separate signature paragraph at the end of the text. Chapter and subsection headings supply bookmarks and the linked contents. Indents separate body paragraphs. The body uses Libertinus Serif from the Typst distribution. The English PDF omits the source page numbers and facsimiles.

The HTML and EPUB use reflowable text, serif fallback families, indented paragraphs and the theme’s title colors. The Word file has named paragraph styles, the same 6 × 9 inch trim and automatic page numbers. Markdown retains heading ranks and textual emphasis. All channels read the continuous English TEI through the existing processing model. The separate comparison view uses the page attributes on aligned segments. The German transcription preserves paragraph divisions even where the English reading text divides a long paragraph.
