// Folios count this rendition. TEI page milestones retain source pagination.
#let sans = ("Source Sans 3", "Noto Sans", "DejaVu Sans")
#let fawn = rgb(cfg.rule)
#let register = grid(columns: (25pt, 1fr), align: left + horizon, gutter: 0pt,
  line(length: 100%, stroke: 2.2pt + accent), line(length: 100%, stroke: .5pt + fawn))
#counter(page).update(int(cfg.first_page))
#set page(width: 6in, height: 9in, binding: if calc.even(int(cfg.first_page)) { right } else { left },
  margin: (inside: 54pt, outside: 44pt, top: 58pt, bottom: 54pt), header-ascent: 15pt, footer-descent: 16pt,
  header: context {
    let n = counter(page).get().first()
    if n != int(cfg.first_page) {
      align(if calc.even(n) { right } else { left },
        text(font: sans, size: 8pt, fill: heading-color, cfg.running_title))
    }
  },
  footer: context {
    let n = counter(page).get().first()
    let even = calc.even(n)
    let folio = text(font: sans, size: 9pt, weight: "semibold", fill: heading-color, str(n))
    let credit = text(font: sans, size: 7.5pt, fill: ink, cfg.citation)
    line(length: 100%, stroke: .45pt + fawn)
    v(3pt)
    grid(columns: if even { (auto, 1fr) } else { (1fr, auto) }, gutter: 12pt,
      if even { folio } else { credit }, align(right, if even { credit } else { folio }))
  })
#set par(justify: true, leading: 7pt, spacing: 7pt, first-line-indent: 13pt)
#show heading: set text(font: body-fonts, size: 15pt, fill: heading-color, weight: "semibold")
#show heading: set par(first-line-indent: 0pt, leading: 3.5pt)
#show heading.where(level: 2): set text(size: 12pt)
#show heading.where(level: 3): set text(size: 11pt, style: "italic")
#show footnote.entry: set text(size: 8.75pt)
#show footnote.entry: set par(leading: 5.5pt, first-line-indent: 0pt)
#set footnote.entry(separator: line(length: 48pt, stroke: .55pt + fawn), indent: 0pt, gap: 4pt)
#let opm-css(name, body) = if name == "block_quote" {
  block(width: 100%, above: 7pt, below: 7pt, inset: (left: 18pt, right: 12pt, top: 1.8pt, bottom: 1.8pt),
    stroke: (left: .8pt + fawn))[
    #set par(first-line-indent: 0pt, leading: 6.3pt)
    #set text(size: 10pt)
    #body
  ]
} else if name == "folio_hebrew" {
  text(font: ("Noto Serif Hebrew", "SBL Hebrew", "Noto Sans Hebrew", "DejaVu Sans"), dir: rtl, lang: "he", body)
} else if name == "folio_foreign" { emph(body) } else { body }
#let folio-colophon() = block(above: 8pt)[
  #set text(font: sans, size: 8pt)
  #set par(first-line-indent: 0pt, justify: false)
  #cfg.imprint #h(3pt) · #h(3pt) #if cfg.rights_url == "" { cfg.rights } else { link(cfg.rights_url, cfg.rights) }
  #if cfg.logo != "" [#linebreak()#box(width: 1.65in, height: .55in)[#image(cfg.logo, width: 100%, height: 100%, fit: "contain", alt: cfg.logo_alt)]]
]
#block(width: 100%, breakable: false, below: 20pt)[
  #set par(first-line-indent: 0pt, justify: false, leading: 3pt)
  #register
  #v(8pt)
  #text(font: sans, size: 8pt, weight: "semibold", fill: accent, cfg.citation)
  #v(8pt)
  #text(size: if cfg.title.len() > 92 { 24pt } else { 26pt }, weight: "regular", fill: heading-color,
        tracking: -.25pt, cfg.title)
  #v(8pt)
  #text(size: 11.5pt, style: "italic", cfg.author)
]
