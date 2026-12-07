// Article pages. Horizontal margins mirror across the spread.
#let running = context {
  let n = counter(page).get().first()
  let folio = text(size: 10pt, str(n))
  let title = text(size: 8pt, smallcaps(cfg.running_title))
  let even = calc.even(n)
  if n == int(cfg.first_page) { align(if even { left } else { right }, folio) } else {
    grid(columns: if even { (auto, 1fr) } else { (1fr, auto) }, gutter: 10pt,
      if even { folio } else { title }, align(right, if even { title } else { folio }))
  }
}
#counter(page).update(int(cfg.first_page))
#set page(width: 6in, height: 9in, binding: if calc.even(int(cfg.first_page)) { right } else { left }, margin: (inside: 58pt, outside: 48pt, top: 56pt, bottom: 60pt),
  header: running, header-ascent: 14pt, footer-descent: 20pt,
  footer: context {
    let n = counter(page).get().first()
    align(if calc.even(n) { right } else { left }, text(size: 7pt, cfg.citation))
  })
#set par(justify: true, leading: 4.8pt, spacing: 9pt, first-line-indent: 18pt)
#show heading: set align(center)
#show heading: set text(font: body-fonts, size: 10pt, weight: "regular")
#show heading.where(level: 1): set text(size: 10pt, weight: "bold")
#show heading.where(level: 2): set text(size: 10pt, style: "italic")
#show footnote.entry: set text(size: 8pt)
#show footnote.entry: set par(leading: 4pt, first-line-indent: 0pt)
#set footnote.entry(separator: line(length: 72pt, stroke: .5pt + ink), indent: 0pt, gap: 2pt)
#let opm-css(name, body) = if name == "block_quote" {
  pad(x: 24pt, block(above: 4pt, below: 4pt)[
    #set text(size: 9pt)
    #set par(first-line-indent: 0pt, leading: 4.2pt)
    #body
  ])
} else { body }
#block(width: 100%, breakable: false, below: 30pt)[
  #align(center)[
    #set text(size: 15pt, tracking: .25pt)
    #set par(first-line-indent: 0pt, leading: 5.4pt)
    #upper(cfg.title)
    #v(18pt)
    #text(size: 10pt, tracking: 0pt, style: "italic", cfg.author)
  ]
]
