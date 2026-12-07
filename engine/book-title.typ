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
