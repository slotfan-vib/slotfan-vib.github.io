#!/usr/bin/env python3
"""
build_cv.py — build cv/Saeed-Lotfan-CV.pdf from the website's own data.

Nothing in the CV is typed here. Each part is read from its source:
  * name, position, email, profile links, positions, degrees -> saeed-lotfan.html
  * research interests                                       -> THEMES in site.js
  * funded projects (no budget, no team names)               -> research.html
  * publications                                             -> publications_data.json
  * courses                                                  -> teaching.html
  * supervised students (counted, not named)                 -> people.html

Run after build_seo.py:  python3 build_cv.py
It needs Chrome, Edge or Chromium, which prints the PDF. The PDF is rebuilt only
when the content changed (cv/content.sha256 remembers it), so it is safe to run
repeatedly. check_site.py reports an error when the PDF is out of date.
Set CHROME=/path/to/browser if it is not found. --force rebuilds anyway.
"""

import base64
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PDF = ROOT / "cv" / "Saeed-Lotfan-CV.pdf"
STAMP = ROOT / "cv" / "content.sha256"
PROFILES = ("Google Scholar", "ORCID", "ResearchGate", "LinkedIn")


# --------------------------------------------------------------------------- #
# Reading the pages


def read(name):
    doc = (ROOT / name).read_text(encoding="utf-8").replace("\r\n", "\n")
    return re.sub(r"<!--.*?-->", "", doc, flags=re.S) if name.endswith(".html") else doc


def text(fragment):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def first(pattern, doc, what):
    m = re.search(pattern, doc, re.S)
    if not m:
        sys.exit(f"build_cv.py: could not find {what}; did the page's HTML change?")
    return m.group(1)


def some(items, what):
    if not items:
        sys.exit(f"build_cv.py: found no {what}; did the page's HTML change?")
    return items


def by_class(cls, doc, what=None):
    return text(first(rf'<(?:div|span|p|h3) class="{cls}">(.*?)</(?:div|span|p|h3)>', doc, what or cls))


def person():
    doc = read("saeed-lotfan.html")
    bio = first(r'<div class="bio">(.*?)</header>', doc, "the home page introduction")
    lines = first(r"</h1>\s*(?:<p class=\"lab-role\">.*?</p>\s*)?<p>(.*?)</p>", bio, "the position under the name").split("<br>")
    links = dict((label, html.unescape(url)) for url, label in
                 re.findall(r'<a href="([^"]+)"[^>]*aria-label="([^"]+)"', bio))
    return {
        "name": text(first(r"<h1>(.*?)</h1>", bio, "the name")),
        "position": [text(line) for line in lines],
        "email": first(r'href="mailto:([^"?]+)', bio, "the email address"),
        "links": [(k, links[k]) for k in PROFILES if k in links],
    }


def timeline():
    doc = first(r'<section[^>]*id="timeline"[^>]*>(.*?)</section>', read("saeed-lotfan.html"), "the timeline")
    positions, degrees = [], []
    for entry in some(doc.split('<div class="timeline-badge">')[1:], "timeline entries"):
        place, dept = by_class("institution", entry), by_class("subtext", entry)
        rows = re.findall(r'<li><span class="degree">(.*?)</span><span class="degree-years">(.*?)</span>', entry)
        if rows:
            degrees += [(text(years), text(degree), dept, place) for degree, years in rows]
        else:
            positions.append((by_class("duration", entry), by_class("position-title", entry), dept, place))
    return some(positions, "positions"), some(degrees, "degrees")


def interests():
    block = first(r"THEMES\s*=\s*\[(.*?)\n\s*\];", read("site.js"), "THEMES in site.js")
    return some([a or b for a, b in re.findall(r"""\b(?:name|label):\s*(?:'([^']+)'|"([^"]+)")""", block)], "research themes")


def projects():
    out = []
    for card in read("research.html").split('<article class="project-card"')[1:]:
        meta = [text(s) for s in re.findall(r"<span>(.*?)</span>", first(r'<p class="project-meta">(.*?)</p>', card, "project details"))]
        meta = [m for m in meta if not m.startswith("Budget")]
        tags = [text(t) for t in re.findall(r'<span class="pub-tag[^"]*">(.*?)</span>', card)]
        years = [m for m in meta if re.fullmatch(r"\d{4}(–\d{4})?", m)]
        out.append({
            "years": years[0] if years else "",
            "title": by_class("project-official", card),
            "grant": ", ".join(m for m in meta if m not in years),
            "status": tags[0], "role": tags[1],
        })
    return some(out, "funded projects")


