#!/usr/bin/env python3
"""Check the built site over HTTP. No browser needed: counts and links only.

    python3 scripts/verify.py                 # serves _site itself on :8931
    python3 scripts/verify.py http://host:port

Exits non-zero on the first failure.
"""
import http.server
import os
import re
import socketserver
import sys
import threading
import urllib.error
import urllib.request
from urllib.parse import urlsplit

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_site")
PORT = 8931
fails = []


def check(cond, label, detail=""):
    print(("  ok   " if cond else "  FAIL ") + label + ("" if cond else f"  <- {detail}"))
    if not cond:
        fails.append(label)


def get(url):
    with urllib.request.urlopen(url, timeout=10) as r:
        return r.status, r.read().decode("utf-8", "replace"), dict(r.headers)


def serve():
    handler = lambda *a, **kw: http.server.SimpleHTTPRequestHandler(*a, directory=ROOT, **kw)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def main():
    base = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else f"http://127.0.0.1:{PORT}"
    # a Pages project site is served under /<repo>/, so the pages already carry
    # that prefix. Splitting base lets both forms resolve.
    parts = urlsplit(base)
    origin = f"{parts.scheme}://{parts.netloc}"
    prefix = parts.path.rstrip("/")

    def abs_url(u):
        if prefix and (u == prefix or u.startswith(prefix + "/")):
            return origin + u
        return origin + prefix + u
    httpd = None if len(sys.argv) > 1 else serve()
    print(f"checking {base}\n")

    status, html, _ = get(f"{base}/")
    check(status == 200, "home page returns 200", status)

    # no template leftovers
    check("{{" not in html and "{%" not in html, "no Liquid left in the output")
    check("Liquid error" not in html, "no Liquid errors")

    def n(pattern):
        return len(re.findall(pattern, html))

    def load(name):
        import yaml
        raw = open(os.path.join(os.path.dirname(ROOT), "_data", name), encoding="utf-8").read()
        body = raw.split("\n", 1)[1] if raw.startswith("#") else raw
        body = "\n".join(l for l in body.splitlines() if not l.startswith("#"))
        return yaml.safe_load(body) if body.strip() else []

    facts = load("facts.yml")
    audience = load("audience.yml") or []
    venue = load("venue.yml")
    committee = load("committee.yml") or []
    contact = load("contact.yml")
    nav = load("nav.yml") or []
    registration = load("registration.yml")
    awards = load("awards.yml")

    # structure: the sections the page is made of, and nothing else
    ids = re.findall(r'id="([\w-]+)"', html)
    for wanted in ["about", "registration", "awards", "venue", "contact", "details", "main"]:
        check(wanted in ids, f"section id #{wanted} present")

    # Programme and Speakers were removed from the site on request. If they come
    # back here it is by accident, not by design.
    for gone in ["programme", "speakers"]:
        check(gone not in ids, f"#{gone} is gone", gone)
    check(n(r'class="sched"') == 0, "no schedule tables", n(r'class="sched"'))
    check(n(r'class="spk"') == 0, "no speaker cards", n(r'class="spk"'))
    check(n(r'class="day-tab"') == 0, "no day tabs", n(r'class="day-tab"'))

    # every in-page link must land somewhere. Removing a section once left the
    # header and hero buttons pointing at a missing anchor.
    anchors = re.findall(r'href="([^"]*)#([\w-]+)"', html)
    dead = [f"#{f}" for pre, f in anchors if (pre == "" or pre.endswith("/")) and f not in ids]
    check(not dead, "no dead in-page anchors", dead)

    # counts follow the data files, whatever they hold
    check(n(r'class="fact"') == len(facts), f"{len(facts)} key facts", n(r'class="fact"'))
    check(n(r'class="aud"') == len(audience), f"{len(audience)} audience cards", n(r'class="aud"'))
    check(n(r'class="row">') == len(venue["travel"] or []),
          f"{len(venue['travel'] or [])} travel rows", n(r'class="row">'))
    check(n(r'class="person"') == len(committee), f"{len(committee)} committee members", n(r'class="person"'))
    check(n(r'class="logo-box"') == len(contact["supporters"] or []),
          f"{len(contact['supporters'] or [])} supporter slots", n(r'class="logo-box"'))

    # the two pending-content sections
    n_items = len(registration["items"] or []) + len(awards["items"] or [])
    check(n(r'class="kv"') == n_items, f"{n_items} pending-detail cells", n(r'class="kv"'))
    check(registration["items"] and awards["items"], "registration and awards both list items")
    bare = [i["label"] for y in (registration, awards) for i in (y["items"] or [])
            if str(i.get("value", "")).strip() != "To be announced"]
    check(not bare, "every pending value reads To be announced", bare)

    # nav must match the sections that exist
    nav_hrefs = [item["href"].lstrip("#") for item in nav]
    check(all(h in ids for h in nav_hrefs), "every nav link has a target", nav_hrefs)
    missing_labels = [i["label"] for i in nav if f">{i['label']}<" not in html]
    check(not missing_labels, "nav labels rendered", missing_labels)

    # nothing unconfirmed may appear as a fact
    forbidden = ["February 2027", "Two days", "two days", "free for students",
                 "example.org", "Long Bui", "University of Wollongong", "General chair",
                 "Keynotes, talks", "08:45", "9 to 19 February",
                 "Peter Neaum", "city.jpg", "does not show the venue",
                 "Programme", "Speakers"]
    found = [s for s in forbidden if s in html]
    check(not found, "no assumed fact in the build", found)

    unconfirmed = sum(1 for f in facts if str(f.get("value", "")).strip() != "To be announced")
    check(unconfirmed == 0, "every key fact reads To be announced", unconfirmed)
    check("To be announced" in html, "the page states what is pending")

    # the site is deliberately kept out of search results until it is accurate
    check('content="noindex,nofollow"' in html, "robots meta asks for noindex")
    check("index,follow" not in html, "nothing still asks for indexing")

    # venue: an embedded map, labelled as pending, and transport rows under it
    check("<iframe" in html, "venue map is embedded")
    check('title="Map of the Sydney central business district"' in html, "map iframe has a title")
    check('loading="lazy"' in html.split("<iframe")[1][:200] if "<iframe" in html else False,
          "map iframe is lazy loaded")
    check("Venue to be announced" in html, "the map is labelled as pending")
    check(len(re.findall(r'class="ic" aria-hidden="true">([^<]*)</div>', html)) == len(venue["travel"] or []),
          "every travel row has an icon")
    row_titles = [t.strip() for t in re.findall(r'<div class="ic"[^>]*>.*?</div>\s*<div><h3>([^<]+)</h3>', html, re.S)]
    check(row_titles == [t["title"] for t in (venue["travel"] or [])],
          "travel rows render their titles", row_titles)
    check("OpenStreetMap" in html, "map attribution present")

    # the Jekyll-only stylesheet must be linked after main.css
    check("site.css" in html, "site.css is linked")
    css_site = open(os.path.join(ROOT, "assets", "css", "site.css"), encoding="utf-8").read()
    check("[hidden]{display:none!important}" in css_site, "site.css keeps [hidden] strong")
    check(html.index("main.css") < html.rindex("site.css"), "site.css loads after main.css")

    # tag balance: a stray closing div silently breaks the grid below it
    for tag in ("div", "section", "table", "figure", "ul"):
        opens = len(re.findall(rf"<{tag}[ >]", html))
        closes = len(re.findall(rf"</{tag}>", html))
        check(opens == closes, f"balanced <{tag}>", f"{opens} open, {closes} close")

    # headings: exactly one h1, no skipped levels
    levels = [int(x) for x in re.findall(r"<h([1-6])[ >]", html)]
    check(levels.count(1) == 1, "exactly one h1", levels.count(1))
    skips = [(a, b) for a, b in zip(levels, levels[1:]) if b > a + 1]
    check(not skips, "no skipped heading levels", skips)

    # head
    check("<title>" in html and len(re.search(r"<title>(.*?)</title>", html).group(1)) > 20, "title present")
    check('name="description"' in html, "meta description")
    check('property="og:title"' in html, "open graph title")
    check('type="application/ld+json"' in html, "json-ld block")
    check('lang="en-AU"' in html, "html lang is en-AU")

    # every asset the page asks for must resolve
    urls = set(re.findall(r'(?:src|href)="(/[^"#]+)"', html))
    urls |= {u for u in re.findall(r'href="(/assets/[^"]+)"', html)}
    for u in sorted(urls):
        if u.endswith(".html"):
            continue
        try:
            st, _, _ = get(abs_url(u))
        except urllib.error.HTTPError as e:
            st = e.code
        check(st == 200, f"{u} resolves", st)

    # 404 page
    try:
        st, body, _ = get(abs_url("/404.html"))
    except urllib.error.HTTPError as e:
        st, body = e.code, ""
    check(st == 200 and "This page does not exist" in body, "404 page built", st)

    if httpd:
        httpd.shutdown()
    print(f"\n{'FAILED: ' + ', '.join(fails) if fails else 'all checks passed'}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
