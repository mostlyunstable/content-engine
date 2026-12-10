"""Compositions. Each answers one kind of slide job; geometry follows the reference decks.

Positions are written as REFERENCE GLYPH TOPS (the 'top' pdfplumber reports on the reference PDFs,
mapped to the 1920 canvas) and converted to text-box tops by `at()`, so the numbers below can be
checked against the measurements in references/measurements.md directly.
"""
from . import figures, textfit

L, R = 95, 1825
BOTTOM = 930


def at(cv, ref_top, role, size=None):
    """Box top that puts a line's glyph top where the reference has it."""
    fk, S, lh, *_ = cv.T[role]
    S = size or S
    k = CAL.get(cv.F.get(fk, fk), 0.80)
    base = ref_top + k * S
    return base - S * lh + 0.22 * S


# glyph-top -> baseline factor per typeface (calibrated against reference renders)
CAL = {"Pixelify Sans Bold": 1.00, "Hanken Grotesk Medium": 1.16, "Hanken Grotesk SemiBold": 1.16,
       "Hanken Grotesk Bold": 1.16, "Patrick Hand": 0.70, "Big Shoulders Display Black": 1.0,
       "Familjen Grotesk": 0.64, "Familjen Grotesk SemiBold": 0.64, "Caveat Bold": 0.80}


def _body(cv, x, ref_top, w, text, role="body", max_h=400, **kw):
    if not text:
        return 0
    return cv.text(x, at(cv, ref_top, role), w, max_h, text, role, **kw)


def _contrast(cv, x, ref_top, w, rows):
    C = cv.C
    for k, r in enumerate(rows):
        yy = ref_top + k * 58
        emph = r.get("emphasis")
        tw = max(cv.width_of(r["tag"], "contrast_tag") + 30, 0)
        bw = 150 if cv.t["id"] in ("pixel-brutalist", "cobalt-editorial") else tw
        bx = x
        cv.rect(bx, yy - 3, bw, 26, fill=C["accent"] if emph else None, line=None if emph else C["text"], lw=1.8)
        cv.text(bx, yy + 2.5, bw, 18, r["tag"], "contrast_tag", align="center", fit=False, lh=1.0,
                color=C["on_accent"] if emph else C["text"])
        S = cv.T["contrast_text"][1]
        cv.text(x + bw + 26, yy + 13 - S * 0.75, w - bw - 26, S * 1.2, None, "contrast_text", fit=False,
                runs=[[(r["text"], {"strike": bool(r.get("strike")), "color": C["muted"] if r.get("strike") and cv.t["id"] != "cobalt-editorial" else C["text"]})]])
    return len(rows) * 58


def _annotation(cv, text, fig_x, ref_top=873, target_y=None):
    if not text:
        return
    S = cv.T["note"][1]
    y = at(cv, ref_top, "note")
    w = cv.width_of(text, "note") + 6
    cv.text(L, y, w, S * 1.2, text, "note", fit=False, max_lines=1,
            color=cv.C["kicker"] if cv.t["connector"] == "hand" else cv.C["text"])
    cy = y + S * 0.62
    cv.hand_arrow((L + w + 30, cy), (fig_x - 14, target_y or cy - 95), bend=-0.09)


