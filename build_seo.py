#!/usr/bin/env python3
"""
build_seo.py — regenerate SEO assets from publications_data.json.

Produces / updates:
  * publications.html  -> JSON-LD ItemList + static crawlable index (ALL papers)
                          + the project links used by the cards (from PROJECTS)
  * papers/<slug>.html -> one landing page per paper (Highwire citation_* meta
                          tags + ScholarlyArticle JSON-LD, for Scholar / AI tools)
  * notes/<slug>.html  -> one landing page per lecture note listed in
                          LECTURE_NOTES (Highwire citation_* tags with
                          citation_pdf_url, for Google Scholar)
  * sitemap.xml        -> every page including the per-paper and note pages
  * robots.txt         -> crawler policy (AI crawlers welcomed) + sitemap pointer
  * every top-level page -> ?v=ASSET_V on style.css / site.js / teaching.js, and
                          the numbers written in the HTML (home tiles, Research,
                          Publications and Teaching headers) recounted from
                          their sources, so the page is right even before
                          site.js / teaching.js run (search engines, no-JS)

Run after editing publications_data.json, people.html, research.html,
teaching.html or style.css / site.js:  python3 build_seo.py
The script is idempotent — safe to run repeatedly. See README.md.
"""

import json
import re
import os
import html
import subprocess
from datetime import date

SITE = "https://saeedlotfan.com"
ROOT = os.path.dirname(os.path.abspath(__file__))
TODAY = date.today().isoformat()

# ORCID iD, e.g. "0000-0002-1825-0097". Leave "" to omit ORCID markup.
ORCID = "0000-0001-8616-2120"
# One address and id for Saeed everywhere: the home page is the lab, not the person
PROFILE = f"{SITE}/saeed-lotfan.html"
PERSON_ID = f"{PROFILE}#person"

# Cache-busting version for shared CSS/JS. Bump it whenever style.css,
# site.js or teaching.js change; running this script writes it into every page.
ASSET_V = "20261231c"

# Display names for publication types (data keys stay Journal/Conference/
# Presentation so filters and ?type= links keep working). Same wording as the
# home-page news tags and the publications page.
TYPE_LABELS = {"Journal": "Journal paper", "Conference": "Conference paper", "Presentation": "Talk", "Poster": "Poster"}

STATIC_PAGES = [
    ("index.html", "1.0", "weekly"),
    ("saeed-lotfan.html", "0.8", "monthly"),
    ("research.html", "0.8", "monthly"),
    ("publications.html", "0.9", "weekly"),
    ("teaching.html", "0.6", "monthly"),
    ("people.html", "0.6", "monthly"),
    ("contact.html", "0.5", "yearly"),
    ("projects/rotating-blades.html", "0.8", "monthly"),
]

# Funded projects with their own write-up page. A paper belongs to a project
# when its entry in publications_data.json has "project": "<key>"; it then gets
# a "Part of project" link and grant metadata (publications.html shows it too).
PROJECTS = {
    "phononic-sandwich": {
        "name": "Design and Fabrication of Phononic Sandwich Composite Structures",
        "page": "research.html#project-phononic",
        "program": "TÜBİTAK 1001",
        "grant": "225M347",
        "years": "2026–2029",
    },
    "rotating-blades": {
        "name": "Dynamics of Rotating Blades",
        "page": "projects/rotating-blades.html",
        "program": "TÜBİTAK 1001",
        "grant": "123M046",
        "years": "2023–2025",
    },
}

