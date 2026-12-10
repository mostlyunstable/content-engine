#!/usr/bin/env python3
"""Publication QA: content, typography, geometry, design and publication checks on a built PDF.

  python3 qa_publication.py out/forge.pdf [--facts work/facts.json]

Reads <out>.build.json (scene dump: every element's box, every text line, size and font),
<out>.design.json (the design system) and the PDF itself. Errors must be fixed; warnings must be
looked at. None of this replaces looking at every rendered page.

Typography  widows (last line = one word), text off the baseline unit, type below 15 px,
            body measure outside 40-95 characters, more type sizes than the reference band
Geometry    elements outside the page margins, page-level text off the column grid,
            overlapping text (glyph zones), too many alignment axes
Design      whitespace and accent coverage per page against the reference craft bands,
            number of type families
Originality reference typefaces or palette echoes
Publication fonts embedded and none substituted; page count matches the build
Evidence    every page cites ledger ids; ids exist; numbers on the page appear in a verified fact
"""
import argparse, json, os, re, subprocess, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from deckkit import direction, textfit

PAGE_LEVEL = {"headline", "body", "lead", "deck", "caption", "small", "figno", "label", "running", "folio", "pullquote",
              "h3", "stat", "footnote", "meta", "list_item"}
FURNITURE = {"running", "folio"}


def glyph_zone(t):
    """Vertical band actually inked by each line: cap top to baseline (+ small descender allowance)."""
    out = []
    p = t["size"] * t["lh"]
    try:
        cap = textfit.cap_height(t["font"])
    except Exception:
        cap = 0.7
    for i, ln in enumerate(t["lines"]):
        if not ln.strip():
            continue
        base = t["y"] + (i + 1) * p - 0.22 * t["size"]
        try:
            lw = textfit.text_width(ln, t["font"], t["size"])
        except Exception:
            lw = t["w"]
        x0 = t["x"] if t.get("align") in (None, "left") else (t["x"] + t["w"] - lw if t.get("align") == "right" else t["x"] + (t["w"] - lw) / 2)
        out.append((x0, base - cap * t["size"], x0 + lw, base + 0.12 * t["size"]))
    return out


