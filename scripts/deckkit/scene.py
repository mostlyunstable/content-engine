"""Scene graph: every slide is recorded as a list of primitive ops, then written twice:

  * pptx_writer -> native, editable PowerPoint shapes and text
  * svg_writer  -> SVG pages printed to PDF by Chromium (true typography, tracking, rotation)

Both writers read the SAME geometry, so the PDF is the designed publication and the PPTX is its
editable twin, not a lossy conversion of one into the other.

Ops (dicts) and their fields:
  rect     x y w h fill alpha line lw dash cap radius rot name
  ellipse  x y w h fill alpha line lw dash rot name
  path     pts closed fill alpha line lw dash cap join name
  text     x y w h size lh align valign paras lines base name rot
           base  = {font, color, tracking, italic, strike}
           paras = [[(text, overrides), ...], ...]   (PPTX paragraphs, natural wrap)
           lines = [[(text, overrides), ...], ...]   (exact lines as measured, used by SVG)
  image    path x y w h crop=(l, t, r, b) name
  group    rot name children=[ops]
  bg       color texture step tex_color
"""


class Scene:
    def __init__(self):
        self.ops = []
        self._stack = [self.ops]

    @property
    def cur(self):
        return self._stack[-1]

    def add(self, op):
        self.cur.append(op)
        return op

    def begin_group(self, rot=0, name=None):
        g = {"op": "group", "rot": rot, "name": name, "children": []}
        self.cur.append(g)
        self._stack.append(g["children"])
        return g

    def end_group(self):
        self._stack.pop()


def bbox(op):
    """Unrotated frame of an op (matches how PowerPoint computes group extents)."""
    k = op["op"]
    if k in ("rect", "ellipse", "text", "image"):
        return (op["x"], op["y"], op["x"] + op["w"], op["y"] + op["h"])
    if k == "path":
        xs = [p[0] for p in op["pts"]]
        ys = [p[1] for p in op["pts"]]
        return (min(xs), min(ys), max(xs), max(ys))
    if k == "group":
        bs = [bbox(c) for c in op["children"]]
        bs = [b for b in bs if b]
        if not bs:
            return None
        return (min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs))
    return None
