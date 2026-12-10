#!/usr/bin/env python3
"""Extract design *principles* (not templates) from reference PDFs.

  python3 analyze_reference.py ref1.pdf [ref2.pdf ...] -o references/principles

For every page it measures what makes a layout read as designed, in units that transfer to any
page size and any style:

  colour   : palette proportions, background luminance, accent coverage, number of hues, ink share
  space    : whitespace ratio (share of the page left as background), margins as % of the page
  type     : display/body scale ratio, number of distinct sizes, families, uppercase share of display
  grid     : number of distinct left-alignment axes, how many text lines share an axis
  density  : words per page, text area share
  balance  : centre of visual mass, left/right and top/bottom weight

Then, across all references, it separates
  * invariants  - values every reference keeps (craft: the quality floor), and
  * variables   - values the references disagree on (art direction: free per project).

Writes <out>/<name>.json per reference, <out>/principles.json (invariants as QA bands) and
<out>/principles.md (readable summary). Nothing here stores coordinates, fonts or colours to reuse;
only ratios and ranges that a new design system must respect.
"""
import argparse, colorsys, json, math, os, statistics as st, subprocess, sys, tempfile
from collections import Counter

import numpy as np
from PIL import Image

try:
    import pdfplumber
except ImportError:  # text metrics are optional
    pdfplumber = None


def render(pdf, dpi=48):
    d = tempfile.mkdtemp(prefix="ref-")
    subprocess.run(["pdftoppm", "-r", str(dpi), "-png", pdf, os.path.join(d, "p")], check=True)
    return [os.path.join(d, f) for f in sorted(os.listdir(d))]


def hexc(rgb):
    return "%02X%02X%02X" % tuple(int(v) for v in rgb)