# =============================================================================== bookends
def cover(cv, s, deck):
    m = deck.get("meta", {})
    cv.meta(m.get("org"), m.get("byline"))
    st = cv.style("hero")
    title = s["title"]
    first = title.split("\n")[0]
    hl = s.get("highlight", first.split(" ")[0])
    txt = title.upper() if st["upper"] else title
    size, lines = textfit.fill_lines(txt, st["font"], st["size"] * s.get("scale", 1.0), 1782, 640, st["lh"], st["tracking"])
    clash = textfit.text_width(lines[0], st["font"], size, st["tracking"]) > 1782 - 480
    y = at(cv, 89 if not clash else 250, "hero", size) + cv.t.get("cover_dy", 0)
    r = cv.headline(74, y, 1782, 700, title, role="hero", highlight=hl, style=cv.t["cover_highlight"], fill=True,
                    max_lines=3, grow=s.get("scale", 1.0))
    bottom = r["baseline0"] + (len(r["lines"]) - 1) * r["size"] * st["lh"]
    tag_top = max(bottom + 70, 777)
    tag = s.get("tag")
    if tag:
        if cv.t["pill"] == "solid":
            tw = cv.width_of(tag, "tag") + 34
            cv.rect(L, tag_top + 6, tw, 34, fill=cv.C["pill_bg"], radius=17)
            cv.text(L, tag_top + 14, tw, 18, tag, "tag", align="center", fit=False, lh=1.0)
            sub_top = tag_top + 71
        else:
            cv.text(L, at(cv, tag_top, "tag"), 900, 60, tag, "tag", fit=False, max_lines=1)
            sub_top = tag_top + 71
    else:
        sub_top = tag_top
    _body(cv, L, sub_top, 830, s.get("subtitle"), "lead", max_h=120)


def closing(cv, s, deck):
    m = deck.get("meta", {})
    cv.meta(m.get("org"), m.get("byline"))
    title = s.get("title", "Thank\nyou.")
    lines = title.split("\n")
    style = cv.t["closing_highlight"]
    hl = s.get("highlight", lines[0] if style == "block" else lines[-1].strip())
    st = cv.style("hero")
    size = st["size"] * (434 / 284 if cv.t["id"] == "pixel-brutalist" else 448 / 373 if cv.t["id"] == "cobalt-editorial" else 1.3)
    txt = title.upper() if st["upper"] else title
    fs, fl = textfit.fill_lines(txt, st["font"], size, 1300, 860, st["lh"], st["tracking"])
    if fs > 400:
        y = at(cv, -48, "hero", fs)
    else:  # a smaller closer sits on the optical centre instead of hugging the top
        y = max(110, (880 - len(fl) * fs * st["lh"]) / 2)
    cv.headline(74, y, 1300, 900, title, role="hero", highlight=hl, style=style, fill=True, max_lines=3, size=fs,
                block_tail=0.10)
    _body(cv, L, 885, 1100, s.get("cta"), "lead", max_h=80, max_lines=2)
    if s.get("link") or m.get("link"):
        cv.text(R - 700, 997, 700, 22, s.get("link") or m["link"], "byline", align="right", fit=False, size=18.5, lh=1.0)


# =============================================================================== type-led
def statement(cv, s, deck):
    r = cv.headline(L, at(cv, 150, "statement"), s.get("width", 1500), 620, s["title"], role="statement",
                    highlight=s.get("highlight"), fill=True, max_lines=4)
    y = r["baseline0"] + (len(r["lines"]) - 1) * r["size"] * cv.T["statement"][2] + 90
    if s.get("body"):
        cv.text(L, y, 900, BOTTOM - y, s["body"], "lead")


def section(cv, s, deck):
    C = cv.C
    cv.text(L - 8, 80, 1000, 520, s.get("number", ""), "stat", fit=False, color=C["accent_display"], size=cv.T["stat"][1] * 2.2)
    cv.headline(L, 620, 1300, 280, s["title"], role="h2", highlight=s.get("highlight"))
    _body(cv, 1240, 162, R - 1240, s.get("body"), "body")


def triad(cv, s, deck):
    """Two to four stacked words that climb to a point, each with a marginal question and answer."""
    items = s["items"]
    n = len(items)
    A = cv.t["id"] == "pixel-brutalist"
    top0, pitch = (142, 206) if A else (117, 206)
    note_dy, sub_dy = (72, 127) if A else (89, 159)
    role = "triad"
    S = cv.T[role][1]
    if n == 4:
        pitch *= 0.78
        S *= 0.8
    hl_i = s.get("highlight_index", n - 1)
    for k, it in enumerate(items):
        t = top0 + k * pitch
        cv.headline(L, at(cv, t, role, S), 960, S * 1.3, it["word"], role=role, size=S,
                    highlight=it["word"] if k == hl_i else None,
                    style="block" if A else cv.t["highlight"])
        if it.get("note"):
            cv.text(1092, at(cv, t + note_dy, "note"), R - 1092, 70, it["note"], "note", max_lines=1, fit=False)
            _body(cv, 1092, t + sub_dy, R - 1092, it.get("sub"), "small", max_h=60, max_lines=2,
                  font=cv.F["strong"] if cv.t["id"] == "cobalt-editorial" else None)
    _body(cv, L, top0 + n * pitch + 40 if n < 3 else 800, 1180, s.get("body"), "body", max_h=150)


