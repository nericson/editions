// The monograph has its own pagination. No facsimile page references in the running text.
#let small(body, size: 10pt, color: accent) = text(size: size, tracking: .13em, fill: color, smallcaps(body))
#let divider = align(center, line(length: 41pt, stroke: 0.65pt + accent))
#set page(binding: left, margin: (inside: 59pt, outside: 48pt, top: 62pt, bottom: 56pt),
  numbering: none, header-ascent: 18pt, footer-descent: 18pt)
#set text(size: 11pt, hyphenate: true, ligatures: true, kerning: true)
#set par(leading: 6.45pt, spacing: 6.45pt, justify: true)
#show heading: set text(weight: "regular", hyphenate: false)
#show heading: set par(justify: false, first-line-indent: 0pt, leading: 4.25pt)
#show heading.where(level: 1): it => block(width: 100%, above: 18pt, below: 14pt, sticky: true)[
  #align(center)[#text(size: 18pt, fill: accent, weight: "regular", it.body)]
]
#show heading.where(level: 2): it => block(width: 100%, above: 13pt, below: 10pt, sticky: true)[
  #align(center)[#text(size: 13pt, style: "italic", weight: "regular", it.body)]
]
#let front = json(bytes(cfg.front))
#let intro = front.filter(p => p.kind == "history")
#let policy = front.filter(p => p.kind == "print")
#let inline(parts) = {
  for it in parts {
    if type(it) == str { it }
    else if it.kind == "hi" { emph(inline(it.body)) }
    else if it.kind == "ref" { link(it.target, inline(it.body)) }
    else if it.kind == "note" { footnote(inline(it.body)) }
  }
}
#let lines = if cfg.cover_lines != "" {cfg.cover_lines.split("\n")} else {(cfg.title,)}
#let cover-title = lines.map(t => text(t)).join(linebreak())
#if cfg.cover != "" {
  let gold = rgb("#ecc784")
  let cream = rgb("#fff3d8")
  page(width: 6in, height: 9in, margin: 0pt, fill: rgb("#112f3a"), numbering: none)[
    #place(bottom + center, image(cfg.cover, width: 100%, height: 288pt, alt: cfg.cover_alt))
    #align(center)[
      #set par(justify: false, first-line-indent: 0pt, leading: 12pt)
      #v(55pt)
      #small(cfg.author, size: 18pt, color: gold)
      #v(21pt)
      #line(length: 52pt, stroke: .8pt + gold)
      #v(23pt)
      #text(size: 51pt, fill: cream, tracking: -.017em, hyphenate: false, cover-title)
      #v(31pt)
      #text(size: 13pt, fill: gold, tracking: .07em, style: "italic", cfg.subtitle)
    ]
  ]
  page(width: 6in, height: 9in, margin: 0pt, numbering: none)[#box()]
}
#counter(page).update(1)
#align(center)[
  #set par(justify: false, first-line-indent: 0pt, leading: 7pt)
  #v(16pt)
  #small(cfg.author, size: 16pt, color: ink)
  #v(40pt)
  #divider
  #v(16pt)
  #text(size: 35pt, fill: ink, tracking: -.014em, hyphenate: false, cover-title)
  #v(23pt)
  #text(size: 12pt, style: "italic", cfg.subtitle)
  #v(1fr)
  #text(size: 11pt, style: "italic", cfg.role)
  #v(6pt)
  #text(size: 13pt, tracking: .04em, cfg.translator)
  #v(1fr)
  #small(cfg.publisher, color: ink) #h(4pt) · #h(4pt) #text(size:10pt, cfg.year)
]
#set page(numbering: "i", footer: context {align(center,text(size:10pt,counter(page).display("i")))})
#block(width: 100%)[
  #set par(first-line-indent: 0pt, justify: false, leading: 5pt)
  #set text(size: 10.5pt)
  #v(15pt)
  #align(center,text(size:18pt, fill:accent)[Contents])
  #v(23pt)
  #context {
    for item in query(heading) {
      let major = item.level == 1
      let n = counter(page).at(item.location()).first()
      let folio = if item.location().page() < locate(<essay>).page() {numbering("i",n)} else {str(n)}
      let size = if major {11pt} else {10pt}
      let title = text(size:size,style: if major {"normal"} else {"italic"},item.body)
      block(width: 100%,above: if major {22pt} else {13pt},
        link(item.location(),grid(columns:(1fr,18pt), gutter: 5pt,
          pad(left: if major {0pt} else {14pt},title),align(right,text(size:size,folio)))))
    }
  }
]
#if intro.len() > 0 [
  #pagebreak()
  #set text(size: 11pt)
  #set par(leading: 7.1pt, spacing: 7.1pt, first-line-indent: 14pt)
  #set footnote.entry(indent: 0pt, gap: 7pt, separator: line(length: 50pt, stroke: .5pt + accent))
  #show footnote.entry: it => block(above: 3pt, below: 3pt, it)
  #show footnote.entry: set text(size: 9.3pt, hyphenate: false)
  #show footnote.entry: set par(leading: 4.5pt, justify: false, first-line-indent: 0pt)
  #heading(level: 1)[Historical Introduction]
  #for p in intro { par(inline(p.body)) }
]
#if policy.len() > 0 [
  #pagebreak()
  #set text(size: 11pt)
  #set par(first-line-indent: 0pt, leading: 7pt, spacing: 7pt)
  #heading(level: 1)[Note on the Text]
  #for p in policy [
    #if p.title != "" {block(above:18pt, below:8pt,small(p.title, size: 10.5pt))}
    #par(inline(p.body))
  ]
  #v(1fr)
  #for p in front.filter(p => p.kind == "art") [
    #divider
    #v(5pt)
    #align(center,text(size:9pt,style:"italic",inline(p.body)))
  ]
]
#pagebreak(to: "odd")
#counter(page).update(1)
#metadata("body") <essay>
#set page(numbering: "1", header: context {
  let n = counter(page).get().first()
  if n > 1 {
    let name = small(if calc.even(n) {cfg.author} else {cfg.title},size:8.8pt,color:ink)
    let number = text(size:10pt,str(n))
    if calc.even(n) {grid(columns:(auto,1fr),number,align(right,name))}
    else {grid(columns:(1fr,auto),name,align(right,number))}
  }
}, footer: context {if counter(page).get().first()==1 { align(center,text(size:10pt,"1")) }})
#set par(justify: true, leading: 6.45pt, spacing: 6.45pt, first-line-indent: 14pt)
#show par: set text(top-edge: "cap-height", bottom-edge: "baseline")