def colour_metrics(png):
    im = Image.open(png).convert("RGB")
    a = np.asarray(im).reshape(-1, 3).astype(np.int16)
    q = (a // 12) * 12 + 6  # coarse bins so anti-aliasing doesn't fragment the palette
    keys, counts = np.unique(q, axis=0, return_counts=True)
    order = np.argsort(-counts)
    total = counts.sum()
    bg = keys[order[0]]
    bg_dist = np.abs(a - bg).sum(1)
    white = float((bg_dist < 40).mean())
    # chroma per pixel (HSV saturation x value), ignoring near-background pixels
    f = a / 255.0
    mx, mn = f.max(1), f.min(1)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    chroma = sat * mx
    non_bg = bg_dist >= 40
    bg_chroma = float(colorsys.rgb_to_hsv(*(bg / 255.0))[1] * max(bg / 255.0))
    accent = non_bg & (chroma > 0.35)
    lum = 0.2126 * f[:, 0] + 0.7152 * f[:, 1] + 0.0722 * f[:, 2]
    ink = non_bg & (chroma <= 0.35)
    # distinct hues among accent pixels
    hues = []
    if accent.any():
        h = np.array([colorsys.rgb_to_hsv(*p)[0] for p in f[accent][:: max(1, accent.sum() // 4000)]])
        hist, _ = np.histogram(h, bins=12, range=(0, 1))
        hues = [i for i, c in enumerate(hist) if c > 0.08 * hist.sum()]
    palette = [(hexc(keys[i]), round(float(counts[i] / total), 4)) for i in order[:8]]
    # visual mass (everything that is not background), on a coarse grid
    H, W = im.size[1], im.size[0]
    m = non_bg.reshape(H, W).astype(float)
    ys, xs = np.nonzero(m)
    com = (float(xs.mean() / W), float(ys.mean() / H)) if len(xs) else (0.5, 0.5)
    left, right = m[:, : W // 2].sum(), m[:, W // 2:].sum()
    top, bottom = m[: H // 2].sum(), m[H // 2:].sum()
    return {
        "background": hexc(bg), "background_luminance": round(float(lum[bg_dist < 40].mean() if white else 0), 3),
        "background_is_colour": bg_chroma > 0.3, "whitespace": round(white, 3),
        "accent_coverage": round(float(accent.mean()), 4), "ink_coverage": round(float(ink.mean()), 4),
        "accent_hue_families": len(hues), "palette": palette,
        "centre_of_mass": [round(com[0], 3), round(com[1], 3)],
        "lr_balance": round(float(left / max(1, left + right)), 3), "tb_balance": round(float(top / max(1, top + bottom)), 3),
    }


def family(fontname):
    n = fontname.split("+")[-1]
    for cut in ("-", ","):
        n = n.split(cut)[0]
    for w in ("Bold", "Black", "Medium", "SemiBold", "ExtraBold", "Regular", "Italic", "Light"):
        n = n.replace(w, "")
    return n


def text_metrics(page):
    W, H = page.width, page.height
    chars = [c for c in page.chars if c["text"].strip()]
    if not chars:
        return None
    sizes = Counter(round(c["size"] * 2) / 2 for c in chars)
    body = max(sizes.items(), key=lambda kv: kv[1])[0]
    big = max(sizes)
    display_chars = [c for c in chars if round(c["size"] * 2) / 2 == big and c["text"].isalpha()]
    upper = sum(1 for c in display_chars if c["text"].isupper()) / max(1, len(display_chars))
    words = page.extract_words(keep_blank_chars=False, use_text_flow=True, extra_attrs=["size"])
    # lines -> left edges -> alignment axes (clusters within 1% of page width)
    lines = {}
    for w in words:
        key = (round(w["top"] / 4), round(w["size"]))
        lines.setdefault(key, []).append(w)
    lefts = sorted(min(x["x0"] for x in ws) / W for ws in lines.values())
    axes = []
    for x in lefts:
        if axes and x - axes[-1][-1] < 0.01:
            axes[-1].append(x)
        else:
            axes.append([x])
    shared = [a for a in axes if len(a) >= 2]
    x0 = min(c["x0"] for c in chars) / W
    x1 = max(c["x1"] for c in chars) / W
    y0 = min(c["top"] for c in chars) / H
    y1 = max(c["bottom"] for c in chars) / H
    text_area = sum((w["x1"] - w["x0"]) * (w["bottom"] - w["top"]) for w in words) / (W * H)
    return {
        "words": len(words), "body_size_pt": body, "display_size_pt": big,
        "scale_ratio": round(big / body, 2), "distinct_sizes": len([s for s, n in sizes.items() if n >= 3]),
        "families": sorted({family(c["fontname"]) for c in chars}),
        "display_uppercase_share": round(upper, 2),
        "alignment_axes": len(axes), "shared_axes": len(shared),
        "lines_on_shared_axes": round(sum(len(a) for a in shared) / max(1, len(lefts)), 2),
        "margins": {"left": round(x0, 3), "right": round(1 - x1, 3), "top": round(y0, 3), "bottom": round(1 - y1, 3)},
        "text_area": round(text_area, 3),
    }


def analyse(pdf):
    pages = []
    pngs = render(pdf)
    pl = pdfplumber.open(pdf) if pdfplumber else None
    for i, png in enumerate(pngs):
        p = {"page": i + 1, **colour_metrics(png)}
        if pl:
            p["type"] = text_metrics(pl.pages[i])
        pages.append(p)
    return {"source": os.path.basename(pdf), "pages": pages, "summary": summarise(pages)}


def rng(vals):
    vals = [v for v in vals if v is not None]
    return [round(min(vals), 3), round(st.median(vals), 3), round(max(vals), 3)] if vals else None


def summarise(pages):
    T = [p["type"] for p in pages if p.get("type")]
    return {
        "pages": len(pages),
        "whitespace": rng([p["whitespace"] for p in pages]),
        "accent_coverage": rng([p["accent_coverage"] for p in pages]),
        "ink_coverage": rng([p["ink_coverage"] for p in pages]),
        "background": Counter(p["background"] for p in pages).most_common(1)[0][0],
        "background_is_colour": any(p["background_is_colour"] for p in pages),
        "accent_hue_families": rng([p["accent_hue_families"] for p in pages]),
        "lr_balance": rng([p["lr_balance"] for p in pages]),
        "scale_ratio": rng([t["scale_ratio"] for t in T]),
        "distinct_sizes": rng([t["distinct_sizes"] for t in T]),
        "families": sorted({f for t in T for f in t["families"]}),
        "display_uppercase_share": rng([t["display_uppercase_share"] for t in T]),
        "words": rng([t["words"] for t in T]),
        "alignment_axes": rng([t["alignment_axes"] for t in T]),
        "lines_on_shared_axes": rng([t["lines_on_shared_axes"] for t in T]),
        "margin_left": rng([t["margins"]["left"] for t in T]),
        "margin_top": rng([t["margins"]["top"] for t in T]),
        "margin_bottom": rng([t["margins"]["bottom"] for t in T]),
        "text_area": rng([t["text_area"] for t in T]),
    }


def principles(refs):
    """Invariant = ranges overlap closely across references; variable = they disagree."""
    keys = ["whitespace", "accent_coverage", "ink_coverage", "scale_ratio", "distinct_sizes", "words",
            "alignment_axes", "lines_on_shared_axes", "margin_left", "margin_top", "margin_bottom", "text_area",
            "accent_hue_families", "lr_balance", "display_uppercase_share"]
    inv, var = {}, {}
    for k in keys:
        rs = [r["summary"][k] for r in refs if r["summary"].get(k)]
        if not rs:
            continue
        lo, hi = min(r[0] for r in rs), max(r[2] for r in rs)
        meds = [r[1] for r in rs]
        spread = (max(meds) - min(meds)) / max(1e-6, abs(st.mean(meds)))
        (inv if spread < 0.35 else var)[k] = {"range": [lo, hi], "medians": meds}
    var["background"] = {"values": [r["summary"]["background"] for r in refs]}
    var["families"] = {"values": [r["summary"]["families"] for r in refs]}
    bands = {
        # QA bands: a new design must sit inside the craft envelope the references share
        "whitespace_min": round(max(0.25, inv.get("whitespace", var.get("whitespace", {"range": [0.3, 1]}))["range"][0] - 0.08), 2),
        "accent_coverage_max": round(max(r["summary"]["accent_coverage"][2] for r in refs) * 1.25, 3),
        "scale_ratio_min": round(min(r["summary"]["scale_ratio"][0] for r in refs if r["summary"]["scale_ratio"]) * 0.85, 2),
        "distinct_sizes_max": int(max(r["summary"]["distinct_sizes"][2] for r in refs if r["summary"]["distinct_sizes"]) + 2),
        "words_per_page_max": int(max(r["summary"]["words"][2] for r in refs if r["summary"]["words"]) * 1.6),
        "alignment_axes_max": int(max(r["summary"]["alignment_axes"][2] for r in refs if r["summary"]["alignment_axes"]) + 3),
        # medians, not extremes: covers deliberately bleed display type off the page
        "margin_min": round(min(r["summary"]["margin_left"][1] for r in refs) * 0.85, 3),
        "reference_families": sorted({f for r in refs for f in r["summary"]["families"]}),
        "reference_backgrounds": [r["summary"]["background"] for r in refs],
        "reference_palettes": [[c for c, _ in r["pages"][0]["palette"][:4]] for r in refs],
    }
    return {"invariants": inv, "variables": var, "qa_bands": bands}


def md(refs, pr):
    L = ["# Reference principles (measured)", "",
         "Generated by `scripts/analyze_reference.py`. Ratios are page-relative, so they transfer to any format.", ""]
    for r in refs:
        s = r["summary"]
        L += [f"## {r['source']}", "",
              f"- background `{s['background']}`{' (a colour field)' if s['background_is_colour'] else ''}; whitespace {s['whitespace']} (min/median/max)",
              f"- accent coverage {s['accent_coverage']}; ink coverage {s['ink_coverage']}; accent hue families {s['accent_hue_families']}",
              f"- display:body scale {s['scale_ratio']}; distinct sizes per page {s['distinct_sizes']}; families {', '.join(s['families'])}",
              f"- words per page {s['words']}; alignment axes {s['alignment_axes']}; share of lines on shared axes {s['lines_on_shared_axes']}",
              f"- margins: left {s['margin_left']}, top {s['margin_top']}, bottom {s['margin_bottom']} (fraction of page)", ""]
    L += ["## Invariants (craft every design must keep)", ""]
    for k, v in pr["invariants"].items():
        L.append(f"- **{k}**: {v['range'][0]} to {v['range'][1]} (medians {v['medians']})")
    L += ["", "## Variables (art direction: free per project)", ""]
    for k, v in pr["variables"].items():
        L.append(f"- **{k}**: {v.get('range', v.get('values'))}")
    L += ["", "## QA bands derived", "", "```json", json.dumps(pr["qa_bands"], indent=1), "```", ""]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdfs", nargs="+")
    ap.add_argument("-o", "--out", default="references/principles")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    refs = []
    for p in a.pdfs:
        r = analyse(p)
        refs.append(r)
        json.dump(r, open(os.path.join(a.out, os.path.splitext(os.path.basename(p))[0] + ".json"), "w"), indent=1)
    pr = principles(refs)
    json.dump(pr, open(os.path.join(a.out, "principles.json"), "w"), indent=1)
    open(os.path.join(a.out, "principles.md"), "w").write(md(refs, pr))
    print(md(refs, pr))


if __name__ == "__main__":
    main()