def overlap(a, b, tol=1.5):
    return a[0] < b[2] - tol and b[0] < a[2] - tol and a[1] < b[3] - tol and b[1] < a[3] - tol


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("--facts")
    a = ap.parse_args()
    stem = os.path.splitext(a.pdf)[0]
    build = json.load(open(stem + ".build.json"))
    ds = json.load(open(stem + ".design.json"))
    G = ds["grid"]
    u, W, H, m = G["baseline"], G["w"], G["h"], G["margin"]
    col_edges = [m + c * (G["col_w"] + G["gutter"]) for c in range(G["cols"])] + \
                [m + c * (G["col_w"] + G["gutter"]) + G["col_w"] for c in range(G["cols"])]
    try:
        bands = json.load(open(direction.PRINCIPLES))["qa_bands"]
    except Exception:
        bands = {}
    E, Wn = [], []

    def err(p, msg):
        E.append(f"page {p}: {msg}")

    def warn(p, msg):
        Wn.append(f"page {p}: {msg}")

    facts = {}
    if a.facts:
        facts = {f["id"]: f for f in json.load(open(a.facts))}
    for pg in build["pages"]:
        p, ops = pg["page"], pg["ops"]
        texts = [o for o in ops if o["op"] == "text" and any(l.strip() for l in o.get("lines", []))]
        sizes = Counter(round(t["size"]) for t in texts if not t["in_group"])
        # ---- typography
        for t in texts:
            if t["size"] < 15:
                err(p, f"type below 15px ({t['size']}px) in [{t['name']}] '{t['lines'][0][:30]}'")
            ls = [l for l in t["lines"] if l.strip()]
            if len(ls) > 1 and len(ls[-1].split()) == 1 and t["name"] in ("body", "lead", "deck", "small", "caption", "pullquote"):
                warn(p, f"widow: last line '{ls[-1]}' alone in [{t['name']}] '{ls[0][:30]}'")
            if t["name"] in ("body", "lead", "deck") and not t["in_group"] and len(ls) > 2:
                meas = max(len(l) for l in ls)
                if meas > 95 or meas < 40:
                    warn(p, f"measure {meas} chars in [{t['name']}] '{ls[0][:30]}' (aim 45-90)")
            hu = u / 2  # the half-unit grid: every page-level text top sits on it
            if t["name"] in PAGE_LEVEL - {"stat"} and not t["in_group"] and abs(t["y"] / hu - round(t["y"] / hu)) > 0.03:
                warn(p, f"[{t['name']}] top {t['y']} is off the {hu:g}px half-baseline grid: '{ls[0][:30]}'")
        if len(sizes) > bands.get("distinct_sizes_max", 10):
            warn(p, f"{len(sizes)} distinct type sizes on one page (band {bands.get('distinct_sizes_max')})")
        # ---- geometry
        for o in ops:
            if o["name"] in ("texture",) or o["op"] == "bg":
                continue
            if o["x"] < m - 2 * u or o["x"] + o["w"] > W - m + 2 * u or o["y"] < 0 or o["y"] + o["h"] > H - 2:
                if not (o["op"] == "text" and o["name"] == "number"):
                    err(p, f"{o['op']} [{o['name']}] leaves the page margins at ({o['x']:.0f},{o['y']:.0f},{o['w']:.0f}x{o['h']:.0f})")
        axes = set()
        for t in texts:
            if t["in_group"] or t["name"] not in PAGE_LEVEL or t["name"] in FURNITURE:
                continue
            if t.get("align") in (None, "left"):
                near = min(abs(t["x"] - e) for e in col_edges)
                axes.add(round(t["x"] / 4))
                if near > 3 and t["name"] not in ("label",):
                    # labels sit inside composed items (contents numbers etc.); everything else hangs on a column
                    if not any(abs(t["x"] - (e + d)) < 3 for e in col_edges for d in (2.6 * u, 2 * u, 1.5 * u)):
                        warn(p, f"[{t['name']}] x={t['x']:.0f} is off the column grid: '{t['lines'][0][:30]}'")
        if len(axes) > bands.get("alignment_axes_max", 17):
            warn(p, f"{len(axes)} left-alignment axes (band {bands.get('alignment_axes_max')})")
        zones = [(t, z) for t in texts for z in glyph_zone(t)]
        for i in range(len(zones)):
            for j in range(i + 1, len(zones)):
                (t1, z1), (t2, z2) = zones[i], zones[j]
                if t1 is t2:
                    continue
                if overlap(z1, z2):
                    err(p, f"text collides: [{t1['name']}] '{t1['lines'][0][:24]}' x [{t2['name']}] '{t2['lines'][0][:24]}'")
        # ---- evidence
        if pg["kind"] not in ("cover",) and not pg["facts"]:
            warn(p, "no evidence ids on this page")
        for fid in pg["facts"]:
            if facts and fid not in facts:
                err(p, f"evidence id {fid} is not in the ledger")
        if facts:
            pool = " ".join(facts[f]["claim"] + " " + facts[f].get("source", "") for f in pg["facts"] if f in facts and facts[f]["status"] == "verified")
            blob = " ".join(l for t in texts for l in t["lines"] if t["name"] not in FURNITURE | {"figno"})
            for n in re.findall(r"(?<![\w.:#-])\d(?:[\d,.]|:(?=\d))*", blob):
                core = n.rstrip(".,")
                if re.fullmatch(r"\d|0\d|(19|20)\d\d", core):
                    continue
                if not re.search(r"(?<![\d.])" + re.escape(core) + r"(?![\d])", pool):
                    err(p, f"number '{core}' is on the page but in none of its verified facts {pg['facts']}")
    # ---- design (rendered pages)
    import analyze_reference as AR
    pngs = AR.render(a.pdf)
    for i, png in enumerate(pngs, 1):
        cm = AR.colour_metrics(png)
        if bands and cm["whitespace"] < bands["whitespace_min"]:
            warn(i, f"whitespace {cm['whitespace']:.2f} below the reference craft band {bands['whitespace_min']}")
        if bands and cm["accent_coverage"] > bands["accent_coverage_max"]:
            warn(i, f"accent covers {cm['accent_coverage']:.3f} of the page (band {bands['accent_coverage_max']})")
    fams = set(build["fonts"])
    if len({f.split(' ')[0] for f in fams}) > 4:
        Wn.append(f"{len(fams)} font families: {sorted(fams)}")
    # ---- originality
    for x in direction.originality(ds):
        E.append(f"originality: {x}")
    # ---- publication
    if len(pngs) != len(build["pages"]):
        E.append(f"PDF has {len(pngs)} pages, build has {len(build['pages'])}")
    pf = subprocess.run(["pdffonts", a.pdf], capture_output=True, text=True).stdout.splitlines()[2:]
    for line in pf:
        cols = line.split()
        if len(cols) >= 5 and cols[-5] != "yes" and "Type 3" not in line:
            E.append(f"font not embedded: {cols[0]}")
    embedded = {re.sub(r"^[A-Z]{6}\+", "", l.split()[0]).split("-")[0].replace(" ", "") for l in pf if l.split()}
    wanted = {f.replace(" ", "") for f in fams}
    for e in embedded:
        if not any(e.lower().startswith(w.lower()[:10]) or w.lower().startswith(e.lower()[:10]) for w in wanted):
            E.append(f"unexpected font in PDF (substitution?): {e}")
    rep = [f"# Publication QA: {os.path.basename(a.pdf)}", "", f"**{len(E)} errors, {len(Wn)} warnings**", ""]
    rep += [f"- ERROR {x}" for x in E] + [f"- warn {x}" for x in Wn]
    open(stem + ".qa.md", "w").write("\n".join(rep) + "\n")
    print("\n".join(rep[:60]))
    sys.exit(1 if E else 0)


if __name__ == "__main__":
    main()
