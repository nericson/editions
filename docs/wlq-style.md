# Wisconsin Lutheran Quarterly · Schoolbook setting

The journal uses WLQ Folio for its current site and newly typeset editions. Editors can select this Schoolbook setting when reproducing the earlier interior. [Current WLQ Folio design](wlq-folio.md)

Select `theme = "wlq"` in an edition’s `edition.toml` for the Quarterly’s single-column, Schoolbook-style reading design. This profile takes its measurements from an editor-supplied *Wisconsin Lutheran Quarterly* interior proof. Page references below identify the source of a design decision. The first page supplied is the contents page. Exterior cover design would require a separate specimen.

## Reading the printed issue

Measurements are in PostScript points, 72 to the inch. Sizes and leading are typical values measured from the PDF. Leading varies slightly between pages, particularly around original-language text.

| Element and specimen pages | Observed treatment |
| --- | --- |
| Page and text area, pp. 3–5 | Trim is 432 × 648 pt (6 × 9 in). The 326 pt column begins 58 pt from the left on rectos and 48 pt on versos, giving 58 pt inside and 48 pt outside. A typical continuation page’s first text baseline is about 65 pt from the top. |
| Type and ink, throughout | New Century Schoolbook LT Std roman, italic and bold. The inspected text resolves to dark charcoal `#231F20` on white. Greek uses SBL Greek, with SBL BibLit also present. Polytonic Greek and Hebrew occur in the issue. |
| Contents, p. 1 | A two-line journal wordmark sits above a centered italic 9 pt faculty credit. Two 0.5 pt rules frame a centered 12 pt volume / number / season and year line. The season and year are bold. The three centered 10 pt bold groups are **Articles**, **News and Comments** and **Reviewers’ Desk**. Entries run 9/11 pt, with a 12 pt continuation indent, dot leaders and a right-aligned opening folio. |
| Masthead and imprint, p. 2 | The staff and publication details begin well below the top of the page. A small centered bold journal name introduces left-aligned staff roles and names. Contact, publication and rights information follows in approximately 7.5/9 pt type. |
| Article and foreword openers, pp. 3, 6, 27 | The centered roman title starts on a baseline about 69 pt from the top. Main article titles are 15 pt uppercase on about 16–17 pt leading. The foreword also uses mixed case. The centered 10 pt italic byline and text each have a distinct space above. A roughly 26.6 pt initial occupies the first two lines of the body. |
| Article prose, quotations and subheads, pp. 3–5, 11, 45 | Justified 10 pt prose on roughly 12 pt leading. Ordinary new paragraphs have an 18 pt first-line indent. A sustained quotation is set at 9/11 pt with 24 pt side insets. Principal subheads are centered 10 pt bold. Preserve changes of emphasis within these elements. |
| Notes, pp. 3, 6, 27 | Raised calls lead to numbered footnotes at the foot of the page. Notes are generally 8/10 pt. A 72 pt horizontal rule, 0.5 pt thick, begins at the text margin above the note area. |
| Running matter, pp. 3–7 | The 10 pt folio sits at the outside top corner, baseline near 41 pt. Continuation pages have an approximately 8 pt running head toward the binding. A 7 pt issue citation sits at the foot toward the binding, baseline near 613 pt. Article openers retain the folio and may omit the running head. |
| News and Comments, pp. 64, 67 | The department opener reads “News & Comments” in centered 16 pt capitals. Individual contributions have left-aligned bold small-cap heads, with larger initial capitals. The body runs approximately 9.75/11.8 pt with a 12 pt first-line indent. An italic contributor signature and short centered ornament can mark the end of a contribution. |
| Reviewers’ Desk, pp. 79–80 | Centered 15 pt department title. An inset 10 pt bibliographic lead gives the reviewed title in bold, followed by author and publication details in roman. The review body runs about 9.25/11–11.25 pt with 12 pt indents. The reviewer’s italic signature is aligned toward the right. |

## Decisions for a digital edition

Use TeX Gyre Schola as the distributable Schoolbook face with Century Schoolbook or Georgia as fallbacks. HTML, PDF and EPUB can carry Schola with the publication. Word uses the installed face. Keep italics visually distinct. Retain the charcoal ink and white paper. Put the title into the source with its editorial capitalization. Apply display capitals and small capitals in the stylesheet or document style so the original spelling survives copying, searching and assistive reading.

