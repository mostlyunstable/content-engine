"""Grid-based publication composer.

Pages are described by *what they say* (kind + content), never by coordinates. Every position is
derived from the project's design system:

  x  = margin + column * (col_w + gutter)          12-column grid, spans snap to columns
  y  = multiples of the baseline unit u            text tops, rules and figure edges sit on it
  type sizes, line pitches, colours, rules, frames come from the system's tokens

Each kind chooses its composition from the content (how long the text is, what kind of figure)
and from the system's archetype (masthead vs plate vs schematic covers, aside styles, rules).
Body copy is wrapped with real font metrics, flows across columns, and is set without widows
(a last line holding a single word). Furniture - running head, folio, figure numbers, evidence
footer listing the ledger ids a page relies on - is part of every page.
"""
import math

from . import textfit
from .draw import smart
from .figures import draw_figure as _draw_figure


def draw_figure(cv, region, spec):
    with cv.group(name="figure"):
        return _draw_figure(cv, region, spec)

COVERS = {"technical-journalism": "masthead", "research-editorial": "masthead", "industrial-documentation": "plate",
          "contemporary-brutalist": "plate", "swiss-editorial": "schematic", "diagrammatic": "schematic"}


class Page:
    def __init__(self, cv, ds, pub, index, total):
        self.cv, self.ds, self.pub, self.index, self.total = cv, ds, pub, index, total
        G = ds["grid"]
        self.G, self.u = G, G["baseline"]
        self.W, self.H, self.m = G["w"], G["h"], G["margin"]
        self.cols, self.g, self.cw = G["cols"], G["gutter"], G["col_w"]
        self.head_y = G["top"]                      # running-head rule
        self.top = self.snap(G["top"] + 3 * self.u)  # first content line
        self.bot = self.H - G["bottom"]             # last content line
        self.C, self.T = cv.C, cv.T
        self.arch = ds["archetype"]
        self.portrait = self.H > self.W   # portrait pages stack what landscape pages set side by side

    # ---------------------------------------------------------------- grid
    def x(self, c):
        return self.m + c * (self.cw + self.g)

    def span(self, c, n):
        return self.x(c), n * self.cw + (n - 1) * self.g

    def snap(self, y):
        return math.ceil(round(y, 3) / self.u) * self.u

    # ---------------------------------------------------------------- type helpers
    def st(self, role, **ov):
        return self.cv.style(role, **ov)

    def pitch(self, role, **ov):
        s = self.st(role, **ov)
        return s["size"] * s["lh"]

    def lines(self, text, role, w, **ov):
        """Wrap with real metrics and no widow: if the last line holds one word, narrow the measure."""
        s = self.st(role, **ov)
        raw = smart(text)
        raw = raw.upper() if s["upper"] else raw
        best = textfit.wrap(raw, s["font"], s["size"], w, s["tracking"], s["italic"])
        if len(best) > 1 and len(best[-1].split()) == 1:
            for k in range(1, 21):
                cand = textfit.wrap(raw, s["font"], s["size"], w * (1 - 0.025 * k), s["tracking"], s["italic"])
                if len(cand[-1].split()) > 1 and len(cand) <= len(best) + (1 if len(best) > 3 else 0):
                    best = cand
                    break
        return best

    def para(self, x, y, w, text, role="body", **ov):
        ls = self.lines(text, role, w, **ov)
        self.cv.text(x, y, w, len(ls) * self.pitch(role, **ov) + 4, "\n".join(ls), role, fit=False, **ov)
        return len(ls) * self.pitch(role, **ov)

    def flow(self, x, y, w, h, paras, role="body", ncol=1, gap=None, **ov):
        """Flow paragraphs into ncol columns of width w (gap = gutter); no widows or orphans at breaks."""
        gap = self.g if gap is None else gap
        p = self.pitch(role, **ov)
        space = self.u  # paragraph space: half a line, keeps the baseline rhythm on the half-unit
        blocks = [self.lines(t, role, w, **ov) for t in paras]
        cap = int(h // p)
        cols, cur, used = [[]], 0, 0.0
        for bi, bl in enumerate(blocks):
            i = 0
            while i < len(bl):
                room = int((h - used) // p)
                take = min(room, len(bl) - i)
                # orphan/widow: never leave 1 line of a paragraph alone at a column edge
                if take < len(bl) - i and (take == 1 or len(bl) - i - take == 1) and len(bl) > 2:
                    take = max(0, take - 1)
                if take <= 0 or (take < len(bl) - i and len(cols) >= ncol):
                    if len(cols) >= ncol:
                        rest = sum(len(b) for b in blocks[bi:]) - i
                        self.cv.warn("overflow", f"{rest} lines did not fit the text columns")
                        return self._emit(x, y, w, cols, gap, role, p, space, **ov)
                    cols.append([])
                    used = 0
                    continue
                cols[-1].append((bl[i:i + take], i == 0))
                used += take * p
                i += take
                if i < len(bl):
                    if len(cols) >= ncol:
                        self.cv.warn("overflow", f"text overflows the last column")
                        return self._emit(x, y, w, cols, gap, role, p, space, **ov)
                    cols.append([])
                    used = 0
            used += space
        return self._emit(x, y, w, cols, gap, role, p, space, **ov)

    def _emit(self, x, y, w, cols, gap, role, p, space, **ov):
        hmax = 0
        for ci, col in enumerate(cols):
            cy = y
            for k, (ls, starts) in enumerate(col):
                if k and starts:
                    cy += space
                self.cv.text(x + ci * (w + gap), cy, w, len(ls) * p + 4, "\n".join(ls), role, fit=False, **ov)
                cy += len(ls) * p
            hmax = max(hmax, cy - y)
        return hmax

    def headline(self, x, y, w, text, role="title", highlight=None, max_h=None, fill=False, **kw):
        r = self.cv.headline(x, y, w, max_h or (self.bot - y), text, role=role, highlight=highlight, fill=fill, **kw)
        return r["height"]

    def rule(self, x, y, w, kind=None, color=None):
        kind = kind or self.ds["graphic"]["rules"]
        C = self.C
        if kind == "double":
            self.cv.rect(x, y, w, 1.4, fill=color or C["ink"], name="rule")
            self.cv.rect(x, y + 4, w, 1.4, fill=color or C["ink"], name="rule")
        elif kind == "heavy":
            self.cv.rect(x, y - 1, w, 3, fill=color or C["ink"], name="rule")
        elif kind == "bars":
            self.cv.rect(x, y - 3, w, 8, fill=color or C["ink"], name="rule")
        else:
            self.cv.rect(x, y, w, 1.4, fill=color or C["rule"], name="rule")

    def label(self, x, y, w, text, role="label", **ov):
        self.cv.text(x, y, w, self.pitch(role) + 6, text, role, fit=False, max_lines=1, **ov)
        return self.pitch(role)

    def figure_no(self):
        self.pub["_fig"] = self.pub.get("_fig", 0) + 1
        return self.pub["_fig"]

    def caption_h(self, w, text, no=None):
        h = self.u + (self.snap(self.pitch("figno") + self.u * 0.5) if no is not None else 0)
        return h + (len(self.lines(text, "caption", w)) * self.pitch("caption") if text else 0)

    def caption(self, x, y, w, text, no=None):
        cy = y
        self.rule(x, cy, w, "hairline")
        cy += self.u
        if no is not None:
            tag = ("PLATE " if self.arch == "industrial-documentation" else "FIG. ") + f"{no:02d}"
            cy += self.label(x, cy, w, tag, "figno") + self.u * 0.5
        if text:
            cy += self.para(x, cy, w, text, "caption")
        return cy - y

    # ---------------------------------------------------------------- furniture
    def furniture(self, section=None, facts=None):
        C, u = self.C, self.u
        x, w = self.span(0, 12)
        y = self.head_y
        run = self.pub.get("running", "")
        self.cv.text(x, y - 2 * u, w * 0.6, 2 * u, run, "running", fit=False, max_lines=1)
        if section:
            self.cv.text(x + w * 0.4, y - 2 * u, w * 0.6, 2 * u, section, "running", fit=False, max_lines=1, align="right")
        self.rule(x, y - u * 0.5, w, "heavy" if self.ds["graphic"]["rules"] in ("heavy", "bars") else "hairline")
        if self.arch == "industrial-documentation":
            code = f"{self.pub.get('code', 'DOC')}-{self.index:02d}"
            self.cv.text(x, self.H - self.G["bottom"] + u, w, 2 * u, code, "folio", fit=False, max_lines=1, align="right")
            self.cv.text(x, self.H - self.G["bottom"] + u, w * 0.2, 2 * u, f"{self.index:02d} / {self.total:02d}", "folio",
                         fit=False, max_lines=1)
        else:
            self.cv.text(x, self.H - self.G["bottom"] + u, w * 0.2, 2 * u, f"{self.index:02d}", "folio", fit=False, max_lines=1)
        if facts:
            ind = self.arch == "industrial-documentation"
            self.cv.text(x + w * 0.25, self.H - self.G["bottom"] + u, w * (0.5 if ind else 0.75),
                         2 * u, "Evidence  " + "  ".join(facts), "folio", fit=False, max_lines=1,
                         align="left" if ind else "right")


# ==================================================================================== page kinds
def k_cover(P, s):
    style = s.get("style") or COVERS.get(P.arch, "masthead")
    C, u = P.C, P.u
    if style == "masthead":
        x, w = P.span(0, 12)
        y = P.head_y
        P.rule(x, y, w, "double")
        y += 2 * u
        P.label(x, y, w * 0.5, s.get("masthead", "Case study"), "label")
        P.cv.text(x + w * 0.5, y, w * 0.5, 2 * u, s.get("issue", ""), "label", fit=False, max_lines=1, align="right",
                  color=C["muted"])
        y += 2 * u
        P.rule(x, y, w, "hairline")
        tx, tw = P.span(0, 12 if P.portrait else 8)
        ty = P.snap(y + 5 * u)
        sx, sw = P.span(0, 10 if P.portrait else 6)
        sh = len(P.lines(s.get("standfirst", ""), "deck", sw)) * P.pitch("deck")
        meta_top = P.bot - 4 * u
        contents_h = 0
        if P.portrait and s.get("contents"):
            rows_ = math.ceil(len(s["contents"]) / 2)
            contents_h = 3 * u + rows_ * 4 * u + 2 * u
            meta_top -= contents_h
        room = meta_top - 3 * u - sh - 3 * u - ty      # title gets what the standfirst leaves
        h = P.headline(tx, ty, tw, s["title"], "display", s.get("highlight"), max_h=min(P.H * 0.5, room), fill=True, grow=1.25)
        P.para(sx, max(P.snap(ty + h + 3 * u), P.snap(meta_top - 3 * u - sh)), sw, s.get("standfirst", ""), "deck")
        if s.get("contents") and P.portrait:
            cy = P.snap(meta_top + u)
            P.label(P.span(0, 6)[0], cy, P.span(0, 6)[1], s.get("contents_label", "In this case study"), "label")
            cy += 3 * u
            for k, (no, title) in enumerate(s["contents"]):
                c, r = divmod(k, math.ceil(len(s["contents"]) / 2))
                cx, cw = P.span(6 * c, 6)
                yy = cy + r * 4 * u
                P.rule(cx, yy, cw - P.g, "hairline")
                P.cv.text(cx, yy + u, 2.2 * u, 2 * u, f"{no:02d}", "figno", fit=False, max_lines=1)
                P.para(cx + 2.6 * u, yy + u, cw - P.g - 2.6 * u, title, "body")
        elif s.get("contents"):
            cx, cw = P.span(9, 3)
            cy = P.snap(P.top + 4 * u)
            P.label(cx, cy, cw, s.get("contents_label", "In this case study"), "label")
            cy += 3 * u
            for no, title in s["contents"]:
                P.rule(cx, cy, cw, "hairline")
                cy += u
                P.cv.text(cx, cy, 2.2 * u, 2 * u, f"{no:02d}", "figno", fit=False, max_lines=1)
                cy = P.snap(cy + P.para(cx + 2.6 * u, cy, cw - 2.6 * u, title, "body") + u)
        mx, mw = P.span(0, 12)
        my = P.bot - 2 * u
        P.rule(mx, my - u, mw, "hairline")
        _meta_row(P, my, s.get("meta", []))
    elif style == "plate":
        x, w = P.span(0, 12)
        y = P.head_y - u
        _meta_row(P, y, s.get("meta", []), label_first=True)
        P.rule(x, y + 4 * u, w, "heavy", color=C["accent"])
        if s.get("motif"):
            fx, fw = P.span(6, 6)
            fy = P.snap(y + 7 * u)
            draw_figure(P.cv, (fx, fy, fw, P.H * 0.36), s["motif"])
        tx, tw = P.span(0, 12)
        size_h = P.H * 0.3
        # measure the lockup first, then set it so its last line sits on the bottom margin
        h = P.cv.headline(tx, 0, tw, size_h, s["title"], role="display", highlight=s.get("highlight"), fill=True)
        _drop_last_headline(P)
        ty = P.bot - h["height"]
        P.cv.headline(tx, ty, tw, size_h, s["title"], role="display", highlight=s.get("highlight"), fill=True)
        sx, sw = P.span(0, 5)
        sh = len(P.lines(s.get("standfirst", ""), "deck", sw)) * P.pitch("deck")
        P.para(sx, P.snap(ty - sh - 3 * u) , sw, s.get("standfirst", ""), "deck")
        if s.get("kicker"):
            P.label(sx, P.snap(ty - sh - 3 * u) - 3 * u, sw, s["kicker"], "label")
    else:  # schematic
        tx, tw = P.span(0, 7)
        ty = P.snap(P.top + 2 * u)
        if s.get("kicker"):
            P.label(tx, ty, tw, s["kicker"], "label")
            ty += 3 * u
        h = P.headline(tx, ty, tw, s["title"], "display", s.get("highlight"), max_h=P.H * 0.36, fill=True)
        ty = P.snap(ty + h + 2 * u)
        sx, sw = P.span(0, 5)
        P.para(sx, ty, sw, s.get("standfirst", ""), "deck")
        if s.get("motif"):
            fx, fw = P.span(6, 6)
            draw_figure(P.cv, (fx, P.snap(P.H * 0.42), fw, P.bot - 4 * u - P.H * 0.42), s["motif"])
        _meta_row(P, P.bot - 2 * u, s.get("meta", []))


def _drop_last_headline(P):
    """Remove the ops of a measuring pass (headline + its highlight shapes) and its report rows."""
    ops = P.cv.scene.ops
    while ops and ops[-1].get("name") in ("headline", "highlight"):
        ops.pop()
    while P.cv.report and P.cv.report[-1].get("name") == "headline" and P.cv.report[-1].get("slide") == P.index:
        P.cv.report.pop()
        break


def _meta_row(P, y, meta, label_first=False):
    if not meta:
        return
    n = len(meta)
    per = 12 // n
    for i, (k, v) in enumerate(meta):
        x, w = P.span(i * per, per)
        P.label(x, y, w - P.g, k, "label")
        P.cv.text(x, y + 1.5 * P.u, w - P.g, 3 * P.u, v, "meta", fit=False, max_lines=2, color=P.C["text"])


def k_opener(P, s):
    """Section opener: an oversized section number as the page's one graphic event, the title set
    against it on the same top line, the introduction hanging below the title."""
    u = P.u
    nx, nw = P.span(0, 5)
    tx, tw = P.span(5, 7)
    ty = P.snap(P.top + 2 * u)
    no = str(s.get("number", ""))
    st = P.st("number")
    if P.portrait:
        size = P.H * 0.24
        lh = 0.9
        P.cv.text(nx - size * 0.03, ty - size * 0.12, P.span(0, 8)[1], size * lh + 4, no, "number", fit=False, max_lines=1,
                  size=size, lh=lh)
        tx, tw = P.span(0, 11)
        y = P.snap(ty + size * 0.92 + 2 * u)
        h = P.headline(tx, y, tw, s["title"], "statement", s.get("highlight"), max_h=P.H * 0.3)
        y = P.snap(y + h + 3 * u)
        bx, bw = P.span(0, 9)
        P.flow(bx, y, bw, P.bot - y, s.get("body", []), "lead")
        return
    size = min(P.H * 0.5, nw / max(0.6, textfit.text_width(no, st["font"], 100, st["tracking"]) / 100))
    h = P.headline(tx, ty, tw, s["title"], "statement", s.get("highlight"), max_h=P.H * 0.4)
    # align the numeral's cap top with the title's cap top (baseline = top + pitch - 0.22 size)
    tst = P.st("statement")
    title_cap_top = ty + tst["size"] * tst["lh"] - 0.22 * tst["size"] - textfit.cap_height(tst["font"]) * tst["size"]
    lh = 0.9
    box_y = title_cap_top - (size * lh - 0.22 * size - textfit.cap_height(st["font"]) * size)
    P.cv.text(nx - size * 0.03, box_y, nw + size * 0.1, size * lh + 4, no, "number", fit=False, max_lines=1, size=size, lh=lh)
    y = P.snap(ty + h + 3 * u)
    bx, bw = P.span(5, 6)
    P.flow(bx, y, bw, P.bot - y, s.get("body", []), "lead")


def _title_block(P, s, cols=8, start=0):
    u = P.u
    x, w = P.span(start, cols)
    y = P.top
    if s.get("kicker"):
        y = P.snap(y + P.label(x, y, w, s["kicker"], "label") + u)
    h = P.headline(x, y, w, s["title"], "title", s.get("highlight"), max_h=P.H * 0.3)
    y = P.snap(y + h + 1.5 * u)
    if s.get("deck"):
        dx, dw = P.span(start, min(cols, 7))
        y = P.snap(y + P.para(dx, y, dw, s["deck"], "deck") + 2 * u)
    return y


def k_essay(P, s):
    u = P.u
    y = _title_block(P, s)
    words = sum(len(p.split()) for p in s.get("body", []))
    aside = s.get("aside")
    if words > 140:
        bx, bw = P.span(0, 4)
        P.flow(bx, y, bw, P.bot - y, s["body"], "body", ncol=2)
    else:
        bx, bw = P.span(0, 6)
        P.flow(bx, y, bw, P.bot - y, s["body"], "body", ncol=1)
    if aside:
        _aside(P, aside, P.span(9, 3), y)


def _aside(P, aside, span, y):
    ax, aw = span
    u = P.u
    if aside.get("type") == "pullquote":
        P.rule(ax, y, aw, "heavy" if P.arch == "industrial-documentation" else "hairline", color=P.C["accent"])
        y += 2 * u
        h = P.para(ax, y, aw, aside["text"], "pullquote")
        if aside.get("source"):
            P.label(ax, y + h + u, aw, aside["source"], "figno")
    else:
        P.label(ax, y, aw, aside.get("label", "Notes"), "label")
        y += 3 * u
        for i, it in enumerate(aside.get("items", []), 1):
            P.rule(ax, y, aw, "hairline")
            y += u
            P.cv.text(ax, y, 2 * u, 2 * u, f"{i}", "figno", fit=False, max_lines=1)
            y = P.snap(y + P.para(ax + 2 * u, y, aw - 2 * u, it, "small") + u)


def k_figure(P, s):
    u = P.u
    fig = dict(s["figure"])
    kind = fig.get("type")
    if P.portrait and kind == "process":
        fig["per_row"] = 2
    wide = s.get("figure_layout") or ("wide" if kind in ("process", "timeline", "table", "chart") or
                                     (kind == "diagram" and fig.get("cols", 2) >= 3) else "side")
    no = P.figure_no()
    if P.portrait:
        y = _title_block(P, s, cols=12)
        notes = s.get("notes", [])
        cw_ = P.span(0, 10)[1]
        cap_h = P.snap(P.caption_h(cw_, s.get("caption"), no)) if s.get("caption") else 0
        half = P.span(0, 6)[1]
        notes_h = 0
        if notes:
            per = [P.u + len(P.lines(n, "small", half - 3 * P.u)) * P.pitch("small") + P.u for n in notes]
            notes_h = P.snap(max(sum(per[0::2]), sum(per[1::2])) + 2 * P.u)
        fh = P.bot - y - cap_h - notes_h - 3 * u
        draw_figure(P.cv, (P.span(0, 12)[0], y, P.span(0, 12)[1], fh), fig)
        ny = P.snap(y + fh + 2 * u)
        for i, it in enumerate(notes, 1):
            c = (i - 1) % 2
            nx = P.span(6 * c, 6)[0]
            P.rule(nx, ny, half - P.g, "hairline")
            P.cv.text(nx, ny + u, 2 * u, 2 * u, f"{i}", "figno", fit=False, max_lines=1)
            h_ = P.para(nx + 2 * u, ny + u, half - P.g - 2 * u, it, "small") + 2 * u
            if c == 1 or i == len(notes):
                ny = P.snap(ny + h_)
        if s.get("caption"):
            P.caption(P.span(0, 1)[0], P.bot - cap_h - u, cw_, s["caption"], no)
        return
    if wide == "wide":
        y = _title_block(P, s, cols=8)
        notes = s.get("notes", [])
        cap_w_cols = 3 if notes else 0
        fx, fw = P.span(0, 12 - cap_w_cols) if notes else P.span(0, 12)
        cw_ = P.span(0, 7)[1]
        cap_h = P.snap(P.caption_h(cw_, s.get("caption"), no)) if s.get("caption") else 0
        fh = P.bot - y - cap_h - 3 * u
        draw_figure(P.cv, (fx, y, fw, fh), fig)
        if s.get("caption"):
            P.caption(P.span(0, 1)[0], P.bot - cap_h - u, cw_, s["caption"], no)
        if notes:
            _aside(P, {"type": "notes", "label": s.get("notes_label", "Read it like this"), "items": notes}, P.span(9, 3), y)
    else:
        lx, lw = P.span(0, 4)
        y = P.top
        if s.get("kicker"):
            y = P.snap(y + P.label(lx, y, lw, s["kicker"], "label") + u)
        h = P.headline(lx, y, lw, s["title"], "title", s.get("highlight"), max_h=P.H * 0.38)
        y = P.snap(y + h + 1.5 * u)
        if s.get("deck"):
            y = P.snap(y + P.para(lx, y, lw, s["deck"], "body") + 2 * u)
        if s.get("notes"):
            for i, it in enumerate(s["notes"], 1):
                P.rule(lx, y, lw, "hairline")
                y += u
                P.cv.text(lx, y, 2 * u, 2 * u, f"{i}", "figno", fit=False, max_lines=1)
                y = P.snap(y + P.para(lx + 2 * u, y, lw - 2 * u, it, "small") + u)
        fx, fw = P.span(5, 7)
        cw_ = fw * 0.8
        cap_h = P.snap(P.caption_h(cw_, s.get("caption"), no)) if s.get("caption") else 0
        draw_figure(P.cv, (fx, P.top, fw, P.bot - P.top - cap_h - 3 * u), fig)
        if s.get("caption"):
            P.caption(fx, P.bot - cap_h - u, cw_, s["caption"], no)


def k_compare(P, s):
    u = P.u
    y = _title_block(P, s, cols=9)
    cols = s["columns"]
    n = len(cols)
    per = 12 // n
    for i, c in enumerate(cols):
        x, w = P.span(i * per, per)
        w -= 0 if i == n - 1 else 0
        cy = y
        emph = c.get("emphasis")
        if emph:
            iw = w - 3 * u
            need = 2.5 * u + len(P.lines(c.get("title", ""), "h3", iw)) * P.pitch("h3") + 1.5 * u + \
                sum(u + len(P.lines(pt, "body", iw)) * P.pitch("body") + u for pt in c.get("points", []))
            P.cv.rect(x, cy - 1.5 * u, w, need + 2.5 * u, fill=P.C["ink"], name="panel")
            x, w = x + 1.5 * u, w - 3 * u
        col_text = P.C["bg"] if emph else P.C["text"]
        P.label(x, cy, w, c.get("label", ""), "label", color=P.C["accent"] if emph else None)
        cy += 2.5 * u
        cy += P.para(x, cy, w, c.get("title", ""), "h3", color=col_text) + 1.5 * u
        for pt in c.get("points", []):
            P.rule(x, cy, w, "hairline", color=P.C["muted"] if emph else None)
            cy += u
            cy += P.para(x, cy, w, pt, "body", color=col_text) + u


def k_findings(P, s):
    u = P.u
    y = _title_block(P, s, cols=9)
    items = s["items"]
    n = len(items)
    per_row = s.get("per_row") or (3 if n in (3, 6) else 2 if n in (2, 4) else 3)
    if P.portrait:
        per_row = min(per_row, 2)
    per = 12 // per_row
    rows = math.ceil(n / per_row)
    # measure each row, then hang rows from the title at a steady gap; leftover space stays below
    def item_h(it, w):
        h = 1.5 * u + (P.pitch("stat") + u if it.get("value") else 2 * u)
        h += len(P.lines(it["title"], "h3", w - P.g)) * P.pitch("h3") + 0.5 * u
        if it.get("text"):
            h += len(P.lines(it["text"], "body", w - P.g)) * P.pitch("body")
        return h
    widths = P.span(0, per)[1]
    row_h = [max(item_h(it, widths) for it in items[r * per_row:(r + 1) * per_row]) for r in range(rows)]
    spare = P.bot - y - sum(row_h)
    gap = min(5 * u, max(1.5 * u, spare / max(1, rows)))
    if spare < gap * (rows - 1):
        P.cv.warn("overflow", f"findings need {round(-spare + gap * (rows - 1))}px more: shorten the deck or item text")
    cy0 = y
    for r in range(rows):
        for c, it in enumerate(items[r * per_row:(r + 1) * per_row]):
            x, w = P.span(c * per, per)
            cy = P.snap(cy0)
            P.rule(x, cy, w - P.g, "heavy" if it.get("emphasis") else None,
                   color=P.C["accent"] if it.get("emphasis") else None)
            cy += u * 1.5
            if it.get("value"):
                P.cv.text(x, cy, w, P.pitch("stat") + 4, it["value"], "stat", fit=False, max_lines=1,
                          color=P.C["accent_text"] if it.get("emphasis") else None)
                cy = P.snap(cy + P.pitch("stat") + u)
            else:
                P.label(x, cy, w, it.get("label", f"{r * per_row + c + 1:02d}"), "figno")
                cy += 2 * u
            cy = P.snap(cy + P.para(x, cy, w - P.g, it["title"], "h3") + u * 0.5)
            if it.get("text"):
                P.para(x, cy, w - P.g, it["text"], "body")
        cy0 = P.snap(cy0 + row_h[r] + gap)


def k_closing(P, s):
    u = P.u
    x, w = P.span(0, 10)
    y = P.snap(P.top + 4 * u)
    if s.get("kicker"):
        y += P.label(x, y, w, s["kicker"], "label") + 2 * u
    # one lockup: every line set together by one measured headline
    h = P.headline(x, y, w, s["title"], "display", s.get("highlight"), max_h=P.H * 0.5, fill=True)
    y = P.snap(y + h + 3 * u)
    if s.get("text"):
        P.para(*P.span(0, 7)[:1], y, P.span(0, 7)[1], s["text"], "deck")
    if s.get("colophon"):
        cx, cw = P.span(0, 12)
        cy = P.bot - 5 * u
        P.rule(cx, cy, cw, "hairline")
        P.flow(cx, cy + u, P.span(0, 6)[1], 5 * u, [s["colophon"]], "footnote", ncol=2)


KINDS = {"cover": k_cover, "opener": k_opener, "essay": k_essay, "figure": k_figure, "compare": k_compare,
         "findings": k_findings, "closing": k_closing}


def compose(cv, ds, pub, s, index, total):
    P = Page(cv, ds, pub, index, total)
    kind = s.get("kind")
    if kind not in KINDS:
        raise SystemExit(f"page {index}: unknown kind '{kind}'. Known: {', '.join(KINDS)}")
    KINDS[kind](P, s)
    if kind != "cover":
        P.furniture(s.get("section"), s.get("facts"))
    return P
