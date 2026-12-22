#!/usr/bin/env python3
"""
build_brand.py — draw the lab's logo files in brand/ and the site icons.

  brand/mark.svg         the mark alone (a resonance peak leaning over)
  brand/logo.svg         the mark with the lab's name, for light backgrounds
  brand/icon-512.png     large icon (search engines, profile pictures)
  brand/share-card.png   1200 x 630 image shown when a page is shared
  favicon.png, apple-touch-icon.png

The mark is the one in the header (site_nav in build_seo.py); the name is LAB
there. Run after changing either:  python3 build_brand.py
Needs Chrome, Edge or Chromium, like build_cv.py.
"""

import base64
import html
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
import build_cv
import build_seo

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "brand"
BLUE = "#14417a"
SHAPE = re.search(r'<path d="([^"]+)"', build_seo.site_nav()).group(1)
NAME = html.escape(build_seo.LAB)
FIELD = html.escape(build_seo.LAB_FIELD)


def mark(radius=14):
    return (f'<rect width="64" height="64" rx="{radius}" fill="{BLUE}"/>'
            f'<path d="{SHAPE}" fill="none" stroke="#fff" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round"/>')


def svg(inner, w, h, size=""):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}"{size}>{inner}</svg>'


def icon(px, radius, target):
    """Draw the mark on a canvas of exactly px x px. (A browser window this small
    is partly covered by its own frame, so a screenshot would cut the icon off.)"""
    data = base64.b64encode(svg(mark(radius), 64, 64, f' width="{px}" height="{px}"').encode()).decode()
    page = f"""<!DOCTYPE html><body><script>
var i = new Image();
i.onload = function () {{
  var c = document.createElement('canvas'); c.width = c.height = {px};
  c.getContext('2d').drawImage(i, 0, 0, {px}, {px});
  document.body.textContent = c.toDataURL('image/png');
}};
i.src = 'data:image/svg+xml;base64,{data}';
</script></body>"""
    out = browse(page, "--virtual-time-budget=3000", "--dump-dom")
    png = re.search(r"data:image/png;base64,([A-Za-z0-9+/=]+)", out)
    if not png:
        sys.exit(f"build_brand.py: the browser did not draw {target.name}.")
    target.write_bytes(base64.b64decode(png.group(1)))


def browse(page, *options):
    """Open page in a headless browser and return what it prints."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        src = Path(tmp) / "page.html"
        src.write_text(page, encoding="utf-8")
        cmd = [build_cv.find_browser(), "--headless=new", "--disable-gpu", f"--user-data-dir={tmp}/profile", *options, src.as_uri()]
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            cmd.insert(1, "--no-sandbox")
        return subprocess.run(cmd, capture_output=True, text=True, timeout=120, check=True).stdout


def shoot(body, w, h, target):
    page = (f"<!DOCTYPE html><meta charset='utf-8'><style>{build_cv.fonts()}*{{margin:0;box-sizing:border-box}}"
            f"html,body{{width:{w}px;height:{h}px;overflow:hidden;background:transparent;font-family:Inter}}svg{{display:block}}</style>{body}")
    browse(page, "--hide-scrollbars", "--force-device-scale-factor=1", f"--window-size={w},{h}", f"--screenshot={target}")


def main():
    OUT.mkdir(exist_ok=True)
    (OUT / "mark.svg").write_text(svg(mark(), 64, 64) + "\n", encoding="utf-8")
    width = 84 + round(max(len(build_seo.LAB) * 17.5, len(build_seo.LAB_FIELD) * 7.2))
    words = (f'<text x="80" y="25" font-family="Inter, Arial, sans-serif" font-size="28" font-weight="700" letter-spacing="-0.6" fill="#101317">{NAME}</text>'
             f'<text x="81" y="44" font-family="Inter, Arial, sans-serif" font-size="13" font-weight="600" fill="{BLUE}">{FIELD}</text>'
             '<text x="81" y="61" font-family="Inter, Arial, sans-serif" font-size="13" fill="#5f6873">Gebze Technical University</text>')
    (OUT / "logo.svg").write_text(svg(mark() + words, width, 64) + "\n", encoding="utf-8")

    for name, px, radius in (("brand/icon-512.png", 512, 14), ("apple-touch-icon.png", 180, 0), ("favicon.png", 96, 14)):
        icon(px, radius, ROOT / name)
    card = (f'<div style="width:1200px;height:630px;padding:0 90px;background:#fbfbfc;display:flex;align-items:center;gap:56px">'
            f'{svg(mark(), 64, 64, " width=240 height=240 style=flex-shrink:0")}<div>'
            f'<div style="font-size:82px;font-weight:700;letter-spacing:-2.5px;line-height:1.08;color:#101317">{NAME}</div>'
            f'<div style="margin-top:20px;font-size:32px;font-weight:600;white-space:nowrap;color:{BLUE}">{FIELD}</div>'
            '<div style="margin-top:10px;font-size:30px;color:#5f6873">Gebze Technical University</div></div></div>')
    shoot(card, 1200, 630, OUT / "share-card.png")
    print("Brand: wrote brand/, favicon.png and apple-touch-icon.png.")


if __name__ == "__main__":
    main()
