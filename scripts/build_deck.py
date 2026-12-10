#!/usr/bin/env python3
"""Build a deck from a spec: editable .pptx + publication .pdf, both from one recorded scene.

  python3 build_deck.py deck.json -o out/name.pptx [--theme pixel-brutalist] [--seed 0] [--no-pdf]

Writes:
  out/name.pptx        native PowerPoint (editable text, shapes, groups)
  out/name.pdf         the publication render (SVG pages printed by Chromium, real fonts)
  out/name.html        the same pages as HTML/SVG (open in a browser)
  out/name.build.json  every text block: role, font, size, box, fit report (read by qa.py)
"""
import argparse, json, os, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pptx import Presentation
from pptx.util import Emu
from PIL import Image, ImageDraw
from deckkit.themes import get_theme, theme_fonts
from deckkit.draw import Canvas
from deckkit.layouts import LAYOUTS, NO_CHROME
from deckkit import pptx_writer, svg_writer


def resolve_paths(obj, base):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("path", "script") and isinstance(v, str) and not os.path.isabs(v):
                obj[k] = os.path.normpath(os.path.join(base, v))
            else:
                resolve_paths(v, base)
    elif isinstance(obj, list):
        for v in obj:
            resolve_paths(v, base)


def texture_png(theme, cache):
    kind = theme.get("texture")
    if not kind:
        return None
    col = theme["colors"]["texture"]
    step = theme.get("texture_step", 40)
    W, H = theme["canvas"].get("w", 1920), theme["canvas"].get("h", 1080)
    path = os.path.join(cache, f"tex-{theme['id']}-{kind}-{col}-{step}-{W}x{H}.png")
    if os.path.exists(path):
        return path
    S = 2  # draw at 2x for crisp lines in PowerPoint
    im = Image.new("RGBA", (int(W * S), int(H * S)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rgb = tuple(int(col[i:i + 2], 16) for i in (0, 2, 4)) + (255,)
    if kind == "grid":
        x = 0.0
        while x <= W:
            d.line([(x * S, 0), (x * S, H * S)], fill=rgb, width=3)
            x += step
        y = 0.0
        while y <= H:
            d.line([(0, y * S), (W * S, y * S)], fill=rgb, width=3)
            y += step
    elif kind == "ticks":
        y = step
        while y < H:
            x = step
            while x < W:
                d.line([((x - 4) * S, y * S), ((x + 4) * S, y * S)], fill=rgb, width=2)
                d.line([(x * S, (y - 4) * S), (x * S, (y + 4) * S)], fill=rgb, width=2)
                x += step
            y += step
    else:
        x = step / 2
        while x < W:
            y = step / 2
            while y < H:
                d.ellipse([(x - 1.6) * S, (y - 1.6) * S, (x + 1.6) * S, (y + 1.6) * S], fill=rgb)
                y += step
            x += step
    im.save(path)
    return path


def build(spec, out, theme_name=None, seed=0, pdf=True):
    meta = spec.get("meta", {})
    theme = get_theme(theme_name or meta.get("theme", "pixel-brutalist"), spec.get("theme_overrides"))
    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(12192000), Emu(6858000)
    blank = prs.slide_layouts[6]
    cache = os.path.join(tempfile.gettempdir(), "deckkit-cache")
    os.makedirs(cache, exist_ok=True)
    tex = texture_png(theme, cache)
    report, svgs = [], []
    sw = svg_writer.SvgWriter()
    slides = spec["slides"]
    total, section_no = len(slides), 0
    for i, s in enumerate(slides, 1):
        layout = s.get("layout")
        if layout not in LAYOUTS:
            raise SystemExit(f"slide {i}: unknown layout '{layout}'. Known: {', '.join(LAYOUTS)}")
        cv = Canvas(theme, report, i, seed=seed)
        LAYOUTS[layout](cv, s, spec)
        if layout not in NO_CHROME:
            sec = None
            if s.get("section"):
                section_no += 1
                sec = f"{section_no:02d} // {s['section']}"
            cv.chrome(page=i, total=total, section=sec, kicker=s.get("kicker"))
        slide = prs.slides.add_slide(blank)
        pptx_writer.write_slide(slide, cv.scene.ops, theme["colors"]["bg"], tex)
        notes = s.get("notes", "")
        if s.get("facts"):
            notes += ("\n\n" if notes else "") + "Sources: " + ", ".join(s["facts"])
        if notes:
            slide.notes_slide.notes_text_frame.text = notes
        svgs.append(sw.slide(cv.scene.ops, theme["colors"]["bg"], theme.get("texture"), theme.get("texture_step", 40),
                             theme["colors"]["texture"]))
    prs.core_properties.title = meta.get("title", "")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    prs.save(out)
    stem = os.path.splitext(out)[0]
    with open(stem + ".html", "w") as f:
        f.write(sw.html(svgs, meta.get("title", "deck")))
    pdf_ok = svg_writer.export_pdf(stem + ".html", stem + ".pdf") if pdf else False
    with open(stem + ".build.json", "w") as f:
        json.dump({"theme": theme["id"], "fonts": theme_fonts(theme), "layouts": [s.get("layout") for s in slides],
                   "pdf": "chromium" if pdf_ok else None, "blocks": report}, f, indent=1)
    bad = [r for r in report if not r["fits"] and r["role"] != "warning"]
    shrunk = [r for r in report if r["role"] != "warning" and r["size_px"] < r["requested_px"] * 0.78]
    print(f"built {out}  ({total} slides, theme={theme['id']}, pdf={'chromium' if pdf_ok else 'none'})")
    print(f"  text blocks: {len(report)}  overflowing: {len(bad)}  shrunk >22%: {len(shrunk)}")
    for r in report:
        if r["role"] == "warning":
            print(f"  ~ slide {r['slide']} [{r['name']}] {r['text']}")
    for r in bad:
        print(f"  ! OVERFLOW slide {r['slide']} [{r['name']}] '{r['text'][:50]}' needs {r['used_h']}px in {r['box'][3]}px")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--theme")
    ap.add_argument("--seed", type=int, default=0, help="varies hand-drawn wobble, sticky tilt, tape placement")
    ap.add_argument("--no-pdf", action="store_true")
    a = ap.parse_args()
    spec = json.load(open(a.spec))
    resolve_paths(spec, os.path.dirname(os.path.abspath(a.spec)))
    build(spec, a.out, a.theme, a.seed, not a.no_pdf)


if __name__ == "__main__":
    main()
