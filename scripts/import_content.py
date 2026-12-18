#!/usr/bin/env python3
"""Build _data/content.json from the content workbook.

The workbook (content/SydneySE-2027-site-content.xlsx) is the single source of
truth. The site renders what this script writes; do not hand-edit _data/.

    python3 scripts/import_content.py [path/to/workbook.xlsx]

Rules taken from the workbook's Guide sheet:
  Confirmed  -> publish as written
  Proposed   -> publish; the wording carries "subject to confirmation"
  Draft      -> preview text for committee review (not yet approved)
  TBA        -> publish; the placeholder reads "To be announced"
  Not on site-> left out of the build
"""
import json
import os
import re
import sys

import openpyxl

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DEFAULT_XLSX = os.path.join(ROOT, "content", "SydneySE-2027-site-content.xlsx")
OUT = os.path.join(ROOT, "_data", "content.json")
HIDDEN = {"Not on site"}


def no_em_dash(text):
    """The site does not use em dashes; read them as a colon break."""
    if re.fullmatch(r"[\u2013\u2014\-\s]*", text):
        return ""
    return re.sub(r"\s*\u2014\s*", ": ", text).strip()


def tba(value):
    """Show a TBA placeholder as the words the Guide asks for."""
    if value is None:
        return ""
    text = no_em_dash(str(value).strip())
    if text in ("TBA", "TBA."):
        return "To be announced."
    text = re.sub(r"\bTBA\b", "to be announced", text)
    return text


def sheet_rows(wb, name):
    """Rows of a sheet as dicts, keyed by the first row that holds headers."""
    ws = wb[name]
    rows = [list(r) for r in ws.iter_rows(values_only=True)]
    header_i = None
    for i, row in enumerate(rows):
        cells = [str(c).strip() if c is not None else "" for c in row]
        if "Status" in cells and any(h in cells for h in ("Item", "Order", "Day", "Name")):
            header_i = i
            break
    if header_i is None:
        raise SystemExit(f"no header row found in sheet {name!r}")
    headers = [str(c).strip() if c is not None else "" for c in rows[header_i]]
    out = []
    for row in rows[header_i + 1:]:
        if not any(c is not None and str(c).strip() for c in row):
            continue
        rec = {}
        for h, v in zip(headers, row):
            if h:
                rec[h] = "" if v is None else no_em_dash(str(v).strip())
        if rec.get("Status", "") in HIDDEN:
            continue
        out.append(rec)
    return out


def sections_by_block(wb):
    blocks = {}
    for r in sheet_rows(wb, "Sections"):
        key = (r.get("Section", ""), r.get("Block", ""))
        blocks[key] = r
    return blocks


def get(blocks, section, block):
    r = blocks.get((section, block))
    if r is None:
        return {"content": "", "status": "Missing"}
    return {"content": r.get("Content", ""), "status": r.get("Status", "")}


