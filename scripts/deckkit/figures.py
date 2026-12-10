"""Figures: the evidence half of a slide. Each draws into a region (x, y, w, h) from a spec dict.

Geometry defaults are taken from the reference decks (measured), so a figure placed in its usual
region lands where a designer put it: cycle nodes ~265 px wide around a 300 px centre; process
cards in 454 px columns with 271 px row pitch; chat bubbles at 101 px pitch; table rows 83-90 px.
"""
import math
from .textfit import text_width


# =========================================================================== node-edge diagram
def _side_point(r, side, off=0):
    x, y, w, h = r
    return {"left": (x, y + h / 2 + off), "right": (x + w, y + h / 2 + off),
            "top": (x + w / 2 + off, y), "bottom": (x + w / 2 + off, y + h)}[side]


def diagram(cv, region, spec):
    """Grid-placed architecture / flow diagram. Nodes sit in cells; the engine measures cards,
    sizes column gaps from edge labels, packs rows, routes elbows with rounded corners, keeps
    labels in clear space, and reports edges that pass under cards."""
    X, Y, W, H = region
    cols, rows = spec.get("cols", 4), spec.get("rows", 3)
    cwf = spec.get("col_widths") or [1] * cols
    cws = [W * f / sum(cwf) for f in cwf]
    xs = [X + sum(cws[:i]) for i in range(cols)]
    col_of = {n["id"]: n["col"] for n in spec["nodes"]}
    lab_w = [cv.width_of(e["label"], "edge") for e in spec.get("edges", [])
             if e.get("label") and not e.get("via") and e["from"] in col_of and e["to"] in col_of
             and col_of[e["from"]] != col_of[e["to"]]]
    need = (max(lab_w) + 44 if lab_w else 60) + (56 if spec.get("groups") else 0)
    gx, gy = spec.get("gap_x", max(60, min(need, 230))), spec.get("gap_y", 44)
    nh_min = spec.get("node_h", 110)
    need_row = {}
    def span(n):
        c0, c1 = n["col"], n["col"] + n.get("colspan", 1)
        lp = 0 if c0 == 0 else gx / 2
        rp = 0 if c1 == cols else gx / 2
        return xs[c0] + lp, sum(cws[c0:c1]) - lp - rp
    for n in spec["nodes"]:
        w = span(n)[1]
        need_row[n["row"]] = max(need_row.get(n["row"], nh_min), cv.card_height(w, n.get("label"), n.get("text"), hand_role="node_hand"))
    row_of = {n["id"]: n["row"] for n in spec["nodes"]}
    gap_before = [0.0] + [gy] * (rows - 1)
    for g in spec.get("groups", []):
        rs = [row_of[m] for m in g["members"]]
        if min(rs) > 0:
            gap_before[min(rs)] += 64
        if max(rs) + 1 < rows:
            gap_before[max(rs) + 1] += 30
    for e in spec.get("edges", []):
        ra, rb = row_of.get(e["from"]), row_of.get(e["to"])
        if e.get("label") and ra is not None and rb is not None and abs(ra - rb) == 1:
            gap_before[max(ra, rb)] += 10
    hs = [need_row.get(r, nh_min) for r in range(rows)]
    slack = max(0, H - sum(hs) - sum(gap_before))
    share = min(slack / (rows - 1), spec.get("max_row_gap", 150)) if rows > 1 else 0
    ytop, y = [], Y + (slack - share * (rows - 1)) / 2
    for r in range(rows):
        y += gap_before[r] + (share if r else 0)
        ytop.append(y)
        y += hs[r]
    rects = {}
    for n in spec["nodes"]:
        x, w = span(n)
        h = n.get("h", hs[n["row"]])
        rects[n["id"]] = (x, ytop[n["row"]] + (hs[n["row"]] - h) / 2 + n.get("dy", 0), w, h)
    top_all = min(r[1] for r in rects.values())
    bot_all = max(r[1] + r[3] for r in rects.values())
    C = cv.C
    grects = {}
    for gi, g in enumerate(spec.get("groups", [])):
        rs = [rects[m] for m in g["members"]]
        x0, y0 = min(r[0] for r in rs) - 26, min(r[1] for r in rs) - 60
        x1, y1 = max(r[0] + r[2] for r in rs) + 26, max(r[1] + r[3] for r in rs) + 26
        grects[g.get("id", f"group{gi}")] = (x0, y0, x1 - x0, y1 - y0)
        kind = cv.t["card"]
        cv.rect(x0, y0, x1 - x0, y1 - y0, fill=C["group"] if kind in ("window",) else None,
                line=C["rule"] if kind == "outline" else C["ink"], lw=2.2, dash="dash", cap="flat",
                radius=14 if kind == "sticky" else None, name="group")
        lx = x0 + 18
        if g.get("icon") and cv.icon(g["icon"], lx, y0 + 18, 18, C["text"], 2):
            lx += 26
        cv.text(lx, y0 + 16, x1 - lx - 18, 26, g["label"], "group", max_lines=1, name="group-label")
    allr = {**rects, **grects}
    if grects:  # lanes must clear group boundaries too
        top_all = min(top_all, min(r[1] for r in grects.values()))
        bot_all = max(bot_all, max(r[1] + r[3] for r in grects.values()))
    side_use, plans = {}, []
    for e in spec.get("edges", []):
        a, b = allr[e["from"]], allr[e["to"]]
        acx, acy, bcx, bcy = a[0] + a[2] / 2, a[1] + a[3] / 2, b[0] + b[2] / 2, b[1] + b[3] / 2
        via = e.get("via")
        if via:
            sa = sb = via
        elif e.get("from_side") and e.get("to_side"):
            sa, sb = e["from_side"], e["to_side"]
        elif abs(acy - bcy) < 4:
            sa, sb = ("right", "left") if bcx > acx else ("left", "right")
        elif abs(acx - bcx) < 4 or (a[0] < bcx < a[0] + a[2] and b[0] < acx < b[0] + b[2]):
            sa, sb = ("bottom", "top") if bcy > acy else ("top", "bottom")
        elif e.get("elbow", "hv") == "hv":
            sa, sb = ("right" if bcx > acx else "left"), ("top" if bcy > acy else "bottom")
        else:
            sa, sb = ("bottom" if bcy > acy else "top"), ("left" if bcx > acx else "right")
        plans.append((e, sa, sb))
        side_use.setdefault((e["from"], sa), []).append(len(plans) - 1)
        side_use.setdefault((e["to"], sb), []).append(len(plans) - 1)
    offs = {}
    for (nid, side), idxs in side_use.items():
        for k, i in enumerate(idxs):
            offs[(i, nid, side)] = (k - (len(idxs) - 1) / 2) * spec.get("port_gap", 56)
    for i, (e, sa, sb) in enumerate(plans):
        a, b = allr[e["from"]], allr[e["to"]]
        p0 = _side_point(a, sa, offs[(i, e["from"], sa)])
        p1 = _side_point(b, sb, offs[(i, e["to"], sb)])
        g = 8
        via = e.get("via")
        if via == "top":
            lane = top_all - spec.get("lane", 52)
            pts = [p0, (p0[0], lane), (p1[0], lane), (p1[0], p1[1] - g)]
        elif via == "bottom":
            lane = bot_all + spec.get("lane", 52)
            pts = [p0, (p0[0], lane), (p1[0], lane), (p1[0], p1[1] + g)]
        elif via in ("left", "right"):
            lane = (min(a[0], b[0]) - 60) if via == "left" else (max(a[0] + a[2], b[0] + b[2]) + 60)
            lane = min(max(lane, X - 30), X + W + 30)
            pts = [p0, (lane, p0[1]), (lane, p1[1]), (p1[0] + (g if via == "right" else -g), p1[1])]
        elif sa in ("left", "right") and sb in ("left", "right"):
            if abs(p0[1] - p1[1]) < 1:
                pts = [p0, (p1[0] + (-g if sb == "left" else g), p1[1])]
            else:
                mx = (p0[0] + p1[0]) / 2
                pts = [p0, (mx, p0[1]), (mx, p1[1]), (p1[0] + (-g if sb == "left" else g), p1[1])]
        elif sa in ("top", "bottom") and sb in ("top", "bottom"):
            if abs(p0[0] - p1[0]) < 1:
                pts = [p0, (p1[0], p1[1] + (-g if sb == "top" else g))]
            else:
                my = (p0[1] + p1[1]) / 2
                pts = [p0, (p0[0], my), (p1[0], my), (p1[0], p1[1] + (-g if sb == "top" else g))]
        elif sa in ("left", "right"):
            pts = [p0, (p1[0], p0[1]), (p1[0], p1[1] + (-g if sb == "top" else g))]
        else:
            pts = [p0, (p0[0], p1[1]), (p1[0] + (-g if sb == "left" else g), p1[1])]
        # start a little outside the source card
        if len(pts) >= 2:
            (x0, y0), (x1, y1) = pts[0], pts[1]
            d = math.dist(pts[0], pts[1]) or 1
            pts[0] = (x0 + (x1 - x0) / d * 6, y0 + (y1 - y0) / d * 6)
        _check_route(cv, pts, rects, e)
        pair = any(o is not e and o["from"] == e["to"] and o["to"] == e["from"] for o, _, _ in plans)
        side = "left" if pair and offs[(i, e["from"], sa)] < 0 else None
        if e.get("label") and side:
            cv.connector(pts)
            cv.edge_label(pts, e["label"], e.get("label_at"), side="left")
            continue
        if via == "bottom" and e.get("label"):
            cv.connector(pts)
            cv.edge_label(pts, e["label"], e.get("label_at"), below=True)
            continue
        if e.get("uncertain"):
            cv.path(cv.round_corners(pts, 20), cv.C["muted"], 2.5, dash="sysDot", name="connector-uncertain")
            cv.edge_label(pts, (e.get("label") or "unspecified") + " ?", e.get("label_at"))
        else:
            cv.connector(pts, label=e.get("label"), label_at=e.get("label_at"))
    for n in spec["nodes"]:
        x, y, w, h = rects[n["id"]]
        cv.card(x, y, w, h, label=n.get("label"), body=n.get("text"), emphasis=n.get("emphasis", False),
                icon=n.get("icon"), hand_role="node_hand", name=f"node-{n['id']}")
    return rects


