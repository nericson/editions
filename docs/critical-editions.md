# Editing a text with variants and facsimiles

In *The Library Key*, witness A puts a key in a **blue cup**. Witness B puts it in an **oak box** and leaves out a sentence about a ribbon. Both witnesses spell a verb **shew**. The edited text prints **show**. A reader should be able to tell which differences belong to the witnesses, which changes an editor introduced, and where to inspect the evidence. Both documents are original teaching specimens composed and typeset for this edition. [Open the sample and downloads](https://nericson.github.io/editions/editions/the-library-key/) · [See the encoded source](../editions/the-library-key/source.xml)

## Try the sample

Open **Read edition** and select **Witness B** under **Reading**. At the first recorded variant the key moves to the oak box. At the next marker an omission is displayed in place of A’s ribbon sentence. Under **Editorial forms**, choose **Source forms** to see “Thurs.” and “shew.” Select **A1** to inspect who attests each reading. Use **Enlarge image** to inspect the copy slip. With scripting disabled, the edited text, notes, witness key and both plates remain available in reading order.

The witness selector changes only the loci encoded in the apparatus. An unattested reading is marked separately from an explicit omission. The PDF, Word, Markdown and EPUB editions carry a fixed edited text with all the comparison evidence in their notes and plate sections.

## Encode witnesses and variants

Identify each witness once in the TEI header’s `fileDesc/sourceDesc/listWit`. Use a durable `xml:id` for references. The displayed siglum comes from `n`, a child `<abbr type="siglum">`, or the identifier, in that order. Describe how a reader can identify the document, including its holding institution and shelfmark when applicable.

```xml
<listWit>
  <witness xml:id="A" n="A">Loose sheet, set in serif type.</witness>
  <witness xml:id="B" n="B">Copy slip, set in monospaced type.</witness>
</listWit>
```

For inline parallel segmentation, place an `app` at the exact point of variation in the running text. Give it one `lem` for the editor’s selected reading and one or more `rdg` elements for the alternatives. Point each attested reading to its witnesses with `wit`. A space-separated list such as `wit="#A #C"` identifies multiple witnesses for one reading. Include only the words that vary. Keep adjacent common words and punctuation outside the entry.

```xml
the <app xml:id="container"><lem wit="#A">blue cup</lem><rdg wit="#B">oak box</rdg></app> beside the clock.
```

An empty reading records an omission by its named witness. A missing witness reference by itself establishes nothing about that witness’s text. The sample gives B an explicit empty reading. Its editorial commentary explains why the relative chronology of the two forms remains open.

```xml
<app xml:id="ribbon"><lem wit="#A">The red ribbon is tied to its bow.</lem><rdg wit="#B"/></app>
```

Describe the basis of the edited text in `encodingDesc/editorialDecl`. The sample declares its apparatus method using `<variantEncoding method="parallel-segmentation" location="internal"/>`. Preserve established entry identifiers when revising an edition. [TEI Guidelines, Critical Apparatus](https://tei-c.org/release/doc/tei-p5-doc/en/html/TC.html)

## Encode an editorial intervention

Use `choice` for two editorial representations of the same text. The profile handles three pairs.

| Source form | Edited form | Example |
| --- | --- | --- |
| `orig` | `reg` | `<choice xml:id="shew"><orig>shew</orig><reg>show</reg></choice>` |
| `abbr` | `expan` | `<choice xml:id="thursday"><abbr>Thurs.</abbr><expan>Thursday</expan></choice>` |
| `sic` | `corr` | `<choice xml:id="correction"><sic>teh</sic><corr>the</corr></choice>` |

The text opens with edited forms. The apparatus preserves both forms and identifies the intervention. A diplomatic display applies the source forms at encoded choices. A diplomatic display of the selected base text still contains that base text’s readings at unaltered variant sites. [TEI Guidelines, choice](https://tei-c.org/release/doc/tei-p5-doc/en/html/ref-choice.html)

## Attach a page image

Place each PNG or JPEG in the edition directory, normally in a `facsimiles/` subdirectory. Declare one local image for each identified `surface`. Place a concise plate title in `n`, a caption or credit in `surface/desc`, and a useful visual description in `graphic/desc`. Give source and rights information for the reproduction. The specimen’s CC0 dedication covers both the letter and the images.

```xml
<facsimile>
  <surface xml:id="leaf-a" n="A · Loose sheet">
    <desc>Teaching witness A. Editions Project, 2026. CC0 1.0.</desc>
    <graphic url="facsimiles/witness-a.png" mimeType="image/png">
      <desc>Cream-colored sheet in serif type. The line about the blue cup is followed by the ribbon sentence.</desc>
    </graphic>
  </surface>
</facsimile>
```

The sample also gives each `witness` its own `facs` pointer so the witness key and reader can identify the corresponding plate. Give the relevant passage a `facs` attribute, for example `<p xml:id="key-letter" facs="#leaf-a #leaf-b">`. Readers can then move from that passage to either plate. Use the full TEI source and image files together when redistributing the encoded edition. [TEI Guidelines, facsimile](https://tei-c.org/release/doc/tei-p5-doc/en/html/ref-facsimile.html)

## What readers receive

| Format | How to use the evidence |
| --- | --- |
| HTML reader and standalone HTML | Read the edited text, change the display of editorial choices, inspect readings and their witnesses, and follow the plate references. The downloaded HTML carries both images for offline use. |
| Word | Read the selected text, follow native numbered footnotes for the readings and editorial choices, and inspect the embedded witness images. The word-processing document remains editable. |
| PDF | Read the selected text with a printable apparatus and full page images. Use the plate titles and sigla to compare the witnesses. The running text and notes are searchable. |
| Markdown | Read the selected text and footnote definitions in a plain-text editor, or use a Markdown viewer with footnote support. For offline plates download the Markdown ZIP and keep its relative paths intact. |
| EPUB | Follow numbered notes within the book and navigate to the plates. Both images travel inside the EPUB. The ebook reader controls zoom, navigation gestures and text size. |
| TEI source | Download the source bundle for the XML, manifest and original image assets. The separate XML download is also available for direct inspection or comparison. |

## Proof the release

Run `python editions.py check` and `python editions.py build`, followed by `python -m unittest discover -s tests -v`. The release tests use the two published examples and Poppler’s `pdftotext` and `pdfimages` commands. The publishing workflow also runs EPUBCheck. For your own text, select passages that exercise your editorial decisions. Compare a lemma and an alternative against the identified plates. Follow a note in each reading interface, read the Markdown bundle offline, and inspect the printed PDF at its intended size. Verify that a genuinely empty reading remains distinguishable from a witness whose text is unknown or unavailable.

A named `rdgGrp` can group alternatives. Put witness pointers directly on each `lem` or `rdg`. An editorial `choice` may occur inside a reading. For an unselected variant containing a choice, the apparatus retains its edited and source forms. Use separate loci for nested apparatus entries or an apparatus inside a `choice`. When the text requires a conjectural or uncertain reading, retain explicit responsibility and certainty in the TEI and review their presentation in the notes.

The implemented profile uses an internal inline apparatus and locally packaged whole-page facsimiles. Stand-off apparatus, double-end-point attachment, cropped zone views, tiles and remote IIIF image services require further profiles. Supply a local reproduction and `surface` for a page you want included in offline editions.
