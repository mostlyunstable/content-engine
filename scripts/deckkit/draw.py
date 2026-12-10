"""Canvas: composition primitives that record into a Scene (see scene.py).

Every component here was rebuilt against measured crops of the reference decks:
  window card  2.7 px ink frame, 32 px accent title bar, three paper-filled rings, 6 px hard shadow
  sticky note  cream paper, translucent tape set off-centre, darker under-strip 12 px below, tilt,
               contents rotate WITH the paper
  connectors   System A: dashed ink with rounded corners and a small solid head
               System B: hand-drawn accent stroke, rounded corners, open chevron head
"""
import math, random, re
from contextlib import contextmanager
from . import textfit
from .scene import Scene
from . import icons as ICONS

BASE_K = 0.22


def smart(t):
    """Typographic quotes and apostrophes (the references never use straight ones)."""
    if not t:
        return t
    t = re.sub(r"(?<=\w)'(?=\w)", "\u2019", t)          # don't, it's
    t = re.sub(r"(^|[\s(\[{\u201c])'", "\\1\u2018", t)   # opening single
    t = t.replace("'", "\u2019")
    t = re.sub(r'(^|[\s(\[{\u2018])"', "\\1\u201c", t)   # opening double
    t = t.replace('"', "\u201d")
    return t  # baseline = top + L - BASE_K * size (LibreOffice/PowerPoint 'exact' spacing, measured)


