"""Creative-direction engine: brief -> three distinct, original design systems -> theme.

A *design system* here is a complete, project-specific set of decisions:

  concept, personality      what the publication should feel like and why
  palette                   generated in OKLCH from the project's own hue anchors, with a tonal ramp
  typography                a pairing chosen by personality from the font library, a modular scale
                            whose line pitches all sit on one baseline unit
  grid, spacing             columns, gutter, margins, baseline unit, spacing steps (all multiples)
  graphic language          rules, frames, markers, numbering, texture
  diagram + image style     how nodes, edges, charts and screenshots are drawn
  layout principles         composition rules the composer follows for this system

Archetypes (swiss-editorial, technical-journalism, ...) are *starting points*. The engine mixes
them with the brief (personality tags, hue anchors, audience, density) so two projects that pick
the same archetype still get different systems. The reference decks' fonts and palettes are never
selected; `originality()` checks every proposal against the measured reference principles.
"""
import colorsys, copy, json, math, os

from . import textfit

HERE = os.path.dirname(os.path.abspath(__file__))
PRINCIPLES = os.path.join(HERE, "..", "..", "references", "principles", "principles.json")

# ------------------------------------------------------------------------------------- formats
FORMATS = {
    # px canvas; 1 px = 0.5 pt in PPTX. Screen publications read at 1920 wide.
    "screen": {"w": 1920, "h": 1080, "body": 24, "label": "16:9 landscape publication / deck"},
    "a4-landscape": {"w": 1754, "h": 1240, "body": 20, "label": "A4 landscape report"},
    "a4-portrait": {"w": 1240, "h": 1754, "body": 19, "label": "A4 portrait report / explainer"},
}

# ------------------------------------------------------------------------------------- colour
def _srgb_to_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _lin_to_srgb(c):
    c = max(0.0, min(1.0, c))
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def hex_to_oklch(h):
    r, g, b = (_srgb_to_lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4))
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l, m, s = (v ** (1 / 3) for v in (l, m, s))
    L = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s
    a = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s
    bb = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s
    return L, math.hypot(a, bb), math.degrees(math.atan2(bb, a)) % 360


def oklch(L, C, H):
    """OKLCH -> hex, reducing chroma until the colour is inside sRGB."""
    for _ in range(40):
        a, b = C * math.cos(math.radians(H)), C * math.sin(math.radians(H))
        l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
        m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
        s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
        r = 4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s
        g = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s
        bl = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s
        if all(-0.001 <= v <= 1.001 for v in (r, g, bl)):
            return "%02X%02X%02X" % tuple(round(_lin_to_srgb(v) * 255) for v in (r, g, bl))
        C *= 0.92
    return "%02X%02X%02X" % tuple(round(_lin_to_srgb(v) * 255) for v in (r, g, bl))


def _lum(h):
    return 0.2126 * _srgb_to_lin(int(h[0:2], 16) / 255) + 0.7152 * _srgb_to_lin(int(h[2:4], 16) / 255) + \
        0.0722 * _srgb_to_lin(int(h[4:6], 16) / 255)


def contrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def delta_e(a, b):
    L1, C1, H1 = hex_to_oklch(a)
    L2, C2, H2 = hex_to_oklch(b)
    a1, b1 = C1 * math.cos(math.radians(H1)), C1 * math.sin(math.radians(H1))
    a2, b2 = C2 * math.cos(math.radians(H2)), C2 * math.sin(math.radians(H2))
    return 100 * math.sqrt((L1 - L2) ** 2 + (a1 - a2) ** 2 + (b1 - b2) ** 2)


def ensure(fg, bg, target):
    """Move fg's lightness away from bg until the WCAG contrast target is met (keeps hue/chroma)."""
    L, C, H = hex_to_oklch(fg)
    darker = _lum(bg) > 0.18
    for _ in range(60):
        h = oklch(L, C, H)
        if contrast(h, bg) >= target:
            return h
        L = L - 0.015 if darker else L + 0.015
    return oklch(L, C, H)


