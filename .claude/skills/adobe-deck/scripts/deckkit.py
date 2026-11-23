#!/usr/bin/env python3
"""Adobe deck toolkit - build / check / export PDF for single-file HTML decks.

Usage (CLI):
  python3 .claude/skills/adobe-deck/scripts/deckkit.py build  <template.html> <out.html>
  python3 .claude/skills/adobe-deck/scripts/deckkit.py check  <deck.html> [--shots <dir>]
  python3 .claude/skills/adobe-deck/scripts/deckkit.py pdf    <deck.html> <out.pdf> [--pages 6-9]

The same functions are exposed as MCP tools by mcp-server/server.py.

Template placeholders (replaced by `build`):
  __ACR__ __ACB__ __NSR__   subset fonts (Adobe Clean Regular/Bold, NanumSquare) as woff2 base64
  __LOGO__                  red Adobe logo (white slides), base64 PNG
  __LOGOW__                 white Adobe logo (black / red slides), base64 PNG
  __LOGOWBIG__              large white logo for title slides, base64 PNG
  __IMG:path__              any image -> full data URL. path is relative to the template file
"""
from __future__ import annotations

import base64
import io
import json
import mimetypes
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # skill folder (.claude/skills/adobe-deck)
ASSETS = ROOT / "assets"
FONTS = {
    "__ACR__": ASSETS / "fonts" / "AdobeClean-Regular.otf",
    "__ACB__": ASSETS / "fonts" / "AdobeClean-Bold.otf",
    "__NSR__": ASSETS / "fonts" / "NanumSquareR.ttf",
}
LOGOS = {  # placeholder -> (file, width px)
    "__LOGOWBIG__": ("adobe-white.png", 820),
    "__LOGOW__": ("adobe-white.png", 254),
    "__LOGO__": ("adobe-red.png", 254),
}
FOOTER_TOP = 720 - 55.68  # nothing but logo/footer below this line


# ---------------------------------------------------------------- build
def _subset(font: Path, chars_file: Path, out: Path) -> str:
    subprocess.run(
        [sys.executable, "-m", "fontTools.subset", str(font), f"--text-file={chars_file}",
         "--flavor=woff2", "--layout-features=*", f"--output-file={out}"],
        check=True, capture_output=True)
    return base64.b64encode(out.read_bytes()).decode()


def _logo(name: str, width: int) -> str:
    from PIL import Image
    im = Image.open(ASSETS / "logos" / name)
    im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode()