# Lecture notes indexed in Google Scholar. Each gets a landing page
# notes/<slug>.html carrying the citation_* tags Scholar reads; the PDF itself
# stays in TeachingMaterials/ and its row on teaching.html is unchanged.
LECTURE_NOTES = [
    {
        "slug": "me664-week01-modeling-and-qualitative-dynamics",
        "title": "Modeling and Qualitative Dynamics",
        "authors": ["Lotfan, Saeed"],
        "date": "2026/12/26",
        "institution": "Gebze Technical University",
        "number": "ME 664 Lecture Notes, Week 1",
        "topics": "nonlinear forces, scaling, phase portraits, energy and stability",
        "course": "ME 664 Nonlinear Oscillations",
        "pdf": "TeachingMaterials/ME664/lecture01-modeling-and-qualitative-dynamics.pdf",
        "abstract": "Course material for ME 664 Nonlinear Oscillations at Gebze Technical University (Week 1). These lecture notes introduce nonlinear oscillators and their qualitative dynamics: linear and nonlinear restoring forces, geometric nonlinearity and other sources of nonlinearity, loss of superposition, nondimensionalization, the energy integral and phase portraits of conservative systems, centers and saddles, hardening and softening springs, the simple pendulum and its separatrix, stability of equilibria from the potential, the bead on a rotating hoop, and linearization at an equilibrium. Worked examples, exercises and answers are included.",
    },
    {
        "slug": "me664-week02-conservative-oscillations-and-perturbation",
        "title": "Conservative Oscillations and Perturbation",
        "authors": ["Lotfan, Saeed"],
        "date": "2026/12/26",
        "institution": "Gebze Technical University",
        "number": "ME 664 Lecture Notes, Week 2",
        "topics": "backbone curves, secular terms, Lindstedt–Poincaré and multiple scales",
        "course": "ME 664 Nonlinear Oscillations",
        "pdf": "TeachingMaterials/ME664/lecture02-conservative-oscillations-and-perturbation.pdf",
        "abstract": "Course material for ME 664 Nonlinear Oscillations at Gebze Technical University (Week 2). These lecture notes cover free vibration of conservative nonlinear oscillators: the exact period and the backbone curve for a cubic spring and the pendulum, the straightforward expansion and its secular terms, the Lindstedt–Poincaré method, nonlinear inertia, springs with quadratic and cubic stiffness, and the method of multiple scales with a comparison of the two methods. Worked examples, exercises and answers are included.",
    },
    {
        "slug": "me664-week03-multiple-scales-and-averaging",
        "title": "Damped Oscillations: Multiple Scales and Averaging",
        "authors": ["Lotfan, Saeed"],
        "date": "2026/12/26",
        "institution": "Gebze Technical University",
        "number": "ME 664 Lecture Notes, Week 3",
        "topics": "damped motion in the phase plane, slow amplitude and phase for three damping laws",
        "course": "ME 664 Nonlinear Oscillations",
        "pdf": "TeachingMaterials/ME664/lecture03-multiple-scales-and-averaging.pdf",
        "abstract": "Course material for ME 664 Nonlinear Oscillations at Gebze Technical University (Week 3). These lecture notes cover free vibration of damped nonlinear oscillators: damping and the energy rate in the phase plane, the damped double well, negative damping, the method of multiple scales with linear damping and a general small force, the damped cubic spring, the method of averaging, quadratic damping and dry friction, and identification of the damping law from a free decay. Worked examples, exercises and answers are included.",
    },
    {
        "slug": "me664-week04-self-excited-oscillations-and-limit-cycles",
        "title": "Self-Excited Oscillations and Limit Cycles",
        "authors": ["Lotfan, Saeed"],
        "date": "2026/12/26",
        "institution": "Gebze Technical University",
        "number": "ME 664 Lecture Notes, Week 4",
        "topics": "negative damping, amplitude selection, stability of limit cycles and the Hopf bifurcation",
        "course": "ME 664 Nonlinear Oscillations",
        "pdf": "TeachingMaterials/ME664/lecture04-self-excited-oscillations-and-limit-cycles.pdf",
        "abstract": "Course material for ME 664 Nonlinear Oscillations at Gebze Technical University (Week 4). These lecture notes cover self-excited oscillations: energy input and negative damping, the block on a moving belt, the van der Pol oscillator, amplitude selection from the slow equations and the energy balance over one cycle, orbital stability of limit cycles, strong self-excitation, and supercritical and subcritical Hopf bifurcations with hysteresis. Worked examples, exercises and answers are included.",
    },
    {
        "slug": "me664-week05-forced-primary-resonance",
        "title": "Forced Primary Resonance",
        "authors": ["Lotfan, Saeed"],
        "date": "2026/12/26",
        "institution": "Gebze Technical University",
        "number": "ME 664 Lecture Notes, Week 5",
        "topics": "modulation equations, frequency response, jumps and hysteresis, forced self-excited oscillators",
        "course": "ME 664 Nonlinear Oscillations",
        "pdf": "TeachingMaterials/ME664/lecture05-forced-primary-resonance.pdf",
        "abstract": "Course material for ME 664 Nonlinear Oscillations at Gebze Technical University (Week 5). These lecture notes cover the primary resonance of weakly nonlinear oscillators: ordering of the small terms, modulation equations for amplitude and phase, hardening and softening frequency response, stability of steady responses, jumps, hysteresis and multistability, the critical force and passage through resonance, combined quadratic and cubic stiffness, and frequency locking and quenching of forced self-excited oscillators. Worked examples, exercises and answers are included.",
    },
    {
        "slug": "me664-week06-secondary-and-combination-resonances",
        "title": "Secondary and Combination Resonances",
        "authors": ["Lotfan, Saeed"],
        "date": "2026/12/26",
        "institution": "Gebze Technical University",
        "number": "ME 664 Lecture Notes, Week 6",
        "topics": "superharmonic, subharmonic and combination resonances under hard excitation",
        "course": "ME 664 Nonlinear Oscillations",
        "pdf": "TeachingMaterials/ME664/lecture06-secondary-and-combination-resonances.pdf",
        "abstract": "Course material for ME 664 Nonlinear Oscillations at Gebze Technical University (Week 6). These lecture notes cover resonances away from the natural frequency under hard excitation: forced and free parts of the response, the terms that resonate, superharmonic resonance and its frequency response, existence of the subharmonic response and its coexistence with the forced response, and combination resonances under two-frequency excitation, including quadratic nonlinearity. Worked examples, exercises and answers are included.",
    },
    {
        "slug": "me664-week07-parametric-excitation-and-floquet-theory",
        "title": "Parametric Excitation and Floquet Theory",
        "authors": ["Lotfan, Saeed"],
        "date": "2026/12/26",
        "institution": "Gebze Technical University",
        "number": "ME 664 Lecture Notes, Week 7",
        "topics": "Mathieu equation, instability tongues, saturation and the stability of periodic responses",
        "course": "ME 664 Nonlinear Oscillations",
        "pdf": "TeachingMaterials/ME664/lecture07-parametric-excitation-and-floquet-theory.pdf",
        "abstract": "Course material for ME 664 Nonlinear Oscillations at Gebze Technical University (Week 7). These lecture notes cover parametric excitation and the stability of periodic motion: the pendulum on a vibrating pivot, the Mathieu equation, the monodromy matrix and Floquet multipliers, principal parametric resonance, instability tongues and the stability chart, nonlinear saturation, the variational equation for periodic responses, the upright pendulum, and dynamic buckling under a pulsating axial load. Worked examples, exercises and answers are included.",
    },
    {
        "slug": "me664-week08-harmonic-balance-fundamentals",
        "title": "Harmonic Balance Fundamentals",
        "authors": ["Lotfan, Saeed"],
        "date": "2026/12/10",
        "institution": "Gebze Technical University",
        "number": "ME 664 Lecture Notes, Week 8",
        "topics": "periodic response, force equilibrium and harmonic convergence",
        "course": "ME 664 Nonlinear Oscillations",
        "pdf": "TeachingMaterials/ME664/lecture08-harmonic-balance-fundamentals.pdf",
        "abstract": ("Course material for ME 664 Nonlinear Oscillations at Gebze Technical University (Week 8). "
                     "These lecture notes introduce the harmonic balance method for the periodic response of "
                     "nonlinear oscillators: Fourier representation of periodic motion, weighted residuals and "
                     "dynamic stiffness, single-harmonic solutions of the forced Duffing oscillator and its primary "
                     "resonance, higher harmonics and orbital stability, asymmetric springs with static offset and "
                     "backbone curves, and harmonic convergence with error measures. Worked examples, exercises "
                     "and answers are included."),
    },
    {
        "slug": "me664-week09-computational-harmonic-balance",
        "title": "Computational Harmonic Balance",
        "authors": ["Lotfan, Saeed"],
        "date": "2026/12/15",
        "institution": "Gebze Technical University",
        "number": "ME 664 Lecture Notes, Week 9",
        "topics": "force sampling, Newton iteration, continuation and verification",
        "course": "ME 664 Nonlinear Oscillations",
        "pdf": "TeachingMaterials/ME664/lecture09-computational-harmonic-balance.pdf",
        "abstract": ("Course material for ME 664 Nonlinear Oscillations at Gebze Technical University (Week 9). "
                     "These lecture notes cover the computational harmonic balance method: evaluating nonlinear "
                     "force coefficients in closed form, piecewise and by the alternating frequency-time scheme, "
                     "sampling and aliasing, contact springs, Newton iteration with the Jacobian matrix, sequential "
                     "and pseudo-arclength continuation around folds, and verification of response curves by "
                     "accuracy tests, Floquet stability and comparison with time integration. Worked examples, "
                     "exercises and answers are included."),
    },
    {
        "slug": "me664-week10-coupled-nonlinear-oscillators",
        "title": "Coupled Nonlinear Oscillators",
        "authors": ["Lotfan, Saeed"],
        "date": "2026/12/23",
        "institution": "Gebze Technical University",
        "number": "ME 664 Lecture Notes, Week 10",
        "topics": "modal coordinates, internal resonance and energy exchange",
        "course": "ME 664 Nonlinear Oscillations",
        "pdf": "TeachingMaterials/ME664/lecture10-coupled-nonlinear-oscillators.pdf",
        "abstract": ("Course material for ME 664 Nonlinear Oscillations at Gebze Technical University (Week 10). "
                     "These lecture notes cover free vibration of coupled nonlinear oscillators: linear modes and "
                     "modal equations of a two-mass chain with a quadratic spring, small divisors and internal "
                     "resonance conditions, the method of multiple scales for two modes, the one-to-two internal "
                     "resonance with its modulation equations, energy exchange and instability of the "
                     "out-of-phase motion, decay through internal resonance with damping, and the swinging "
                     "spring. Worked examples, exercises and answers are included."),
    },
]