# ------------------------------------------------------------------------------------- fonts
# Each entry: weight map (role -> family name built by build_font_library.py), class, tags.
FONTS = {
    "inter-display": {"weights": {"light": "Inter Display Light", "regular": "Inter Display", "medium": "Inter Display Medium",
                                  "semibold": "Inter Display SemiBold", "bold": "Inter Display Bold", "black": "Inter Display Black"},
                      "italic": "Inter Display Italic", "class": "neo-grotesk", "tags": {"swiss", "precise", "premium", "neutral", "technical"}},
    "inter": {"weights": {"regular": "Inter", "medium": "Inter Medium", "semibold": "Inter SemiBold"}, "italic": "Inter Italic",
              "class": "neo-grotesk", "tags": {"swiss", "neutral", "technical", "product"}},
    "fira": {"weights": {"light": "Fira Sans Light", "regular": "Fira Sans", "medium": "Fira Sans Medium",
                         "semibold": "Fira Sans SemiBold", "bold": "Fira Sans Bold"}, "italic": "Fira Sans Italic",
             "class": "humanist", "tags": {"technical", "documentation", "industrial", "warm", "readable"}},
    "space-grotesk": {"weights": {"regular": "Space Grotesk", "medium": "Space Grotesk Medium", "bold": "Space Grotesk Bold"},
                      "class": "techno-grotesk", "tags": {"technical", "experimental", "product", "diagrammatic"}},
    "archivo": {"weights": {"regular": "Archivo", "medium": "Archivo Medium", "semibold": "Archivo SemiBold",
                            "bold": "Archivo ExtraBold", "expanded": "Archivo Expanded ExtraBold",
                            "condensed": "Archivo ExtraCondensed ExtraBold"},
                "class": "grotesk-widths", "tags": {"industrial", "brutalist", "poster", "documentation", "loud"}},
    "anton": {"weights": {"bold": "Anton"}, "class": "condensed-poster", "tags": {"poster", "brutalist", "loud"}},
    "dm-sans": {"weights": {"regular": "DM Sans", "medium": "DM Sans Medium", "bold": "DM Sans Bold"},
                "class": "geometric", "tags": {"product", "friendly", "neutral"}},
    "instrument-serif": {"weights": {"regular": "Instrument Serif"}, "italic": "Instrument Serif",
                         "class": "display-serif", "tags": {"editorial", "journalism", "literary", "premium"}},
    "crimson": {"weights": {"regular": "Crimson Text", "semibold": "Crimson Text SemiBold"}, "italic": "Crimson Text Italic",
                "class": "oldstyle-serif", "tags": {"research", "literary", "editorial", "readable"}},
    "lora": {"weights": {"regular": "Lora", "semibold": "Lora SemiBold"}, "italic": "Lora Italic",
             "class": "contemporary-serif", "tags": {"editorial", "warm", "readable", "journalism"}},
    "bitter": {"weights": {"regular": "Bitter", "semibold": "Bitter SemiBold", "bold": "Bitter ExtraBold"}, "italic": "Bitter Italic",
               "class": "slab", "tags": {"industrial", "documentation", "research", "sturdy"}},
    "jetbrains": {"weights": {"regular": "JetBrains Mono", "medium": "JetBrains Mono Medium", "bold": "JetBrains Mono Bold"},
                  "class": "mono", "tags": {"technical", "code", "data", "diagrammatic"}},
}
# typefaces measured in the references: kept for calibration, never selected for new work
REFERENCE_FAMILIES = {"Pixelify Sans", "Pixelify Sans Bold", "Hanken Grotesk", "Patrick Hand", "Big Shoulders Display",
                      "Familjen Grotesk", "Caveat"}