def _check_route(cv, pts, rects, e):
    for nid, (x, y, w, h) in rects.items():
        if nid in (e["from"], e["to"]):
            continue
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            hit = (abs(y0 - y1) < 1 and y + 4 < y0 < y + h - 4 and min(x0, x1) < x + w - 4 and max(x0, x1) > x + 4) or \
                  (abs(x0 - x1) < 1 and x + 4 < x0 < x + w - 4 and min(y0, y1) < y + h - 4 and max(y0, y1) > y + 4)
            if hit:
                cv.warn("edge-route", f"edge {e['from']}->{e['to']} passes under '{nid}': move nodes or use via/from_side/to_side")
                return


# =========================================================================== cycle
def cycle(cv, region, spec):
    """A loop of 3-6 stages around a centre condition (the reference's 'goal with a stop rule')."""
    X, Y, W, H = region
    nodes = spec["nodes"]
    n = len(nodes)
    nw = spec.get("node_w", min(268, W * 0.29))
    nh = max(spec.get("node_h", 0), max(cv.card_height(nw, d.get("label"), d.get("text")) for d in nodes))
    cw = spec.get("center_w", min(300, W * 0.32))
    rects = []
    if n == 4:
        rects = [(X + W / 2 - nw / 2, Y, nw, nh), (X + W - nw, Y + H / 2 - nh / 2, nw, nh),
                 (X + W / 2 - nw / 2, Y + H - nh, nw, nh), (X, Y + H / 2 - nh / 2, nw, nh)]
        t, r, b, l = rects
        g = 10
        paths = [[(t[0] + t[2] + 6, t[1] + t[3] / 2), (r[0] + r[2] / 2, t[1] + t[3] / 2), (r[0] + r[2] / 2, r[1] - g)],
                 [(r[0] + r[2] / 2, r[1] + r[3] + 6), (r[0] + r[2] / 2, b[1] + b[3] / 2), (b[0] + b[2] + g, b[1] + b[3] / 2)],
                 [(b[0] - 6, b[1] + b[3] / 2), (l[0] + l[2] / 2, b[1] + b[3] / 2), (l[0] + l[2] / 2, l[1] + l[3] + g)],
                 [(l[0] + l[2] / 2, l[1] - 6), (l[0] + l[2] / 2, t[1] + t[3] / 2), (t[0] - g, t[1] + t[3] / 2)]]
    else:
        cx, cy, rx, ry = X + W / 2, Y + H / 2, (W - nw) / 2, (H - nh) / 2
        for k in range(n):
            a = -math.pi / 2 + k * 2 * math.pi / n
            rects.append((cx + rx * math.cos(a) - nw / 2, cy + ry * math.sin(a) - nh / 2, nw, nh))
        paths = [[_clip(rects[k], rects[(k + 1) % n], 8), _clip(rects[(k + 1) % n], rects[k], 12)] for k in range(n)]
    for p, lab in zip(paths, spec.get("edge_labels", [None] * len(paths))):
        cv.connector(p, label=lab)
    for d, r in zip(nodes, rects):
        cv.card(*r, label=d.get("label"), body=d.get("text"), emphasis=d.get("emphasis", False), icon=d.get("icon"), name="cycle-node")
    if spec.get("center"):
        c = spec["center"]
        chh = max(nh, cv.card_height(cw, c.get("label"), c.get("text")))
        cv.card(X + W / 2 - cw / 2, Y + H / 2 - chh / 2, cw, chh, label=c.get("label"), body=c.get("text"),
                emphasis=c.get("emphasis", True), icon=c.get("icon"), name="cycle-center")


