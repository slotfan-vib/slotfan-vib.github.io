# slotfan-vib.github.io

My personal academic website, [saeedlotfan.com](https://saeedlotfan.com) (GitHub Pages, plain HTML/CSS/JS).

## One source for each thing

Change a fact in its source and every page that shows it follows.

| What | Source | Shown on |
|---|---|---|
| Publications (title, authors, abstract, DOI, figure) | `publications_data.json` | Publications, paper pages `papers/*.html`, home counts, Research counts and themes |
| Search description, note, keywords and full author names of each paper | `papers_seo.json` (keyed by page slug; own words, never paper text) | Not visible: meta tags and JSON-LD of `papers/*.html` |
| Which project a paper belongs to | `"project": "<key>"` in `publications_data.json` | "Part of project" on Publications and paper pages, project paper counts |
| Funded projects that have papers | `PROJECTS` in `build_seo.py` (page = its story page, or its card `research.html#project-…`) + the card on `research.html` | Research, paper pages, Publications links, home "Funded projects" |
| Research themes | `THEMES` in `site.js` (optional `"themes": [...]` in a paper places it by hand) | Research theme links and counts, Publications theme filter |
| Students | `<article class="person-card">` blocks on `people.html` | People, home "Students mentored" |
| Courses and PDFs | `teaching.html` (folders in `TeachingMaterials/`) | Teaching header counts, download names (`teaching.js`) |
| CV (PDF) | none of its own: `build_cv.py` reads the pages, `publications_data.json` and `THEMES` | Home "CV (PDF)" button |
| Asset version (cache busting) | `ASSET_V` in `build_seo.py` | `?v=` on every page |

Numbers are never typed by hand: `site.js` / `teaching.js` recount them in the browser, and
`build_seo.py` writes the same numbers into the HTML for search engines and visitors without JavaScript.

## After any change

```bash
python build_seo.py
python build_cv.py
python check_site.py
```

`build_seo.py` regenerates the paper pages, the publications JSON-LD and plain list, `sitemap.xml` and
`robots.txt`, writes `ASSET_V` into every page, and recounts the numbers in the HTML. It is safe to
run repeatedly; "Pages brought up to date: none" means everything was already in step.

`build_cv.py` rebuilds `cv/Saeed-Lotfan-CV.pdf` when its content changed. Never edit the PDF: every part
of it is read from the pages. It needs Chrome, Edge or Chromium. Project budgets and student names stay out.

`check_site.py` checks the conventions below (versions, links, image sizes, news labels and dates,
publication fields, wording, PDF names and sizes) and must end with `0 error(s)` before a push.

## Checklist for every update (handoff)

Read this file first, then make the edit in its source and finish with the commands above.

1. **Source, not copies.** Change the fact where it lives (table above). Never type a count by hand.
2. **Same wording as the existing cards.** Copy the nearest existing block of the same kind and
   follow the patterns under *Wording conventions*. Paper titles exactly as in
   `publications_data.json`; project titles as on `research.html`; people's titles by the Prof./Dr. rule.
3. **One update touches every place it belongs:**
   - *New paper* → `publications_data.json` (+ `"project"` if any) → news card → `build_seo.py`.
   - *Paper accepted/presented* → news card titled exactly as the data entry, linking the title to
     `papers/<slug>.html` and "Read paper ↗" to the DOI (or "View abstract ↗" before a DOI exists).
   - *Funded project* → project card on Research + "Funded project" news card (date funded);
     on completion, a second news card linking to its story page.
   - *Student* → People card + thesis news card when they defend.
   - *Course material* → PDF in `TeachingMaterials/<COURSE>/`, named and compressed, + its row on Teaching.
4. **Images:** compress (news thumbnails ≲ 150 KB, figures ≲ 400 KB), give `alt`, `width` and `height`
   (news thumbnails are `width="164" height="108"`).
5. **Links:** pages on this site in the same tab with →; other sites in a new tab with ↗ and
   `rel="noopener noreferrer"`.
6. **CSS/JS changed?** Bump `ASSET_V`.
7. **Check on localhost** (desktop, mobile, dark mode) before pushing.

## How to add…

- **A paper:** add an entry to `publications_data.json` (newest first; `type` is `Journal`, `Conference`,
  `Presentation` or `Poster`; figure in `PublicationPage/`). Add `"project": "<key>"` if a funded project
  produced it. Add its search notes to `papers_seo.json`. Run `build_seo.py`. Add a news card on the home page if wanted.
- **A news card:** copy one `<article class="news-item">` on `index.html`, newest first. Follow the
  wording patterns below. The "Show all news (N)" count updates itself.
- **A home highlight:** copy one `<li class="hl-slide">` in the Highlights section of `index.html` (own short title and one
  sentence; the full story stays in its news card). Picture 3:2, about 1280 px wide, WebP, in `home/`. Keep it to five or six.
- **A student:** copy one `person-card` on `people.html` into the right group. Run `build_seo.py`.
  Co-advised with another university: same card and group, plus a `person-coadvised` line ("METU, co-advised with" / "Prof./Dr. Name"; short university name so the box stays low, long titles fold behind "See more"). News card only if Saeed asks for one.
- **A funded project:** copy a `project-card` on `research.html`; add a news card. If it gets a story page,
  add it to `PROJECTS` and `STATIC_PAGES` in `build_seo.py`. Run `build_seo.py`.
- **A lecture PDF:** compress it, name it like the others (e.g. `lecture07-topic-words.pdf`) in the course
  folder, and copy one row in that course on `teaching.html`. Run `build_seo.py`.
- **Lecture notes indexed in Google Scholar:** add an entry to `LECTURE_NOTES` in `build_seo.py` (title,
  author "Last, First", date `YYYY/MM/DD`, report number like "ME 664 Lecture Notes, Week 8", topics for the search description, abstract, PDF path),
  link the week's title on `teaching.html` to that page, and add it to `llms.txt`.
  Run `build_seo.py`; it writes `notes/<slug>.html` with the `citation_*` tags and adds it to the sitemap.
- **A past exam:** compress it, name it `midterm-<term>-<year>-solutions.pdf` (e.g. `midterm-fall-2025-solutions.pdf`;
  `final-…` for finals) in the course folder, and add one chip to that exam's row on `teaching.html`
  (newest first, label "Fall 2025", `data-title="Midterm Exam · Fall 2025 (with solutions)"`). Run `build_seo.py`.
- **A CSS/JS change:** bump `ASSET_V` in `build_seo.py`, then run it.

## Wording conventions

- Types: Journal paper · Conference paper · Talk · Poster (filters: Journal papers, Conference papers,
  Talks & posters). News also uses M.Sc. thesis, Funded project, Student project, Open positions.
- Titles: "Prof." only for full professors; "Dr." for assistant and associate professors.
- Degrees B.Sc., M.Sc., Ph.D.; year ranges with an unspaced en dash (2022–Present); serial comma
  (a, b, and c); Turkish spelling (Türkiye, Sabancı, Koç, Ciğeroğlu).
- News: type label first, then the date (Mon YYYY).
  - Journal: "Accepted in *Journal*. With Prof./Dr. X (University)."
  - Conference/Talk/Poster: "Presented at the *Full Name* (ACRONYM), D–D Month, City, Country."
  - Funded project: "Accepted for funding under *TÜBİTAK 1001* – … (years). My role: PI/Researcher.
    Principal investigator/Researcher: …"
  - M.Sc. thesis: thesis title; "Our master's student **Name** successfully defended…"
- Links: pages on this site open in the same tab (→); other sites open in a new tab (↗). The CV PDF also opens in a new tab.

## Eigen Lab identity and colour themes

- The home page `index.html` is the lab page (name, motto, three theme tiles, highlights, projects, collaborations, news). Saeed Lotfan's own page (photo, biography, counts, timeline, CV) is `saeed-lotfan.html`; `build_cv.py` reads the CV data from it.
- Four colour themes (Charcoal, Stone, Copper, Blue) are token sets under `:root[data-palette=...]` in `style.css`. The inline script in each page's `<head>` applies the saved choice (localStorage key `palette`, default Charcoal) before first paint, and `palette.js` (loaded by `site.js`) draws the "Colors" menu in the header.
- The 3D pictures in `home/` are rendered illustrations. The 2021 to 2023 news pictures are schematics, flat SVG drawings in the same style as the motion cueing picture; none are figures from the papers.
- `llms.txt` is a short plain-text summary of the site for AI search tools; update it when pages are added or renamed.