# ------------------------------------------------------------------------------------- archetypes
ARCHETYPES = {
    "swiss-editorial": {
        "concept": "International-style rigour: a strict column grid, flush-left type, one signal colour, rules instead of boxes.",
        "affinity": {"precise", "technical", "premium", "minimal", "product", "clean"},
        "display": [("inter-display", "bold"), ("archivo", "semibold")], "text": [("inter", None), ("dm-sans", None)],
        "accent_font": ("jetbrains", "medium"), "case": "sentence", "tracking": -0.035, "ratio": 1.5, "density": 0.9,
        "ground": "light", "paper_L": 0.975, "paper_C": 0.006, "accent_C": 0.19, "secondary": False,
        "graphic": {"rules": "hairline", "frame": "rule", "markers": "numerals", "texture": None, "corner": 0},
        "diagram": {"card": "rule", "connector": "hairline", "node_fill": "paper"},
        "highlight": "color", "layout": ["asymmetric 5/7 splits", "flush-left everything", "large figure numbers",
                                         "headlines hang from the top margin", "captions in the outer column"],
        "image": "full-bleed or column-exact crops, no frames, caption below a hairline",
    },
    "technical-journalism": {
        "concept": "A long-read in a serious technology magazine: serif headlines, sans body, numbered evidence, pull quotes.",
        "affinity": {"investigative", "journalism", "editorial", "story", "honest", "technical", "critical"},
        "display": [("instrument-serif", "regular"), ("lora", "regular")], "text": [("inter", None), ("fira", None)],
        "accent_font": ("jetbrains", "medium"), "case": "sentence", "tracking": -0.02, "ratio": 1.414, "density": 1.0,
        "ground": "warm", "paper_L": 0.965, "paper_C": 0.012, "accent_C": 0.17, "secondary": True,
        "graphic": {"rules": "double", "frame": "plain", "markers": "evidence", "texture": None, "corner": 0},
        "diagram": {"card": "spec", "connector": "hairline", "node_fill": "paper"},
        "highlight": "italic", "layout": ["standfirst under every headline", "two-column body with margin notes",
                                          "pull quotes break the grid", "figures numbered and captioned"],
        "image": "inset with a thin keyline and a numbered caption",
    },
    "industrial-documentation": {
        "concept": "A machine's service manual: part numbers, spec tables, dimension lines and a signal colour on soot.",
        "affinity": {"industrial", "tool", "infrastructure", "systems", "engineering", "sturdy", "forge", "hardware"},
        "display": [("archivo", "expanded"), ("bitter", "bold")], "text": [("fira", None), ("inter", None)],
        "accent_font": ("jetbrains", "medium"), "case": "upper", "tracking": 0.0, "ratio": 1.333, "density": 1.1,
        "ground": "dark", "paper_L": 0.2, "paper_C": 0.01, "accent_C": 0.17, "secondary": True,
        "graphic": {"rules": "heavy", "frame": "spec", "markers": "part-numbers", "texture": "ticks", "corner": 0},
        "diagram": {"card": "spec", "connector": "hairline", "node_fill": "raised"},
        "highlight": "color", "layout": ["spec-sheet tables", "part numbers on every figure", "dimension ticks on rules",
                                         "dense but ordered: everything sits on the column grid"],
        "image": "framed like a plate, with a reference number and corner ticks",
    },
    "research-editorial": {
        "concept": "A research report that people actually read: oldstyle serif, generous margins, footnoted evidence.",
        "affinity": {"research", "scientific", "evaluation", "academic", "literary", "careful"},
        "display": [("crimson", "semibold"), ("lora", "semibold")], "text": [("crimson", None), ("lora", None)],
        "accent_font": ("inter", "medium"), "case": "sentence", "tracking": -0.01, "ratio": 1.25, "density": 1.15,
        "ground": "light", "paper_L": 0.985, "paper_C": 0.004, "accent_C": 0.12, "secondary": True,
        "graphic": {"rules": "hairline", "frame": "plain", "markers": "footnotes", "texture": None, "corner": 0},
        "diagram": {"card": "plain", "connector": "hairline", "node_fill": "tint"},
        "highlight": "italic", "layout": ["single wide measure with a margin column", "figures span the text column",
                                          "small caps labels", "numbered footnote markers"],
        "image": "plates with figure numbers, generous white margins",
    },
    "contemporary-brutalist": {
        "concept": "Raw scale and contrast: condensed capitals at poster size, thick bars, mono text, one hot colour.",
        "affinity": {"loud", "experimental", "poster", "bold", "brutalist", "launch"},
        "display": [("anton", "bold"), ("archivo", "condensed")], "text": [("jetbrains", None), ("space-grotesk", None)],
        "accent_font": ("jetbrains", "bold"), "case": "upper", "tracking": 0.0, "ratio": 1.618, "density": 0.85,
        "ground": "light", "paper_L": 0.95, "paper_C": 0.0, "accent_C": 0.22, "secondary": False,
        "graphic": {"rules": "bars", "frame": "block", "markers": "numerals", "texture": None, "corner": 0},
        "diagram": {"card": "block", "connector": "hairline", "node_fill": "tint"},
        "highlight": "block", "layout": ["type at the edge of the page", "thick bars as dividers", "mono everywhere else"],
        "image": "hard crops, high contrast, no frames",
    },
    "diagrammatic": {
        "concept": "Visual storytelling through schematics: the system's own structure is the art.",
        "affinity": {"architecture", "systems", "diagrammatic", "data", "technical", "pipeline"},
        "display": [("space-grotesk", "bold"), ("inter-display", "semibold")], "text": [("inter", None), ("space-grotesk", None)],
        "accent_font": ("jetbrains", "medium"), "case": "sentence", "tracking": -0.025, "ratio": 1.414, "density": 0.95,
        "ground": "light", "paper_L": 0.97, "paper_C": 0.01, "accent_C": 0.16, "secondary": True,
        "graphic": {"rules": "hairline", "frame": "spec", "markers": "node-ids", "texture": "dots", "corner": 6},
        "neutral": "accent",
        "diagram": {"card": "spec", "connector": "hairline", "node_fill": "paper"},
        "highlight": "underline", "layout": ["diagram-first pages", "text in a narrow lead column", "node ids in captions"],
        "image": "screenshots set inside schematic frames",
    },
}


