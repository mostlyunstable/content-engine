#!/usr/bin/env python3
"""Publication pipeline: brief + content -> creative direction -> composed pages -> PDF (+ PPTX).

  # 1. explore: three original directions, each as a cover + a dense page, plus a comparison sheet
  python3 publish.py work/publication.json --brief work/brief.json --prototype -o out/proto/

  # 2. publish with the chosen direction (archetype id, or a saved design-system json)
  python3 publish.py work/publication.json --brief work/brief.json --direction technical-journalism -o out/forge.pdf

Writes <out>.pdf (Chromium, vector, fonts embedded), <out>.pptx (native editable shapes),
<out>.html, <out>.design.json (the full design system) and <out>.build.json (every text block,
measured, for QA). Formats: screen (16:9), a4-landscape, a4-portrait.
"""
import argparse, json, os, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pptx import Presentation
from pptx.util import Emu

from deckkit import direction, pptx_writer, svg_writer
from deckkit.compose import compose
from deckkit.draw import Canvas
from deckkit.themes import theme_fonts
from build_deck import texture_png, resolve_paths


def scene_dump(ops, depth=0):
    """Flatten the scene (groups included) into boxes + text lines, for geometric/typographic QA."""
    from deckkit.scene import bbox
    out = []
    for op in ops:
        if op.get("op") == "group":
            out += scene_dump(op.get("children", []), depth + 1)
            continue
        b = bbox(op)
        if not b:
            continue
        x, y, w, h = b[0], b[1], b[2] - b[0], b[3] - b[1]
        d = {"op": op["op"], "name": op.get("name"), "x": round(x, 2), "y": round(y, 2), "w": round(w, 2), "h": round(h, 2),
             "in_group": depth > 0}
        if op["op"] == "text":
            d.update(size=op["size"], lh=op["lh"], font=op["base"]["font"], align=op.get("align"),
                     lines=["".join(t for t, _ in ln) for ln in op["lines"]])
        out.append(d)
    return out


def render(pub, ds, out, pages=None, pdf=True):
    theme = direction.to_theme(ds)
    W, H = ds["grid"]["w"], ds["grid"]["h"]
    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(int(W * pptx_writer.PX)), Emu(int(H * pptx_writer.PX))
    blank = prs.slide_layouts[6]
    cache = os.path.join(tempfile.gettempdir(), "deckkit-cache")
    os.makedirs(cache, exist_ok=True)
    tex = texture_png(theme, cache)
    sw = svg_writer.SvgWriter()
    report, svgs, dump = [], [], []
    sel = [p for i, p in enumerate(pub["pages"]) if pages is None or i in pages]
    state = {k: v for k, v in pub.get("meta", {}).items()}
    for i, s in enumerate(sel, 1):
        cv = Canvas(theme, report, i)
        compose(cv, ds, state, s, i, len(sel))
        slide = prs.slides.add_slide(blank)
        pptx_writer.write_slide(slide, cv.scene.ops, theme["colors"]["bg"], tex, W, H)
        if s.get("facts"):
            slide.notes_slide.notes_text_frame.text = "Evidence: " + ", ".join(s["facts"])
        svgs.append(sw.slide(cv.scene.ops, theme["colors"]["bg"], theme.get("texture"), theme.get("texture_step", 40),
                             theme["colors"]["texture"], W, H))
        dump.append({"page": i, "kind": s.get("kind"), "facts": s.get("facts", []), "ops": scene_dump(cv.scene.ops)})
    stem = os.path.splitext(out)[0]
    os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)
    prs.core_properties.title = pub.get("meta", {}).get("title", "")
    prs.save(stem + ".pptx")
    open(stem + ".html", "w").write(sw.html(svgs, pub.get("meta", {}).get("title", "publication"), W, H))
    ok = svg_writer.export_pdf(stem + ".html", stem + ".pdf", W, H) if pdf else False
    json.dump(ds, open(stem + ".design.json", "w"), indent=1)
    json.dump({"theme": theme["id"], "fonts": theme_fonts(theme), "kinds": [p.get("kind") for p in sel],
               "pdf": "chromium" if ok else None, "grid": ds["grid"], "blocks": report, "pages": dump}, open(stem + ".build.json", "w"), indent=1)
    warn = [r for r in report if r["role"] == "warning"]
    bad = [r for r in report if not r["fits"] and r["role"] != "warning"]
    print(f"built {stem}.pdf  ({len(sel)} pages, {ds['archetype']}, {W}x{H}, pdf={'ok' if ok else 'FAILED'})")
    for r in warn:
        print(f"  ~ page {r['slide']} [{r['name']}] {r['text']}")
    for r in bad:
        print(f"  ! OVERFLOW page {r['slide']} [{r['name']}] '{r['text'][:50]}'")
    return stem + ".pdf"