STOPWORDS = set("""a an and the of in on for with to by from using based via under
including its their into toward towards new study analysis approach model models
method methods system systems""".split())


# --------------------------------------------------------------------------- #
# Parsing helpers
# --------------------------------------------------------------------------- #
def load_pubs():
    with open(os.path.join(ROOT, "publications_data.json"), encoding="utf-8") as f:
        return json.load(f)


def load_seo():
    """Background search data (papers_seo.json): for each paper slug a short
    description, a plain-language note, keywords and the online date, plus the
    full author names. Written in our own words; never paste paper text here."""
    with open(os.path.join(ROOT, "papers_seo.json"), encoding="utf-8") as f:
        return json.load(f)


SEO = load_seo()


def full_name(author):
    """'Lotfan, S.' -> 'Lotfan, Saeed' when the full name is known."""
    return SEO["authors"].get(author, author)


def slugify(title):
    s = title.lower()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    s = re.sub(r"-+", "-", s).strip("-")
    return s[:80].rstrip("-")


def parse_year(cite):
    years = re.findall(r"(19|20)\d{2}", cite)
    m = re.findall(r"\b((?:19|20)\d{2})\b", cite)
    return m[-1] if m else ""


def parse_authors(author_str):
    """Return a list of 'Surname, I.' strings, tolerant of the varied formats."""
    authors = []
    for surname, initials in re.findall(r"([^,]+?)\s*,?\s*((?:[A-Z]\.){1,3})", author_str):
        surname = surname.strip()
        surname = re.sub(r"^(and|&)\s+", "", surname, flags=re.I).strip()
        if surname:
            authors.append(f"{surname}, {initials}")
    return authors


def parse_venue(pub):
    """Journal/conference name = text before the first comma of the citation."""
    return pub["cite"].split(",")[0].strip().rstrip(".")


def parse_volume_issue_pages(cite):
    volume = issue = firstpage = lastpage = ""
    m = re.search(r",\s*(\d+)\((\d+(?:-\d+)?)\)", cite)  # 27(80)
    if m:
        volume, issue = m.group(1), m.group(2)
    else:
        m = re.search(r",\s*(\d+(?:[-–]\d+)?)\s*,\s*pp", cite)  # 218, pp...
        if m:
            volume = m.group(1)
    m = re.search(r"pp\.?\s*([0-9]+)\s*[-–]\s*([0-9]+)", cite)
    if m:
        firstpage, lastpage = m.group(1), m.group(2)
    else:
        m = re.search(r"pp\.?\s*([0-9]+)", cite)
        if m:
            firstpage = m.group(1)
    return volume, issue, firstpage, lastpage


def parse_doi(pub):
    m = re.search(r"10\.\d{4,9}/[^\s\"'<>]+", pub.get("doi", ""))
    return m.group(0) if m else ""


def esc(s):
    return html.escape(s or "", quote=True)


# --------------------------------------------------------------------------- #
# Per-paper landing pages
# --------------------------------------------------------------------------- #
def project_of(pub):
    return PROJECTS.get(pub.get("project", ""))


def title_tokens(title):
    return {w for w in re.findall(r"[a-z0-9]+", title.lower()) if len(w) > 3 and w not in STOPWORDS}


def related_for(i, pubs, slugs, n=4):
    """Most similar other papers by shared title words (same project first)."""
    me = title_tokens(pubs[i]["title"])
    pr = project_of(pubs[i])
    scored = []
    for j, other in enumerate(pubs):
        if j == i:
            continue
        score = len(me & title_tokens(other["title"]))
        if pr and project_of(other) is pr:
            score += 5
        if score:
            scored.append((-score, j))
    scored.sort()
    picked = [j for _, j in scored[:n]]
    # Top up with the papers nearest in the (chronological) list, so every
    # paper page links to a few others.
    for j in sorted(range(len(pubs)), key=lambda k: abs(k - i)):
        if len(picked) >= n:
            break
        if j != i and j not in picked:
            picked.append(j)
    return [(pubs[j], slugs[j]) for j in picked]