# ------------------------------------------------------------------------------------- brief -> choice
def rank(brief):
    tags = set(brief.get("personality", [])) | set(brief.get("subject_tags", []))
    scores = {k: len(tags & a["affinity"]) + (0.5 if brief.get("density", 1) > 1 and a["density"] > 1 else 0)
              for k, a in ARCHETYPES.items()}
    return sorted(scores, key=lambda k: -scores[k]), scores


def choose_three(brief):
    """Top archetypes by affinity, forcing variety: different display classes and grounds."""
    order, scores = rank(brief)
    picked = []
    for k in order:
        a = ARCHETYPES[k]
        cls = FONTS[a["display"][0][0]]["class"]
        if any(FONTS[ARCHETYPES[p]["display"][0][0]]["class"] == cls or
               (ARCHETYPES[p]["ground"] == a["ground"] and len(picked) >= 2) for p in picked):
            continue
        picked.append(k)
        if len(picked) == 3:
            break
    return picked, scores


# ------------------------------------------------------------------------------------- palette
def palette(arch, brief, variant=0):
    """Ground, ink, accent (+ secondary) from the brief's hue anchors, graded in OKLCH."""
    anchors = brief.get("hue_anchors") or [30]
    ah = anchors[variant % len(anchors)]
    sh = anchors[(variant + 1) % len(anchors)] if len(anchors) > 1 else (ah + 180) % 360
    # each direction tints its ground differently: warm brief neutral, or a whisper of its own accent
    neutral_h = ah if arch.get("neutral") == "accent" else brief.get("neutral_hue", ah)
    g = arch["ground"]
    if g == "dark":
        bg = oklch(arch["paper_L"], arch["paper_C"], neutral_h)
        ink = oklch(0.95, 0.008, neutral_h)
        raised = oklch(arch["paper_L"] + 0.06, arch["paper_C"], neutral_h)
        muted = oklch(0.72, 0.012, neutral_h)
        rule = oklch(0.45, 0.01, neutral_h)
        accent = oklch(0.72, arch["accent_C"], ah)
    else:
        warm = 0.012 if g == "warm" else arch["paper_C"]
        bg = oklch(arch["paper_L"], warm, neutral_h)
        ink = oklch(0.2, 0.012, neutral_h)
        raised = oklch(min(0.995, arch["paper_L"] + 0.02), warm * 0.5, neutral_h)
        muted = oklch(0.5, 0.012, neutral_h)
        rule = oklch(0.78, 0.01, neutral_h)
        accent = oklch(0.6, arch["accent_C"], ah)
    secondary = oklch(0.55 if g != "dark" else 0.78, arch["accent_C"] * 0.6, sh) if arch["secondary"] else None
    tint = oklch(*((hex_to_oklch(bg)[0] + (0.05 if g == "dark" else -0.035)), 0.03, ah))
    C = {"bg": bg, "ink": ink, "raised": raised, "muted": ensure(muted, bg, 4.6), "rule": rule, "accent": accent,
         "accent_text": ensure(accent, bg, 4.5), "secondary": secondary, "tint": tint,
         "ramp": [oklch(l, arch["accent_C"] * (0.35 + 0.65 * (1 - abs(l - 0.6) / 0.4)), ah) for l in (0.92, 0.8, 0.68, 0.56, 0.44, 0.32)]}
    C["on_accent"] = "FFFFFF" if contrast("FFFFFF", accent) >= contrast("111111", accent) else "111111"
    return C