# =============================================================================== text + figure
FIG_REGIONS = {
    "chat": (944, 147, 896, 758),
    "cycle": (905, 152, 935, 770),
    "diagram": (690, 150, 1150, 760),
    "image": (900, 110, 940, 790),
    "code": (900, 140, 925, 720),
    "stack": (900, 140, 925, 760),
    "chart": (900, 200, 925, 640),
    "timeline": (860, 200, 965, 640),
    "process": (860, 200, 965, 640),
    "table": (860, 200, 965, 640),
}
TEXT_W = {"chat": 730, "cycle": 720, "diagram": 540, "image": 700, "code": 700, "stack": 700, "chart": 700,
          "timeline": 640, "process": 640, "table": 640}


def split(cv, s, deck):
    """Claim and argument on the text side, the evidence on the other."""
    fig = s.get("figure")
    kind = fig.get("type", "image") if fig else None
    rx, ry, rw, rh = s.get("figure_region") or FIG_REGIONS.get(kind, (900, 120, 925, 790))
    tw = s.get("text_width") or TEXT_W.get(kind, 700)
    mirror = s.get("mirror", False)
    if mirror:
        rx = L + (R - (rx + rw)) if s.get("figure_region") is None else rx
        tx = R - tw
    else:
        tx = L
    hrole = "h2"
    # the references set the diagram slide's headline smaller, to give the figure the room
    hsize = cv.T[hrole][1] * (cv.t.get("diagram_h2", 0.9) if kind == "diagram" else 1.0)
    r = cv.headline(tx, at(cv, 136 if cv.t["id"] == "pixel-brutalist" else 130, hrole, hsize), tw, 450, s["title"],
                    role=hrole, highlight=s.get("highlight"), size=hsize)
    bottom = r["baseline0"] + (len(r["lines"]) - 1) * r["size"] * cv.T[hrole][2]
    body_role = "body_s" if kind == "diagram" or (s.get("body") and len(s["body"]) > 300) else "body"
    anchor = {"chat": 595, "cycle": 632, "diagram": 527}.get(kind, 595)
    btop = max(bottom + 110, s.get("body_top", anchor))
    bw = s.get("body_width") or {"diagram": 540, "cycle": 730}.get(kind, 820)
    used = _body(cv, tx, btop, min(bw, (rx - 60 - tx) if not mirror else (R - tx)), s.get("body"), body_role, max_h=380)
    if s.get("contrast"):
        _contrast(cv, tx, max(btop + used + 70, 828), tw, s["contrast"])
    if fig:
        if kind == "diagram" and any(e.get("via") == "top" for e in fig.get("edges", [])) and ry < 175:
            rh, ry = rh - (175 - ry), 175  # keep the loop-back lane clear of the section pill
        if kind == "diagram" and any(e.get("via") == "bottom" for e in fig.get("edges", [])):
            rh = min(rh, 930 - 105 - ry)    # keep the bottom lane and its label above the kicker
        figures.draw_figure(cv, (rx, ry, rw, rh), fig)
        if s.get("annotation") and not mirror:
            _annotation(cv, s["annotation"], rx, target_y=s.get("annotation_target"))