class Canvas:
    def __init__(self, theme, report, index, seed=0):
        self.t, self.report, self.index = theme, report, index
        self.scene = Scene()
        self.rng = random.Random(seed * 7919 + index * 31)
        self.C, self.F, self.T = theme["colors"], theme["fonts"], theme["type"]
        self.W, self.H = theme["canvas"].get("w", 1920), theme["canvas"].get("h", 1080)
        self.mx = theme["canvas"]["margin_x"]
        self.L, self.R = self.mx, self.W - self.mx

    # ------------------------------------------------------------------ primitives
    @contextmanager
    def group(self, rot=0, name=None):
        self.scene.begin_group(rot, name)
        try:
            yield
        finally:
            self.scene.end_group()

    def rect(self, x, y, w, h, fill=None, line=None, lw=0, dash=None, alpha=None, rot=0, radius=None, name=None,
             cap="flat", line_alpha=None):
        return self.scene.add({"op": "rect", "x": x, "y": y, "w": w, "h": h, "fill": fill, "line": line, "lw": lw,
                               "dash": dash, "alpha": alpha, "rot": rot, "radius": radius, "name": name, "cap": cap,
                               "line_alpha": line_alpha})

    def oval(self, x, y, w, h, fill=None, line=None, lw=0, name=None):
        return self.scene.add({"op": "ellipse", "x": x, "y": y, "w": w, "h": h, "fill": fill, "line": line, "lw": lw,
                               "name": name})

    def path(self, pts, line=None, lw=3, dash=None, closed=False, fill=None, cap="rnd", name=None):
        return self.scene.add({"op": "path", "pts": [(float(a), float(b)) for a, b in pts], "line": line, "lw": lw,
                               "dash": dash, "closed": closed, "fill": fill, "cap": cap, "name": name})

    def image(self, path, x, y, w, h, mode="cover", focus=(0.5, 0.0), name=None):
        from PIL import Image
        with Image.open(path) as im:
            iw, ih = im.size
        crop = (0, 0, 0, 0)
        if mode == "fit":
            ar = iw / ih
            if ar > w / h:
                nh = w / ar
                y, h = y + (h - nh) / 2, nh
            else:
                nw = h * ar
                x, w = x + (w - nw) / 2, nw
        else:
            ar_box, ar_img = w / h, iw / ih
            if ar_img > ar_box:
                ex = 1 - ar_box / ar_img
                crop = (ex * focus[0], 0, ex * (1 - focus[0]), 0)
            else:
                ex = 1 - ar_img / ar_box
                crop = (0, ex * focus[1], 0, ex * (1 - focus[1]))
        self.scene.add({"op": "image", "path": path, "x": x, "y": y, "w": w, "h": h, "crop": crop, "name": name})
        return (x, y, w, h)

    # ------------------------------------------------------------------ type
    def style(self, role, **ov):
        fk, size, lh, tr, upper, ck = self.T[role]
        font = self.F.get(fk, fk)
        st = {"font": font, "size": size, "lh": lh, "tracking": tr, "upper": upper,
              "color": self.C.get(ck, ck) if ck else self.C["text"],
              "italic": bool(fk == "hand" and self.t.get("hand_italic")), "align": "left", "valign": "top"}
        for k, v in ov.items():
            if v is not None:
                st[k] = v
        return st

    def text(self, x, y, w, h, content, role="body", fit=True, max_lines=None, runs=None, name=None,
             min_scale=0.78, **ov):
        """Set a text block; returns the height it uses. `content` may contain '\\n' hard breaks.
        runs: [[(text, overrides), ...], ...] paragraphs with mixed styling (each paragraph one line)."""
        st = self.style(role, **ov)
        size, lh, tr, it = st["size"], st["lh"], st["tracking"], st["italic"]
        if role != "code":
            content = smart(content)
            if runs is not None:
                runs = [[(smart(t), o) for t, o in p] for p in runs]
        if runs is None:
            raw = (content or "")
            raw = raw.upper() if st["upper"] else raw
            r = textfit.fit(raw, st["font"], size, w, h if fit else None, size * min_scale, lh, tr, it, max_lines)
            size, lines, used, fits = r["size"], r["lines"], r["height"], r["fits"]
            paras = [[(p, {})] for p in raw.split("\n")]
            line_runs = [[(l, {})] for l in lines]
        else:
            runs = [[((s.upper() if st["upper"] else s), o) for s, o in para] for para in runs]
            plain = "\n".join("".join(s for s, _ in p) for p in runs)
            r = textfit.fit(plain, st["font"], size, w, h if fit else None, size * min_scale, lh, tr, it, max_lines)
            size, used, fits = r["size"], r["height"], r["fits"]
            paras = runs
            line_runs = runs if len(r["lines"]) == len(runs) else [[(l, runs[0][0][1] if runs and runs[0] else {})] for l in r["lines"]]
        n = len(line_runs)
        used = n * size * lh
        box_h = used if st["valign"] == "top" else max(h, used)
        base = {"font": st["font"], "color": st["color"], "tracking": tr, "italic": it}
        self.scene.add({"op": "text", "x": x, "y": y, "w": w, "h": box_h, "size": size, "lh": lh,
                        "align": st["align"], "valign": st["valign"], "paras": paras, "lines": line_runs,
                        "base": base, "name": name or role, "rot": ov.get("rot", 0)})
        self.report.append({"slide": self.index, "name": name or role, "role": role, "font": st["font"],
                            "size_px": round(size, 1), "requested_px": round(st["size"], 1),
                            "box": [round(x), round(y), round(w), round(h)], "used_h": round(used, 1),
                            "lines": n, "fits": bool(fits), "text": (content or "".join(s for p in (runs or []) for s, _ in p))[:80]})
        return used

    def measure(self, content, w, role="body", **ov):
        st = self.style(role, **ov)
        raw = content.upper() if st["upper"] else content
        r = textfit.fit(raw, st["font"], st["size"], w, None, st["size"], st["lh"], st["tracking"], st["italic"])
        return r["height"]

    def width_of(self, s, role="body", **ov):
        st = self.style(role, **ov)
        s = s.upper() if st["upper"] else s
        return textfit.text_width(s, st["font"], st["size"], st["tracking"], st["italic"])

    def warn(self, kind, msg):
        self.report.append({"slide": self.index, "name": kind, "role": "warning", "font": "", "size_px": 0,
                            "requested_px": 0, "box": [0, 0, 0, 0], "used_h": 0, "lines": 0, "fits": True, "text": msg})

    # ------------------------------------------------------------------ headlines
    def headline(self, x, y, w, h, text, role="h2", highlight=None, style=None, align="left", color=None,
                 fill=False, max_lines=5, size=None, grow=1.0, block_tail=0.40):
        """Display headline. Lines break on meaning (explicit '\\n' wins, else balanced), the size is the
        system's role size (fill=True: as large as the box allows), and one phrase may be highlighted:
        block (marker behind), color, italic, ellipse (hand loop), underline."""
        st = self.style(role, align=align)
        if color:
            st["color"] = color
        text, highlight = smart(text), smart(highlight)
        txt = text.upper() if st["upper"] else text
        font, tr, lh = st["font"], st["tracking"], st["lh"]
        if fill:
            # fit within the box, never larger than the role size x grow (references cap at role size)
            size, lines = textfit.fill_lines(txt, font, (size or st["size"]) * grow, w, h, lh, tr, max_lines)
        else:
            size = size or st["size"]
            req_size = size
            while True:
                lines = textfit.balance(txt, font, size, w, tr)
                ok_w = all(textfit.text_width(l, font, size, tr) <= w * textfit.SAFETY for l in lines)
                if (ok_w and len(lines) * size * lh <= h + 1) or size <= st["size"] * 0.6:
                    break
                size *= 0.97
        req_size = None if fill else (size if size else None)
        style = style or self.t["highlight"]
        hl = (highlight.upper() if (highlight and st["upper"]) else highlight)
        if hl and not any(c.isalnum() for c in hl) and style in ("block", "ellipse", "underline"):
            style = "color"
        L = size * lh
        spans = {}
        if hl and style != "none":
            joined = " ".join(lines)
            j = joined.find(hl.replace("\n", " "))
            if j < 0:
                self.warn("highlight", f"highlight '{highlight}' not found in '{text[:40]}'")
            else:
                a, b, off = j, j + len(hl), 0
                for i, line in enumerate(lines):
                    lo, hi = max(a, off), min(b, off + len(line))
                    if lo < hi:
                        spans[i] = (lo - off, hi - off)
                    off += len(line) + 1
        runs, boxes, line_w = [], [], {}
        ital = style == "italic"
        # true italics: a separate italic family when the system has one, else the family's italic face
        ifam = self.F.get("display_italic") if st["font"] == self.F.get("display") else None
        ifam = ifam if (ifam and ifam != font) else None
        mfont = ifam or font
        mital = ital and not ifam
        for i, line in enumerate(lines):
            if i in spans:
                j0, j1 = spans[i]
                pre, mid, post = line[:j0], line[j0:j1], line[j1:]
                wpre = textfit.text_width(pre, font, size, tr) + (tr * size if pre else 0)
                wmid = textfit.text_width(mid.rstrip(), mfont if ital else font, size, tr, italic=mital)
                lw_ = textfit.text_width(line, font, size, tr)
                line_w[i] = lw_ - textfit.text_width(mid, font, size, tr) + textfit.text_width(mid, mfont if ital else font, size, tr, italic=mital)
                lx = x if align == "left" else (x + w - lw_ if align == "right" else x + (w - lw_) / 2)
                boxes.append((lx + wpre, y + i * L, wmid, L))
                ov = {"color": self.C["accent_display"]} if style == "color" else \
                     ({"color": self.C["accent_display"], "font": ifam} if ifam else {"color": self.C["accent_display"], "italic": True}) if ital else \
                     {"color": self.C["on_accent"]} if style == "block" else {}
                runs.append([(s, o) for s, o in ((pre, {}), (mid, ov), (post, {})) if s])
            else:
                runs.append([(line, {})])
        if style == "block" and boxes:
            # marker geometry measured on the references: covers/closers sit low with a long tail,
            # in-slide headlines wrap the word evenly
            cap = textfit.cap_height(font) * size
            hero = role == "hero"
            # covers drop the marker into the next line; closers stop it above the next line
            a_top, a_bot, pl, pr = ((0.02, 0.32 if block_tail > 0.2 else 0.10, 0.07, block_tail) if hero
                                    else (-0.19, 0.16, 0.06, 0.14))
            last_top = y + (len(lines) - 1) * L
            for (bx, by, bw, bh) in boxes:
                b = by + L - BASE_K * size
                ab, r = a_bot, pr
                if hero and by >= last_top - 1:
                    # nothing below to drop into (one-line covers, last-line highlights): stay snug
                    ab, r = min(a_bot, 0.10), min(pr, 0.14)
                self.rect(bx - pl * size, b - cap + a_top * size, bw + (pl + r) * size,
                          cap - a_top * size + ab * size, fill=self.C["accent"], name="highlight")
        widest = max(line_w.get(i, textfit.text_width(l, font, size, tr)) for i, l in enumerate(lines)) * (1.06 if ital else 1)
        self.scene.add({"op": "text", "x": x, "y": y, "w": max(w, widest / textfit.SAFETY + 8) if align == "left" else w,
                        "h": len(lines) * L, "size": size, "lh": lh, "align": align, "valign": "top",
                        "paras": runs, "lines": runs, "base": {"font": font, "color": st["color"], "tracking": tr,
                                                               "italic": False}, "name": "headline"})
        self.report.append({"slide": self.index, "name": "headline", "role": role, "font": font,
                            "size_px": round(size, 1), "requested_px": round(size if fill else (req_size or st["size"]), 1),
                            "box": [round(x), round(y), round(w), round(h)], "used_h": round(len(lines) * L, 1),
                            "lines": len(lines), "fits": len(lines) * L <= h + 2, "text": text[:80]})
        for (bx, by, bw, bh) in boxes:
            if style == "ellipse":
                # measured on the references: the loop hangs low, around the word's lower body
                b = by + L - BASE_K * size
                cap = textfit.cap_height(font) * size
                loose = block_tail > 0.2  # cover: loose loop with a tail; closer: snug
                top = b - cap + (0.11 if loose else 0.05) * size
                bot = b + (0.29 if loose else 0.08) * size
                self.scribble_ellipse(bx - 0.06 * size, top, bw + (0.32 if loose else 0.10) * size, bot - top,
                                      lw=max(3.8, size * 0.0135))
            elif style == "underline":
                self.rect(bx, by + L - BASE_K * size + size * 0.08, bw, max(6, size * 0.07), fill=self.C["accent"])
        return {"height": len(lines) * L, "size": size, "lines": lines, "boxes": boxes,
                "baseline0": y + L - BASE_K * size}

    # ------------------------------------------------------------------ strokes
    def wobble(self, pts, amp=1.4, step=22):
        out = []
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            d = math.hypot(x1 - x0, y1 - y0) or 1
            n = max(2, int(d / step))
            nx, ny = -(y1 - y0) / d, (x1 - x0) / d
            for k in range(n):
                t = k / n
                j = self.rng.uniform(-amp, amp) if k else 0
                out.append((x0 + (x1 - x0) * t + nx * j, y0 + (y1 - y0) * t + ny * j))
        out.append(pts[-1])
        return out

    @staticmethod
    def round_corners(pts, r=22):
        if len(pts) < 3:
            return pts
        out = [pts[0]]
        for a, b, c in zip(pts, pts[1:], pts[2:]):
            d1, d2 = math.dist(a, b), math.dist(b, c)
            rr = min(r, d1 / 2, d2 / 2)
            if rr < 2:
                out.append(b)
                continue
            p1 = (b[0] - (b[0] - a[0]) * rr / d1, b[1] - (b[1] - a[1]) * rr / d1)
            p2 = (b[0] + (c[0] - b[0]) * rr / d2, b[1] + (c[1] - b[1]) * rr / d2)
            for k in range(9):
                t = k / 8
                out.append(((1 - t) ** 2 * p1[0] + 2 * (1 - t) * t * b[0] + t ** 2 * p2[0],
                            (1 - t) ** 2 * p1[1] + 2 * (1 - t) * t * b[1] + t ** 2 * p2[1]))
        out.append(pts[-1])
        return out

    def tri_head(self, tip, ang, col, size=15):
        p1 = (tip[0] - size * math.cos(ang) + size * 0.5 * math.sin(ang), tip[1] - size * math.sin(ang) - size * 0.5 * math.cos(ang))
        p2 = (tip[0] - size * math.cos(ang) - size * 0.5 * math.sin(ang), tip[1] - size * math.sin(ang) + size * 0.5 * math.cos(ang))
        self.path([tip, p1, p2], None, 0, closed=True, fill=col, name="arrowhead")

    def chevron(self, tip, ang, col, lw, size=16):
        a1, a2 = ang + math.radians(148), ang - math.radians(148)
        self.path([(tip[0] + size * math.cos(a1), tip[1] + size * math.sin(a1)), tip,
                   (tip[0] + size * math.cos(a2), tip[1] + size * math.sin(a2))], col, lw, name="arrowhead")

    def connector(self, pts, label=None, style=None, color=None, label_at=None, faint=False):
        """Arrow along a polyline ending at pts[-1] (the tip)."""
        style = style or self.t["connector"]
        C = self.C
        ang = math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0])
        if style == "dashed":
            col = color or (C["muted"] if self.t["id"] == "noir-terminal" else C["ink"])
            head = C["accent"] if self.t["id"] == "noir-terminal" else col
            body = list(pts[:-1]) + [(pts[-1][0] - 12 * math.cos(ang), pts[-1][1] - 12 * math.sin(ang))]
            self.path(self.round_corners(body, 26), col, 3.2, dash="dash", cap="flat", name="connector")
            self.tri_head(pts[-1], ang, head, 15)
        elif style == "hairline":
            col = color or C["ink"]
            body = list(pts[:-1]) + [(pts[-1][0] - 9 * math.cos(ang), pts[-1][1] - 9 * math.sin(ang))]
            self.path(body, col, 1.8, cap="flat", name="connector")
            self.tri_head(pts[-1], ang, col, 11)
        elif style in ("hand", "hand-ink"):
            col = color or (C["accent"] if style == "hand" else C["ink"])
            lw = 4.4 if style == "hand" else 3
            self.path(self.wobble(self.round_corners(pts, 30)), col, lw, name="connector")
            self.chevron(pts[-1], ang, col, lw, 17)
        else:
            col = color or C["ink"]
            body = list(pts[:-1]) + [(pts[-1][0] - 10 * math.cos(ang), pts[-1][1] - 10 * math.sin(ang))]
            self.path(self.round_corners(body, 14), col, 2.4, name="connector")
            self.tri_head(pts[-1], ang, col, 13)
        if label:
            self.edge_label(pts, label, label_at)

    def edge_label(self, pts, label, where=None, side=None, below=False):
        segs = list(zip(pts, pts[1:]))
        i = where if where is not None else max(range(len(segs)), key=lambda k: math.dist(*segs[k]))
        (x0, y0), (x1, y1) = segs[i]
        w = self.width_of(label, "edge") / textfit.SAFETY + 10   # never wraps
        s = self.T["edge"][1]
        lo, hi = self.mx - 40, self.W - self.mx + 40
        if abs(y1 - y0) < 1:
            cx = min(max((x0 + x1) / 2, lo + w / 2), hi - w / 2)
            self.text(cx - w / 2, y0 + 8 if below else y0 - s * 1.75, w, s * 1.3, label, "edge", align="center", fit=False,
                      name="edge-label")
        else:
            cy = (y0 + y1) / 2
            left = side == "left" or x0 + 12 + w > hi
            lx = x0 - 12 - w if left else x0 + 12
            self.text(lx, cy - s * 0.65, w, s * 1.3, label, "edge", fit=False, name="edge-label",
                      align="right" if left else "left")

    def hand_arrow(self, start, end, bend=0.18, color=None, lw=None):
        """Annotation arrow from a note to what it describes (gentle curve, like a pen stroke)."""
        color = color or (self.C["kicker"] if self.t["connector"] == "hand" else self.C["ink"])
        (x0, y0), (x1, y1) = start, end
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        cx, cy = mx - (y1 - y0) * bend, my + (x1 - x0) * bend
        pts = [((1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t ** 2 * x1, (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t ** 2 * y1)
               for t in [k / 30 for k in range(31)]]
        dashed = self.t["connector"] == "dashed"
        lw = lw or (3.2 if dashed else 4.4)
        self.path(pts[:-1], color, lw, dash="dash" if dashed else None, cap="flat" if dashed else "rnd", name="annotation")
        ang = math.atan2(pts[-1][1] - pts[-3][1], pts[-1][0] - pts[-3][0])
        if dashed:
            self.tri_head(pts[-1], ang, color, 14)
        else:
            self.chevron(pts[-1], ang, color, lw, 16)

    def scribble_ellipse(self, x, y, w, h, color=None, lw=4.2):
        color = color or self.C["accent"]
        cx, cy, rx, ry = x + w / 2, y + h / 2, w / 2, h / 2
        start = self.rng.uniform(2.7, 3.1)  # begins at the left, like a pen
        tilt = math.radians(-4)
        pts = []
        for k in range(84):
            a = start + k / 70 * 2 * math.pi
            grow = 1 + 0.035 * math.sin(k / 7) + (0.06 * (k - 70) / 14 if k > 70 else 0)
            ex, ey = rx * grow * math.cos(a), ry * grow * math.sin(a)
            pts.append((cx + ex * math.cos(tilt) - ey * math.sin(tilt), cy + ex * math.sin(tilt) + ey * math.cos(tilt) - k * 0.15))
        self.path(pts, color, lw, name="scribble")

    # ------------------------------------------------------------------ icons
    def icon(self, name, x, y, size=20, color=None, lw=2.2):
        if name and name in ICONS.ICONS:
            ICONS.ICONS[name](self, x, y, size, color or self.C["paper_text"], lw)
            return True
        return False

    # ------------------------------------------------------------------ cards
    def card_text_color(self, emphasis=False):
        k, C = self.t["card"], self.C
        if not emphasis:
            return C["paper_text"]
        return {"window": C["on_dark"], "flat": C["on_dark"], "outline": C["paper_text"], "spec": C["on_dark"],
                "rule": C["paper_text"], "plain": C["paper_text"], "block": C["on_accent"]}.get(k, C["on_accent"])

    def card_label_color(self, emphasis=False):
        k, C = self.t["card"], self.C
        if k == "window":
            return C["accent"] if emphasis else C["paper_text"]
        if k == "flat":
            return C["accent"] if emphasis else C["accent_text"]
        if k in ("outline", "rule", "plain"):
            return C["accent_text"] if emphasis else C["muted"]
        if k == "spec":
            return C["on_dark"] if emphasis else C["accent_text"]
        if k == "block":
            return C["on_accent"] if emphasis else C["muted"]
        return C["on_accent"] if emphasis else C["paper_text"]

    def chrome_top(self):
        return {"window": 32 + 20, "sticky": 30, "flat": 28, "outline": 24, "paper": 26, "spec": 22, "rule": 20,
                "plain": 18, "block": 22}[self.t["card"]]

    def card_height(self, w, label=None, body=None, title=None, hand_role="card_hand"):
        h = self.chrome_top() + 18
        cw = w - 44
        if label:
            h += self.T["label"][1] * 1.25 + 12
        if title:
            h += self.measure(title, cw, "card_title") + 8
        if body:
            h += self.measure(body, cw, hand_role)
        return h + 6

    def card(self, x, y, w, h, label=None, body=None, emphasis=False, title=None, number=None, icon=None,
             tilt=None, hand_role="card_hand", name="card", content_w=None, tape=True):
        kind, C = self.t["card"], self.C
        rot = 0
        if kind in ("sticky", "paper") and self.t.get("tilt"):
            rot = tilt if tilt is not None else self.rng.uniform(-self.t["tilt"], self.t["tilt"])
        lab_col, body_col = self.card_label_color(emphasis), self.card_text_color(emphasis)
        with self.group(rot=rot, name=name):
            if kind == "window":
                self.rect(x + 6, y + 6, w, h, fill=C["shadow"])
                self.rect(x, y, w, h, fill=C["dark"] if emphasis else C["paper"], line=C["ink"], lw=2.7)
                self.rect(x, y, w, 32, fill=C["paper"] if emphasis else C["accent"], line=C["ink"], lw=2.7)
                for k in range(3):
                    self.oval(x + 13 + k * 19, y + 10.5, 11, 11, fill=C["paper"], line=C["ink"], lw=2.2)
            elif kind == "sticky":
                self.rect(x + 3, y + 12, w - 3, h, fill=C["shadow"])
                self.rect(x, y, w, h, fill=C["accent"] if emphasis else C["paper"])
            elif kind == "flat":
                self.rect(x, y, w, h, fill=C["dark"] if emphasis else C["paper"])
                self.rect(x, y, w, 6, fill=C["accent"])
            elif kind == "spec":
                # engineering plate: hairline frame, corner ticks, emphasis filled in ink
                self.rect(x, y, w, h, fill=C["dark"] if emphasis else C["paper"], line=C["ink"], lw=1.6)
                t = 9
                for (px, py, dx, dy) in ((x, y, 1, 1), (x + w, y, -1, 1), (x, y + h, 1, -1), (x + w, y + h, -1, -1)):
                    self.path([(px - 5 * dx, py), (px + t * dx, py)], C["accent"], 3.2, cap="flat", name="tick")
                    self.path([(px, py - 5 * dy), (px, py + t * dy)], C["accent"], 3.2, cap="flat", name="tick")
            elif kind == "rule":
                # no box: a heavy rule on top, the content hangs from it
                self.rect(x, y, w, 4, fill=C["accent"] if emphasis else C["ink"])
            elif kind == "plain":
                self.rect(x, y, w, h, fill=C["accent"] if False else C["paper"])
                self.rect(x, y, w, 1.5, fill=C["rule"])
            elif kind == "block":
                self.rect(x, y, w, h, fill=C["accent"] if emphasis else C["paper"])
            elif kind == "outline":
                self.rect(x, y, w, h, fill=C["paper"], line=C["accent"] if emphasis else C["rule"], lw=2)
                if emphasis:
                    self.rect(x, y, 4, h, fill=C["accent"])
            else:  # paper
                self.rect(x + 2, y + 6, w, h, fill=C["shadow"])
                self.rect(x, y, w, h, fill=C["accent"] if emphasis else C["paper"], line=C["ink"], lw=1.4)
            pad = 0 if kind == "rule" else 22
            cx, cw = x + pad, (content_w or w) - 2 * pad
            cur = y + self.chrome_top()
            if label or number is not None:
                lab = f"{number} · {label}" if number is not None and label else (label or str(number))
                ix = cx
                if icon and self.icon(icon, cx, cur + 1, 18, lab_col if kind != "window" or emphasis else C["paper_text"]):
                    ix = cx + 28
                self.text(ix, cur, cw - (ix - cx), 30, lab, "label", color=lab_col, max_lines=1, name="card-label")
                cur += self.T["label"][1] * 1.25 + 12
            if title:
                cur += self.text(cx, cur, cw, max(30, y + h - cur), title, "card_title", color=body_col, name="card-title") + 8
            if body:
                self.text(cx, cur, cw, max(26, y + h - 12 - cur), body, hand_role, color=body_col, name="card-body")
            if kind == "sticky" and tape:
                tw = min(118, w * 0.4)
                tx = x + (w - tw) / 2 + self.rng.uniform(-0.12, 0.12) * w
                self.rect(tx, y - 12, tw, 26, fill=C.get("tape", "FFFFFF"), alpha=0.55, rot=self.rng.uniform(-2.5, 2.5),
                          name="tape")
        return (cx, y, cw, h)

    # ------------------------------------------------------------------ chrome
    def pill(self, text):
        C, kind = self.C, self.t["pill"]
        st = self.style("pill")
        tw = self.width_of(text, "pill")
        h, top, right = 38, 61, self.R
        if kind in ("solid", "outline"):
            w = tw + 34
            self.rect(right - w, top, w, h, fill=C["pill_bg"] if kind == "solid" else None,
                      line=None if kind == "solid" else C["pill_text"], lw=2, radius=h / 2, name="pill")
            self.text(right - w, top + (h - st["size"]) / 2 - 1.5, w, st["size"], text, "pill", align="center", fit=False, lh=1.0)
        elif kind == "square":
            bw = tw / textfit.SAFETY + 8
            self.rect(right - tw - 22, top + 13, 12, 12, fill=C["accent"])
            self.text(right - bw, top + 10, bw, 20, text, "pill", fit=False, lh=1.0, align="right")
        else:
            bw = tw / textfit.SAFETY + 8
            self.text(right - bw, top + 8, bw, 20, text, "pill", fit=False, lh=1.0, align="right")
            self.rect(right - tw, top + 8 + st["size"] * 1.35, tw, 2, fill=C["pill_text"])

    def chrome(self, page=None, total=None, section=None, kicker=None):
        if page is not None:
            self.text(self.L, 1002, 300, 22, f"{page:02d} / {total:02d}", "page", fit=False, lh=1.0)
        if section:
            self.pill(section)
        if kicker:
            k = self.t.get("hand_prefix", "") + kicker
            s = self.T["kicker"][1]
            self.text(420, 1018 - s * 1.0, self.R - 420, s * 1.2, k, "kicker", align="right", max_lines=1, lh=1.15,
                      name="kicker")

    def meta(self, org=None, byline=None):
        y = 120
        if org:
            y += self.text(self.R - 420, y, 420, 90, org, "meta", align="right", max_lines=2, name="meta-org") + 18
        if byline:
            self.text(self.R - 420, y, 420, 70, byline, "byline", align="right", name="meta-byline")