def _clip(a, b, pad=4):
    ax, ay, bx, by = a[0] + a[2] / 2, a[1] + a[3] / 2, b[0] + b[2] / 2, b[1] + b[3] / 2
    dx, dy = bx - ax, by - ay
    s = min((a[2] / 2 + pad) / abs(dx) if dx else 1e9, (a[3] / 2 + pad) / abs(dy) if dy else 1e9)
    return (ax + dx * s, ay + dy * s)


# =========================================================================== serpentine process
def process(cv, region, spec):
    X, Y, W, H = region
    if spec.get("loops"):
        H -= 70  # room for retry arcs under the cards
    steps = spec["steps"]
    n = len(steps)
    per = spec.get("per_row") or (n if n <= 4 else 4 if n <= 8 else 5)
    rows = math.ceil(n / per)
    gap = spec.get("gap", 66)
    nw = (W - (per - 1) * gap) / per
    vgap = spec.get("vgap", 96)
    need = max(cv.card_height(nw, f"{i + 1} · {s.get('label', '')}", s.get("text")) for i, s in enumerate(steps))
    nh = min(max(spec.get("node_h", 0), need + (38 if cv.t["card"] == "window" else 14)), (H - (rows - 1) * vgap) / rows)
    Y += max(0, H - (rows * nh + (rows - 1) * vgap)) * 0.3
    pos = []
    for i in range(n):
        r, c = divmod(i, per)
        if r % 2:
            c = per - 1 - c
        pos.append((X + c * (nw + gap), Y + r * (nh + vgap)))
    for i in range(n - 1):
        (x0, y0), (x1, y1) = pos[i], pos[i + 1]
        if abs(y0 - y1) < 1:
            pts = [(x0 + nw + 8, y0 + nh / 2), (x1 - 10, y1 + nh / 2)] if x1 > x0 else [(x0 - 8, y0 + nh / 2), (x1 + nw + 10, y1 + nh / 2)]
        else:
            pts = [(x0 + nw / 2, y0 + nh + 12), (x1 + nw / 2, y1 - 14)]
        cv.connector(pts)
    for lp in spec.get("loops", []):  # [from_step, to_step, label]: a retry drawn under the cards
        a, b = lp[0] - 1, lp[1] - 1
        (xa, ya), (xb, yb) = pos[a], pos[b]
        low = max(ya, yb) + nh + 46
        pts = [(xa + nw * 0.5, ya + nh + 12), (xa + nw * 0.5, low), (xb + nw * 0.5, low), (xb + nw * 0.5, yb + nh + 14)]
        cv.connector(pts, label=lp[2] if len(lp) > 2 else None, label_at=1)
    for i, (s, (x, y)) in enumerate(zip(steps, pos)):
        cv.card(x, y, nw, nh, label=s.get("label"), body=s.get("text"), number=i + 1, icon=s.get("icon"),
                emphasis=s.get("emphasis", False), name="process-step")