def build_paper_page(pub, slug, related=(), project=None):
    title = pub["title"]
    authors = parse_authors(pub["authors"])
    year = parse_year(pub["cite"])
    venue = parse_venue(pub)
    volume, issue, firstpage, lastpage = parse_volume_issue_pages(pub["cite"])
    doi = parse_doi(pub)
    source = pub.get("doi", "")
    url = f"{SITE}/papers/{slug}.html"
    seo = SEO["papers"].get(slug, {})
    keywords = seo.get("keywords", [])

    is_journal = pub["type"] == "Journal"
    venue_tag = "citation_journal_title" if is_journal else "citation_conference_title"

    meta = [f'<meta name="citation_title" content="{esc(title)}">']
    for a in authors:
        meta.append(f'<meta name="citation_author" content="{esc(full_name(a))}">')
    if year:
        meta.append(f'<meta name="citation_publication_date" content="{esc(year)}">')
        meta.append(f'<meta name="citation_online_date" content="{esc(seo.get("online", year))}">')
    meta.append(f'<meta name="{venue_tag}" content="{esc(venue)}">')
    if volume:
        meta.append(f'<meta name="citation_volume" content="{esc(volume)}">')
    if issue:
        meta.append(f'<meta name="citation_issue" content="{esc(issue)}">')
    if firstpage:
        meta.append(f'<meta name="citation_firstpage" content="{esc(firstpage)}">')
    if lastpage:
        meta.append(f'<meta name="citation_lastpage" content="{esc(lastpage)}">')
    if doi:
        meta.append(f'<meta name="citation_doi" content="{esc(doi)}">')
    meta.append(f'<meta name="citation_abstract_html_url" content="{esc(url)}">')
    if keywords:
        meta.append(f'<meta name="citation_keywords" content="{esc("; ".join(keywords))}">')
    citation_meta = "\n  ".join(meta)

    # JSON-LD ScholarlyArticle — attach ORCID to the site owner's author entry.
    def author_node(name):
        full = full_name(name)
        node = {"@type": "Person", "name": name}
        if full != name:
            family, given = full.split(", ", 1)
            node = {"@type": "Person", "name": f"{given} {family}",
                    "givenName": given, "familyName": family, "alternateName": name}
        if ORCID and name.lower().startswith("lotfan"):
            node["@id"] = PERSON_ID
            node["url"] = PROFILE
            node["identifier"] = f"https://orcid.org/{ORCID}"
            node["sameAs"] = f"https://orcid.org/{ORCID}"
        return node

    crumb = short_crumb(title)
    jsonld = {
        "@context": "https://schema.org",
        "@type": "ScholarlyArticle",
        "headline": title,
        "name": title,
        "author": [author_node(a) for a in authors],
        "isPartOf": {"@type": "Periodical", "name": venue},
        "abstract": pub["abstract"],
        "url": url,
    }
    if year:
        jsonld["datePublished"] = year
    if seo.get("note"):
        jsonld["description"] = seo["note"]
    if keywords:
        jsonld["keywords"] = keywords
    if doi:
        jsonld["identifier"] = {"@type": "PropertyValue", "propertyName": "DOI", "value": doi}
        jsonld["sameAs"] = f"https://doi.org/{doi}"
    if project:
        jsonld["funding"] = {
            "@type": "Grant",
            "identifier": project["grant"],
            "name": project["name"],
            "url": f"{SITE}/{project['page']}",
            "funder": {"@type": "Organization",
                       "name": "TÜBİTAK – Scientific and Technological Research Council of Türkiye"},
        }

    project_html = ""
    if project:
        project_html = (
            '\n      <aside class="paper-project">\n'
            '        <p class="paper-project-label">Part of a funded project</p>\n'
            f'        <p><a href="../{project["page"]}">{esc(project["name"])}</a>'
            f' <span>{esc(project["program"])} · No. {esc(project["grant"])} · {esc(project["years"])}</span></p>\n'
            '      </aside>'
        )
    related_html = ""
    if related:
        rows = []
        for p2, s2 in related:
            y2 = parse_year(p2["cite"])
            rows.append(f'        <li><a href="{s2}.html">{esc(p2["title"])}</a>'
                        f' <span>{esc(TYPE_LABELS.get(p2["type"], p2["type"]))}{" · " + esc(y2) if y2 else ""}</span></li>')
        related_html = ('\n\n      <h2>Related publications</h2>\n      <ul class="related-list">\n'
                        + "\n".join(rows) + '\n      </ul>')

    type_label = TYPE_LABELS.get(pub["type"], pub["type"])
    desc = (pub["abstract"][:155].rsplit(" ", 1)[0] + "…") if pub["abstract"] else title
    desc = seo.get("description", desc)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(title)} | Eigen Lab</title>
  <meta name="description" content="{esc(desc)}" />
  <meta name="author" content="Saeed Lotfan" />
  <meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large" />
  <link rel="canonical" href="{url}" />

  {citation_meta}

  <meta property="og:type" content="article" />
  <meta property="og:title" content="{esc(title)}" />
  <meta property="og:description" content="{esc(desc)}" />
  <meta property="og:url" content="{url}" />
  <meta property="og:image" content="{SITE}/{esc(pub.get('image',''))}" />
  <meta property="og:site_name" content="Eigen Lab" />

  <link rel="icon" href="../favicon.png" type="image/png" sizes="96x96" />
  <link rel="apple-touch-icon" href="../apple-touch-icon.png" />
  <link rel="preload" href="../fonts/inter-latin.woff2" as="font" type="font/woff2" crossorigin />
  <link rel="stylesheet" href="../style.css?v={ASSET_V}" />
  <link rel="stylesheet" href="../publications-style.css?v={ASSET_V}" />
  <script>(function(){{var d=document.documentElement,p='charcoal';try{{p=localStorage.getItem('palette')||p;}}catch(e){{}}d.setAttribute('data-palette',p);d.setAttribute('data-theme',p==='charcoal'?'dark':'light');}})();</script>

  <script type="application/ld+json">
  {json.dumps(jsonld, ensure_ascii=False, indent=2)}
  </script>
  <script type="application/ld+json">
  {breadcrumb_jsonld("Publications", "publications.html", title, url)}
  </script>
