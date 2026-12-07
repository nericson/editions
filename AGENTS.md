# Editions project instructions

When creating or updating an edition from the command line, follow [the edition specification](docs/edition-spec.md), [template registry](docs/templates.md), [WLS source guidance](docs/sources-and-style.md), and [publishing guide](docs/publishing.md).

- Keep TEI source text and bibliographic metadata in `editions/<slug>/source.xml`. Select the style explicitly in `edition.toml`. Use `wls-modern` as the default.
- Generate and review HTML, DOCX, PDF, Markdown, EPUB and the complete static website together. Update the design contract for every affected format when adding a style.
- Use the Open Processing Model ODD for semantic reading decisions. Include format checks for unusual scripts, punctuation, note links, critical readings or other scholarly structures introduced by the edition.
- Keep the public slug and section identifiers stable. Record the source, contributors, publisher, version and rights, and check all files before enabling publication.
- Run `python editions.py check`, `python editions.py build` and `python editions.py verify` for a release. Merge the reviewed source into `main` to publish.