def courses():
    doc, out = read("teaching.html"), []
    for card in doc.split('<article class="teaching-card')[1:]:
        role, years, place = [s.strip() for s in by_class("course-when", card).split("·")]
        level = text(first(r'<span class="course-level[^"]*">(.*?)</span>', card, "course level"))
        out.append((years, by_class("course-code", card), by_class("course-title", card), role, level, place))
    for row in doc.split('<li class="archive-row"')[1:]:
        role, when = [text(s) for s in re.findall(r"<span>(.*?)</span>", first(r'<p class="archive-meta">(.*?)</p>', row, "course dates"))]
        years, place = [s.strip() for s in when.split("·")]
        out.append((years, by_class("archive-code", row), by_class("archive-title", row), role, "", place))
    return [c[:5] + (c[5].replace("GTU", "Gebze Technical University"),) for c in some(out, "courses")]


def students():
    """(label, number) for each kind of student. Names stay out of the CV."""
    order, n = [], {}
    for role in re.findall(r'<p class="person-role">(.*?)(?:<span|</p>)', read("people.html"), re.S):
        role = text(role)
        level = "Undergraduate" if role.startswith("Undergraduate") else role.split()[0]
        kind = f"{level} students, " + ("current" if role.endswith("student") else "graduated")
        if kind not in n:
            order.append(kind)
        n[kind] = n.get(kind, 0) + 1
    return some([(k, n[k]) for k in order], "students")


# --------------------------------------------------------------------------- #
# Publications: same data as the website, in one consistent reference style


def tidy_authors(s):
    s = re.sub(r",?\s+and\s+", ", ", s)
    s = re.sub(r"([a-zçğıöşü]{2})[.]? (?=(?:[A-Z]\.)+)", r"\1, ", s)      # "Sadeghi. M.H." / "Tabar M.T."
    s = re.sub(r"(\.) (?=\w[\w-]{2,},)", r"\1, ", s)                      # "H. Choupani,"
    return s


def tidy_cite(s):
    s = re.sub(r"\bTurkey\b", "Türkiye", s)
    s = re.sub(r"pp\.\s*(\d+)\s*[-–]\s*(\d+)", r"pp. \1–\2", s)
    s = re.sub(r"pp\.\s*(\d+)(?=,)", r"\1", s)                            # article number, not a page range
    return re.sub(r"(?<=\d)\s*-\s*(?=\d+ [A-Z])", "–", s)                 # "30-31 May"


def publications():
    pubs = json.loads(read("publications_data.json"))
    pubs.sort(key=lambda p: -int(re.findall(r"(?:19|20)\d\d", p["cite"])[-1]))   # newest first; ties keep the site's order
    groups = [("Journal papers", ("Journal",)), ("Conference papers", ("Conference",)), ("Talks and posters", ("Presentation", "Poster"))]
    return [(name, rows) for name, kinds in groups
            if (rows := [(tidy_authors(p["authors"]), p["title"], tidy_cite(p["cite"]), p["doi"]) for p in pubs if p["type"] in kinds])]


# --------------------------------------------------------------------------- #
# The document

CSS = """
@page { size: A4; margin: 18mm 18mm 18mm;
  @bottom-left { content: "NAME · Curriculum vitae"; font: 7.5pt Inter; color: #5b6673; }
  @bottom-right { content: counter(page) " / " counter(pages); font: 7.5pt Inter; color: #5b6673; } }
* { box-sizing: border-box; }
body { margin: 0; font: 9.3pt/1.45 Inter, sans-serif; color: #1c232b; }
a { color: inherit; text-decoration: none; }
header { padding-bottom: 10pt; border-bottom: 1.2pt solid #14417a; }
h1 { margin: 0 0 3pt; font-size: 21pt; line-height: 1.15; font-weight: 700; letter-spacing: -0.02em; }
header p { margin: 0; }
.contact { margin-top: 6pt; color: #14417a; }
.contact a + a::before { content: "·"; margin: 0 5pt; color: #8a94a0; }
h2 { margin: 15pt 0 6pt; font-size: 11.5pt; line-height: 1.3; font-weight: 700; color: #14417a; break-after: avoid; }
h3 { margin: 9pt 0 4pt; font-size: 9.3pt; font-weight: 600; break-after: avoid; }
.row { display: grid; grid-template-columns: 25mm 1fr; gap: 0 4mm; margin-bottom: 5pt; break-inside: avoid; }
.row .when, .sub { color: #505b67; }
.row strong { font-weight: 600; }
ol { margin: 0; padding: 0; list-style: none; counter-reset: n; }
ol li { position: relative; padding-left: 8mm; margin-bottom: 5pt; break-inside: avoid; counter-increment: n; }
ol li::before { content: counter(n) "."; position: absolute; left: 0; color: #505b67; font-variant-numeric: tabular-nums; }
.doi { color: #14417a; white-space: nowrap; }
"""


def esc(s):
    return html.escape(s, quote=True)


def row(when, head, sub):
    return f'<div class="row"><span class="when">{esc(when)}</span><div><strong>{esc(head)}</strong><br><span class="sub">{esc(sub)}</span></div></div>'


