# Wisconsin Lutheran Quarterly · WLQ Folio

**Publication template** `wlq-folio` · [Theme tokens](../themes/wlq-folio.json) · [Journal](https://nericson.github.io/wlq/) · [Specimen in five formats](https://nericson.github.io/wlq/style/)

WLQ Folio is the house design for new journal issues and newly typeset archival contributions. Spectral gives the journal its reading voice. Source Sans 3 carries compact information such as issue identification and folios. The digital cover uses the geometry of a bound volume. Inside, a fine rule, an occasional red stroke and generous margins give the reader quieter cues.

Select `theme = "wlq-folio"` in the contribution’s `edition.toml`. An existing contribution can be restyled from its TEI. The historical `wlq` identifier selects the Schoolbook setting. [Schoolbook specification](wlq-style.md) · [Journal publishing guide](https://github.com/nericson/wlq/blob/main/docs/publishing.md)

## Color and material

| Color | Value | Role |
| --- | --- | --- |
| Midnight Blue | `#002140` | Journal identity, large titles and the field of the digital cover. |
| Arctic Blue | `#273739` | Long-form text and high-contrast information. |
| Seminary Red | `#830B0D` | Links, a short opening rule and selected section cues. |
| Fawn Brown | `#A88B69` | Fine rules and warm tints. Use dark ink for words placed on pale tints. |
| Light Gamboge | `#F6C979` | Small warm details against the dark cover. |
| Warm ivory | `#F9F7F1` | Screen paper. White paper carries the print interior. |

The five named institutional colors come from Wisconsin Lutheran Seminary’s *2023 Visual Identity Standards Quick Guide*. The ivory, cover drawing, choice of typefaces and their editorial roles are design decisions for the Quarterly. In grayscale the title’s scale, a note’s number, an underlined link and a change of rule weight still identify their functions. [WLS palette and print color values](sources-and-style.md)

## Cover, contents and article

- **Digital cover.** Set the issue’s real volume, number and date on a Midnight Blue field. Nested arcs and offset planes pick up the curve of turning leaves. Let this be the largest area of ornament in the issue. Identify the historical journal title when the issue appeared under an earlier name. Preserve an original cover or title leaf as a separate facsimile when one is supplied.
- **Contents.** Group entries under their printed departments in source order. Give the contribution title first priority, followed by its writer, print folio and available reading format. Align the folios for scanning. Allow the title and byline to wrap on a phone. A local article title opens the full text at its permanent address.
- **Article opening.** Set the title in Spectral, retaining the author’s capitalization. Give an italic byline room below it. Keep the volume, issue and date visually distinct in sans serif. The short red stroke and fine Fawn rule introduce the text without competing with a title that runs to several lines.
- **Reading page.** Use a single column with a measure near 65 characters on a large screen. Set paragraph spacing, indents and section headings consistently within a format. Set extended quotations off with an inset. Preserve meaningful italics and bold. Keep notes, plate captions and page references quieter than prose but legible at ordinary reading size.

## Production across formats

| Surface | Design and behavior |
| --- | --- |
| Journal site | Use an ivory ground and a type-led masthead. Feature an issue with its digital cover, then give direct routes to its contents and to articles. Let the composition stack naturally on a phone. Article tools, downloads and citations belong outside the running text. An external full-text link identifies where the reader will go. |
| Standalone HTML | Give the article its own title, contributor line, edition identification and one readable column. Use fluid type and generous line height. Preserve internal note links, page markers and the original language of each passage. Package reading fonts and any plates for offline use. |
| Typeset PDF | Use a 6 × 9 inch leaf with mirrored margins. Start with a mixed-case display title, a byline and the opening rule. Set the body in Spectral at 11 pt and footnotes smaller. Keep a heading with its first paragraph. Use sans serif for running information and folios. Print a spread at actual size to check the gutter, note rule, line breaks and outer folios. |
| Editable Word | Give the document the same trim, margins and hierarchy as the typeset PDF. Use real title, paragraph and heading styles, editable footnotes and page fields. The document embeds the editable Spectral and Source Sans 3 faces and includes their license notices. Test a long title and a page with several notes in the target editor. |
| EPUB | Keep a reflowable chapter sequence. Use relative type sizes, hanging or indented material where appropriate, and restrained rules. Preserve titles, contributor information, note identities, plate captions and edition credits when a reader enlarges text or changes the application’s fonts and colors. |
| Markdown | Place the title, author, section headings, quotations and footnote definitions in ordinary Markdown. Keep citations, page references and Unicode in reading order. The host reader supplies typography and color. When a publication contains plates, distribute the Markdown-and-images package. |

### Typeset article measurements

The 432 × 648 pt page has a 334 pt text column. Allow 54 pt at the binding, 44 pt at the fore edge, 58 pt at the head and 54 pt at the foot. Mirror the inside and outside margins on facing pages.

| Element | PDF setting |
| --- | --- |
| Opening | A 25 pt Seminary Red stroke meets a fine Fawn rule. The issue citation, title and author align at the same left edge. |
| Title and byline | Spectral 26 pt roman, with a 24 pt setting for long titles. The byline uses 11.5 pt italic. |
| Prose and subheads | Spectral 11 pt on approximately 14.25 pt baselines, with a 13 pt first-line indent. Major and minor subheads use 15 pt and 12 pt semibold respectively. |
| Quotations and notes | Quotation text uses 10 pt with an 18 pt inset and a Fawn rule. Footnotes use 8.75 pt beneath a 48 pt separator. |
| Running matter | A short running title begins on the first continuation page. A fine line separates the footer from the body. The source citation sits toward the binding and the folio toward the fore edge. |

The standalone screen reader targets a 65-character measure and a 1.62 line-height. Body type ranges from 1.1 to 1.24 rem and remains responsive to the reader’s chosen root font size. [Article stylesheet](../engine/folio.css) · [PDF composition](../engine/folio.typ)

## Citing the printed source

An archival article may identify three different things on the same screen. The **source page** marks the boundary in the issue being transcribed. A **facsimile** shows the printed leaf. A **typeset PDF** gives the reflowed article its own pages and folios. Cite the source volume, issue and printed page range. Keep the original issue PDF or offprint separately identifiable in the download list.

In notes and apparatus, retain the distinction between an author’s citation, an editor’s intervention and a witness’s reading. A raised note call needs a recoverable number and, in HTML, a return path. Use `xml:lang` where the language changes and preserve direction and combining marks in Hebrew. Check polytonic Greek, Hebrew pointing, sigla, italicized foreign words and typographic quotes in each rendition carrying them. Spectral and Source Sans 3 cover different character sets. Use appropriate Unicode fallback fonts for the source. [Critical-edition conventions](critical-editions.md) · [Font files and licenses](../assets/fonts/SOURCES.md)

## Proof a release

1. Open the issue contents and follow an article title to a full paragraph. Enlarge the text and repeat at phone width. Check a long byline, a departmental heading and the issue’s earliest and latest print-page links.
2. Compare the same passage across the standalone HTML, Word, PDF, Markdown and EPUB. Include a note, a section change or an original-language word when the contribution has one. Open the site and its downloaded reading copy offline.
3. Inspect an opening and a continuation in the typeset PDF. Check the title at the top, the amount of text beneath it, the running folio and the last note above the foot of the page. Compare the cited source page with the original scan.
4. Read the title and article text with images hidden or the ebook reader’s font override enabled. Verify that access labels, contribution titles, note numbers and captions still convey the information a reader needs. [Full edition acceptance checks](edition-spec.md)
