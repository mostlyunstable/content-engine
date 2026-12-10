"""Real text measurement with the actual font files (PIL), so layouts are computed, not guessed.

Why: python-pptx cannot tell how tall wrapped text will be. Every overflow bug in generated decks
comes from that blind spot. Here each text block is wrapped with the same font metrics the renderer
uses, then shrunk (within a floor) until it fits, and the result is logged for QA.
"""
import os, glob, functools
from PIL import ImageFont
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIRS = [os.path.join(HERE, "..", "..", "assets", "fonts"), os.path.expanduser("~/.fonts"),
             os.path.expanduser("~/.local/share/fonts"), "/usr/share/fonts", "/Library/Fonts",
             os.path.expanduser("~/Library/Fonts"), "C:/Windows/Fonts"]
SAFETY = 0.965  # wrap against 96.5% of the box width: renderer kerning differs slightly


@functools.lru_cache(maxsize=1)
def font_index():
    idx = {}
    for d in FONT_DIRS:
        for p in glob.glob(os.path.join(d, "**", "*.[ot]tf"), recursive=True):
            try:
                f = TTFont(p, lazy=True, fontNumber=0)
                fam = f["name"].getDebugName(1)
                sub = (f["name"].getDebugName(2) or "").lower()
            except Exception:
                continue
            key = (fam, "italic" in sub)
            idx.setdefault(key, p)  # first hit wins: bundled assets take priority
    return idx


def font_path(family, italic=False):
    idx = font_index()
    p = idx.get((family, italic)) or (italic and idx.get((family + " Italic", False))) or idx.get((family, False))
    if not p:
        raise SystemExit(f"Font '{family}' not found. Run scripts/install_fonts.sh first.")
    return p


@functools.lru_cache(maxsize=512)
def _pil(family, italic, size):
    return ImageFont.truetype(font_path(family, italic), max(1, int(round(size))))


def text_width(s, family, size, tracking=0.0, italic=False):
    if not s:
        return 0.0
    f = _pil(family, italic, size * 4)  # measure at 4x for sub-pixel accuracy
    return f.getlength(s) / 4 + tracking * size * max(0, len(s) - 1)


def wrap(text, family, size, width, tracking=0.0, italic=False):
    """Greedy wrap honouring explicit newlines. Returns list of lines."""
    lines = []
    limit = width * SAFETY
    for para in text.split("\n"):
        words = para.split(" ")
        cur = ""
        for w in words:
            trial = (cur + " " + w) if cur else w
            if text_width(trial, family, size, tracking, italic) <= limit or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
    return lines


def longest_word_fits(text, family, size, width, tracking=0.0, italic=False):
    return all(text_width(w, family, size, tracking, italic) <= width * SAFETY
               for w in text.replace("\n", " ").split(" ") if w)


def fit(text, family, size, width, height=None, min_size=None, lh=1.2, tracking=0.0,
        italic=False, max_lines=None):
    """Largest size <= size that fits width (no word broken) and height / max_lines.

    Returns dict(size, lines, height, fits). Shrinks in 2% steps down to min_size.
    """
    min_size = min_size or size
    s = size
    while True:
        lines = wrap(text, family, s, width, tracking, italic)
        h = len(lines) * s * lh
        ok = longest_word_fits(text, family, s, width, tracking, italic)
        ok = ok and (height is None or h <= height + 0.5) and (max_lines is None or len(lines) <= max_lines)
        if ok or s <= min_size:
            return {"size": s, "lines": lines, "height": h, "fits": ok}
        s = max(min_size, s * 0.98)


def balance(text, family, size, width, tracking=0.0, italic=False):
    """Break a headline into visually balanced lines (designer-style rag) instead of greedy fill."""
    if "\n" in text:
        return text.split("\n")
    greedy = wrap(text, family, size, width, tracking, italic)
    n = len(greedy)
    if n <= 1:
        return greedy
    words = text.split(" ")
    best, best_score = greedy, None
    # try narrowing the measure to even out the rag while keeping the same line count
    for frac in [x / 100 for x in range(100, 54, -3)]:
        ls = wrap(text, family, size, width * frac, tracking, italic)
        if len(ls) != n:
            continue
        widths = [text_width(l, family, size, tracking, italic) for l in ls]
        # penalise a one-word last line (widow) and uneven rag
        score = (max(widths) - min(widths)) + (width * 0.6 if len(ls[-1].split(" ")) == 1 and len(words) > 3 else 0)
        if best_score is None or score < best_score:
            best, best_score = ls, score
    return best


def partition(words, n, width_fn):
    """Split words into n consecutive lines minimising the widest line (designer rag)."""
    m = len(words)
    if n >= m:
        return list(words)
    import functools as ft

    @ft.lru_cache(maxsize=None)
    def best(i, k):  # words[i:] into k lines -> (maxwidth, splits)
        if k == 1:
            return width_fn(" ".join(words[i:])), (m,)
        out = None
        for j in range(i + 1, m - k + 2):
            w0 = width_fn(" ".join(words[i:j]))
            rest, sp = best(j, k - 1)
            cand = (max(w0, rest), (j,) + sp)
            if out is None or cand[0] < out[0]:
                out = cand
        return out
    _, splits = best(0, n)
    lines, i = [], 0
    for j in splits:
        lines.append(" ".join(words[i:j]))
        i = j
    return lines


def fill_lines(text, family, max_size, width, height, lh, tracking=0.0, max_lines=5):
    """Pick line breaks + size so a headline fills its box as large as possible."""
    if "\n" in text:
        cands = [text.split("\n")]
    else:
        words = text.split(" ")
        cands = [partition(words, n, lambda s: text_width(s, family, 100, tracking))
                 for n in range(1, min(max_lines, len(words)) + 1)]
    best = None
    for lines in cands:
        widest = max(text_width(l, family, 100, tracking) for l in lines)
        s = min(max_size, width * 0.975 / widest * 100, height / (len(lines) * lh))
        if best is None or s > best[0] * 1.04:  # prefer fewer lines unless clearly bigger
            best = (s, lines)
    return best


@functools.lru_cache(maxsize=64)
def cap_height(family, italic=False):
    """Cap height as a fraction of the em (OS/2 sCapHeight, measured from 'H' if missing)."""
    f = TTFont(font_path(family, italic), lazy=True)
    upm = f["head"].unitsPerEm
    ch = getattr(f["OS/2"], "sCapHeight", 0) or 0
    if ch <= 0:
        img = _pil(family, italic, 200)
        bb = img.getbbox("H")
        return (bb[3] - bb[1]) / 200
    return ch / upm


def ink_width(s, family, size, tracking=0.0, italic=False):
    """Width from first to last inked pixel (no side bearings)."""
    if not s:
        return 0.0
    f = _pil(family, italic, size * 2)
    bb = f.getbbox(s)
    return (bb[2] - bb[0]) / 2 + tracking * size * max(0, len(s) - 1), bb[0] / 2