# ------------------------------------------------------------------------------------- type + grid
def type_scale(arch, fmt):
    B = FORMATS[fmt]["body"] * arch["density"] ** -0.15
    B = round(B * 2) / 2
    r = arch["ratio"]
    pitch = 2 * round(B * 0.75)  # even, so the half-unit is a whole pixel
    u = pitch // 2  # baseline half-unit: every line pitch and vertical position is a multiple of u

    def pitch_for(size, lh):
        return max(u, round(size * lh / u) * u)

    steps = {"micro": B / r ** 1.2, "caption": B / r ** 0.5, "body": B, "lead": B * r ** 0.75, "h3": B * r,
             "h2": B * r ** 3.2, "statement": B * r ** 4.2, "display": B * r ** 5.4}
    steps["micro"] = max(steps["micro"], 15.5)
    steps["caption"] = max(steps["caption"], 19)
    return {"base": B, "ratio": r, "baseline": u, "pitch": pitch,
            "sizes": {k: round(v, 1) for k, v in steps.items()},
            "pitches": {k: pitch_for(v, 1.0 if k in ("display", "statement", "h2") else (1.25 if k in ("h3", "lead") else 1.5))
                        for k, v in steps.items()}}


def grid(fmt, arch):
    W, H = FORMATS[fmt]["w"], FORMATS[fmt]["h"]
    ts = type_scale(arch, fmt)
    u = ts["baseline"]
    m = max(0.05 * W, 4 * ts["pitch"]) if W > H else 0.08 * W
    margin = round(m / u) * u
    top = round((0.065 * H) / u) * u
    bottom = round((0.07 * H) / u) * u
    cols = 12
    gutter = 2 * u
    cw = (W - 2 * margin - (cols - 1) * gutter) / cols
    return {"w": W, "h": H, "margin": margin, "top": top, "bottom": bottom, "cols": cols, "gutter": gutter,
            "col_w": round(cw, 2), "baseline": u, "spacing": [u, 2 * u, 3 * u, 4 * u, 6 * u, 8 * u, 12 * u]}