def full(cv, s, deck):
    """Headline top-left, a short intro top-right, the evidence across the full width below."""
    fig = s["figure"]
    kind = fig.get("type")
    tw = s.get("title_width", 1050)
    r = cv.headline(L, at(cv, 131, "h2"), tw, 300, s["title"], role="h2", highlight=s.get("highlight"))
    ix = 1319 if kind == "table" else 1192
    if s.get("body"):
        cv.text(ix, at(cv, 162, "body"), R - ix, 260, s["body"], "body")
    bottom = r["baseline0"] + (len(r["lines"]) - 1) * r["size"] * cv.T["h2"][2]
    top = max(bottom + 70, s.get("figure_top", 395 if kind == "table" else 440))
    figures.draw_figure(cv, (L, top, R - L, s.get("figure_bottom", 940) - top), fig)


def steps(cv, s, deck):
    """Big imperative + a short ordered list ruled like a ledger."""
    r = cv.headline(L, at(cv, 120, "statement"), 860, 680, s["title"], role="statement",
                    highlight=s.get("highlight"), fill=True, max_lines=4)
    x = 1029
    used = 0
    if s.get("body"):
        used = cv.text(x, at(cv, 167, "body"), R - x, 260, s["body"], "body")
    top = max(445, at(cv, 167, "body") + used + 120)
    figures.rule_list(cv, (x, top, R - x, len(s["items"]) * 95), s["items"])


def metrics(cv, s, deck):
    """Verified numbers only. One shared size so they read as a set."""
    C = cv.C
    r = cv.headline(L, at(cv, 131, "h2"), 1050, 300, s["title"], role="h2", highlight=s.get("highlight"))
    if s.get("body"):
        cv.text(1192, at(cv, 162, "body"), R - 1192, 260, s["body"], "body")
    stats = s["stats"]
    n = len(stats)
    top = 470
    colw = (R - L) / n
    st = cv.style("stat")
    size = st["size"]
    for x in stats:
        v = x["value"].upper() if st["upper"] else x["value"]
        size = min(size, textfit.fit(v, st["font"], st["size"], colw - 72, None, 40, st["lh"], st["tracking"])["size"])
    for k, x in enumerate(stats):
        cx = L + k * colw
        if k:
            cv.rect(cx, top, 2, BOTTOM - top - 30, fill=C["rule"] if cv.t["id"] != "cobalt-editorial" else "8C9CE8")
        ix, iw = cx + (36 if k else 0), colw - (72 if k else 36)
        cv.text(ix, top, iw, size, x["value"], "stat", size=size, fit=False,
                color=C["accent_display"] if x.get("emphasis") and cv.t["highlight"] != "block" else C["text"])
        y = top + size * st["lh"] + 30
        y += cv.text(ix, y, iw, 60, x.get("label", ""), "label", max_lines=2, color=C["text"]) + 12
        if x.get("note"):
            cv.text(ix, y, iw, BOTTOM - y, x["note"], "small")


def compare(cv, s, deck):
    """Before / after, or rejected / chosen. Right column is the answer."""
    C = cv.C
    r = cv.headline(L, at(cv, 131, "h2"), 1050, 300, s["title"], role="h2", highlight=s.get("highlight"))
    if s.get("body"):
        cv.text(1192, at(cv, 162, "body"), R - 1192, 260, s["body"], "body")
    colw = (R - L - 140) / 2
    hand = "card_hand"
    need = max(cv.card_height(colw, side.get("label"), None, side.get("title"))
               + sum(cv.measure(p, colw - 90, hand) + 22 for p in side.get("points", [])) + 20 for side in s["columns"])
    top = max(430, s.get("figure_top", 0))
    h = min(BOTTOM - top, max(need, 300))
    top += max(0, (BOTTOM - top) - h) * 0.3
    for k, side in enumerate(s["columns"]):
        x = L + k * (colw + 140)
        emph = side.get("emphasis", k == 1)
        cv.card(x, top, colw, h, label=side.get("label"), title=side.get("title"), emphasis=emph, icon=side.get("icon"),
                tilt=(-0.8 if k == 0 else 0.9), name="compare-col")
        yy = top + cv.card_height(colw, side.get("label"), None, side.get("title")) - 6
        col = cv.card_text_color(emph)
        for p in side.get("points", []):
            hgt = cv.text(x + 56, yy, colw - 90, 140, p, hand, color=col, name="compare-point")
            cv.rect(x + 26, yy + cv.T[hand][1] * 0.55, 16, 3, fill=C["accent"] if not emph or cv.t["card"] != "sticky" else C["paper_text"])
            yy += hgt + 22
    mid = top + h / 2
    cv.connector([(L + colw + 34, mid), (L + colw + 108, mid)])


