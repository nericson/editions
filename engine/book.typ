// Print layout. Values supplied through sys.inputs are strings, never executable markup.
#let cfg = sys.inputs
#let body-fonts = (cfg.body_font, "Noto Serif", "DejaVu Serif", "Libertinus Serif")
#let heading-fonts = (cfg.heading_font, "Noto Sans", "DejaVu Sans", "Libertinus Sans")
#let ink = rgb(cfg.ink)
#let accent = rgb(cfg.accent)
#let heading-color = rgb(cfg.heading_color)
#set document(title: cfg.title, author: cfg.author)
#set page(paper: cfg.paper, margin: float(cfg.margin) * 1in, numbering: "1")
#set text(font: body-fonts, size: float(cfg.body_pt) * 1pt, fill: ink, lang: cfg.lang)
#set par(leading: (float(cfg.line_height) - 1) * 1em,
  spacing: if cfg.indent == "true" { 0.2em } else { 0.7em },
  first-line-indent: if cfg.indent == "true" { 1.4em } else { 0em })
#show heading: set text(font: heading-fonts, fill: heading-color, weight: int(cfg.weight))
#show heading.where(level: 1): set text(size: 1.42em)
#show link: set text(fill: accent)
#show link: underline
#let opm-css(name, body) = body
#let opm-xref(id, body) = context {
  let target = label(id)
  if query(target).len() > 0 { link(target, body) } else { body }
}
#let marginnote(body, marker: none) = if marker == none { footnote(body) } else {
  footnote(numbering: (..) => marker, body)
}
#let pb(body) = body

#block(width: 100%, breakable: false, below: .65em)[
  #line(length: 2.3em, stroke: 2pt + accent)
  #v(0.35em)
  #text(font: heading-fonts, size: 2.55em, weight: int(cfg.weight), fill: heading-color, cfg.title)
  #v(0.35em)
  #text(size: 1.03em, cfg.author)
  #linebreak()
  #text(size: .80em)[#cfg.imprint · #if cfg.rights_url == "" { cfg.rights } else { link(cfg.rights_url, cfg.rights) }]
  #if cfg.logo != "" [
    #linebreak()
    #box(width: 1.65in, height: .55in)[#image(cfg.logo, width: 100%, height: 100%, fit: "contain", alt: cfg.logo_alt)]
  ]
  #v(0.15em)
  #line(length: 100%, stroke: 0.65pt + rgb(cfg.rule))
]