def contact(pdfs, labels, out, width=900):
    from PIL import Image, ImageDraw, ImageFont
    rows = []
    for pdf in pdfs:
        d = tempfile.mkdtemp()
        subprocess.run(["pdftoppm", "-r", "40", "-png", pdf, os.path.join(d, "p")], check=True)
        ims = [Image.open(os.path.join(d, f)).convert("RGB") for f in sorted(os.listdir(d))]
        ims = [im.resize((width, int(im.height * width / im.width))) for im in ims]
        rows.append(ims)
    pad, lab = 24, 46
    W = pad + max(len(r) for r in rows) * (width + pad)
    Hs = [max(im.height for im in r) for r in rows]
    sheet = Image.new("RGB", (W, sum(h + lab + pad for h in Hs) + pad), "#2b2b2b")
    dr = ImageDraw.Draw(sheet)
    try:
        f = ImageFont.truetype(os.path.join(os.path.dirname(__file__), "..", "assets", "fonts", "JetBrainsMonoMedium.ttf"), 22)
    except Exception:
        f = None
    y = pad
    for r, h, l in zip(rows, Hs, labels):
        dr.text((pad, y + 8), l, fill="#eeeeee", font=f)
        x = pad
        for im in r:
            sheet.paste(im, (x, y + lab))
            x += width + pad
        y += h + lab + pad
    sheet.save(out)
    return out


def score_table(pdfs, props):
    """Rendered prototypes vs the invariant bands from analyze_reference (craft, not style)."""
    import analyze_reference as AR
    try:
        bands = json.load(open(direction.PRINCIPLES))["qa_bands"]
    except Exception:
        bands = {"whitespace_min": 0.4, "accent_coverage_max": 0.17}
    rows = ["| direction | affinity | whitespace (min) | accent coverage (max) | display:body | originality |", "|---|---|---|---|---|---|"]
    for pdf, ds in zip(pdfs, props):
        pngs = AR.render(pdf)
        cm = [AR.colour_metrics(p) for p in pngs]
        ws = min(c["whitespace"] for c in cm)
        ac = max(c["accent_coverage"] for c in cm)
        ratio = ds["type"]["sizes"]["display"] / ds["type"]["sizes"]["body"]
        ok = lambda c: "ok" if c else "OUT"
        rows.append(f"| {ds['archetype']} | {ds['affinity_score']} | {ws:.2f} {ok(ws >= bands['whitespace_min'])} | "
                    f"{ac:.3f} {ok(ac <= bands['accent_coverage_max'])} | {ratio:.1f} {ok(ratio >= bands.get('scale_ratio_min', 3))} | "
                    f"{'ok' if not ds['originality'] else 'echo'} |")
    return "\n".join(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("publication")
    ap.add_argument("--brief", required=True)
    ap.add_argument("--direction", help="archetype id from the proposals, or a design-system .json")
    ap.add_argument("--format", default=None)
    ap.add_argument("--prototype", action="store_true", help="render cover + dense page for three directions")
    ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args()
    pub = json.load(open(a.publication))
    resolve_paths(pub, os.path.dirname(os.path.abspath(a.publication)))
    brief = json.load(open(a.brief))
    fmt = a.format or brief.get("format", "screen")
    if a.prototype:
        props = direction.propose(brief, fmt)
        idx = [i for i, p in enumerate(pub["pages"]) if p.get("prototype")] or [0, 1]
        os.makedirs(a.out, exist_ok=True)
        pdfs, labels, md = [], [], ["# Creative directions explored", ""]
        for k, ds in enumerate(props, 1):
            pdfs.append(render(pub, ds, os.path.join(a.out, f"direction-{k}-{ds['archetype']}.pdf"), idx))
            labels.append(f"{k}. {ds['archetype']}  |  {ds['fonts']['display']} / {ds['fonts']['text']}  |  "
                          f"{ds['palette']['bg']} {ds['palette']['accent']}")
            md += [direction.describe(ds), ""]
        md += ["## Measured against the reference craft bands", "", score_table(pdfs, props), ""]
        open(os.path.join(a.out, "directions.md"), "w").write("\n".join(md))
        print("comparison:", contact(pdfs, labels, os.path.join(a.out, "directions.png")))
        return
    if a.direction and a.direction.endswith(".json"):
        ds = json.load(open(a.direction))
    else:
        props = {p["archetype"]: p for p in direction.propose(brief, fmt)}
        key = a.direction or next(iter(props))
        ds = props.get(key) or direction.build(key, brief, fmt)
    render(pub, ds, a.out)


if __name__ == "__main__":
    main()
