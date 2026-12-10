#!/usr/bin/env python3
"""Automated QA for a built deck. Run AFTER build_deck.py and render.py, BEFORE looking at slides.

  python3 qa.py out/deck.pptx [--facts facts.json] [--spec deck.json]

Checks (errors fail the run, warnings need a human/agent look):
  overflow      text measured taller/wider than its box at build time (deck.build.json)
  shrink        text auto-shrunk > 22% (a sign the slide is too dense)
  min-size      text below a legible floor
  bounds        any shape outside the slide, or text outside the safe area
  overlap       two text boxes colliding
  fonts         runs using fonts outside the theme; fonts substituted in the rendered PDF
  render-text   words present in the pptx but missing from the rendered PDF (clipping / glyph loss)
  contrast      text vs. what is behind it, WCAG ratio
  rhythm        repeated compositions, text-only streaks
  density       too many words on a slide
  facts         numbers on slides that no verified fact supports; references to unknown facts

Writes out/deck.qa.md and prints a summary. Exit code 1 if any error.
"""
import argparse, json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deckkit import textfit
from collections import Counter
from pptx import Presentation
from pptx.util import Emu

PX = 6350
W, H = 1920, 1080
SAFE = 36


def px(v):
    return (v or 0) / PX


def iter_shapes(shapes, depth=0):
    for sh in shapes:
        if sh.shape_type == 6:  # group
            yield from iter_shapes(sh.shapes, depth + 1)
        else:
            yield sh