</head>
<body>
  <a class="skip-link" href="#main">Skip to content</a>
  <nav class="navbar" aria-label="Main navigation">
    <a class="nav-brand" href="../index.html"><svg class="lab-logo" viewBox="0 0 64 64" aria-hidden="true"><defs><linearGradient id="lab-lg" gradientUnits="userSpaceOnUse" x1="6" y1="58" x2="58" y2="6"><stop offset="0" stop-color="var(--lg1)"/><stop offset=".5" stop-color="var(--lg2)"/><stop offset="1" stop-color="var(--lg3)"/></linearGradient></defs><path d="M12.0 7.0 L13.1 7.8 L13.8 8.5 L14.5 9.3 L15.2 10.0 L15.8 10.8 L16.5 11.5 L17.1 12.3 L17.7 13.0 L18.3 13.8 L18.9 14.5 L19.4 15.3 L20.0 16.0 L20.5 16.8 L21.1 17.5 L21.6 18.3 L22.2 19.0 L22.7 19.8 L23.2 20.5 L23.7 21.3 L24.3 22.0 L24.8 22.8 L25.3 23.5 L25.8 24.3 L26.3 25.0 L26.7 25.8 L27.2 26.5 L27.7 27.3 L28.2 28.1 L28.7 28.8 L29.1 29.6 L29.6 30.3 L30.1 31.1 L30.5 31.8 L31.0 32.6 L31.5 33.3 L31.9 34.1 L32.4 34.8 L32.8 35.6 L33.3 36.3 L33.8 37.1 L34.2 37.8 L34.7 38.6 L35.2 39.3 L35.7 40.1 L36.2 40.8 L36.7 41.6 L37.2 42.3 L37.7 43.1 L38.2 43.8 L38.8 44.6 L39.4 45.3 L40.0 46.1 L40.6 46.8 L41.3 47.6 L42.0 48.4 L42.7 49.1 L43.5 49.9 L44.3 50.6 L45.3 51.4 L46.3 52.1 L47.4 52.9 L48.7 53.6 L50.1 54.4 L51.7 55.1 L53.5 55.9 L55.7 56.6M7.0 57.0 L9.3 56.2 L11.1 55.5 L12.7 54.7 L14.0 54.0 L15.1 53.2 L16.1 52.5 L16.9 51.7 L17.6 51.0 L18.3 50.2 L18.8 49.5 L19.3 48.7 L19.7 48.0 L20.1 47.2 L20.4 46.5 L20.7 45.7 L20.9 45.0 L21.1 44.2 L21.3 43.5 L21.4 42.7 L21.5 42.0 L21.6 41.2 L21.7 40.5 L21.7 39.7 L21.7 39.0" fill="none" stroke="url(#lab-lg)" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/></svg><span>Eigen Lab</span></a>
    <div class="nav-links" id="site-nav">
      <a href="../index.html">Home</a>
      <a href="../research.html">Research</a>
      <a href="../publications.html" class="active">Publications</a>
      <a href="../teaching.html">Teaching</a>
      <a href="../people.html">People</a>
      <a href="../saeed-lotfan.html">Saeed&nbsp;Lotfan</a>
      <a href="../contact.html">Contact</a>
    </div>
    <div class="nav-actions">
      <button class="icon-btn theme-toggle" type="button" aria-label="Switch theme">
        <svg class="sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>
        <svg class="moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z"/></svg>
      </button>
      <button class="icon-btn nav-toggle" type="button" aria-label="Toggle menu" aria-expanded="false" aria-controls="site-nav">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>
      </button>
    </div>
  </nav>

  <main id="main" class="container">
    <article class="publication-detail">
      <nav class="breadcrumb" aria-label="Breadcrumb"><a href="../index.html">Home</a><span aria-hidden="true">/</span><a href="../publications.html">Publications</a><span aria-hidden="true">/</span><span aria-current="page">{esc(crumb)}</span></nav>
      <h1>{esc(title)}</h1>
      <p class="pub-authors">{esc(pub['authors'])}</p>
      <p class="pub-cite"><em>{esc(pub['cite'])}</em>
        <span class="pub-tag {pub['type']}">{esc(type_label)}</span></p>

      <figure class="pub-figure">
        <img src="../{esc(pub.get('image',''))}" alt="{esc(pub.get('imageAlt') or 'Figure for ' + title)}"{size_attrs(pub.get('image',''))} loading="lazy" />
      </figure>

      <h2>Abstract</h2>
      <p>{esc(pub['abstract'])}</p>

      <p><a class="news-link" href="{esc(source)}" target="_blank" rel="noopener noreferrer">Read paper <svg class="i" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 17 17 7M8 7h9v9"/></svg></a></p>{project_html}{related_html}
    </article>
  </main>

  <footer class="footer">&copy; {date.today().year} Eigen Lab &middot; Saeed Lotfan &middot; Gebze Technical University &middot; All rights reserved.</footer>
  <script src="../site.js?v={ASSET_V}" defer></script>
