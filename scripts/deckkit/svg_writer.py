"""Scene -> SVG pages -> one PDF via headless Chromium.

The PDF is the publication: real font files, exact tracking, rotated paper with its contents,
dashed strokes and translucency rendered by a browser engine. Baselines follow the same rule
LibreOffice/PowerPoint use for 'exact' line spacing (baseline = top + L*(i+1) - 0.22*size), so the
PDF and the PPTX agree line for line.
"""
import html, os, base64, json, subprocess, sys, tempfile
from . import textfit
from .scene import bbox

DASH = {"dash": (4, 3), "sysDash": (3, 1), "sysDot": (1, 1.2), "lgDash": (8, 3), "dashDot": (4, 3, 1, 3)}
BASE_K = 0.22


def esc(s):
    return html.escape(s, quote=True)


def _font_faces(families):
    css = []
    for fam, italic in sorted(families):
        try:
            p = textfit.font_path(fam, italic)
        except SystemExit:
            continue
        css.append(f"@font-face{{font-family:'{fam}';src:url('file://{p}');font-style:{'italic' if italic else 'normal'};font-weight:400;}}")
    return "\n".join(css)


class SvgWriter:
    def __init__(self):
        self.families = set()
        self.clip_id = 0

    def _paint(self, color, alpha=None):
        if not color:
            return "none", ""
        a = f' fill-opacity="{alpha}"' if alpha is not None and alpha < 1 else ""
        return f"#{color}", a

    def _stroke(self, op):
        if not op.get("line") or not op.get("lw"):
            return ' stroke="none"'
        s = f' stroke="#{op["line"]}" stroke-width="{op["lw"]:.2f}"'
        if op.get("line_alpha") is not None and op["line_alpha"] < 1:
            s += f' stroke-opacity="{op["line_alpha"]}"'
        cap = {"rnd": "round", "round": "round", "flat": "butt", "square": "square"}.get(op.get("cap", "rnd"), "round")
        s += f' stroke-linecap="{cap}" stroke-linejoin="{op.get("join", "round")}"'
        if op.get("dash"):
            pat = DASH.get(op["dash"], (4, 3))
            s += f' stroke-dasharray="{",".join(f"{v * op["lw"]:.2f}" for v in pat)}"'
        return s

    def ops(self, ops):
        out = []
        for op in ops:
            k = op["op"]
            if k == "group":
                inner = self.ops(op["children"])
                b = bbox(op)
                if op.get("rot") and b:
                    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
                    out.append(f'<g transform="rotate({op["rot"]:.3f} {cx:.2f} {cy:.2f})">{inner}</g>')
                else:
                    out.append(f"<g>{inner}</g>")
            elif k == "rect":
                fill, a = self._paint(op.get("fill"), op.get("alpha"))
                rx = f' rx="{op["radius"]:.1f}"' if op.get("radius") else ""
                rot = self._rot(op)
                out.append(f'<rect x="{op["x"]:.2f}" y="{op["y"]:.2f}" width="{op["w"]:.2f}" height="{op["h"]:.2f}"{rx} fill="{fill}"{a}{self._stroke(op)}{rot}/>')
            elif k == "ellipse":
                fill, a = self._paint(op.get("fill"), op.get("alpha"))
                out.append(f'<ellipse cx="{op["x"] + op["w"] / 2:.2f}" cy="{op["y"] + op["h"] / 2:.2f}" rx="{op["w"] / 2:.2f}" ry="{op["h"] / 2:.2f}" fill="{fill}"{a}{self._stroke(op)}{self._rot(op)}/>')
            elif k == "path":
                pts = op["pts"]
                d = "M" + " L".join(f"{x:.2f} {y:.2f}" for x, y in pts) + (" Z" if op.get("closed") else "")
                fill, a = self._paint(op.get("fill"), op.get("alpha"))
                out.append(f'<path d="{d}" fill="{fill}"{a}{self._stroke(op)}/>')
            elif k == "image":
                out.append(self._image(op))
            elif k == "text":
                out.append(self._text(op))
        return "".join(out)

    def _rot(self, op):
        if not op.get("rot"):
            return ""
        cx, cy = op["x"] + op["w"] / 2, op["y"] + op["h"] / 2
        return f' transform="rotate({op["rot"]:.3f} {cx:.2f} {cy:.2f})"'

    def _image(self, op):
        l, t, r, b = op.get("crop") or (0, 0, 0, 0)
        fw = op["w"] / max(1e-6, 1 - l - r)
        fh = op["h"] / max(1e-6, 1 - t - b)
        fx, fy = op["x"] - l * fw, op["y"] - t * fh
        self.clip_id += 1
        cid = f"c{self.clip_id}"
        with open(op["path"], "rb") as f:
            data = base64.b64encode(f.read()).decode()
        ext = os.path.splitext(op["path"])[1].lower().strip(".")
        mime = "jpeg" if ext in ("jpg", "jpeg") else ext
        return (f'<clipPath id="{cid}"><rect x="{op["x"]:.2f}" y="{op["y"]:.2f}" width="{op["w"]:.2f}" height="{op["h"]:.2f}"/></clipPath>'
                f'<image clip-path="url(#{cid})" x="{fx:.2f}" y="{fy:.2f}" width="{fw:.2f}" height="{fh:.2f}" preserveAspectRatio="none" '
                f'href="data:image/{mime};base64,{data}"/>')

    def _text(self, op):
        base, S, L = op["base"], op["size"], op["size"] * op["lh"]
        n = len(op["lines"])
        off = 0
        if op.get("valign") == "middle":
            off = (op["h"] - n * L) / 2
        elif op.get("valign") == "bottom":
            off = op["h"] - n * L
        anchor = {"left": "start", "right": "end", "center": "middle"}[op.get("align", "left")]
        x = {"left": op["x"], "right": op["x"] + op["w"], "center": op["x"] + op["w"] / 2}[op.get("align", "left")]
        parts = []
        for i, line in enumerate(op["lines"]):
            y = op["y"] + off + (i + 1) * L - BASE_K * S
            spans = []
            for seg, ov in line:
                st = dict(base)
                st.update(ov or {})
                self.families.add((st["font"], bool(st.get("italic"))))
                attrs = [f"font-family=\"'{st['font']}'\"", f'fill="#{st["color"]}"']
                if st.get("italic"):
                    attrs.append('font-style="italic"')
                if st.get("strike"):
                    attrs.append('text-decoration="line-through"')
                if st.get("tracking"):
                    attrs.append(f'letter-spacing="{st["tracking"] * S:.2f}"')
                if st.get("size_mult"):
                    attrs.append(f'font-size="{S * st["size_mult"]:.2f}"')
                spans.append(f'<tspan {" ".join(attrs)}>{esc(seg)}</tspan>')
            parts.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{S:.2f}" text-anchor="{anchor}" xml:space="preserve" '
                         f'style="font-kerning:normal">{"".join(spans)}</text>')
        rot = self._rot(op)
        return f"<g{rot}>{''.join(parts)}</g>" if rot else "".join(parts)

    def slide(self, ops, bg, tex=None, step=40, tex_color=None, W=1920, H=1080):
        defs = ""
        layers = [f'<rect width="{W}" height="{H}" fill="#{bg}"/>']
        if tex == "grid":  # explicit lines: a pattern tile clips half of each stroke
            d, x = [], 0.0
            while x <= W:
                d.append(f"M{x:.2f} 0V{H}")
                x += step
            y = 0.0
            while y <= H:
                d.append(f"M0 {y:.2f}H{W}")
                y += step
            layers.append(f'<path d="{"".join(d)}" stroke="#{tex_color}" stroke-width="1.6" fill="none"/>')
        elif tex == "ticks":  # registration ticks at grid crossings: an engineering-sheet ground
            d, y = [], step
            while y < H:
                x = step
                while x < W:
                    d.append(f"M{x - 4:.1f} {y:.1f}H{x + 4:.1f}M{x:.1f} {y - 4:.1f}V{y + 4:.1f}")
                    x += step
                y += step
            layers.append(f'<path d="{"".join(d)}" stroke="#{tex_color}" stroke-width="1.2" fill="none"/>')
        elif tex == "dots":
            defs += (f'<pattern id="dots" width="{step}" height="{step}" patternUnits="userSpaceOnUse">'
                     f'<circle cx="{step / 2}" cy="{step / 2}" r="1.6" fill="#{tex_color}"/></pattern>')
            layers.append(f'<rect width="{W}" height="{H}" fill="url(#dots)"/>')
        body = self.ops(ops)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                f'width="{W}" height="{H}" viewBox="0 0 {W} {H}"><defs>{defs}</defs>{"".join(layers)}{body}</svg>')

    def html(self, svgs, title="deck", W=1920, H=1080):
        css = _font_faces(self.families)
        pages = "\n".join(f'<div class="page">{s}</div>' for s in svgs)
        return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>{esc(title)}</title><style>
{css}
@page {{ size: {W}px {H}px; margin: 0; }}
html, body {{ margin: 0; padding: 0; background: #555; }}
.page {{ width: {W}px; height: {H}px; overflow: hidden; page-break-after: always; break-after: page; }}
.page:last-child {{ page-break-after: auto; break-after: auto; }}
svg {{ display: block; text-rendering: geometricPrecision; }}
</style></head><body>{pages}</body></html>"""


def export_pdf(html_path, pdf_path, W=1920, H=1080):
    """Print the HTML to PDF with headless Chromium (Playwright, Python or Node)."""
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page()
            pg.goto("file://" + os.path.abspath(html_path), wait_until="load")
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(250)
            pg.pdf(path=pdf_path, width=f"{W}px", height=f"{H}px", print_background=True,
                   margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
            b.close()
        return True
    except Exception as e:  # fall back to node playwright if python bindings are missing
        js = f"""const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();const p=await b.newPage();
await p.goto('file://{os.path.abspath(html_path)}');await p.evaluate(()=>document.fonts.ready);
await p.pdf({{path:'{os.path.abspath(pdf_path)}',width:'{W}px',height:'{H}px',printBackground:true}});await b.close();}})();"""
        r = subprocess.run(["node", "-e", js], capture_output=True, text=True,
                           env={**os.environ, "NODE_PATH": os.environ.get("NODE_PATH", "/opt/npm-tools/node_modules")})
        if r.returncode:
            print(f"PDF export failed ({e}); node: {r.stderr[:300]}", file=sys.stderr)
            return False
        return True