def lum(hexcol):
    def ch(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (int(hexcol[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def fill_hex(sh):
    try:
        if sh.fill.type == 1:
            return str(sh.fill.fore_color.rgb)
    except Exception:
        pass
    return None


def slide_bg(slide):
    try:
        return str(slide.background.fill.fore_color.rgb)
    except Exception:
        return "FFFFFF"


def line_rects(sh, box):
    """Per-paragraph ink rectangles, measured with the real fonts (falls back to the whole box)."""
    x, y, w, h = box
    paras = [p for p in sh.text_frame.paragraphs if p.runs]
    if not paras:
        return [box]
    out, cy = [], y
    for p in paras:
        r = p.runs[0]
        size = (r.font.size.pt * 2) if r.font.size else 24
        lh = (p.line_spacing.pt * 2) if (p.line_spacing is not None and hasattr(p.line_spacing, "pt")) else size * 1.2
        try:
            tw = sum(textfit.text_width(rr.text, rr.font.name, size) for rr in p.runs)
            cap = textfit.cap_height(r.font.name) * size
        except SystemExit:
            return [box]
        tw = min(w, tw)
        al = str(p.alignment)
        lx = x + (w - tw if "RIGHT" in al else (w - tw) / 2 if "CENTER" in al else 0)
        base = cy + lh - 0.22 * size          # where the line's ink actually is: cap top to just below baseline
        out.append((lx, base - cap, tw, cap + 0.18 * size))
        cy += lh
    return out


def text_of(sh):
    return sh.text_frame.text if sh.has_text_frame else ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pptx")
    ap.add_argument("--facts")
    ap.add_argument("--spec")
    a = ap.parse_args()
    stem = os.path.splitext(a.pptx)[0]
    errors, warns = [], []

    def E_(slide, kind, msg):
        errors.append((slide, kind, msg))

    def W_(slide, kind, msg):
        warns.append((slide, kind, msg))

    # ------------------------------------------------ build report checks
    rep = {}
    if os.path.exists(stem + ".build.json"):
        rep = json.load(open(stem + ".build.json"))
        for b in rep["blocks"]:
            if b["role"] == "warning":
                W_(b["slide"], b["name"], b["text"])
                continue
            if not b["fits"]:
                E_(b["slide"], "overflow", f"[{b['name']}] '{b['text'][:60]}' needs {b['used_h']}px, box {b['box'][3]}px")
            if b["size_px"] < b["requested_px"] * 0.78 and b["role"] not in ("table",):
                W_(b["slide"], "shrink", f"[{b['name']}] shrunk {b['requested_px']}->{b['size_px']}px: '{b['text'][:50]}' (cut words?)")
            floor = 13 if b["role"] in ("micro", "label", "chat_who", "chat_title", "contrast_tag", "th", "pill",
                                        "page", "caption", "tag", "td_label", "edge", "group") else 17
            if b["size_px"] < floor and b["role"] != "table":
                W_(b["slide"], "min-size", f"[{b['name']}] {b['size_px']}px ({b['size_px'] / 2}pt) is below legible floor")
    else:
        W_(0, "report", "no .build.json next to the pptx: build with build_deck.py to enable overflow checks")
    theme_fonts = set(rep.get("fonts", []))

    # ------------------------------------------------ pptx structural checks
    prs = Presentation(a.pptx)
    all_words = []
    per_slide_words = []
    for i, slide in enumerate(prs.slides, 1):
        bg = slide_bg(slide)
        shapes = list(iter_shapes(slide.shapes))
        texts, fills = [], []
        words = 0
        for sh in shapes:
            x, y, w, h = px(sh.left), px(sh.top), px(sh.width), px(sh.height)
            if sh.name == "texture":
                continue
            if x < -2 or y < -2 or x + w > W + 2 or y + h > H + 2:
                if not (sh.rotation and abs(sh.rotation) < 5):
                    W_(i, "bounds", f"'{sh.name}' extends off-slide ({x:.0f},{y:.0f},{w:.0f}x{h:.0f})")
            f = fill_hex(sh)
            if f and sh.name != "texture":
                fills.append(((x, y, w, h), f, sh.name))
            t = text_of(sh).strip()
            if sh.has_text_frame and t:
                texts.append((sh, (x, y, w, h), t))
                words += len(t.split())
                all_words.extend(re.findall(r"[A-Za-z]{4,}", t))
                if x < SAFE or x + w > W - SAFE + 1 or y < SAFE - 10 or y + h > H - 30:
                    W_(i, "bounds", f"text '{t[:40]}' outside safe area")
                for p in sh.text_frame.paragraphs:
                    for r in p.runs:
                        if theme_fonts and r.font.name and r.font.name not in theme_fonts:
                            E_(i, "fonts", f"run uses '{r.font.name}', not a theme font: '{r.text[:30]}'")
                # contrast: every run vs the top-most filled shape under the box centre (else the ground).
                # Runs sitting on a highlight marker may pass against the marker instead.
                try:
                    cx, cy = x + w / 2, y + min(h, 40) / 2
                    under, marks = bg, []
                    for (fx, fy, fw, fh), fcol, nm in fills:
                        inside = fx <= cx <= fx + fw and fy <= cy <= fy + fh
                        if nm == "highlight":
                            if fx < x + w and fx + fw > x and fy < y + h and fy + fh > y:
                                marks.append(fcol)
                        elif inside:
                            under = fcol
                    size = sh.text_frame.paragraphs[0].runs[0].font.size.pt * 2
                    need = 3.0 if size >= 36 else 4.5
                    for p in sh.text_frame.paragraphs:
                        for r in p.runs:
                            col = str(r.font.color.rgb)
                            best = max([contrast(col, under)] + [contrast(col, m) for m in marks])
                            if best < need:
                                W_(i, "contrast", f"'{r.text[:40]}' {col} on {under}: {best:.1f}:1 (< {need})")
                                raise StopIteration
                except Exception:
                    pass
        # text overlap
        for j in range(len(texts)):
            for k in range(j + 1, len(texts)):
                (s1, B1, t1), (s2, B2, t2) = texts[j], texts[k]
                hit = False
                for b1 in line_rects(s1, B1):
                    for b2 in line_rects(s2, B2):
                        ix = min(b1[0] + b1[2], b2[0] + b2[2]) - max(b1[0], b2[0])
                        iy = min(b1[1] + b1[3], b2[1] + b2[3]) - max(b1[1], b2[1])
                        small = min(b1[2] * b1[3], b2[2] * b2[3]) or 1
                        if ix > 4 and iy > 4 and ix * iy / small > 0.12:
                            hit = True
                if hit:
                    W_(i, "overlap", f"'{t1[:28]}' overlaps '{t2[:28]}'")
        per_slide_words.append(words)
        if words > 140:
            W_(i, "density", f"{words} words on one slide: split it or cut")

    # ------------------------------------------------ rhythm
    spec = json.load(open(a.spec)) if a.spec else None
    if spec:
        keys = []
        for s in spec["slides"]:
            k = s["layout"]
            if s.get("figure"):
                k += ":" + s["figure"].get("type", "image")
            keys.append(k)
        for i in range(1, len(keys)):
            if keys[i] == keys[i - 1] and keys[i] not in ("cover", "closing"):
                W_(i + 1, "rhythm", f"same composition as previous slide ({keys[i]})")
        content = [k for k in keys if k not in ("cover", "closing")]
        for k, n in Counter(content).items():
            if len(content) >= 6 and n / len(content) > 0.4:
                W_(0, "rhythm", f"'{k}' used on {n}/{len(content)} content slides: vary the compositions")
        streak = 0
        for i, s in enumerate(spec["slides"], 1):
            textonly = s["layout"] in ("statement", "triad", "quote", "section") or (s["layout"] in ("split", "full") and not s.get("figure"))
            streak = streak + 1 if textonly else 0
            if streak == 3:
                W_(i, "rhythm", "three type-only slides in a row: show something")

    # ------------------------------------------------ rendered output checks (publication PDF + PPTX render)
    renders = [("pdf", stem + ".pdf"), ("pptx", os.path.join(os.path.dirname(stem), "render", "pptx-render.pdf"))]
    if not os.path.exists(renders[1][1]):
        W_(0, "render", "no PPTX render: run render.py so the editable deck is checked too")
    for tag, pdf in renders:
        if not os.path.exists(pdf):
            if tag == "pdf":
                W_(0, "render", "no publication PDF next to the pptx (build without --no-pdf)")
            continue
        out = subprocess.run(["pdffonts", pdf], capture_output=True, text=True).stdout
        used = set()
        for line in out.splitlines()[2:]:
            name = line.split()[0] if line.split() else ""
            used.add(name.split("+", 1)[-1].lower())
        subs = [u for u in used if any(x in u for x in ("dejavu", "liberation", "opensymbol", "freesans", "carlito", "arial", "helvetica", "times"))]
        if subs:
            E_(0, "fonts", f"{tag}: renderer substituted fonts {subs}: run scripts/install_fonts.sh and rebuild")
        txt = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout.lower()
        txt = re.sub(r"\s+", "", txt)
        missing = sorted({w for w in all_words if w.lower() not in txt})
        if missing:
            E_(0, "render-text", f"{tag}: {len(missing)} words missing from the render (clipped or lost): {missing[:12]}")
    drift_p = os.path.join(os.path.dirname(stem), "render", "drift.json")
    if os.path.exists(drift_p):
        for k, v in json.load(open(drift_p)).items():
            if v > 0.06:
                W_(int(k), "drift", f"PPTX render differs from the PDF ({v}): open both and compare (wrapping, fonts, shapes)")

    # ------------------------------------------------ facts
    if a.facts and spec:
        facts = {f["id"]: f for f in json.load(open(a.facts))}
        verified_text = " ".join(f["claim"] + " " + f.get("value", "") for f in facts.values()
                                 if f.get("status") == "verified")
        illus_text = " ".join(f["claim"] + " " + f.get("value", "") for f in facts.values()
                              if f.get("status") == "illustrative")
        for i, s in enumerate(spec["slides"], 1):
            for fid in s.get("facts", []):
                if facts.get(fid, {}).get("status") == "illustrative":
                    continue
                if fid not in facts:
                    E_(i, "facts", f"slide cites unknown fact '{fid}'")
                elif facts[fid].get("status") in ("unknown", "unavailable"):
                    E_(i, "facts", f"slide cites '{fid}', marked {facts[fid]['status']}: it can't be stated as fact")
                elif facts[fid].get("status") == "inferred" and not re.search(
                        r"\b(designed|built for|aimed|appears|likely|illustrative|sample|may|might|could|can mean|seems|probably)\b",
                        json.dumps(s, ensure_ascii=False), re.I):
                    W_(i, "facts", f"'{fid}' is inferred: wording must signal interpretation (e.g. 'designed to', 'appears to')")
            def strings(o, key=None):
                if isinstance(o, str):
                    if key not in ("facts", "notes", "layout", "path", "script", "id", "from", "to", "via",
                                   "type", "frame", "mode", "kind", "number_format", "from_side", "to_side", "who"):
                        yield o
                elif isinstance(o, dict):
                    for k2, v2 in o.items():
                        if k2 not in ("facts", "notes", "values"):
                            yield from strings(v2, k2)
                elif isinstance(o, list):
                    for v2 in o:
                        yield from strings(v2, key)
            blob = " \n ".join(strings(s))
            blob = re.sub(r"fig\.\s*\d+", "", blob, flags=re.I)
            for num in set(re.findall(r"(?<![\w.:])\d(?:[\d,.]|:(?=\d))*\s?(?:%|x|ms|s|k|K|M|B|\+)?", blob)):
                n = num.strip().rstrip(",.:")
                if re.fullmatch(r"\d", n) or re.fullmatch(r"0\d", n) or re.fullmatch(r"(19|20)\d\d", n):
                    continue  # single digits and zero-padded ordinals (step/row numbers), years
                core = n.rstrip("%xmsKMB+ ")
                pat = r"(?<![\d.,])" + re.escape(core) + r"(?![\d])"
                if re.search(pat, illus_text) and not re.search(pat, verified_text):
                    if not re.search(r"illustrative|example|plausible|e\.g\.|sample|fig\.", json.dumps(s).lower()):
                        W_(i, "facts", f"'{n}' is illustrative: label it on the slide (caption, 'e.g.', 'a plausible')")
                    continue
                if not re.search(pat, verified_text):
                    E_(i, "facts", f"number '{n}' appears on the slide but in no verified fact")

    # ------------------------------------------------ report
    lines = [f"# QA report: {os.path.basename(a.pptx)}", "",
             f"**{len(errors)} errors, {len(warns)} warnings**", ""]
    for title, items in (("Errors", errors), ("Warnings", warns)):
        if items:
            lines.append(f"## {title}")
            for s, k, m in sorted(items):
                lines.append(f"- slide {s or '-'} · {k}: {m}")
            lines.append("")
    lines += ["## Next: visual review",
              "Open render/contact.png, then every slide PNG at full size. Check the list in references/qa.md."]
    open(stem + ".qa.md", "w").write("\n".join(lines))
    print("\n".join(lines[:4] + [l for l in lines[4:] if l.startswith("- ")][:40]))
    print(f"\nreport: {stem}.qa.md")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
