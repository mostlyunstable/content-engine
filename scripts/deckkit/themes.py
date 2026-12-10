"""Design systems. Each is a complete visual language, measured, not guessed.

Systems A and B are reverse-engineered from the reference PDFs: colours sampled from renders, type
sizes/positions read from the PDF text layer (pdfplumber), font weights matched by measuring word
widths against every weight of the variable fonts. Canvas: 1920 x 1080 px (1 px = 0.5 pt).

`type` maps a ROLE (what the text is for) to its exact setting. Components ask for roles, so a table
cell, a card note and a kicker each get the size the reference gives them, instead of one global
'body' size squeezed everywhere (the main failure of v1).
role = (font_key, size_px, line_height, tracking_em, uppercase, colour_key)
"""
import copy

SCALE = {"stat": 200}


def _lum(h):
    def ch(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def readable(fg, bgs, target):
    rgb = [int(fg[i:i + 2], 16) for i in (0, 2, 4)]
    dark_ground = sum(_lum(b) for b in bgs) / len(bgs) < 0.25
    for _ in range(60):
        h = "%02X%02X%02X" % tuple(rgb)
        if all(contrast(h, b) >= target for b in bgs):
            return h
        rgb = [min(255, int(c + (255 - c) * 0.08)) if dark_ground else int(c * 0.93) for c in rgb]
    return "%02X%02X%02X" % tuple(rgb)


# --------------------------------------------------------------------------- System A
PIXEL = {
    "name": "Pixel Brutalist (System A)",
    "mood": "independent engineering publication: graph paper, pixel type, outlined machines",
    "colors": {
        "bg": "EEEDE6", "texture": "E0DFD8", "ink": "141414", "text": "141414", "muted": "55544E",
        "paper": "FFFFFF", "paper_text": "141414", "accent": "F2C230", "on_accent": "141414",
        "rule": "141414", "group": "EEE6C8", "shadow": "141414", "dark": "141414", "on_dark": "FFFFFF",
        "pill_bg": "141414", "pill_text": "F2C230", "kicker": "141414", "bubble_you": "F2C230",
        "bubble_other": "FFFFFF", "chip": "FFFFFF",
    },
    "fonts": {
        "display": "Pixelify Sans Bold", "body": "Hanken Grotesk Medium", "strong": "Hanken Grotesk SemiBold",
        "label": "Hanken Grotesk Bold", "hand": "Patrick Hand", "mono": "JetBrains Mono", "meta": "Pixelify Sans Bold",
    },
    "type": {
        "hero": ("display", 284, 0.90, 0.0, True, "text"),
        "statement": ("display", 191, 0.98, 0.0, True, "text"),
        "triad": ("display", 171, 1.20, 0.0, True, "text"),
        "h2": ("display", 111, 0.98, 0.0, True, "text"),
        "meta": ("meta", 34.3, 0.97, 0.0, True, "text"),
        "byline": ("body", 22.4, 1.30, 0.0, False, "text"),
        "lead": ("body", 26.4, 1.40, 0.0, False, "text"),
        "body": ("body", 25.1, 1.50, 0.0, False, "text"),
        "body_s": ("body", 23.7, 1.50, 0.0, False, "text"),
        "small": ("body", 22.4, 1.40, 0.0, False, "text"),
        "pill": ("label", 17.1, 1.0, 0.12, True, "pill_text"),
        "tag": ("label", 17.1, 1.0, 0.15, True, "pill_text"),
        "page": ("body", 17.1, 1.0, 0.10, False, "text"),
        "kicker": ("hand", 31.6, 1.15, 0.0, False, "kicker"),
        "note": ("hand", 39.6, 1.15, 0.0, False, "text"),
        "caption": ("body", 17.1, 1.3, 0.0, False, "text"),
        "label": ("label", 15.8, 1.25, 0.15, True, "paper_text"),
        "card_hand": ("hand", 27.7, 1.12, 0.0, False, "paper_text"),
        "node_hand": ("hand", 25.1, 1.13, 0.0, False, "paper_text"),
        "edge": ("body", 18.5, 1.2, 0.0, False, "text"),
        "group": ("body", 18.5, 1.2, 0.0, False, "text"),
        "th": ("label", 15.8, 1.2, 0.12, True, "on_accent"),
        "td_label": ("label", 17.1, 1.2, 0.10, True, "paper_text"),
        "td": ("body", 22.4, 1.3, 0.0, False, "paper_text"),
        "td_hand": ("hand", 27.7, 1.1, 0.0, False, "paper_text"),
        "list_num": ("label", 18.5, 1.0, 0.0, False, "on_accent"),
        "list_item": ("strong", 29.0, 1.25, 0.0, False, "text"),
        "chat_title": ("label", 15.8, 1.0, 0.04, False, "ink"),
        "chat_who": ("label", 14.5, 1.0, 0.15, True, "paper_text"),
        "chat_text": ("body", 22.4, 1.3, 0.0, False, "paper_text"),
        "contrast_tag": ("label", 15.8, 1.0, 0.12, True, "text"),
        "contrast_text": ("hand", 31.6, 1.1, 0.0, False, "text"),
        "stat": ("display", 200, 0.9, 0.0, True, "text"),
        "code": ("mono", 22, 1.5, 0.0, False, "text"),
        "card_title": ("strong", 30, 1.15, 0.0, False, "paper_text"),
    },
    "card": "window", "connector": "dashed", "highlight": "block", "cover_highlight": "block",
    "closing_highlight": "block", "texture": "grid", "texture_step": 42.2, "pill": "solid", "table": "window",
    "tilt": 0, "chat": "window", "number_badge": "square", "diagram_h2": 0.955,
}

# --------------------------------------------------------------------------- System B
COBALT = {
    "name": "Cobalt Editorial (System B)",
    "mood": "art-directed technical magazine: cobalt field, cream paper, tape, hand annotation",
    "colors": {
        "bg": "2443D0", "texture": "2443D0", "ink": "F7F2E4", "text": "F7F2E4", "muted": "D6DCF6",
        "paper": "F7F2E4", "paper_text": "1A1A1A", "accent": "FFD84A", "on_accent": "1A1A1A",
        "rule": "8C9CE8", "group": None, "shadow": "1E38AE", "dark": "FFD84A", "on_dark": "1A1A1A",
        "pill_bg": None, "pill_text": "F7F2E4", "kicker": "FFD84A", "tape": "FFFFFF",
        "bubble_you": "FFD84A", "bubble_other": "E9E2CF", "chip": "F7F2E4", "table_rule": "CFCBBF",
    },
    "fonts": {
        "display": "Big Shoulders Display Black", "body": "Familjen Grotesk", "strong": "Familjen Grotesk SemiBold",
        "label": "Familjen Grotesk Bold", "hand": "Caveat Bold", "mono": "JetBrains Mono", "meta": "Big Shoulders Display Black",
    },
    "type": {
        "hero": ("display", 373, 0.82, 0.0, True, "text"),
        "statement": ("display", 212, 0.86, 0.0, True, "text"),
        "triad": ("display", 227, 0.91, 0.0, True, "text"),
        "h2": ("display", 145, 0.86, 0.0, True, "text"),
        "meta": ("meta", 39.6, 0.98, 0.0, True, "text"),
        "byline": ("body", 22.4, 1.30, 0.0, False, "text"),
        "lead": ("body", 26.4, 1.40, 0.0, False, "text"),
        "body": ("body", 25.1, 1.50, 0.0, False, "text"),
        "body_s": ("body", 23.7, 1.50, 0.0, False, "text"),
        "small": ("body", 22.4, 1.40, 0.0, False, "text"),
        "pill": ("label", 17.1, 1.0, 0.12, True, "pill_text"),
        "tag": ("hand", 47.5, 1.0, 0.0, False, "kicker"),
        "page": ("label", 17.1, 1.0, 0.10, False, "text"),
        "kicker": ("hand", 40.9, 1.1, 0.0, False, "kicker"),
        "note": ("hand", 50.1, 1.1, 0.0, False, "text"),
        "caption": ("body", 17.1, 1.3, 0.0, False, "text"),
        "label": ("label", 15.8, 1.25, 0.15, True, "paper_text"),
        "card_hand": ("hand", 35.6, 1.12, 0.0, False, "paper_text"),
        "node_hand": ("hand", 33.0, 1.12, 0.0, False, "paper_text"),
        "edge": ("strong", 18.5, 1.2, 0.0, False, "text"),
        "group": ("strong", 18.5, 1.2, 0.0, False, "text"),
        "th": ("label", 15.8, 1.2, 0.12, True, "on_accent"),
        "td_label": ("label", 17.1, 1.2, 0.10, True, "paper_text"),
        "td": ("body", 22.4, 1.3, 0.0, False, "paper_text"),
        "td_hand": ("hand", 35.6, 1.05, 0.0, False, "paper_text"),
        "list_num": ("label", 18.5, 1.0, 0.0, False, "on_accent"),
        "list_item": ("strong", 29.0, 1.25, 0.0, False, "text"),
        "chat_title": ("label", 15.8, 1.0, 0.04, False, "paper_text"),
        "chat_who": ("label", 14.7, 1.0, 0.15, True, "paper_text"),
        "chat_text": ("body", 22.7, 1.3, 0.0, False, "paper_text"),
        "contrast_tag": ("label", 15.8, 1.0, 0.12, True, "text"),
        "contrast_text": ("hand", 40.9, 1.05, 0.0, False, "text"),
        "stat": ("display", 220, 0.86, 0.0, True, "text"),
        "code": ("mono", 22, 1.5, 0.0, False, "text"),
        "card_title": ("strong", 30, 1.15, 0.0, False, "paper_text"),
    },
    "card": "sticky", "connector": "hand", "highlight": "color", "cover_highlight": "ellipse",
    "closing_highlight": "ellipse", "texture": None, "pill": "outline", "table": "paper", "tilt": 1.3,
    "chat": "paper", "number_badge": "circle", "diagram_h2": 0.83,
}

# --------------------------------------------------------------------------- original systems
def _derive(base, name, mood, colors, fonts, type_over=None, **kw):
    t = copy.deepcopy(base)
    t["name"], t["mood"] = name, mood
    t["colors"].update(colors)
    t["fonts"].update(fonts)
    for k, v in (type_over or {}).items():
        t["type"][k] = v
    t.update(kw)
    return t


SWISS = _derive(PIXEL, "Swiss Minimal", "premium, quiet, international grid, one loud colour", {
    "bg": "F4F2ED", "texture": "F4F2ED", "ink": "111111", "text": "111111", "muted": "66635E",
    "paper": "FFFFFF", "paper_text": "111111", "accent": "E4361B", "on_accent": "FFFFFF", "rule": "111111",
    "group": "ECE9E2", "shadow": None, "dark": "111111", "on_dark": "FFFFFF", "pill_bg": None, "pill_text": "111111",
    "kicker": "111111", "bubble_you": "111111", "bubble_other": "FFFFFF", "chip": "FFFFFF"},
    {"display": "Archivo ExtraBold", "body": "Hanken Grotesk", "strong": "Hanken Grotesk SemiBold",
     "label": "JetBrains Mono Medium", "hand": "Instrument Serif", "meta": "JetBrains Mono Medium"},
    {"hero": ("display", 300, 0.92, -0.04, False, "text"), "statement": ("display", 170, 0.95, -0.035, False, "text"),
     "triad": ("display", 160, 1.05, -0.035, False, "text"), "h2": ("display", 104, 0.96, -0.035, False, "text"),
     "meta": ("meta", 22, 1.2, 0.06, True, "text"), "kicker": ("hand", 36, 1.1, 0.0, False, "kicker"),
     "note": ("hand", 44, 1.1, 0.0, False, "text"), "card_hand": ("body", 24, 1.35, 0.0, False, "paper_text"),
     "node_hand": ("body", 22, 1.35, 0.0, False, "paper_text"), "td_hand": ("hand", 30, 1.1, 0.0, False, "paper_text"),
     "contrast_text": ("hand", 34, 1.1, 0.0, False, "text"), "tag": ("hand", 36, 1.0, 0.0, False, "text"),
     "label": ("label", 15, 1.25, 0.06, True, "accent_text"), "pill": ("label", 15, 1.0, 0.06, True, "pill_text")},
    card="flat", connector="solid", highlight="color", cover_highlight="color", closing_highlight="color",
    texture=None, pill="square", table="rules", tilt=0, chat="flat", number_badge="mono", hand_italic=True)

NOIR = _derive(PIXEL, "Noir Terminal", "technical engineering explainer, dark, precise, mono annotations", {
    "bg": "0D0E10", "texture": "23262C", "ink": "ECEAE4", "text": "ECEAE4", "muted": "8C9097",
    "paper": "15171B", "paper_text": "ECEAE4", "accent": "C8F135", "on_accent": "0D0E10", "rule": "3A3E46",
    "group": "121417", "shadow": None, "dark": "C8F135", "on_dark": "0D0E10", "pill_bg": None, "pill_text": "C8F135",
    "kicker": "8C9097", "bubble_you": "C8F135", "bubble_other": "1E2126", "chip": "15171B"},
    {"display": "Space Grotesk Bold", "body": "Hanken Grotesk", "strong": "Hanken Grotesk SemiBold",
     "label": "JetBrains Mono Medium", "hand": "JetBrains Mono", "meta": "JetBrains Mono Medium"},
    {"hero": ("display", 280, 0.92, -0.035, False, "text"), "statement": ("display", 170, 0.95, -0.03, False, "text"),
     "triad": ("display", 160, 1.05, -0.03, False, "text"), "h2": ("display", 100, 0.98, -0.03, False, "text"),
     "meta": ("meta", 22, 1.2, 0.06, True, "text"), "kicker": ("hand", 24, 1.2, 0.0, False, "kicker"),
     "note": ("hand", 26, 1.2, 0.0, False, "accent_text"), "card_hand": ("body", 23, 1.35, 0.0, False, "paper_text"),
     "node_hand": ("body", 21, 1.35, 0.0, False, "paper_text"), "td_hand": ("mono", 20, 1.3, 0.0, False, "paper_text"),
     "contrast_text": ("hand", 24, 1.2, 0.0, False, "text"), "tag": ("label", 20, 1.0, 0.08, True, "accent_text"),
     "label": ("label", 15, 1.25, 0.08, True, "muted"), "pill": ("label", 15, 1.0, 0.08, True, "pill_text")},
    card="outline", connector="dashed", highlight="block", cover_highlight="block", closing_highlight="block",
    texture="dots", texture_step=32, pill="outline", table="rules", tilt=0, chat="flat", number_badge="mono",
    hand_prefix="// ")

PAPER = _derive(COBALT, "Paper Serif", "literary long-read: warm paper, serif display, terracotta, hand notes", {
    "bg": "F1EBDF", "texture": "F1EBDF", "ink": "1F1A17", "text": "1F1A17", "muted": "6E655C",
    "paper": "FBF8F2", "paper_text": "1F1A17", "accent": "C2502E", "on_accent": "FBF8F2", "rule": "1F1A17",
    "group": "EAE2D2", "shadow": "D9CFBD", "dark": "1F1A17", "on_dark": "FBF8F2", "pill_bg": None,
    "pill_text": "A23E20", "kicker": "A23E20", "tape": "FFFFFF", "bubble_you": "C2502E", "bubble_other": "EFE7D8",
    "chip": "FBF8F2", "table_rule": "1F1A17"},
    {"display": "Instrument Serif", "body": "Hanken Grotesk", "strong": "Hanken Grotesk SemiBold",
     "label": "Hanken Grotesk SemiBold", "hand": "Caveat Bold", "meta": "Hanken Grotesk SemiBold"},
    {"hero": ("display", 330, 0.88, -0.02, False, "text"), "statement": ("display", 200, 0.92, -0.015, False, "text"),
     "triad": ("display", 200, 1.0, -0.015, False, "text"), "h2": ("display", 128, 0.92, -0.015, False, "text"),
     "meta": ("meta", 20, 1.2, 0.14, True, "text"), "note": ("hand", 44, 1.1, 0.0, False, "kicker"),
     "tag": ("hand", 44, 1.0, 0.0, False, "kicker"), "chat_who": ("label", 14.7, 1.0, 0.15, True, "paper_text")},
    card="paper", connector="hand-ink", highlight="italic", cover_highlight="italic", closing_highlight="italic",
    texture=None, pill="underline", table="rules", tilt=0.8, chat="paper", number_badge="circle")

THEMES = {"pixel-brutalist": PIXEL, "cobalt-editorial": COBALT, "swiss-minimal": SWISS,
          "noir-terminal": NOIR, "paper-serif": PAPER}


def get_theme(name, overrides=None):
    if name not in THEMES:
        raise SystemExit(f"Unknown theme '{name}'. Available: {', '.join(THEMES)}")
    t = copy.deepcopy(THEMES[name])
    t["id"] = name
    t["canvas"] = {"w": 1920, "h": 1080, "margin_x": 95}
    for k, v in (overrides or {}).items():
        if isinstance(v, dict) and isinstance(t.get(k), dict):
            t[k].update(v)
        else:
            t[k] = v
    C = t["colors"]
    grounds = [C["bg"]] + ([C["paper"]] if t["card"] in ("flat", "outline", "paper") else [])
    C.setdefault("accent_text", readable(C["accent"], grounds, 4.5))
    C.setdefault("accent_display", readable(C["accent"], [C["bg"]], 3.0))
    C["kicker"] = readable(C["kicker"], [C["bg"]], 4.5)
    C["pill_text"] = readable(C["pill_text"], [C["pill_bg"] or C["bg"]], 4.5)
    return t


def theme_fonts(t):
    return sorted({v for v in t["fonts"].values() if isinstance(v, str)})