# =========================================================================== chat transcript
def chat(cv, region, spec):
    """Conversation evidence. System A: a window with square outlined bubbles. System B: one big
    taped sheet of paper, tilted, rounded bubbles that tilt with it."""
    X, Y, W, H = region
    C, kind = cv.C, cv.t.get("chat", "flat")
    msgs = spec["messages"]
    pad = 36
    bw = W * spec.get("bubble_w", 0.65)
    hs = [cv.measure(m["text"], bw - 44, "chat_text") + 50 for m in msgs]
    head = 38 if kind == "window" else 0
    avail = H - head - 2 * pad
    gapm = max(10, min(24, (avail - sum(hs)) / max(1, len(msgs) - 1)))
    rot = spec.get("tilt", 1.3) if kind == "paper" else 0
    with cv.group(rot=rot, name="chat"):
        if kind == "window":
            cv.rect(X + 6, Y + 6, W, H, fill=C["shadow"])
            cv.rect(X, Y, W, H, fill=C["paper"], line=C["ink"], lw=2.7)
            cv.rect(X, Y, W, head, fill=C["accent"], line=C["ink"], lw=2.7)
            for k in range(3):
                cv.oval(X + 14 + k * 20, Y + 13.5, 11, 11, fill=C["paper"], line=C["ink"], lw=2.2)
            if spec.get("title"):
                cv.text(X + 84, Y + 11, W - 110, 18, spec["title"], "chat_title", fit=False, lh=1.0)
        elif kind == "paper":
            cv.rect(X + 3, Y + 12, W - 3, H, fill=C["shadow"])
            cv.rect(X, Y, W, H, fill=C["paper"])
        else:
            cv.rect(X, Y, W, H, fill=C["paper"], line=C["rule"] if cv.t["card"] == "outline" else None, lw=1.5)
            if spec.get("title"):
                cv.text(X + pad, Y + 18, W - 2 * pad, 18, spec["title"], "chat_title", fit=False, lh=1.0, color=C["muted"])
                head = 30
        cur = Y + head + pad
        for m, h in zip(msgs, hs):
            me = m.get("who", "you") in ("you", "user", "me")
            bx = X + W - pad - bw if me else X + pad
            fill = C["bubble_you"] if me else C["bubble_other"]
            tc = C["on_accent"] if me and fill == C["accent"] else (C["paper"] if me and kind == "flat" and fill != C["accent"] else C["paper_text"])
            cv.rect(bx, cur, bw, h, fill=fill, line=C["ink"] if kind == "window" else None, lw=2.4,
                    radius=16 if kind == "paper" else None, name="bubble")
            cv.text(bx + 21, cur + 14, bw - 42, 16, m.get("label") or ("You" if me else "Agent"), "chat_who", fit=False,
                    lh=1.0, color=tc)
            cv.text(bx + 21, cur + 38, bw - 42, h - 44, m["text"], "chat_text", color=tc)
            cur += h + gapm
        if kind == "paper":
            cv.rect(X + W * 0.42, Y - 12, 112, 26, fill=C.get("tape", "FFFFFF"), alpha=0.55, rot=-1.5, name="tape")
    if spec.get("caption"):
        cv.text(X, Y + H + 18, W, 22, spec["caption"], "caption", fit=False)


