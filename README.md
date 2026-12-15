# Sydney Summer School in Software Engineering 2027

The website for a summer school in software engineering, planned for 2027 by a
group of academics at universities in Sydney.

Live at **https://dsl-uow.github.io/SydneySE-School/**

## The school

Nothing about this event is settled yet. The site exists so the address can be
shared with colleagues while the organisers work out the details.

Every value the page could assert reads "To be announced". No date, venue, fee,
name or affiliation is invented. The placeholders are kept rather than dropped,
so a visitor sees the shape of the school, and what will be published, before
the specifics exist.

The site also asks search engines not to list it. A page where every fact reads
"To be announced" should not rank, so that stays on until real content lands.

## Changing the text

Edit the workbook, then rebuild:

```bash
python3 scripts/import_content.py   # workbook -> _data/content.json
make build                          # or jekyll build --baseurl /
```

Do not hand-edit `_data/content.json`.

## Running the site

```bash
make serve     # preview at http://127.0.0.1:4000
make verify    # build, then check every section, link and placeholder
```

The site is Jekyll, published by GitHub Pages from this repository. A push to the
main branch publishes it. `make verify` fails if a section disappears, if a link
points nowhere, or if a placeholder turns into a claim.

This file describes the school on purpose, not the machinery. The build notes
belong to whoever maintains the site, not to whoever fills in the dates.
