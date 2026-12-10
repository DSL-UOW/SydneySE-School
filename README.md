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

## What the page says

| Section | Today | Will hold |
| --- | --- | --- |
| Header | The name, and "details to be announced" | The same, plus links to each section |
| Hero | The name over a Sydney Harbour photo | The same, with dates in the badge once fixed |
| Key facts | Four cells, all "To be announced" | Dates, location, format, attendance |
| About the school | One sentence: a summer school in software engineering | What the school is for, who teaches, what a week looks like |
| Who should attend | Four cards, all "To be announced" | The audiences the school is built for, each with a short description |
| Registration | Four cells, all "To be announced" | When registration opens and closes, the fee, and how to register |
| Funding awards | Four cells, all "To be announced" | Who may apply, the value of an award, how to apply, and the closing date |
| Venue | A map of central Sydney labelled "venue to be announced", plus three travel rows | The building and room, the address, and how to get there by train, light rail and on foot |
| Supporters | Four empty logo slots | Sponsors and supporting institutions |
| Organising committee | Three seats, all "To be announced" | Who runs the school, and where they work |
| Footer | Section links, visit links, contact | The same, with a working contact address |

The map carries no marker on purpose. It shows the city, not a building, because
the venue is not chosen. The label says so, so nobody reads the map as the answer.

## What is pending

These decisions come before the site can say anything real:

1. The school's official name, and whether it uses an acronym.
2. The dates, and whether the school runs in one block or across days.
3. The host institution, the building and the room.
4. Who owns the registration form, and what it must ask.
5. The funding awards: who may apply, how much, how to apply, and the closing date.
6. A contact address to publish.
7. Whether attendance costs anything, and if so how it is paid.

When these are answered, set `noindex: false` in `_config.yml` and let search
engines in.

## Changing the text

All the wording lives in `_data/`, one small file per section. Replace a value,
rebuild, and the page changes. No template editing is needed. The counts on the
page follow the lists: four audience cards stay four cards, three travel rows
stay three rows.

| File | Section |
| --- | --- |
| `_data/home.yml` | Hero badge, headline, sentence, buttons |
| `_data/facts.yml` | The four key facts |
| `_data/about.yml` | About the school |
| `_data/audience.yml` | Who should attend |
| `_data/registration.yml` | Registration |
| `_data/awards.yml` | Funding awards |
| `_data/venue.yml` | Venue, map, transport |
| `_data/contact.yml` | Supporters, contact |
| `_data/committee.yml` | Organising committee |
| `_data/nav.yml` | Header links |
| `_config.yml` | Title, year, description, contact email, search-engine flag |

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