# =========================================================================== framed image
def image(cv, region, spec):
    X, Y, W, H = region
    C = cv.C
    frame, path = spec.get("frame", "browser"), spec["path"]
    focus = tuple(spec.get("focus", (0.5, 0.0)))
    from PIL import Image as I
    with I.open(path) as im:
        ar = im.size[0] / im.size[1]
    if frame == "phone":
        pw = min(W, H * min(ar, 0.52) + 28)
        px = X + (W - pw) / 2
        cv.rect(px, Y, pw, H, fill="111111", radius=38)
        inner = cv.image(path, px + 14, Y + 14, pw - 28, H - 28, mode=spec.get("mode", "cover"), focus=focus)
    elif frame in ("browser", "window"):
        bar = 40
        fw = min(W, (H - bar) * ar)
        fh = fw / ar + bar
        X, Y, W, H = X + (W - fw) / 2, Y + (H - fh) / 2 if spec.get("valign", "middle") == "middle" else Y, fw, fh
        kind = cv.t["card"]
        with cv.group(rot=spec.get("tilt", 0.9 if kind == "sticky" else 0), name="screenshot"):
            if kind == "window":
                cv.rect(X + 6, Y + 6, W, H, fill=C["shadow"])
            elif kind in ("sticky", "paper"):
                cv.rect(X + 3, Y + 12, W - 3, H, fill=C["shadow"])
            cv.rect(X, Y, W, H, fill=C["paper"], line=C["ink"] if kind in ("window", "paper") else C["rule"],
                    lw=2.7 if kind == "window" else 1.4)
            cv.rect(X, Y, W, bar, fill=C["accent"] if kind == "window" else (C["paper"] if kind == "sticky" else C.get("group") or C["paper"]),
                    line=C["ink"] if kind == "window" else None, lw=2.7)
            for k in range(3):
                cv.oval(X + 14 + k * 20, Y + bar / 2 - 5.5, 11, 11, fill=C["paper"], line=C["ink"] if kind == "window" else C["muted"], lw=2)
            if frame == "browser" and spec.get("url"):
                uw = min(W * 0.46, 420)
                cv.rect(X + (W - uw) / 2, Y + 8, uw, bar - 16, fill=C["paper"] if kind != "window" else "FFFFFF",
                        line=None if kind != "sticky" else C["muted"], lw=1, radius=(bar - 16) / 2)
                cv.text(X + (W - uw) / 2, Y + 13, uw, 16, spec["url"], "caption", align="center", fit=False, lh=1.0,
                        color=C["paper_text"])
            inner = cv.image(path, X + 2, Y + bar, W - 4, H - bar - 2, mode="fit")
            if kind == "sticky":
                cv.rect(X + W * 0.4, Y - 12, 112, 26, fill="FFFFFF", alpha=0.55, rot=-1.5, name="tape")
    else:
        cv.rect(X + 6, Y + 6, W, H, fill=C["shadow"] or C["rule"])
        inner = cv.image(path, X, Y, W, H, mode=spec.get("mode", "cover"), focus=focus)
    if spec.get("caption"):
        cv.text(X, Y + H + 18, W, 22, spec["caption"], "caption", fit=False)
    return inner