</body>
</html>
"""


def build_note_page(note):
    title = note["title"]
    url = f"{SITE}/notes/{note['slug']}.html"
    pdf_url = f"{SITE}/{note['pdf']}"
    meta = [f'<meta name="citation_title" content="{esc(title)}">']
    for a in note["authors"]:
        meta.append(f'<meta name="citation_author" content="{esc(a)}">')
    meta += [
        f'<meta name="citation_publication_date" content="{esc(note["date"])}">',
        f'<meta name="citation_technical_report_institution" content="{esc(note["institution"])}">',
        f'<meta name="citation_technical_report_number" content="{esc(note["number"])}">',
        f'<meta name="citation_pdf_url" content="{esc(pdf_url)}">',
    ]
    abstract = note.get("abstract", "")
    if abstract:
        meta.append(f'<meta name="citation_abstract" content="{esc(abstract)}">')
    citation_meta = "\n  ".join(meta)
    year = note["date"][:4]
    desc = f"{title}: {note['number']}, {note['course']}, {note['institution']} ({year})."
    abstract_html = f"\n      <h2>Abstract</h2>\n      <p>{esc(abstract)}</p>\n" if abstract else ""
    if abstract:
        desc = abstract[:155].rsplit(" ", 1)[0] + "…"
    if note.get("topics"):
        desc = f"{title}: {note['topics']}. {note['number']}, {note['institution']}."
    shown_authors = ", ".join(" ".join(reversed(a.split(", ", 1))) for a in note["authors"])

    def author_node(name):
        node = {"@type": "Person", "name": " ".join(reversed(name.split(", ", 1)))}
        if ORCID and name.lower().startswith("lotfan"):
            node["@id"] = PERSON_ID
            node["url"] = PROFILE
            node["identifier"] = f"https://orcid.org/{ORCID}"
            node["sameAs"] = f"https://orcid.org/{ORCID}"
        return node

    crumb = short_crumb(title)
    jsonld = {
        "@context": "https://schema.org",
        "@type": ["Report", "LearningResource"],
        "name": title,
        "headline": title,
        "author": [author_node(a) for a in note["authors"]],
        "reportNumber": note["number"],
        "datePublished": note["date"].replace("/", "-"),
        "publisher": {"@type": "CollegeOrUniversity", "name": note["institution"]},
        "learningResourceType": "Lecture notes",
        "inLanguage": "en",
        "isAccessibleForFree": True,
        **({"abstract": abstract, "description": abstract} if abstract else {}),
        "encoding": {"@type": "MediaObject", "encodingFormat": "application/pdf", "contentUrl": pdf_url},
        "url": url,
    }

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(title)} | {esc(note['number'])} | Eigen Lab</title>
  <meta name="description" content="{esc(desc)}" />
  <meta name="author" content="Saeed Lotfan" />
  <meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large" />
  <link rel="canonical" href="{url}" />

  {citation_meta}

  <meta property="og:type" content="article" />
  <meta property="og:title" content="{esc(title)}" />
  <meta property="og:description" content="{esc(desc)}" />
  <meta property="og:url" content="{url}" />
  <meta property="og:site_name" content="Eigen Lab" />

  <link rel="icon" href="../favicon.png" type="image/png" sizes="96x96" />
  <link rel="apple-touch-icon" href="../apple-touch-icon.png" />
  <link rel="preload" href="../fonts/inter-latin.woff2" as="font" type="font/woff2" crossorigin />
  <link rel="stylesheet" href="../style.css?v={ASSET_V}" />
  <link rel="stylesheet" href="../publications-style.css?v={ASSET_V}" />
  <script>(function(){{var d=document.documentElement,p='charcoal';try{{p=localStorage.getItem('palette')||p;}}catch(e){{}}d.setAttribute('data-palette',p);d.setAttribute('data-theme',p==='charcoal'?'dark':'light');}})();</script>

  <script type="application/ld+json">
  {json.dumps(jsonld, ensure_ascii=False, indent=2)}
  </script>
  <script type="application/ld+json">
  {breadcrumb_jsonld("Teaching", "teaching.html", title, url)}
  </script>
</head>
<body>
  <a class="skip-link" href="#main">Skip to content</a>
  <nav class="navbar" aria-label="Main navigation">
    <a class="nav-brand" href="../index.html"><svg class="lab-logo" viewBox="0 0 64 64" aria-hidden="true"><defs><linearGradient id="lab-lg" gradientUnits="userSpaceOnUse" x1="6" y1="58" x2="58" y2="6"><stop offset="0" stop-color="var(--lg1)"/><stop offset=".5" stop-color="var(--lg2)"/><stop offset="1" stop-color="var(--lg3)"/></linearGradient></defs><path d="M12.0 7.0 L13.1 7.8 L13.8 8.5 L14.5 9.3 L15.2 10.0 L15.8 10.8 L16.5 11.5 L17.1 12.3 L17.7 13.0 L18.3 13.8 L18.9 14.5 L19.4 15.3 L20.0 16.0 L20.5 16.8 L21.1 17.5 L21.6 18.3 L22.2 19.0 L22.7 19.8 L23.2 20.5 L23.7 21.3 L24.3 22.0 L24.8 22.8 L25.3 23.5 L25.8 24.3 L26.3 25.0 L26.7 25.8 L27.2 26.5 L27.7 27.3 L28.2 28.1 L28.7 28.8 L29.1 29.6 L29.6 30.3 L30.1 31.1 L30.5 31.8 L31.0 32.6 L31.5 33.3 L31.9 34.1 L32.4 34.8 L32.8 35.6 L33.3 36.3 L33.8 37.1 L34.2 37.8 L34.7 38.6 L35.2 39.3 L35.7 40.1 L36.2 40.8 L36.7 41.6 L37.2 42.3 L37.7 43.1 L38.2 43.8 L38.8 44.6 L39.4 45.3 L40.0 46.1 L40.6 46.8 L41.3 47.6 L42.0 48.4 L42.7 49.1 L43.5 49.9 L44.3 50.6 L45.3 51.4 L46.3 52.1 L47.4 52.9 L48.7 53.6 L50.1 54.4 L51.7 55.1 L53.5 55.9 L55.7 56.6M7.0 57.0 L9.3 56.2 L11.1 55.5 L12.7 54.7 L14.0 54.0 L15.1 53.2 L16.1 52.5 L16.9 51.7 L17.6 51.0 L18.3 50.2 L18.8 49.5 L19.3 48.7 L19.7 48.0 L20.1 47.2 L20.4 46.5 L20.7 45.7 L20.9 45.0 L21.1 44.2 L21.3 43.5 L21.4 42.7 L21.5 42.0 L21.6 41.2 L21.7 40.5 L21.7 39.7 L21.7 39.0" fill="none" stroke="url(#lab-lg)" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/></svg><span>Eigen Lab</span></a>
    <div class="nav-links" id="site-nav">
      <a href="../index.html">Home</a>
      <a href="../research.html">Research</a>
      <a href="../publications.html">Publications</a>
      <a href="../teaching.html" class="active">Teaching</a>
      <a href="../people.html">People</a>
      <a href="../saeed-lotfan.html">Saeed&nbsp;Lotfan</a>
      <a href="../contact.html">Contact</a>
    </div>
    <div class="nav-actions">
      <button class="icon-btn theme-toggle" type="button" aria-label="Switch theme">
        <svg class="sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>
        <svg class="moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z"/></svg>
      </button>
      <button class="icon-btn nav-toggle" type="button" aria-label="Toggle menu" aria-expanded="false" aria-controls="site-nav">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>
      </button>
    </div>
  </nav>

  <main id="main" class="container">
    <article class="publication-detail">
      <nav class="breadcrumb" aria-label="Breadcrumb"><a href="../index.html">Home</a><span aria-hidden="true">/</span><a href="../teaching.html">Teaching</a><span aria-hidden="true">/</span><span aria-current="page">{esc(crumb)}</span></nav>
      <h1>{esc(title)}</h1>
      <p class="pub-authors">{esc(shown_authors)}</p>
      <p class="pub-cite"><em>{esc(note['number'])}, {esc(note['course'])}, {esc(note['institution'])}, {esc(year)}.</em></p>
{abstract_html}
      <p><a class="news-link" href="../{esc(note['pdf'])}" target="_blank" rel="noopener">Read lecture notes (PDF) <svg class="i" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 17 17 7M8 7h9v9"/></svg></a></p>
    </article>
  </main>

  <footer class="footer">&copy; {date.today().year} Eigen Lab &middot; Saeed Lotfan &middot; Gebze Technical University &middot; All rights reserved.</footer>
  <script src="../site.js?v={ASSET_V}" defer></script>
</body>
</html>
"""


# --------------------------------------------------------------------------- #
# publications.html injection (JSON-LD ItemList + static crawlable index)
# --------------------------------------------------------------------------- #
def short_crumb(title, limit=70):
    """Title for the last breadcrumb item: whole words, at most `limit` characters."""
    if len(title) <= limit:
        return title
    return title[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def breadcrumb_jsonld(section, section_url, title, url):
    return json.dumps({
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE}/"},
            {"@type": "ListItem", "position": 2, "name": section, "item": f"{SITE}/{section_url}"},
            {"@type": "ListItem", "position": 3, "name": title, "item": url},
        ]}, ensure_ascii=False, indent=2)



def build_itemlist_jsonld(pubs, slugs):
    items = []
    for i, (pub, slug) in enumerate(zip(pubs, slugs), start=1):
        doi = parse_doi(pub)
        item = {
            "@type": "ScholarlyArticle",
            "headline": pub["title"],
            "author": [{"@type": "Person", "name": a} for a in parse_authors(pub["authors"])],
            "isPartOf": {"@type": "Periodical", "name": parse_venue(pub)},
            "url": f"{SITE}/papers/{slug}.html",
        }
        year = parse_year(pub["cite"])
        if year:
            item["datePublished"] = year
        if doi:
            item["sameAs"] = f"https://doi.org/{doi}"
        items.append({"@type": "ListItem", "position": i, "item": item})

    author = {
        "@type": "Person",
        "@id": PERSON_ID,
        "name": "Saeed Lotfan",
        "url": PROFILE,
        "affiliation": {"@type": "CollegeOrUniversity", "name": "Gebze Technical University"},
    }
    if ORCID:
        author["identifier"] = f"https://orcid.org/{ORCID}"
        author["sameAs"] = f"https://orcid.org/{ORCID}"

    data = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "Publications | Eigen Lab",
        "url": f"{SITE}/publications.html",
        "description": "Publications by Saeed Lotfan in nonlinear vibrations, structural "
        "dynamics, computational mechanics, rotordynamics, reduced-order modeling, "
        "and related areas.",
        "author": author,
        "mainEntity": {
            "@type": "ItemList",
            "name": "Publications by Saeed Lotfan",
            "numberOfItems": len(items),
            "itemListElement": items,
        },
    }
    return (
        '  <script type="application/ld+json">\n  '
        + json.dumps(data, ensure_ascii=False, indent=2)
        + "\n  </script>"
    )


