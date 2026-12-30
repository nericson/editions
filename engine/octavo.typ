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
#align(center)[
  #set par(justify: false, first-line-indent: 0pt, leading: 6pt)
  #v(20pt)
  #small(cfg.author,size:15pt,color:ink)
  #v(40pt)
  #divider
  #v(20pt)
  #text(size: 30pt, fill: ink, weight: "regular", tracking: -.014em, hyphenate: false)[#cfg.title]
  #v(24pt)
  #text(size: 12pt, style: "italic", cfg.subtitle)
  #v(1fr)
  #text(size: 11pt, style: "italic", cfg.original)
  #v(10pt)
  #small[An English translation]
  #v(34pt)
  #small(cfg.publisher, color: ink) #h(4pt) · #h(4pt) #text(size:10pt, cfg.year)
]
#pagebreak()
#block(width: 100%)[
  #set par(first-line-indent: 0pt, justify: false, leading: 5pt)
  #set text(size: 10.5pt)
  #small(size:13pt)[Contents]
  #v(10pt)
  #context {
    for item in query(heading) {
      let major = item.level == 1
      let n = counter(page).at(item.location()).first()
      let size = if major {11pt} else {10pt}
      let title = text(size:size,style: if major {"normal"} else {"italic"},item.body)
      block(width: 100%,above: if major {13pt} else {7pt},
        link(item.location(),grid(columns:(1fr,22pt), gutter: 8pt,
          pad(left: if major {0pt} else {14pt},title),align(right,text(size:size,str(n))))))
    }
  }
]
#v(1fr)
#block(width: 100%, breakable: false)[
  #set par(first-line-indent: 0pt, leading: 4.2pt, spacing: 7pt)
  #set text(size: 9.7pt)
  #small(size:11pt)[Note on the text]
  #v(4pt)
  #for para in cfg.policy.split("\n") { par(para) }
  #v(6pt)
  #text(size:8.75pt,style:"italic",cfg.credit + " · Reading edition pending scholarly review")
]
#pagebreak()
#counter(page).update(1)
#set page(header: context {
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