def callout_markers(cv, inner, items):
    C = cv.C
    X, Y, W, H = inner
    for k, it in enumerate(items, 1):
        mx, my = X + it["x"] * W, Y + it["y"] * H
        cv.oval(mx - 18, my - 18, 36, 36, fill=C["accent"], line=C["ink"] if cv.t["card"] == "window" else None, lw=2.4)
        cv.text(mx - 18, my - 10, 36, 20, str(k), "list_num", align="center", fit=False, lh=1.0)


# =========================================================================== code
def code(cv, region, spec):
    X, Y, W, H = region
    C = cv.C
    lines = spec["code"].rstrip("\n").split("\n")
    S = cv.T["code"][1]
    need = len(lines) * S * 1.5 + 110
    if need < H:
        Y, H = Y + (H - need) / 2, need
    bg = "15171B" if cv.t["id"] != "noir-terminal" else C["paper"]
    with cv.group(rot=0.8 if cv.t["card"] == "sticky" else 0, name="code"):
        if cv.t["card"] == "window":
            cv.rect(X + 6, Y + 6, W, H, fill=C["shadow"])
        cv.rect(X, Y, W, H, fill=bg, line=C["ink"] if cv.t["card"] == "window" else None, lw=2.7)
        cv.rect(X, Y, W, 38, fill="23262C")
        for k in range(3):
            cv.oval(X + 14 + k * 18, Y + 14, 10, 10, fill="5B6068")
        cv.text(X + 84, Y + 11, W - 110, 18, spec.get("title", ""), "caption", fit=False, lh=1.0, color="AEB3BB")
        runs = []
        for ln in lines:
            s = ln.strip()
            col = "7F858F" if s.startswith(("#", "//", "--")) else (C["accent"] if s.endswith(":") or s.startswith(("def ", "class ", "function ", "export ", "async ", "const ")) else "E6E4DE")
            runs.append([(ln or " ", {"color": col})])
        cv.text(X + 28, Y + 60, W - 56, H - 80, None, "code", runs=runs, fit=False, color="E6E4DE")


# =========================================================================== native chart
def chart(cv, region, spec):
    """Charts are drawn as shapes (bars, lines, labels) so they match the system and render in both
    PPTX and PDF. Values print on the marks; no gridline clutter."""
    X, Y, W, H = region
    C = cv.C
    cats, series = spec["categories"], spec["series"]
    vals = [v for s in series for v in s["values"]]
    vmax = max(vals) if vals else 1
    fmt = spec.get("format", "{:g}")
    base = Y + H - 40
    cv.rect(X, base, W, 2.4, fill=C["ink"] if cv.t["card"] != "sticky" else C["text"])
    n, m = len(cats), len(series)
    slot = W / n
    bw = min(120, slot * 0.7 / m)
    cols = [C["accent"], C["paper"] if cv.t["card"] == "sticky" else C["ink"], C["muted"]]
    for i, cat in enumerate(cats):
        for j, s in enumerate(series):
            v = s["values"][i]
            h = (H - 120) * v / vmax
            bx = X + i * slot + (slot - bw * m) / 2 + j * bw
            cv.rect(bx, base - h, bw - 6, h, fill=cols[j % 3], line=C["ink"] if cv.t["card"] == "window" else None, lw=2.2)
            cv.text(bx - 20, base - h - 40, bw + 34, 30, fmt.format(v), "td_label", align="center", fit=False, color=C["text"])
        cv.text(X + i * slot, base + 12, slot, 26, cat, "caption", align="center", fit=False)
    if m > 1:
        lx = X
        for j, s in enumerate(series):
            cv.rect(lx, Y, 18, 18, fill=cols[j % 3])
            cv.text(lx + 26, Y - 1, 300, 22, s["name"], "caption", fit=False)
            lx += 40 + cv.width_of(s["name"], "caption")