def build_static_index(pubs, slugs):
    rows = []
    for pub, slug in zip(pubs, slugs):
        source = pub.get("doi", "")
        rows.append(
            f"""      <article class="publication-seo-item">
        <h3><a href="papers/{slug}.html">{esc(pub['title'])}</a></h3>
        <p>{esc(pub['authors'])} <em>{esc(pub['cite'])}</em></p>
        <a class="news-link" href="{esc(source)}" target="_blank" rel="noopener noreferrer">Read paper<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 17 17 7M8 7h9v9"/></svg></a>
      </article>"""
        )
    return "\n\n".join(rows)


def inject_publications_html(pubs, slugs):
    path = os.path.join(ROOT, "publications.html")
    with open(path, encoding="utf-8") as f:
        html_doc = f.read()

    # Replace the head JSON-LD block (there is exactly one ld+json script).
    html_doc = re.sub(
        r'  <script type="application/ld\+json">.*?</script>',
        lambda m: build_itemlist_jsonld(pubs, slugs),
        html_doc,
        count=1,
        flags=re.S,
    )

    # Replace the static index (a folded plain list that search engines read)
    # between its two markers, including the count in the summary line.
    static_rows = build_static_index(pubs, slugs)
    html_doc = re.sub(
        r"(<!-- static-index:start -->).*?(<!-- static-index:end -->)",
        lambda m: (m.group(1)
                   + f'\n      <summary>Show all {len(pubs)} publications as a plain list</summary>\n\n'
                   + static_rows + "\n      " + m.group(2)),
        html_doc,
        count=1,
        flags=re.S,
    )

    with open(path, "w", encoding="utf-8") as f:
        f.write(html_doc)


# --------------------------------------------------------------------------- #
# Image sizes (width/height on <img> reserve space while the image loads)


def image_size(rel):
    """(width, height) of a PNG, JPEG, WebP or SVG file, read with the standard library."""
    path = os.path.join(ROOT, rel)
    try:
        with open(path, "rb") as f:
            head = f.read(64 * 1024)
    except OSError:
        return None
    if head[:8] == b"\x89PNG\r\n\x1a\n":
        return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        kind = head[12:16]
        if kind == b"VP8X":
            return int.from_bytes(head[24:27], "little") + 1, int.from_bytes(head[27:30], "little") + 1
        if kind == b"VP8L":
            b = int.from_bytes(head[21:25], "little")
            return (b & 0x3FFF) + 1, ((b >> 14) & 0x3FFF) + 1
        if kind == b"VP8 ":
            return int.from_bytes(head[26:28], "little") & 0x3FFF, int.from_bytes(head[28:30], "little") & 0x3FFF
    if head[:2] == b"\xff\xd8":
        with open(path, "rb") as f:
            data = f.read()
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                i += 1
                continue
            marker = data[i + 1]
            if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                return int.from_bytes(data[i + 7:i + 9], "big"), int.from_bytes(data[i + 5:i + 7], "big")
            i += 2 + int.from_bytes(data[i + 2:i + 4], "big")
        return None
    if rel.lower().endswith(".svg"):
        tag = re.search(rb"<svg\b[^>]*>", head, re.S)
        if not tag:
            return None
        vb = re.search(rb'viewBox="\s*[-\d.]+[\s,]+[-\d.]+[\s,]+([\d.]+)[\s,]+([\d.]+)', tag.group(0))
        if vb:
            return round(float(vb.group(1))), round(float(vb.group(2)))
    return None


def size_attrs(rel):
    wh = image_size(rel) if rel else None
    return f' width="{wh[0]}" height="{wh[1]}"' if wh else ""


# --------------------------------------------------------------------------- #
# Keep the hand-written pages in step with their sources


def strip_comments(doc):
    return re.sub(r"<!--.*?-->", "", doc, flags=re.S)


def read_page(page):
    with open(os.path.join(ROOT, page), encoding="utf-8", newline="") as f:
        return f.read()


def site_counts(pubs):
    """Every number the pages show, counted from where it really lives."""
    c = {
        "publications": len(pubs),
        "journal": sum(p["type"] == "Journal" for p in pubs),
        "project-papers": sum(bool(p.get("project")) for p in pubs),
    }
    for key in PROJECTS:
        c[f"project:{key}"] = sum(p.get("project") == key for p in pubs)
    # Publications page header (Talks & posters together, as on the filters)
    c["pub:All"] = len(pubs)
    c["pub:Journal"] = c["journal"]
    c["pub:Conference"] = sum(p["type"] == "Conference" for p in pubs)
    c["pub:Presentation"] = sum(p["type"] in ("Presentation", "Poster") for p in pubs)
    # Same selectors as site.js: student cards on People, project cards on Research
    people = strip_comments(read_page("people.html"))
    c["students"] = len(re.findall(r'<article class="person-card[" ]', people))
    research = strip_comments(read_page("research.html"))
    c["projects"] = len(re.findall(r'<article class="project-card[" ]', research))
    # Same rules as teaching.js
    teach = strip_comments(read_page("teaching.html"))
    cut = teach.find('id="past-list"')
    card = r'class="(?:teaching-card|archive-row)[" ]'
    c["teach:current"] = len(re.findall(card, teach[teach.find('id="current-list"'):cut]))
    c["teach:past"] = len(re.findall(card, teach[cut:]))
    c["teach:courses"] = c["teach:current"] + c["teach:past"]
    c["teach:pdfs"] = len(set(re.findall(r'<a\b(?=[^>]*\bdata-pdf\b)[^>]*\bhref="([^"]+)"', teach)))
    # People groups (current students, M.Sc. alumni, ...): the cards in each list
    for gid in sorted(set(re.findall(r'data-count-for="([^"]+)"', people))):
        start = people.find(f'id="{gid}"')
        end = people.find("</section>", start)
        c[f"people:{gid}"] = len(re.findall(r'<article class="person-card[" ]', people[start:end])) if start >= 0 else 0
    return c


