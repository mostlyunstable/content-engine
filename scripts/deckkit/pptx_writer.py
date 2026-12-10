"""Scene -> native PowerPoint shapes (editable text, shapes, groups)."""
import os
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.oxml.ns import qn
from lxml import etree

PX = 6350  # EMU per canvas px (1920 px = 13.333 in)
ALIGN = {"left": PP_ALIGN.LEFT, "right": PP_ALIGN.RIGHT, "center": PP_ALIGN.CENTER}
VANCHOR = {"top": MSO_ANCHOR.TOP, "middle": MSO_ANCHOR.MIDDLE, "bottom": MSO_ANCHOR.BOTTOM}


def E(v):
    return Emu(int(round(v * PX)))


def _strip_style(shape):
    st = shape._element.find(qn("p:style"))
    if st is not None:
        shape._element.remove(st)


def _solid(parent, hexcol, alpha=None):
    sf = etree.SubElement(parent, qn("a:solidFill"))
    c = etree.SubElement(sf, qn("a:srgbClr"), val=hexcol)
    if alpha is not None and alpha < 1:
        etree.SubElement(c, qn("a:alpha"), val=str(int(alpha * 100000)))


def _line(shape, color, width, dash=None, cap="rnd", alpha=None):
    spPr = shape._element.spPr
    old = spPr.find(qn("a:ln"))
    if old is not None:
        spPr.remove(old)
    ln = etree.SubElement(spPr, qn("a:ln"), w=str(int((width or 0) * PX)), cap={"round": "rnd", "rnd": "rnd", "flat": "flat", "square": "sq"}.get(cap, "rnd"))
    if not color:
        etree.SubElement(ln, qn("a:noFill"))
        return
    _solid(ln, color, alpha)
    if dash:
        etree.SubElement(ln, qn("a:prstDash"), val=dash)
    etree.SubElement(ln, qn("a:round"))


def _fill(shape, color, alpha=None):
    if not color:
        shape.fill.background()
        return
    shape.fill.solid()
    shape.fill.fore_color.rgb = RGBColor.from_string(color)
    if alpha is not None and alpha < 1:
        clr = shape.fill._xPr.find(qn("a:solidFill"))[0]
        etree.SubElement(clr, qn("a:alpha"), val=str(int(alpha * 100000)))


def write_ops(shapes, ops, tex_png=None):
    for op in ops:
        k = op["op"]
        if k == "bg":
            continue
        if k == "group":
            g = shapes.add_group_shape()
            if op.get("name"):
                g.name = op["name"]
            write_ops(g.shapes, op["children"])
            if op.get("rot"):
                g.rotation = op["rot"]
        elif k in ("rect", "ellipse"):
            if k == "ellipse":
                kind = MSO_SHAPE.OVAL
            elif op.get("radius"):
                kind = MSO_SHAPE.ROUNDED_RECTANGLE
            else:
                kind = MSO_SHAPE.RECTANGLE
            s = shapes.add_shape(kind, E(op["x"]), E(op["y"]), E(op["w"]), E(op["h"]))
            _strip_style(s)
            if kind == MSO_SHAPE.ROUNDED_RECTANGLE:
                s.adjustments[0] = min(0.5, op["radius"] / max(1, min(op["w"], op["h"])))
            _fill(s, op.get("fill"), op.get("alpha"))
            _line(s, op.get("line"), op.get("lw", 0), op.get("dash"), op.get("cap", "rnd"), op.get("line_alpha"))
            if op.get("rot"):
                s.rotation = op["rot"]
            if op.get("name"):
                s.name = op["name"]
        elif k == "path":
            pts = op["pts"]
            fb = shapes.build_freeform(pts[0][0], pts[0][1], scale=PX)
            fb.add_line_segments(pts[1:], close=op.get("closed", False))
            s = fb.convert_to_shape()
            _strip_style(s)
            _fill(s, op.get("fill"), op.get("alpha"))
            _line(s, op.get("line"), op.get("lw", 0), op.get("dash"), op.get("cap", "rnd"))
            if op.get("name"):
                s.name = op["name"]
        elif k == "image":
            pic = shapes.add_picture(op["path"], E(op["x"]), E(op["y"]), E(op["w"]), E(op["h"]))
            l, t, r, b = op.get("crop") or (0, 0, 0, 0)
            pic.crop_left, pic.crop_top, pic.crop_right, pic.crop_bottom = l, t, r, b
            if op.get("name"):
                pic.name = op["name"]
        elif k == "text":
            _text(shapes, op)


def _text(shapes, op):
    base = op["base"]
    tb = shapes.add_textbox(E(op["x"]), E(op["y"]), E(op["w"]), E(op["h"]))
    if op.get("name"):
        tb.name = op["name"]
    tf = tb.text_frame
    # Headline lines were broken with real font metrics, one paragraph per line. Turn wrapping
    # off for them: on a machine or preview without the deck's fonts, a substitute font can
    # then no longer re-wrap a display line down into the body below (the failure seen in a
    # font-less PPTX preview). Everything else keeps wrapping, so cells and labels stay inside
    # their boxes and body text stays editable.
    single_lines = len(op.get("lines") or []) == len(op["paras"])
    tf.word_wrap = not (single_lines and op.get("name") == "headline")
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = VANCHOR[op.get("valign", "top")]
    size = op["size"]
    for i, para in enumerate(op["paras"]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = ALIGN[op.get("align", "left")]
        p.line_spacing = Pt(size * op["lh"] / 2)
        p.space_before = p.space_after = Pt(0)
        for seg, ov in para:
            st = dict(base)
            st.update(ov or {})
            r = p.add_run()
            r.text = seg
            f = r.font
            f.name = st["font"]
            f.size = Pt(round(size * st.get("size_mult", 1) / 2, 2))
            f.bold = False
            f.italic = bool(st.get("italic"))
            f.color.rgb = RGBColor.from_string(st["color"])
            rPr = r._r.get_or_add_rPr()
            if st.get("tracking"):
                rPr.set("spc", str(int(st["tracking"] * size / 2 * 100)))
            if st.get("strike"):
                rPr.set("strike", "sngStrike")
    if op.get("rot"):
        tb.rotation = op["rot"]


def write_slide(slide, scene_ops, bg_color, tex_png=None, W=1920, H=1080):
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = RGBColor.from_string(bg_color)
    if tex_png:
        pic = slide.shapes.add_picture(tex_png, 0, 0, E(W), E(H))
        pic.name = "texture"
    write_ops(slide.shapes, scene_ops)