# ------------------------------------------------------------------------------------- build
def build(arch_key, brief, fmt="screen", variant=0):
    a = ARCHETYPES[arch_key]
    df, dw = a["display"][variant % len(a["display"])]
    tf, _ = a["text"][variant % len(a["text"])]
    mf, mw = a["accent_font"]
    disp = FONTS[df]["weights"].get(dw) or next(iter(FONTS[df]["weights"].values()))
    text = FONTS[tf]["weights"]
    ts = type_scale(a, fmt)
    ds = {
        "id": f"{brief.get('slug', 'project')}-{arch_key}",
        "archetype": arch_key, "format": fmt,
        "concept": brief.get("concepts", {}).get(arch_key) or a["concept"],
        "personality": sorted(set(brief.get("personality", [])) & a["affinity"]) or sorted(a["affinity"])[:3],
        "palette": palette(a, brief, variant),
        "fonts": {"display": disp, "display_italic": FONTS[df].get("italic", disp),
                  "text": text["regular"], "text_medium": text.get("medium", text["regular"]),
                  "text_strong": text.get("semibold", text.get("bold", text.get("medium", text["regular"]))),
                  "text_italic": FONTS[tf].get("italic", text["regular"]),
                  "mono": FONTS[mf]["weights"].get(mw, FONTS[mf]["weights"]["regular"]),
                  "mono_regular": FONTS["jetbrains"]["weights"]["regular"]},
        "pairing": f"{FONTS[df]['class']} display + {FONTS[tf]['class']} text + {FONTS[mf]['class']} labels",
        "case": a["case"], "tracking": a["tracking"],
        "type": ts, "grid": grid(fmt, a),
        "graphic": a["graphic"], "diagram": a["diagram"], "highlight": a["highlight"],
        "image": a["image"], "layout_principles": a["layout"],
    }
    return ds