def set_numbers(doc, attr, value, n):
    """Write n into every element carrying attr="value" (and into the
    leading number of an aria-label on the link around it)."""
    q = re.escape(f'{attr}="{value}"')
    doc = re.sub(r'(<[a-zA-Z][^<>]*\b' + q + r'[^<>]*>)\s*\d*\s*(<)', lambda m: f"{m.group(1)}{n}{m.group(2)}", doc)
    doc = re.sub(r'(aria-label=")\d+(\b[^"<>]*"[^<>]*>\s*<[a-zA-Z][^<>]*\b' + q + ')', lambda m: f"{m.group(1)}{n}{m.group(2)}", doc)
    return doc


def build_project_pages_js():
    rows = ",\n".join(f"      '{k}': {{ name: '{p['name']}', url: '{p['page']}' }}" for k, p in PROJECTS.items())
    return "const PROJECT_PAGES = {\n" + rows + "\n    };"


def sync_static_pages(pubs):
    counts = site_counts(pubs)
    changed = []
    for page, _, _ in STATIC_PAGES:
        raw = read_page(page)
        eol = "\r\n" if "\r\n" in raw else "\n"   # keep each file's own line endings
        doc = raw.replace("\r\n", "\n")
        new = re.sub(r'((?:style|site|teaching|publications-style)\.(?:css|js))\?v=[\w.-]+', rf"\1?v={ASSET_V}", doc)
        for key in ("publications", "journal", "project-papers", "students", "projects"):
            new = set_numbers(new, "data-count", key, counts[key])
        for key in PROJECTS:
            new = set_numbers(new, "data-count", f"project:{key}", counts[f"project:{key}"])
        if page == "research.html":
            new = set_numbers(new, "data-stat", "projects", counts["projects"])
        if page == "publications.html":
            for k in ("All", "Journal", "Conference", "Presentation"):
                new = set_numbers(new, "data-pubstat", k, counts[f"pub:{k}"])
                new = set_numbers(new, "data-filter-count", k, counts[f"pub:{k}"])
            new = re.sub(r"const PROJECT_PAGES = \{.*?\n    \};", lambda m: build_project_pages_js(), new, count=1, flags=re.S)
        if page == "teaching.html":
            for k in ("current", "courses", "pdfs"):
                new = set_numbers(new, "data-stat", k, counts[f"teach:{k}"])
            new = set_numbers(new, "data-count-for", "current-list", counts["teach:current"])
            new = set_numbers(new, "data-count-for", "past-list", counts["teach:past"])
        if page == "people.html":
            for k in [k for k in counts if k.startswith("people:")]:
                new = set_numbers(new, "data-count-for", k[len("people:"):], counts[k])
        new = new.replace("\n", eol)
        if new != raw:
            with open(os.path.join(ROOT, page), "w", encoding="utf-8", newline="") as f:
                f.write(new)
            changed.append(page)
    return counts, changed


# --------------------------------------------------------------------------- #
# robots.txt + sitemap.xml
# --------------------------------------------------------------------------- #
def build_robots():
    ai_bots = [
        "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-Web",
        "anthropic-ai", "PerplexityBot", "Google-Extended", "Applebot-Extended",
        "CCBot", "Bytespider", "Amazonbot", "cohere-ai",
    ]
    lines = ["# robots.txt for saeedlotfan.com", "User-agent: *", "Allow: /", ""]
    lines.append("# Explicitly welcome AI / research crawlers")
    for bot in ai_bots:
        lines += [f"User-agent: {bot}", "Allow: /", ""]
    lines.append(f"Sitemap: {SITE}/sitemap.xml")
    return "\n".join(lines) + "\n"


def lastmod(path):
    """Date the file last really changed: its last commit, or today if it has
    uncommitted edits. Google ignores <lastmod> when every page says "today"."""
    try:
        dirty = subprocess.run(["git", "status", "--porcelain", "--", path], cwd=ROOT,
                               capture_output=True, text=True).stdout.strip()
        if dirty:
            return TODAY
        out = subprocess.run(["git", "log", "-1", "--format=%cs", "--", path], cwd=ROOT,
                             capture_output=True, text=True).stdout.strip()
        return out or TODAY
    except Exception:
        return TODAY


def build_sitemap(slugs):
    urls = []
    for page, prio, freq in STATIC_PAGES:
        loc = f"{SITE}/" if page == "index.html" else f"{SITE}/{page}"
        urls.append((loc, prio, freq, lastmod(page)))
    for slug in slugs:
        page = f"papers/{slug}.html"
        urls.append((f"{SITE}/{page}", "0.7", "yearly", lastmod(page)))
    for note in LECTURE_NOTES:
        page = f"notes/{note['slug']}.html"
        urls.append((f"{SITE}/{page}", "0.6", "yearly", lastmod(page)))

    body = "\n".join(
        f"  <url>\n"
        f"    <loc>{loc}</loc>\n"
        f"    <lastmod>{mod}</lastmod>\n"
        f"    <changefreq>{freq}</changefreq>\n"
        f"    <priority>{prio}</priority>\n"
        f"  </url>"
        for loc, prio, freq, mod in urls
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{body}\n</urlset>\n"
    )


# --------------------------------------------------------------------------- #
def main():
    pubs = load_pubs()

    # Stable, unique slugs (papers_seo.json is keyed by them).
    slugs, seen = [], {}
    for pub in pubs:
        base = slugify(pub["title"])
        slug = base
        n = seen.get(base, 0)
        if n:
            slug = f"{base}-{n + 1}"
        seen[base] = n + 1
        slugs.append(slug)

    missing = [s for s in slugs if s not in SEO["papers"]]
    if missing:
        print("No search notes in papers_seo.json (abstract used instead): " + ", ".join(missing))

    os.makedirs(os.path.join(ROOT, "papers"), exist_ok=True)
    for i, (pub, slug) in enumerate(zip(pubs, slugs)):
        with open(os.path.join(ROOT, "papers", f"{slug}.html"), "w", encoding="utf-8") as f:
            f.write(build_paper_page(pub, slug, related_for(i, pubs, slugs), project_of(pub)))

    os.makedirs(os.path.join(ROOT, "notes"), exist_ok=True)
    for note in LECTURE_NOTES:
        with open(os.path.join(ROOT, "notes", f"{note['slug']}.html"), "w", encoding="utf-8") as f:
            f.write(build_note_page(note))

    inject_publications_html(pubs, slugs)
    counts, changed = sync_static_pages(pubs)

    with open(os.path.join(ROOT, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(build_robots())
    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(build_sitemap(slugs))

    print(f"Generated {len(pubs)} paper pages, {len(LECTURE_NOTES)} lecture-note pages, sitemap.xml, robots.txt, "
          f"and updated publications.html.")
    print("Counts: " + ", ".join(f"{k} {v}" for k, v in counts.items()))
    print("Pages brought up to date: " + (", ".join(changed) if changed else "none (already in step)"))


if __name__ == "__main__":
    main()