# =========================================================================== editorial table
def table(cv, region, spec):
    """Editorial table built from shapes + text boxes (System A: framed window with accent header and
    ink rules; System B: cream paper with yellow header and warm rules)."""
    X, Y, W, H = region
    C, style = cv.C, cv.t["table"]
    cols, rows = spec["columns"], spec["rows"]
    widths = spec.get("widths") or [1 / len(cols)] * len(cols)
    xs = [X + W * sum(widths[:i]) / sum(widths) for i in range(len(cols))] + [X + W]
    head = 48
    pitch = spec.get("row_h") or (83 if style == "window" else 90)
    hand_col = spec.get("hand_col")
    for r in rows:  # grow rows if a cell needs two lines
        for j, v in enumerate(r):
            role = "td_label" if j == 0 else ("td_hand" if j == hand_col else "td")
            pitch = max(pitch, cv.measure(v, xs[j + 1] - xs[j] - 40, role) + 34)
    total = head + pitch * len(rows)
    if total > H:
        pitch = (H - head) / len(rows)
        total = H
    rot = 0
    with cv.group(rot=rot, name="table"):
        if style == "window":
            cv.rect(X + 6, Y + 6, W, total, fill=C["shadow"])
            cv.rect(X, Y, W, total, fill=C["paper"], line=C["ink"], lw=2.7)
            cv.rect(X, Y, W, head, fill=C["accent"], line=C["ink"], lw=2.7)
            rule = C["ink"]
        elif style == "paper":
            cv.rect(X + 3, Y + 12, W - 3, total, fill=C["shadow"])
            cv.rect(X, Y, W, total, fill=C["paper"])
            cv.rect(X, Y, W, head, fill=C["accent"])
            rule = C.get("table_rule", "CFCBBF")
        else:
            cv.rect(X, Y + head - 2, W, 2, fill=C["rule"])
            rule = C["rule"]
        th_col = C["on_accent"] if style in ("window", "paper") else C["muted"]
        for j, c in enumerate(cols):
            cv.text(xs[j] + 24, Y + (head - cv.T["th"][1]) / 2, xs[j + 1] - xs[j] - 40, 20, c, "th", fit=False, lh=1.0, color=th_col)
        for i, r in enumerate(rows):
            ry = Y + head + i * pitch
            if i:
                cv.rect(X + (2 if style == "window" else 0), ry - 1.3, W - (4 if style == "window" else 0), 2.6 if style == "window" else 1.6, fill=rule)
            for j, v in enumerate(r):
                role = "td_label" if j == 0 else ("td_hand" if j == hand_col else "td")
                th = cv.measure(v, xs[j + 1] - xs[j] - 40, role)
                cv.text(xs[j] + 24, ry + (pitch - th) / 2, xs[j + 1] - xs[j] - 40, th + 2, v, role, name="cell")
        if style == "rules":
            cv.rect(X, Y + total, W, 2, fill=C["rule"])
    return total