def propose(brief, fmt="screen"):
    keys, scores = choose_three(brief)
    out = []
    for i, k in enumerate(keys):
        ds = build(k, brief, fmt, variant=i)
        ds["affinity_score"] = scores[k]
        ds["originality"] = originality(ds)
        # resolve palette echoes by walking the accent hue away from the reference, not by giving up
        tries = 0
        def clash():
            return any("accent" in x or "background" in x for x in ds["originality"]) or \
                any(delta_e(ds["palette"]["accent"], o["palette"]["accent"]) < 18 for o in out)
        while clash() and tries < 12:
            tries += 1
            step = 18 * ((tries + 1) // 2) * (1 if tries % 2 else -1)
            b2 = dict(brief, hue_anchors=[(h + step) % 360 for h in brief.get("hue_anchors", [30])])
            ds["palette"] = palette(ARCHETYPES[k], b2, i)
            ds["originality"] = originality(ds)
            ds["palette_note"] = f"accent hue shifted {step:+d}deg to clear a reference or sibling echo"
        out.append(ds)
    return out


# ------------------------------------------------------------------------------------- originality
def originality(ds):
    issues = []
    try:
        pr = json.load(open(PRINCIPLES))["qa_bands"]
    except Exception:
        pr = {"reference_backgrounds": [], "reference_palettes": []}
    fams = {v for v in ds["fonts"].values()}
    for f in fams:
        if any(f.startswith(r) for r in REFERENCE_FAMILIES):
            issues.append(f"uses a reference typeface: {f}")
    # A light neutral ground is common property; a coloured field or a near-identical ground is not.
    bg = ds["palette"]["bg"]
    for rb in pr.get("reference_backgrounds", []):
        chromatic = hex_to_oklch(rb)[1] > 0.04
        if delta_e(bg, rb) < (12 if chromatic else 2.5):
            issues.append(f"background {bg} repeats the reference ground {rb}")
    for pal in pr.get("reference_palettes", []):
        for rc in pal[1:]:
            if hex_to_oklch(rc)[1] > 0.05 and delta_e(ds["palette"]["accent"], rc) < 10:
                issues.append(f"accent {ds['palette']['accent']} repeats reference colour {rc}")
    return issues


# ------------------------------------------------------------------------------------- -> theme
def to_theme(ds):
    """Compile a design system into the theme structure Canvas and the figure library consume."""
    P, F, T, G = ds["palette"], ds["fonts"], ds["type"], ds["grid"]
    S = T["sizes"]
    dark = ds["palette"]["bg"] and _lum(P["bg"]) < 0.2
    up = ds["case"] == "upper"
    tr = ds["tracking"] if not up else 0.01
    card = ds["diagram"]["card"]
    paper = P["raised"] if ds["diagram"]["node_fill"] in ("raised", "paper") else P["tint"]
    if card == "rule":
        paper = P["bg"]
    colors = {
        "bg": P["bg"], "texture": P["rule"], "ink": P["ink"], "text": P["ink"], "muted": P["muted"],
        "paper": paper, "paper_text": P["ink"], "accent": P["accent"], "on_accent": P["on_accent"],
        "rule": P["rule"], "group": P["tint"], "shadow": None, "dark": P["ink"] if not dark else P["accent"],
        "on_dark": P["bg"] if not dark else P["on_accent"], "pill_bg": None, "pill_text": P["accent_text"],
        "kicker": P["accent_text"], "bubble_you": P["accent"], "bubble_other": paper, "chip": paper,
        "accent_text": P["accent_text"], "accent_display": P["accent_text"], "secondary": P["secondary"] or P["accent"],
        "tint": P["tint"],
    }

    def R(font, size, lh, tracking=0.0, upper=False, col="text"):
        return [font, round(size, 1), lh, tracking, upper, col]

    lab_tr = 0.08
    th = {
        "hero": R("display", S["display"], 0.92, tr, up), "statement": R("display", S["statement"], 0.98, tr, up),
        "triad": R("display", S["h2"] * 1.2, 1.0, tr, up), "h2": R("display", S["h2"], 1.02, tr, up),
        "meta": R("mono", S["micro"], 1.3, lab_tr, True), "byline": R("body", S["caption"], 1.35),
        "lead": R("body", S["lead"], T["pitches"]["lead"] / S["lead"]), "body": R("body", S["body"], T["pitch"] / S["body"]),
        "body_s": R("body", S["body"] * 0.93, 1.45), "small": R("body", S["caption"], 1.45),
        "pill": R("mono", S["micro"], 1.0, lab_tr, True, "pill_text"), "tag": R("mono", S["micro"], 1.0, lab_tr, True, "accent_text"),
        "page": R("mono", S["micro"], 1.0, lab_tr, True, "muted"), "kicker": R("italic", S["lead"], 1.25, 0, False, "accent_text"),
        "note": R("italic", S["lead"], 1.25), "caption": R("body", S["caption"], 1.4, 0, False, "muted"),
        "label": R("mono", S["micro"], 1.25, lab_tr, True, "accent_text"),
        "card_hand": R("body", S["caption"] * 1.06, 1.38, 0, False, "paper_text"),
        "node_hand": R("body", S["caption"], 1.36, 0, False, "paper_text"),
        "edge": R("mono", S["micro"], 1.2, 0.02, False, "muted"), "group": R("mono", S["micro"], 1.2, lab_tr, True, "muted"),
        "th": R("mono", S["micro"], 1.2, lab_tr, True, "on_accent"), "td_label": R("mono", S["caption"] * 0.92, 1.25, 0.02, False, "paper_text"),
        "td": R("body", S["body"] * 0.92, 1.35, 0, False, "paper_text"), "td_hand": R("body", S["body"] * 0.92, 1.35, 0, False, "paper_text"),
        "list_num": R("mono", S["caption"], 1.0, 0, False, "on_accent"), "list_item": R("strong", S["lead"], 1.3),
        "chat_title": R("mono", S["micro"], 1.0), "chat_who": R("mono", S["micro"], 1.0, lab_tr, True, "paper_text"),
        "chat_text": R("body", S["caption"], 1.35, 0, False, "paper_text"),
        "contrast_tag": R("mono", S["micro"], 1.0, lab_tr, True), "contrast_text": R("italic", S["lead"], 1.2),
        "stat": R("display", S["statement"] * 0.9, 0.95, tr, False), "code": R("mono_regular", S["caption"], 1.5),
        "card_title": R("strong", S["body"] * 1.05, 1.2, 0, False, "paper_text"),
        # publication roles
        "display": R("display", S["display"], 0.94, tr, up), "title": R("display", S["h2"], T["pitches"]["h2"] / S["h2"], tr, up),
        "deck": R("body", S["lead"], T["pitches"]["lead"] / S["lead"], 0, False, "text"),
        "h3": R("strong", S["h3"], T["pitches"]["h3"] / S["h3"]), "pullquote": R("display_italic", S["h2"] * 0.62, 1.12, tr * 0.5, False, "accent_text"),
        "folio": R("mono", S["micro"], 1.0, lab_tr, True, "muted"), "running": R("mono", S["micro"], 1.0, lab_tr, True, "muted"),
        "figno": R("mono", S["micro"], 1.0, lab_tr, True, "accent_text"), "number": R("display", S["statement"], 0.9, tr, False, "accent_text"),
        "footnote": R("body", S["micro"] * 1.05, 1.4, 0, False, "muted"),
    }
    # baseline grid: every page-level line pitch is a whole number of half-units, so text
    # set anywhere on the half-unit grid keeps its baselines on it
    half = T["baseline"] / 2
    for role in ("body", "lead", "deck", "small", "caption", "h3", "pullquote", "footnote", "title", "statement",
                 "display", "label", "figno", "meta", "list_item", "stat", "number", "folio", "running"):
        f_, sz, lh, *rest = th[role]
        th[role] = [f_, sz, max(half, round(sz * lh / half) * half) / sz, *rest]
    theme = {
        "name": ds["id"], "mood": ds["concept"], "id": ds["id"], "colors": colors,
        "fonts": {"display": F["display"], "display_italic": F["display_italic"], "body": F["text"], "strong": F["text_strong"],
                  "medium": F["text_medium"], "italic": F["text_italic"], "label": F["mono"], "hand": F["text_italic"],
                  "mono": F["mono"], "mono_regular": F["mono_regular"], "meta": F["mono"]},
        "type": th, "card": card, "connector": ds["diagram"]["connector"],
        "highlight": ds["highlight"], "cover_highlight": ds["highlight"], "closing_highlight": ds["highlight"],
        "texture": ds["graphic"]["texture"], "texture_step": G["baseline"] * 4, "pill": "underline", "table": "rules",
        "tilt": 0, "chat": "flat", "number_badge": "mono", "diagram_h2": 1.0, "hand_italic": False,
        "canvas": {"w": G["w"], "h": G["h"], "margin_x": G["margin"]},
        "system": ds,
    }
    return theme


def describe(ds):
    P, F, T, G = ds["palette"], ds["fonts"], ds["type"], ds["grid"]
    return "\n".join([
        f"### {ds['archetype']}  ({ds['id']})",
        f"- concept: {ds['concept']}",
        f"- personality: {', '.join(ds['personality'])}",
        f"- palette: ground {P['bg']}, ink {P['ink']}, accent {P['accent']} (text-safe {P['accent_text']})"
        + (f", secondary {P['secondary']}" if P['secondary'] else "") + f", tint {P['tint']}, rule {P['rule']}",
        f"- type: {F['display']} / {F['text']} / {F['mono']} ({ds['pairing']}); case {ds['case']}, tracking {ds['tracking']}",
        f"- scale: base {T['base']}px, ratio {T['ratio']}, baseline unit {T['baseline']}px; sizes {T['sizes']}",
        f"- grid: {G['cols']} cols x {G['col_w']}px, gutter {G['gutter']}, margins {G['margin']}/{G['top']}/{G['bottom']}",
        f"- graphic: {ds['graphic']}; diagrams: {ds['diagram']}; highlight: {ds['highlight']}",
        f"- images: {ds['image']}",
        f"- layout: {'; '.join(ds['layout_principles'])}",
        f"- originality: {'ok' if not ds['originality'] else '; '.join(ds['originality'])}",
    ])