def cards(cv, s, deck):
    r = cv.headline(L, at(cv, 131, "h2"), 1050, 300, s["title"], role="h2", highlight=s.get("highlight"))
    if s.get("body"):
        cv.text(1192, at(cv, 162, "body"), R - 1192, 260, s["body"], "body")
    items = s["items"]
    n = len(items)
    cols = n if n <= 4 else 3
    rows = (n + cols - 1) // cols
    top, gap = 450, 44
    cw = (R - L - gap * (cols - 1)) / cols
    ch = min(300, (BOTTOM - top - gap * (rows - 1)) / rows)
    for k, it in enumerate(items):
        rr, cc = divmod(k, cols)
        cv.card(L + cc * (cw + gap), top + rr * (ch + gap), cw, ch, label=it.get("label"), title=it.get("title"),
                body=it.get("text"), emphasis=it.get("emphasis", False), icon=it.get("icon"), number=it.get("number"),
                name="feature-card")


def showcase(cv, s, deck):
    """A real screenshot, framed, with numbered callouts explained beside it (never text on the UI)."""
    fig = dict(s["figure"])
    items = fig.pop("callouts", [])
    fig["type"] = "image"
    mirror = s.get("mirror", False)
    fw = 1080
    fx = L if not mirror else R - fw
    tx = fx + fw + 70 if not mirror else L
    tw = (R - tx) if not mirror else (fx - 70 - L)
    inner = figures.image(cv, (fx, 130, fw, 780), fig)
    if items:
        figures.callout_markers(cv, inner, items)
    r = cv.headline(tx, at(cv, 136, "h2"), tw, 330, s["title"], role="h2", highlight=s.get("highlight"))
    y = r["baseline0"] + (len(r["lines"]) - 1) * r["size"] * cv.T["h2"][2] + 70
    if s.get("body"):
        y += cv.text(tx, y, tw, 200, s["body"], "small") + 36
    C = cv.C
    slot = min(130, (BOTTOM - y) / max(len(items), 1))
    for k, it in enumerate(items, 1):
        yy = y + (k - 1) * slot
        cv.oval(tx, yy, 34, 34, fill=C["accent"])
        cv.text(tx, yy + 8, 34, 19, str(k), "list_num", align="center", fit=False, lh=1.0)
        u = cv.text(tx + 52, yy + 2, tw - 52, 34, it.get("title", ""), "list_item", max_lines=1, size=25)
        if it.get("text"):
            cv.text(tx + 52, yy + 2 + u + 2, tw - 52, slot - u - 12, it["text"], "small")


def quote(cv, s, deck):
    C = cv.C
    cv.text(L - 10, 60, 300, 300, "“", "stat", fit=False, color=C["accent_display"], size=cv.T["stat"][1] * 1.5)
    cv.headline(L, 330, 1500, 440, s["quote"], role="h2", highlight=s.get("highlight"))
    cv.text(L, 840, 1200, 40, s.get("attribution", ""), "label", color=C["text"])


def custom(cv, s, deck):
    import importlib.util
    spec = importlib.util.spec_from_file_location("custom_slide", s["script"])
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.draw(cv, s, deck)


LAYOUTS = {"cover": cover, "closing": closing, "statement": statement, "section": section, "triad": triad,
           "split": split, "full": full, "steps": steps, "metrics": metrics, "compare": compare, "cards": cards,
           "showcase": showcase, "quote": quote, "custom": custom}
NO_CHROME = {"cover", "closing"}
