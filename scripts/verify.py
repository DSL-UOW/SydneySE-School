#!/usr/bin/env python3
"""Check the built site over HTTP. No browser needed: counts and links only.

    python3 scripts/verify.py                 # serves _site itself on :8931
    python3 scripts/verify.py http://host:port

Exits non-zero on the first failure.
"""
import http.server
import json
import os
import re
import socketserver
import sys
import threading
import urllib.error
import urllib.request
from urllib.parse import urlsplit

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
ROOT = os.path.join(REPO, "_site")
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

    check("{{" not in html and "{%" not in html, "no Liquid left in the output")
    check("Liquid error" not in html, "no Liquid errors")

    def n(pattern):
        return len(re.findall(pattern, html))

    with open(os.path.join(REPO, "_data", "content.json"), encoding="utf-8") as fh:
        content = json.load(fh)

    # structure: sections in workbook page order
    ids = re.findall(r'id="([\w-]+)"', html)
    for wanted in ["details", "acknowledgement", "about", "venue", "programme",
                   "registration", "awards", "hackathon", "contact", "main"]:
        check(wanted in ids, f"section id #{wanted} present")
    order = [html.find(f'id="{x}"') for x in
             ["details", "acknowledgement", "about", "venue", "programme",
              "registration", "awards", "hackathon", "contact"]]
    check(order == sorted(order), "sections follow the workbook page order", order)

    # every in-page link must land somewhere
    anchors = re.findall(r'href="([^"]*)#([\w-]+)"', html)
    dead = [f"#{f}" for pre, f in anchors if (pre == "" or pre.endswith("/")) and f not in ids]
    check(not dead, "no dead in-page anchors", dead)

    # counts follow the content file
    check(n(r'class="fact"') == len(content["facts"]), f"{len(content['facts'])} key facts", n(r'class="fact"'))
    prog_rows = sum(len(d["rows"]) for d in content["programme"]["days"])
    trs = n(r'<tr class="row-') 
    check(trs == prog_rows, f"{prog_rows} programme rows", trs)
    check(n(r'class="person"') == len(content["committee"]), f"{len(content['committee'])} committee members", n(r'class="person"'))
    check(n(r'class="sponsor-card"') == len(content["sponsors"]), f"{len(content['sponsors'])} sponsors", n(r'class="sponsor-card"'))
    check(n(r'class="sponsor-logo"') == len(content["sponsors"]), "one logo slot per sponsor", n(r'class="sponsor-logo"'))
    check(n(r'class="person-photo') == len(content["committee"]), "one photo slot per committee member", n(r'class="person-photo'))

    # house style and hero extras
    check("\u2014" not in html, "no em dashes on the page")
    facts_at = html.find('id="details"')
    cd_at = html.find('id="countdown"')
    check(cd_at != -1 and facts_at != -1 and facts_at < cd_at < html.find('id="acknowledgement"'),
          "countdown sits in the key-facts bar under the date")
    check(html.count('btn btn-accent btn-disabled') == 1 and
          '>Registration (coming soon)</span>' in html,
          "hero registration button is greyed out and marked Registration (coming soon)")
    check('class="pill"' not in html, "hero date pill removed")
    check('class="hero-display"' in html, "hero tagline uses the display variant")
    check(re.search(r'<a class="btn[^"]*" href="[^"]*#registration"', html) is None,
          "no active registration button remains")
    check("Proposed fees, subject to confirmation" not in html, "fee disclaimer removed")
    check("aim, to allow time for travel and visa arrangements" not in html, "award notification note removed")
    check(re.search(r'Seed domains and judging</h3>.*?<li>\s*<span class="k">Seed domains</span>.*?<li>\s*<span class="k">Judging</span>', html, re.S) is not None, "seed domains and judging use the facts-list table")
    check(n(r'class="tl"') == 2 and "timeline" in html, "two timeline stops for the dates",
          n(r'class="tl"'))
    check(n(r'class="sec-rule"') >= 8, "divider line above each section", n(r'class="sec-rule"'))
    card = html.find('class="price-card"')
    check(card != -1 and html.find('class="price-value"', card) < html.find('class="price-who"', card),
          "fee card shows the price first")
    check(n(r'role="tab"') == 2 and n(r'role="tabpanel"') == 2, "one programme tab per day",
          n(r'role="tab"'))
    check(n(r'class="day-panel"') == 2 and html.count("day-panel") and
          re.search(r'class="day-panel"[^>]*hidden', html) is not None, "one day panel starts hidden")
    check('class="quest"' in html, "hackathon main quest in a box")
    check('address:<a' not in html and 'email address: <a href="mailto:' in html,
          "email address keeps the space after the colon")
    check(n(r'<colgroup>') == 2 and 'class="c-t"' in html,
          "programme tables declare fixed column widths", n(r'<colgroup>'))
    check(n(r'class="title"') == len(content["committee"]), "committee title shown under each name",
          n(r'class="title"'))
    check(n(r'class="price-card"') == len(content["registration"]["fee_cards"]),
          f"{len(content['registration']['fee_cards'])} fee cards", n(r'class="price-card"'))
    check(n(r'class="award-card"') == len(content["awards"]["types"]),
          f"{len(content['awards']['types'])} award cards", n(r'class="award-card"'))

    _, css, _ = get(abs_url("/assets/css/site.css"))
    quest = re.search(r'\.quest\{[^}]*\}', css)
    check(quest is not None and "border-left" not in quest.group(0), "quest box has no left border")

    check('class="utility"' not in html and ">Location</a>" not in html.split('id="mainNav"')[0],
          "no utility bar above the menu")
    hero_at = html.find('class="hero-copy"')
    hero_end = html.find("</section>", hero_at)
    check(hero_at != -1 and "Primary university sponsor" not in html[hero_at:hero_end],
          "no sponsor line under the hero title")

    # no repeated headings or repeated facts
    check(n(r'class="eyebrow"') == 0, "no short heading above each divider", n(r'class="eyebrow"'))
    check("tag-proposed" not in html and ">Proposed fees<" not in html, "no Proposed fees pill")
    check(html.count("50–60") == 2, "places count shown in facts and Registration intro", html.count("50–60"))
    check(html.count("special approval") == 1, "online access rule is said once", html.count("special approval"))
    organiser_email = "trustworthyai.school2027@gmail.com"
    reg = html[html.find('id="registration"'):html.find('id="awards"')]
    check('class="callout"' not in html and 'class="online-note"' not in html,
          "online access is not a box")
    check('<h3>Special considerations</h3>' in reg and
          '<span class="k">Fee waiver</span>' in reg and
          '<span class="k">Online access</span>' in reg,
          "fee waiver and online access use the facts-list table")
    check(reg.count('href="mailto:' + organiser_email + '"') == 1 and reg.count('>'+organiser_email+'</a>') == 1,
          "registration section mentions the organiser email once")
    check("Expected teams" not in html, "no Expected teams row in the hackathon")
    check("Unconfirmed details" not in html, "programme note has no to-be-announced legend")
    check(n(r'class="tl-map"') == 2 and "google.com/maps" in html, "map link under each location",
          n(r'class="tl-map"'))
    check("<caption>" not in html, "no date caption under the day theme in the programme")
    check('class="apply-text"' in html and '<ol class="steps">' not in html and
          'class="sub-list"' not in html, "how to apply reads as plain text", n(r'class="apply-text"'))
    check("Themes:" not in html, "no themes line in About the school")
    check("Hackathon participation" not in html and
          "You can attend without joining the hackathon." in html,
          "registration intro welcomes attendees without the hackathon")
    check(html.count('href="mailto:' + organiser_email + '"') >= 4,
          "organiser email links are clickable")
    for phrase in ("24 December 2026", "6 January 2027", "AUD 50", "30% early bird",
                   "13:15–13:45", "13:45–14:45", "agricultural monitoring", "problem and evidence"):
        check(phrase.lower() in html.lower(), "updated content: " + phrase)
    check("Free online access" not in html, "online access is not described as free")
    check("Shared email address: to be announced" not in html and "address TBA" not in html,
          "no TBA placeholder left for the organiser inbox")
    check("Speaking slot" not in html and "speaking slot" not in html.lower(),
          "speaking slot line is removed")
    day2 = html.find('id="panel-day-2"')
    check(day2 != -1 and html.find('class="note day-note"', day2) < html.find('<table class="sched">', day2),
          "Day 2 note sits above the table")
    site_css = get(abs_url("/assets/css/site.css"))[1]
    q_css = re.search(r'\.quest p\{[^}]*\}', site_css)
    check(q_css is not None and "max-width" not in q_css.group(0), "main quest text fills the box")
    apply_css = re.search(r'\.apply-text\{[^}]*\}', site_css)
    check(apply_css is not None, "how to apply paragraph is styled")
    check("apply-panel" not in html and "crit-grid" not in html and "key-grid" not in html,
          "awards use lists, not nested boxes")

    check("finish time subject to venue confirmation" not in html and
          "(subject to confirmation)" not in html, "programme provisional notes are removed")
    check("Award caps" not in html and ">Dates and limits<" not in html and
          "Dates and limits" not in html, "award caps row and 'and limits' heading are removed")
    check("Supported by ACM SIGSOFT" not in html, "SIGSOFT supported-by line removed")
    check('class="ack-primary"' in html and
          "<strong>Primary university sponsor and opening-day host: The University of Sydney</strong>" in html,
          "primary sponsor line is bold above acknowledgement")
    check("Prizes</span>" in html and
          "Hackathon prizes are separate from participation awards." in html,
          "hackathon prizes row is present")
    check("Entries will be assessed on:" in html and
          "Problem and evidence: Is the reliability problem clear and well supported?" in html and
          "Working response: Can the team demonstrate an inspectable response?" in html and
          "Usefulness and limitations: Who might benefit, and what does the result not yet show?" in html,
          "hackathon judging criteria are listed")
    check("application email address:" in html and
          "shared organiser inbox" in html, "award application copy is updated")
    check("Financial or access need, alignment with the school" in html,
          "selection criteria copy is updated")
    check("Eligible flight and accommodation expenses will be reimbursed after the event" in html,
          "reimbursement copy is updated")
    check("Work in teams of three to five to investigate a concrete AI reliability problem and develop an inspectable response" in html,
          "main quest copy is updated")
    check("mentoring before and after lunch" in html and
          "The specific challenge will be announced at the Day 1 briefing." in html,
          "hackathon schedule copy is updated")
    check("Day 1 The University of Sydney<br>Day 2 UOW Sydney CBD" in html,
          "location subtext is two lines")
    check("class=\"judging-list\"" in html, "judging criteria use a list")

    # confirmed content from the workbook is on the page
    for expected in [
        content["hero"]["title"]["text"],
        content["hero"]["subtitle"]["text"],
        "The University of Sydney",
        "ACM SIGSOFT",
        "University of Wollongong, Sydney CBD campus",
        "Monday 22 February 2027",
        "Tuesday 23 February 2027",
        "Xi (James) Zheng",
        "Long Bui",
        "Research Hackathon: Reliability Where It Matters",
    ]:
        check(expected in html, f"content present: {expected[:44]}")

    # rows the workbook marks Not on site stay out
    for hidden in ["Diamond sponsor tier", "Gold sponsor tier", "Silver sponsor tier",
                   "AUD 5,000", "Social Media Chair", "AUD 3,000"]:
        check(hidden not in html, f"held back: {hidden}")

    # the preview keeps itself out of search results until deployment
    check('content="noindex,nofollow"' in html, "robots meta asks for noindex")
    check("index,follow" not in html, "nothing still asks for indexing")

    # tag balance: a stray closing div silently breaks the grid below it
    for tag in ("div", "section", "table", "figure", "ul", "li", "tr", "td", "th", "p"):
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