# =========================================================================== numbered rule list
def rule_list(cv, region, items, pitch=95):
    X, Y, W, H = region
    C = cv.C
    n = len(items)
    pitch = min(pitch, H / max(n, 1))
    rule_col = C["rule"] if cv.t["id"] != "cobalt-editorial" else "8C9CE8"
    badge = cv.t.get("number_badge", "square")
    for k, it in enumerate(items, 1):
        y = Y + (k - 1) * pitch
        cv.rect(X, y, W, 1.6, fill=rule_col)
        mid = y + pitch / 2
        title = it if isinstance(it, str) else it.get("title")
        sub = None if isinstance(it, str) else it.get("text")
        if badge in ("square", "circle"):
            (cv.rect if badge == "square" else cv.oval)(X, mid - 15, 30, 30, fill=C["accent"])
            S = cv.T["list_num"][1]
            cap = cv.measure  # digits centred on the badge: baseline = centre + cap/2
            from .textfit import cap_height
            base = mid + cap_height(cv.F[cv.T["list_num"][0]]) * S / 2
            cv.text(X, base - S + 0.22 * S, 30, S, str(k), "list_num", align="center", fit=False, lh=1.0)
        else:
            cv.text(X, mid - 11, 50, 22, f"{k:02d}", "list_num", fit=False, lh=1.0, color=C["accent_text"])
        tx = X + 50
        S = cv.T["list_item"][1]
        if sub:
            cv.text(tx, mid - S * 1.05, W - 50, S * 1.3, title, "list_item", max_lines=1)
            cv.text(tx, mid + 6, W - 50, pitch / 2 - 6, sub, "small", color=C["muted"] if cv.t["id"] not in ("cobalt-editorial",) else C["text"])
        else:
            cv.text(tx, mid - S * 0.62, W - 50, S * 1.3, title, "list_item", max_lines=1)
    cv.rect(X, Y + n * pitch, W, 1.6, fill=rule_col)


# =========================================================================== stack
def stack(cv, region, spec):
    X, Y, W, H = region
    C = cv.C
    layers = spec["layers"]
    n = len(layers)
    gap = 20
    lh = (H - gap * (n - 1)) / n
    for k, L in enumerate(layers):
        y = Y + k * (lh + gap)
        emph = L.get("emphasis", False)
        chip_x = X + W * 0.45
        cv.card(X, y, W, lh, label=L.get("label"), body=L.get("text"), emphasis=emph, icon=L.get("icon"), tilt=0,
                hand_role="card_hand", name="stack-layer", content_w=(chip_x - X - 10) if L.get("items") else None, tape=False)
        if L.get("items"):
            tc = cv.card_text_color(emph)
            cx = chip_x
            for c in L["items"]:
                cw = cv.width_of(c, "label") + 30
                if cx + cw > X + W - 18:
                    break
                cv.rect(cx, y + lh / 2 - 16, cw, 32, line=tc, lw=1.6, radius=16)
                cv.text(cx, y + lh / 2 - 9, cw, 20, c, "label", align="center", fit=False, color=tc, lh=1.0)
                cx += cw + 10


# =========================================================================== timeline
def timeline(cv, region, spec):
    X, Y, W, H = region
    C = cv.C
    ev = spec["events"]
    axis = Y + H / 2
    cv.connector([(X, axis), (X + W, axis)])
    step = W / len(ev)
    for k, e in enumerate(ev):
        cx = X + step * k + step / 2
        up = k % 2 == 0
        cv.oval(cx - 11, axis - 11, 22, 22, fill=C["accent"] if e.get("emphasis") else C["bg"], line=C["ink"], lw=3)
        # stay centred on the tick: end events get a narrower column instead of a sideways shift
        cw = min(step * 1.6, 380, 2 * (cx - X), 2 * (X + W - cx))
        bx = cx - cw / 2
        y0 = Y if up else axis + 70
        cv.rect(cx - 1, axis - 60 if up else axis + 12, 2, 48, fill=C["ink"])
        cv.text(bx, y0, cw, 24, e.get("when", ""), "label", align="center", fit=False, color=C["text"])
        cv.text(bx, y0 + 34, cw, 80, e["title"], "list_item", align="center", max_lines=2)
        if e.get("text"):
            cv.text(bx, y0 + 112, cw, (axis - 70 - (y0 + 112)) if up else (Y + H - y0 - 112), e["text"], "small", align="center")


FIGURES = {"diagram": diagram, "cycle": cycle, "process": process, "chat": chat, "image": image, "code": code,
           "chart": chart, "table": table, "stack": stack, "timeline": timeline}


def draw_figure(cv, region, spec):
    kind = spec.get("type", "image")
    if kind not in FIGURES:
        raise SystemExit(f"Unknown figure type '{kind}'. Known: {', '.join(FIGURES)}")
    out = FIGURES[kind](cv, region, spec)
    if kind == "image" and spec.get("callouts"):
        callout_markers(cv, out, spec["callouts"])
    return out