Carry journal title, volume, number, season and year together. Each contribution needs a title, department, stable identifier and any credited contributor. Keep the **reviewer** as the contributor and the **reviewed work’s author** in its bibliographic lead. Copy opening folios and page spans from the issued print version when available. Only source folios can serve as print citations.

For an abbreviated running title, add a second `title` with `type="short"` in the TEI `fileDesc/titleStmt`. For the issue citation, record the journal title and `biblScope` values with units `volume` and `issue` in `fileDesc/seriesStmt`. Give the `publicationStmt/date` a readable season and year alongside its machine-readable date.

The table defines the design targets. The shared CLI supplies contribution renditions. The journal issue record supplies the masthead, issue identity, contents order and links. The exact staff list, folios, imprint, running heads and article-specific typography of a complete printed issue require issue-level composition and a publisher-approved proof.

| Delivery | WLQ treatment |
| --- | --- |
| **HTML reader** | Set a responsive single column, at most 65ch, in flush-left Schoolbook text with 1.55 line height. Center the main display heading and italic byline. Keep section heads centered and bold, the next level visually subordinate, and all headings in document order. Use a modest inset for quotations and a traceable link from each note call to its text. Enhance the initial in supporting browsers and keep the opening word selectable. |
| **Word** | Use a 6 × 9 in section and editable named styles for the title, headings, body and quotations. Target 10/12 pt prose, an 18 pt first-line indent, centered 10 pt bold main section heads, 9/11 pt quotations and 8/10 pt notes. Use the identified Schoolbook face on the editing machine. Keep the opening paragraph flush left and its first word intact. Preserve editable title, author, note numbers and original-language text. |
| **PDF** | Target the source trim, mirrored measure, paragraph indentation and note size. Give display titles enough space to wrap on the small page. Set main section heads in centered 10 pt bold. Keep a heading with its first paragraph and size note blocks for the page. Open with a full, flush-left first word. Embed suitable fonts and keep text searchable. Verify running matter at issue layout. A standalone contribution’s generated page number identifies its own PDF. |
| **Markdown** | Use one title, an italic contributor line, hierarchical headings, ordinary paragraphs, block quotations and footnote calls and definitions. Express a review’s lead and signature in reading order. Preserve Unicode and emphasis. Supply image assets with the Markdown download where an edition has plates. |
| **EPUB 3** | Use relative sizes, reflowable paragraphs, a navigation document, an italic byline and an inset quotation style. Let the reader enlarge type or choose a font and colors. Keep each note and image caption in reading order. Use source page labels only when available. |
| **Journal website** | Use a text masthead or approved journal artwork, a visible issue identity and the source department sequence. Link the archive to a stable issue record and each available reading text or download. Permit long titles to wrap independently of folios. Use real navigation, headings and links. Communicate the distinction between preview material, contents and full text at the link where a reader chooses a format. |

For a scholarly contribution, preserve the chosen reading in the text, alternate readings and witnesses in the apparatus, and captions with related facsimiles. Label an editorial note and a textual variant separately. Preserve script and direction changes in the source. Proof vowel points, combining accents, final characters, punctuation and line breaks in a mixed Greek, Hebrew and Latin passage across all released renditions. [Scholarly encoding and facsimiles](critical-editions.md)

## Editorial proof

1. Compare the issue identifier, contents order, contributor credits and cited print folios against the authorized issue record. Read a review’s lead and signature together to check attribution.
2. Inspect a long title, quotation, note call and multilingual paragraph at print size. In a browser and an EPUB reader, repeat at a narrow width and with enlarged type. Read the same passage in editable Word and plain Markdown.
3. Follow each advertised reading and download link from the published issue page. Check the identification and access status shown to the reader against the contents of the file.

The issue specimen informs typography and page composition. Use the publication’s rights and editorial records when selecting public text, artwork, masthead details and downloads. For new editorial copy, follow the project’s WLS and SBL guidance. [Editorial sources](sources-and-style.md) · [Template registry](templates.md) · [Edition specification](edition-spec.md)