def main():
    xlsx = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_XLSX
    wb = openpyxl.load_workbook(xlsx)
    b = sections_by_block(wb)

    def text(section, block, transform=True):
        item = get(b, section, block)
        value = item["content"]
        if transform:
            value = tba(value).replace("marked to be announced", "marked \u201cto be announced\u201d")
            if block == "Call to action" and not value.endswith("."):
                value += "."
        return {"text": value, "status": item["status"]}

    # Hero
    hero = {
        "title": text("Hero", "Event title"),
        "subtitle": text("Hero", "Subtitle"),
        "sponsor": text("Hero", "Sponsor line"),
        "cta": text("Hero", "Call to action"),
    }
    # The workbook holds the CTA placeholder until registration details exist.
    # The hero button still needs a short label, so TBA becomes "Coming soon".
    hero["cta"]["label"] = "Coming soon" if (hero["cta"]["status"] == "TBA" or not hero["cta"]["text"]) else hero["cta"]["text"]

    # About
    about = {
        "intro": text("About", "Intro paragraph"),
        "themes": text("About", "Themes"),
    }

    # Dates and venue: each day row reads "<date>: <venue>. <detail>"
    def venue_day(block):
        item = text("Dates and venue", block)
        date, _, rest = item["text"].partition(": ")
        venue_name, _, detail = rest.partition(". ")
        if not venue_name or not detail:
            return {"date": date or item["text"], "venue": rest or "", "detail": "", "status": item["status"]}
        return {"date": date, "venue": venue_name, "detail": detail, "status": item["status"]}

    venue = {
        "day1": text("Dates and venue", "Day 1"),
        "day2": text("Dates and venue", "Day 2"),
        "format": text("Dates and venue", "Format"),
        "days": [venue_day("Day 1"), venue_day("Day 2")],
    }
    # Map link under each location. Addresses are from each host's own site:
    # USyd main campus, Camperdown; UOW Sydney CBD campus, Level 2, Tower 1,
    # Darling Park, 201 Sussex Street, Sydney NSW 2000 (uow.edu.au).
    VENUE_MAP = [
        "https://www.google.com/maps/search/?api=1&query=The%20University%20of%20Sydney%2C%20Camperdown%20NSW%202006",
        "https://www.google.com/maps/search/?api=1&query=UOW%20Sydney%20CBD%20Campus%2C%20Darling%20Park%2C%20201%20Sussex%20Street%2C%20Sydney%20NSW%202000",
    ]
    for day, url in zip(venue["days"], VENUE_MAP):
        day["map"] = url

    # Programme: section rows plus the Programme sheet
    prog_rows = sheet_rows(wb, "Programme")
    days = []
    for day in ("Day 1", "Day 2"):
        rows = [r for r in prog_rows if r.get("Day") == day]
        if not rows:
            continue
        out_rows = []
        for r in rows:
            out_rows.append({
                "time": f"{r.get('Start', '')}–{r.get('End', '')}".strip("–"),
                "session": tba(r.get("Session", "")),
                "type": r.get("Type", ""),
                "speakers": tba(r.get("Speakers / lead", "")),
                "chair": "" if r.get("Chair / host", "") in ("", "-") else r.get("Chair / host", ""),
                "status": r.get("Status", ""),
                "note": r.get("Notes", ""),
            })
        days.append({"day": day, "date": rows[0].get("Date", ""), "rows": out_rows})

    prog_note = text("Programme", "Programme note")
    # Open details say "to be announced" where they appear, so the legend
    # sentence is not needed on the page.
    prog_note["text"] = re.sub(r"\s*Unconfirmed details are marked [^.]*\.\s*$", "", prog_note["text"]).strip()

    programme = {
        "note": prog_note,
        "day1_theme": text("Programme", "Day 1 theme"),
        "day2_theme": text("Programme", "Day 2 theme"),
        "day2_note": text("Programme", "Day 2 track note"),
        "call_for_talks": text("Programme", "Call for talks"),
        "days": days,
    }

    # Structured rows from the Fees and Awards sheets, shown as scan cards
    sheet_names = {ws.title for ws in wb.worksheets}
    fee_rows = {r.get("Item", ""): r for r in sheet_rows(wb, "Fees")} if "Fees" in sheet_names else {}
    award_rows = {r.get("Item", ""): r for r in sheet_rows(wb, "Awards")} if "Awards" in sheet_names else {}

    def fee_card(item):
        r = fee_rows.get(item)
        if not r:
            return None
        who, _, mode = item.partition(" (")
        value = r.get("Value", "")
        price, sub = value, ""
        if "(" in value and value.startswith("Free"):
            price, sub = value[:value.find("(")].strip(), value[value.find("(") + 1:value.find(")")]
            if sub.replace(" ", "").upper() in ("AUD0", "AUD$0", "$0", "0"):
                sub = ""  # Free already says zero; do not print AUD 0 under it
        return {"who": who, "mode": mode.rstrip(")"), "price": price, "sub": sub, "status": r.get("Status", "")}

    # Registration: the page rows from the Sections sheet, plus the Fees sheet
    registration = {
        "intro": text("Registration", "Registration intro"),
        "fees": text("Registration", "Fees line"),
        "link": text("Registration", "Registration link and deadline"),
        "online": text("Registration", "Online access"),
        "fee_cards": [c for c in (fee_card(i) for i in
                       ("Students (in person)", "Academics (in person)", "Industry participants (in person)")) if c],
        "places": fee_rows.get("In-person places", {}).get("Value", ""),
        "deadline": tba(fee_rows.get("Registration deadline", {}).get("Value", "")),
        "hackathon": fee_rows.get("Hackathon participation", {}).get("Value", ""),
    }

    # Participation awards: page paragraphs plus the structured Awards sheet rows
    award_blocks = ["Awards summary", "Eligibility", "How to apply", "Selection criteria", "Deadline and caps"]
    awards = {"paragraphs": [text("Participation awards", block) for block in award_blocks]}

    def award_text(item):
        return award_rows.get(item, {}).get("Content", "")

    def tba_split(item):
        """'TBA (note)' -> value 'To be announced', note 'note'."""
        raw = award_rows.get(item, {}).get("Content", "")
        value, _, note = raw.partition(" (")
        return {"value": tba(value), "note": note.rstrip(")")}

    awards["types"] = [
        {"name": "Flight Support Award", "amount": "One award"},
        {"name": "Accommodation Support Awards", "amount": "A limited number"},
        {"name": "Computing Support", "amount": "Limited, for remote participants"},
    ]
    awards["eligibility"] = award_text("Eligibility")
    awards["priority"] = award_text("Priority for flight support")
    # How to apply renders as one paragraph. The sheet names the inbox as
    # "address to be announced"; the page asks for the short "(TBA)" form.
    awards["apply_text"] = awards["paragraphs"][2]["text"].replace(
        " (address to be announced)", " (TBA)")
    awards["criteria"] = award_text("Selection criteria")
    awards["reimbursement"] = award_text("Reimbursement")
    awards["deadline"] = tba_split("Application deadline")
    awards["notification"] = tba_split("Award notification")
    awards["caps"] = tba_split("Award caps")
    awards["sigsoft"] = award_text("SIGSOFT funds")
    awards["deadline_note"] = awards["paragraphs"][4]["text"]

    # Research hackathon: the quest paragraph, the facts a team plans around,
    # and the rules note. Sheet rows hold the facts; editorial notes stay out.
    hack_blocks = ["What teams do", "Schedule", "Rules and judging"]
    hack_rows = {r.get("Item", ""): r.get("Content", "") for r in sheet_rows(wb, "Hackathon")}
    hackathon = {
        "title": text("Research hackathon", "Hackathon title"),
        "paragraphs": [text("Research hackathon", block) for block in hack_blocks],
        "quest": text("Research hackathon", "What teams do"),
        "fine": text("Research hackathon", "Rules and judging"),
        "facts": [
            {"k": "Team size", "v": hack_rows.get("Team size", "")},
            {"k": "Schedule", "v": hack_rows.get("Schedule", "")},
            {"k": "Demo format", "v": hack_rows.get("Demo format", "")},
            {"k": "Submissions close", "v": hack_rows.get("Submissions close", "")},
            {"k": "Mentoring", "v": hack_rows.get("Mentoring", "")},
            {"k": "Prizes", "v": hack_rows.get("Prizes", "")},
        ],
    }
    # Split the rules note into seed domains and the judging criteria list.
    fine_parts = [part.strip() for part in hackathon["fine"]["text"].split("\n\n") if part.strip()]
    if fine_parts:
        hackathon["seed_domains"] = fine_parts[0].removeprefix("Seed domains:").strip()
        judging_lines = [line.strip() for line in fine_parts[1].split("\n") if line.strip()] if len(fine_parts) > 1 else []
        hackathon["judging_intro"] = judging_lines[0] if judging_lines else ""
        hackathon["judging_items"] = [line.removeprefix("- ").strip() for line in judging_lines[1:]]
    else:
        hackathon["seed_domains"] = ""
        hackathon["judging_intro"] = ""
        hackathon["judging_items"] = []

    SPONSOR_LOGOS = {
        "The University of Sydney": "usyd.svg",
        "University of Wollongong, Sydney CBD campus": "uow.svg",
        "ACM SIGSOFT": "sigsoft.png",
    }
    PEOPLE_PHOTOS = {
        "Xi (James) Zheng": "james-zheng.jpg",
        "Xiao Cheng": "xiao-cheng.jpg",
        "Yongqiang Tian": "yongqiang-tian.jpg",
        "Guoxin Su": "guoxin-su.jpg",
        "Hoa Khanh Dam": "hoa-khanh-dam.jpg",
        "James Hoang": "james-hoang.jpg",
        "Hong Jin Kang": "hong-jin-kang.jpg",
        "Long Bui": "long-bui.jpg",
    }

    # Sponsors: only rows marked Confirmed; tiers say "Not on the site yet"
    wb_sheets = {ws.title for ws in wb.worksheets}
    sponsors = []
    if "Sponsorship" in wb_sheets:
        for r in sheet_rows(wb, "Sponsorship"):
            if r.get("Status") == "Confirmed":
                name = tba(r.get("Detail", ""))
                sponsors.append({"role": r.get("Item", ""), "name": name,
                                 "logo": SPONSOR_LOGOS.get(name, "")})

    # Committee: the Confirmed organising committee, in sheet order
    committee = [
        {"name": r.get("Name", ""), "title": r.get("Title") or "",
         "position": r.get("Position") or "",
         "affiliation": r.get("Affiliation", ""), "roles": r.get("Role(s)", ""),
         "photo": PEOPLE_PHOTOS.get(r.get("Name", ""), "")}
        for r in sheet_rows(wb, "People")
        if r.get("Group") == "Organising committee" and r.get("Status") == "Confirmed"
    ]

    contact = text("Contact", "Contact line")
    committee_heading = text("Organising committee", "Committee heading and note")
    acknowledgement = text("Acknowledgement", "Sponsor thank-you paragraph")

    # Key facts shown under the hero. The places count and the online-access
    # rule are stated in full in the Registration section.
    facts = [
        {"label": "Dates", "value": hero["subtitle"]["text"].split(",")[0], "note": ""},
        {"label": "Location", "value": "Sydney, Australia", "note": "Day 1 The University of Sydney<br>Day 2 UOW Sydney CBD"},
        {"label": "Format", "value": "In person", "note": ""},
        {"label": "Attendance", "value": "About 50–60 places", "note": "Students, researchers, practitioners and government"},
    ]

    data = {
        "meta": {
            "source": os.path.basename(xlsx),
            "note": "Generated by scripts/import_content.py from the content workbook. Do not edit by hand.",
        },
        "hero": hero,
        "facts": facts,
        "acknowledgement": acknowledgement,
        "about": about,
        "venue": venue,
        "programme": programme,
        "registration": registration,
        "awards": awards,
        "hackathon": hackathon,
        "sponsors": sponsors,
        "committee_heading": committee_heading,
        "committee": committee,
        "contact": contact,
    }

    # Surface anything in the workbook that no slot above reads yet
    known = {
        ("Hero", "Event title"), ("Hero", "Subtitle"), ("Hero", "Sponsor line"), ("Hero", "Call to action"),
        ("Acknowledgement", "Sponsor thank-you paragraph"),
        ("About", "Intro paragraph"), ("About", "Themes"),
        ("Dates and venue", "Day 1"), ("Dates and venue", "Day 2"), ("Dates and venue", "Format"),
        ("Programme", "Programme note"), ("Programme", "Day 1 theme"), ("Programme", "Day 2 theme"),
        ("Programme", "Day 2 track note"), ("Programme", "Call for talks"),
        ("Registration", "Registration intro"), ("Registration", "Fees line"),
        ("Registration", "Registration link and deadline"), ("Registration", "Online access"),
        ("Participation awards", "Awards summary"), ("Participation awards", "Eligibility"),
        ("Participation awards", "How to apply"), ("Participation awards", "Selection criteria"),
        ("Participation awards", "Deadline and caps"),
        ("Research hackathon", "Hackathon title"), ("Research hackathon", "What teams do"),
        ("Research hackathon", "Schedule"), ("Research hackathon", "Rules and judging"),
        ("Organising committee", "Committee heading and note"),
        ("Contact", "Contact line"),
    }
    # Awards section rows live on their own sheet; note them so they are not
    # silently dropped if the Sections rows and Awards sheet drift apart.
    missing = sorted(set(b) - known)
    if missing:
        for section, block in missing:
            print(f"warning: workbook row not rendered yet: {section} / {block}", file=sys.stderr)

    # Make the shared organiser inbox a clickable mailto link wherever it shows.
    # A colon glued to the address ("address:name@...") is one unbreakable
    # word, so it reads badly and overflows a narrow screen. Put a space back.
    email = "trustworthyai.school2027@gmail.com"
    def link_emails(obj):
        if isinstance(obj, str):
            obj = re.sub(r":(?=" + re.escape(email) + r")", ": ", obj)
            return obj.replace(email, f'<a href="mailto:{email}">{email}</a>')
        if isinstance(obj, dict):
            return {k: link_emails(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [link_emails(v) for v in obj]
        return obj
    data = link_emails(data)

    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    print(f"wrote {os.path.relpath(OUT, ROOT)} from {os.path.relpath(xlsx, ROOT)}")
    print(f"  {len(days[0]['rows']) if days else 0} Day 1 rows, {len(days[1]['rows']) if len(days) > 1 else 0} Day 2 rows, "
          f"{len(committee)} committee members, {len(sponsors)} sponsors")


if __name__ == "__main__":
    main()