def body():
    me = person()
    positions, degrees = timeline()
    site = "https://" + read("CNAME").strip()
    contact = [(me["email"], "mailto:" + me["email"]), (site.split("//")[1], site)] + me["links"]
    out = [f'<header><h1>{esc(me["name"])}</h1>' + "".join(f"<p>{esc(line)}</p>" for line in me["position"]),
           '<p class="contact">' + "".join(f'<a href="{esc(u)}">{esc(t)}</a>' for t, u in contact) + "</p></header>"]
    out += ["<h2>Research interests</h2>", f'<p style="margin:0">{esc("; ".join(t if i == 0 else t[0].lower() + t[1:] for i, t in enumerate(interests())))}</p>']
    out += ["<h2>Academic positions</h2>"] + [row(y, t, f"{d}, {p}") for y, t, d, p in positions]
    out += ["<h2>Education</h2>"] + [row(y, t, f"{d}, {p}") for y, t, d, p in degrees]
    out += ["<h2>Funded projects</h2>"] + [row(p["years"], p["title"], f'{p["grant"]} · {p["role"]} · {p["status"]}') for p in projects()]
    out += ["<h2>Publications</h2>"]
    for name, rows in publications():
        out.append(f"<h3>{esc(name)} ({len(rows)})</h3><ol>")
        for authors, title, cite, url in rows:
            who = esc(authors).replace("Lotfan, S.", "<strong>Lotfan, S.</strong>")
            doi = re.match(r"https://doi\.org/(.+)", url)
            link = f' <a class="doi" href="{esc(url)}">{esc("doi:" + doi.group(1)) if doi else "Link"}</a>'
            out.append(f"<li>{who} {esc(title)}. <em>{esc(cite)}</em>{link}</li>")
        out.append("</ol>")
    out += ["<h2>Teaching</h2>"] + [row(y, f"{code} {title}", " · ".join(x for x in (role, level, place) if x))
                                    for y, code, title, role, level, place in courses()]
    out += ["<h2>Student supervision</h2>"] + [f'<div class="row"><span class="when">{n}</span><div>{esc(k)}</div></div>' for k, n in students()]
    return me["name"], "\n".join(out)


def content_hash():
    name, doc = body()
    return hashlib.sha256((name + CSS + doc).encode("utf-8")).hexdigest()


def is_current():
    return PDF.exists() and STAMP.exists() and STAMP.read_text().strip() == content_hash()


# --------------------------------------------------------------------------- #
# Printing


def find_browser():
    names = ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge", "microsoft-edge")
    paths = [os.environ.get("CHROME")] + [shutil.which(n) for n in names]
    for base in filter(None, (os.environ.get(k) for k in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"))):
        paths += [os.path.join(base, "Google/Chrome/Application/chrome.exe"), os.path.join(base, "Microsoft/Edge/Application/msedge.exe")]
    paths += ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
              "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge", "/opt/pw-browsers/chromium"]
    for p in paths:
        if p and os.path.isfile(p):
            return p
    sys.exit("build_cv.py: no Chrome, Edge or Chromium found. Set CHROME to the browser's path.")


def fonts():
    """The website's own Inter files, embedded so that the PDF never depends on installed fonts."""
    css = ""
    for face in re.findall(r"@font-face \{.*?\}", read("style.css"), re.S):
        if "'Inter'" in face:
            file = re.search(r"url\('([^']+)'\)", face).group(1)
            data = base64.b64encode((ROOT / file).read_bytes()).decode()
            css += face.replace(file, f"data:font/woff2;base64,{data}")
    return css


def main():
    if is_current() and "--force" not in sys.argv:
        print("CV: already up to date.")
        return
    name, doc = body()
    updated = f'<p class="sub" style="margin-top:14pt">Last updated {date.today():%B %Y}</p>'
    page = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{esc(name)} – Curriculum vitae</title>'
            f"<style>{fonts()}{CSS.replace('NAME', name)}</style></head><body>{doc}{updated}</body></html>")
    PDF.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        src, new = Path(tmp) / "cv.html", Path(tmp) / "cv.pdf"
        src.write_text(page, encoding="utf-8")
        cmd = [find_browser(), "--headless=new", "--disable-gpu", f"--user-data-dir={tmp}/profile",
               "--no-pdf-header-footer", f"--print-to-pdf={new}", src.as_uri()]
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            cmd.insert(1, "--no-sandbox")   # Chrome refuses to run as root otherwise (cloud containers)
        run = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if not new.exists() or new.stat().st_size < 10_000:
            sys.exit(f"build_cv.py: the browser made no PDF.\n{run.stderr[-800:]}")
        shutil.copyfile(new, PDF)
    STAMP.write_text(content_hash() + "\n")
    print(f"CV: wrote {PDF.relative_to(ROOT).as_posix()} ({PDF.stat().st_size // 1024} KB).")


if __name__ == "__main__":
    main()