def build(template: str, output: str) -> dict:
    """Embed fonts (subset), logos and images into a single self-contained HTML."""
    tpl = Path(template).resolve()
    src = tpl.read_text(encoding="utf-8")
    text = re.sub(r"<style>.*?</style>|<script>.*?</script>", "", src, flags=re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    chars = "".join(sorted(set(text))) + "0123456789 |·→←"
    with tempfile.TemporaryDirectory() as td:
        cf = Path(td) / "chars.txt"
        cf.write_text(chars, encoding="utf-8")
        for ph, font in FONTS.items():
            if ph in src:
                src = src.replace(ph, _subset(font, cf, Path(td) / (ph.strip("_") + ".woff2")))
    for ph, (name, w) in LOGOS.items():
        if ph in src:
            src = src.replace(ph, _logo(name, w))
    missing = []

    def img(m):
        p = (tpl.parent / m.group(1)).resolve()
        if not p.exists():
            missing.append(m.group(1))
            return ""
        mime = mimetypes.guess_type(p.name)[0] or "image/png"
        return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()

    src = re.sub(r"__IMG:([^_][^\"')]*?)__", img, src)
    leftover = sorted(set(re.findall(r"__[A-Z0-9]{3,}__", src)))
    out = Path(output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(src, encoding="utf-8")
    return {"output": str(out.resolve()), "kb": round(out.stat().st_size / 1024),
            "missing_images": missing, "unreplaced_placeholders": leftover}


# ---------------------------------------------------------------- check
_CHECK_JS = r"""
(footerTop) => {
  const issues = [];
  const slide = document.querySelector('.slide.active');
  const sr = slide.getBoundingClientRect(), s = sr.width / 1280;
  const skip = el => el.closest('.pop') || el.closest('.logo,.src,.legal,.pg,.thread');
  slide.querySelectorAll('*').forEach(el => {
    if (skip(el)) return;
    const cs = getComputedStyle(el);
    if (cs.visibility === 'hidden' || cs.display === 'none') return;
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) return;
    const bottom = (r.bottom - sr.top) / s, right = (r.right - sr.left) / s;
    const label = (el.className && el.className.baseVal === undefined ? el.className : el.tagName) + ' "' + (el.textContent || '').trim().slice(0, 40) + '"';
    if (bottom > footerTop + 0.5 && el.children.length === 0) issues.push({type: 'footer-overlap', el: label, bottom: Math.round(bottom)});
    if (right > 1280 - 20 && el.children.length === 0) issues.push({type: 'right-edge', el: label, right: Math.round(right)});
  });
  slide.querySelectorAll('.card,.panel,.tint,.key,.nt,.cs,.abx').forEach(el => {
    if (skip(el)) return;
    if (el.scrollHeight > el.clientHeight + 2) issues.push({type: 'box-overflow', el: el.className + ' "' + el.textContent.trim().slice(0, 40) + '"', over: el.scrollHeight - el.clientHeight});
  });
  return issues;
}
"""

_POP_JS = r"""
() => [...document.querySelectorAll('.slide.active .pop')].map(p => {
  p.classList.add('open');
  const c = p.querySelector('.popcard'); const res = [];
  const panes = c.querySelectorAll('.tabp');
  const check = tag => { if (c.scrollHeight > c.clientHeight + 2) res.push({type: 'popup-overflow', pop: p.id + tag, over: c.scrollHeight - c.clientHeight}); };
  if (panes.length) panes.forEach((t, i) => { panes.forEach(x => x.classList.toggle('on', x === t)); check('#tab' + (i + 1)); });
  else check('');
  p.classList.remove('open');
  return res;
}).flat()
"""


def check(deck: str, shots_dir: str | None = None) -> dict:
    """Open every slide at its final build step, report layout issues, optionally screenshot."""
    from playwright.sync_api import sync_playwright
    url = Path(deck).resolve().as_uri()
    report = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 720})
        pg.goto(url)
        pg.wait_for_timeout(600)
        n = pg.evaluate("document.querySelectorAll('.slide').length")
        for i in range(1, n + 1):
            pg.goto(f"{url}#{i}")
            pg.reload()
            # The engine opens #1 at step 0 (normal presentation start), so force every
            # slide - including slide 1 - to its final build state before checking.
            pg.evaluate("document.querySelectorAll('.slide.active [data-step]').forEach(e => e.classList.add('on'))")
            pg.wait_for_timeout(1300)
            issues = pg.evaluate(_CHECK_JS, FOOTER_TOP) + pg.evaluate(_POP_JS)
            shot = None
            if shots_dir:
                Path(shots_dir).mkdir(parents=True, exist_ok=True)
                pg.add_style_tag(content="#nav,#hint{display:none!important}")
                shot = str(Path(shots_dir, f"slide-{i:02d}.png").resolve())
                pg.screenshot(path=shot)
            title = pg.evaluate("(document.querySelector('.slide.active h1')||{}).textContent||''")
            report.append({"slide": i, "title": title.strip(), "issues": issues, "screenshot": shot})
        b.close()
    return {"slides": n, "issue_count": sum(len(r["issues"]) for r in report), "report": report}


# ---------------------------------------------------------------- pdf
def _pages(spec: str | None, total: int) -> list[int]:
    if not spec:
        return list(range(total))
    out = []
    for part in spec.split(","):
        a, _, c = part.strip().partition("-")
        out += list(range(int(a) - 1, int(c or a)))
    return [i for i in out if 0 <= i < total]


def export_pdf(deck: str, output: str, pages: str | None = None) -> dict:
    """Print the deck (every slide at its final state, popups excluded) to a 1280x720 PDF."""
    from playwright.sync_api import sync_playwright
    from pypdf import PdfReader, PdfWriter
    with tempfile.TemporaryDirectory() as td:
        full = Path(td) / "all.pdf"
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page(viewport={"width": 1280, "height": 720})
            pg.goto(Path(deck).resolve().as_uri())
            pg.wait_for_timeout(1200)
            pg.emulate_media(media="print")
            pg.pdf(path=str(full), width="1280px", height="720px", print_background=True,
                   margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
            b.close()
        r = PdfReader(str(full))
        w = PdfWriter()
        sel = _pages(pages, len(r.pages))
        for i in sel:
            w.add_page(r.pages[i])
        Path(output).parent.mkdir(parents=True, exist_ok=True)
        w.write(output)
    return {"output": str(Path(output).resolve()), "pages": [i + 1 for i in sel]}


# ---------------------------------------------------------------- cli
def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] not in {"build", "check", "pdf"}:
        print(__doc__)
        return 2
    cmd, args = argv[0], argv[1:]
    if cmd == "build":
        res = build(args[0], args[1])
    elif cmd == "check":
        shots = args[args.index("--shots") + 1] if "--shots" in args else None
        res = check(args[0], shots)
    else:
        pages = args[args.index("--pages") + 1] if "--pages" in args else None
        res = export_pdf(args[0], args[1], pages)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
