"""Build the editable A4 PowerPoint version of the ISG2 Success Stories.

Same copy, order and layout as the HTML/PDF (all copy comes from build.py).
Everything is a native PowerPoint object:
  * slide size A4 portrait (210 x 297 mm), 6 slides, two stories each;
  * theme colours and fonts (Arial) set in the theme, so a restyle happens in one place;
  * the repeated header (Success Stories title and angled rule) sits on the
    "Success Stories page" layout, so it is edited once for all six slides;
  * scene photos are picture fills inside the chamfered photo shape: Format Shape > Fill > Picture
    replaces one without losing the shape;
  * the card fade, SOLUTIONS / BENEFITS bars, diagram lines, port labels and icon circles are
    shapes; icons and QR codes are pictures.

    python3 make_pptx.py          # writes out/ISG2_Success_Stories_A4.pptx
"""
import math
import os
import re

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_THEME_COLOR
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.oxml.ns import qn
from pptx.util import Mm, Pt
from PIL import Image

import build

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out", "ISG2_Success_Stories_A4.pptx")
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

# Theme colours sampled from Advantech_Success_Stories_A4.
THEME = {
    "dk1": "333A40",      # body text
    "lt1": "FFFFFF",
    "dk2": "053F75",      # "Success Stories", page theme, page numbers
    "lt2": "DCEFFB",      # diagram icon circles
    "accent1": "0069A8",  # section labels, model name in diagram
    "accent2": "004E95",  # product names in text
    "accent3": "073865",  # story card
    "accent4": "55A4CD",  # header rule
    "accent5": "7DB9E0",  # diagram lines and port labels
    "accent6": "8ED4F8",  # category label on the card
    "hlink": "0069A8",
    "folHlink": "004E95",
}
TC = {  # name -> python-pptx theme colour
    "text": MSO_THEME_COLOR.TEXT_1, "white": MSO_THEME_COLOR.BACKGROUND_1,
    "title": MSO_THEME_COLOR.TEXT_2, "circle": MSO_THEME_COLOR.BACKGROUND_2,
    "head": MSO_THEME_COLOR.ACCENT_1, "model": MSO_THEME_COLOR.ACCENT_2,
    "navy": MSO_THEME_COLOR.ACCENT_3, "rule": MSO_THEME_COLOR.ACCENT_4,
    "line": MSO_THEME_COLOR.ACCENT_5, "cyan": MSO_THEME_COLOR.ACCENT_6,
}
HEX = {"grey": "5F6B76", "learn": "2B3A4A", "divider": "9FB3C8", "rule2": "B9DDF1", "card2": "08457A", "bar": "E2F0FA"}
SCHEME = {"navy": "accent3", "line": "accent5"}

CARD_H, CHAMFER = 50.0, 3.2
PHOTO_FRAC = 0.62


# ----------------------------------------------------------------- low-level helpers
def a(tag, **attrs):
    el = etree.Element(f"{{{A_NS}}}{tag}")
    for k, v in attrs.items():
        el.set(k, str(v))
    return el


def colour(target, name):
    """Set a font colour or fill fore colour from a theme name or a hex key."""
    if name in TC:
        target.theme_color = TC[name]
    else:
        target.rgb = RGBColor.from_string(HEX[name])


def replace_fill(shape, fill_el):
    spPr = shape._element.spPr
    for tag in ("noFill", "solidFill", "gradFill", "blipFill", "pattFill", "grpFill"):
        for e in spPr.findall(qn(f"a:{tag}")):
            spPr.remove(e)
    geom = spPr.find(qn("a:custGeom"))
    if geom is None:
        geom = spPr.find(qn("a:prstGeom"))
    geom.addnext(fill_el)


def no_line(shape):
    shape.line.fill.background()


def solid(shape, name):
    shape.fill.solid()
    colour(shape.fill.fore_color, name)
    no_line(shape)


def scheme_or_rgb(name, alpha=None):
    el = a("schemeClr", val=SCHEME[name]) if name in SCHEME else a("srgbClr", val=HEX[name])
    if alpha is not None:
        el.append(a("alpha", val=int(alpha * 1000)))
    return el


def gradient(shape, stops, angle_deg):
    """stops: [(pos %, colour name, alpha % or None)]"""
    g = a("gradFill", rotWithShape="1")
    lst = etree.SubElement(g, f"{{{A_NS}}}gsLst")
    for pos, name, alpha in stops:
        gs = a("gs", pos=int(pos * 1000))
        gs.append(scheme_or_rgb(name, alpha))
        lst.append(gs)
    g.append(a("lin", ang=int(angle_deg * 60000), scaled="0"))
    replace_fill(shape, g)
    no_line(shape)


def picture_fill(slide, shape, path, crop):
    """crop: (l, t, r, b) fractions removed from each side."""
    _, rId = slide.part.get_or_add_image_part(path)
    bf = a("blipFill", rotWithShape="1")
    blip = a("blip")
    blip.set(f"{{{R_NS}}}embed", rId)
    bf.append(blip)
    l, t, r, b = (int(round(v * 100000)) for v in crop)
    bf.append(a("srcRect", l=l, t=t, r=r, b=b))
    st = a("stretch")
    st.append(a("fillRect"))
    bf.append(st)
    replace_fill(shape, bf)
    no_line(shape)


def poly(shapes, pts, name, close=True):
    ff = shapes.build_freeform(Mm(pts[0][0]), Mm(pts[0][1]), scale=1.0)
    ff.add_line_segments([(Mm(x), Mm(y)) for x, y in pts[1:]], close=close)
    shp = ff.convert_to_shape()
    shp.name = name
    return shp


def chamfer_rect(x, y, w, h, c, corners="tl tr br bl"):
    """Polygon for a rectangle with the named corners cut at 45 degrees."""
    cs = corners.split()
    pts = []
    pts += [(x + c, y)] if "tl" in cs else [(x, y)]
    pts += [(x + w - c, y), (x + w, y + c)] if "tr" in cs else [(x + w, y)]
    pts += [(x + w, y + h - c), (x + w - c, y + h)] if "br" in cs else [(x + w, y + h)]
    pts += [(x + c, y + h), (x, y + h - c)] if "bl" in cs else [(x, y + h)]
    if "tl" in cs:
        pts.append((x, y + c))
    return pts


def runs_from_markup(text):
    """'a <b>b</b><br>c' -> [('a ', False), ('b', True), ('\\n', None), ('c', False)]"""
    out = []
    for part in re.split(r"(<b>.*?</b>|<br>)", text):
        if not part:
            continue
        if part == "<br>":
            out.append(("\n", None))
        elif part.startswith("<b>"):
            out.append((part[3:-4], True))
        else:
            out.append((part, False))
    return out


def textbox(shapes, x, y, w, h, name, paras, anchor=MSO_ANCHOR.TOP):
    """paras: list of dicts {runs, size, colour, bold_colour, bold, spc, caps, align, line, bullet, after}"""
    tb = shapes.add_textbox(Mm(x), Mm(y), Mm(w), Mm(h))
    tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for i, pd in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = pd.get("align", PP_ALIGN.LEFT)
        if pd.get("line"):
            p.line_spacing = Pt(pd["line"])
        if pd.get("after"):
            p.space_after = Pt(pd["after"])
        if pd.get("bullet"):
            pPr = p._p.get_or_add_pPr()
            pPr.set("marL", str(Mm(3.6)))
            pPr.set("indent", str(-Mm(3.6)))
            bc = a("buClr")
            bc.append(a("schemeClr", val="accent1"))
            pPr.append(bc)
            pPr.append(a("buSzPct", val="90000"))
            pPr.append(a("buFont", typeface="Arial"))
            pPr.append(a("buChar", char="\u2022"))
        for text, is_bold in pd["runs"]:
            if is_bold is None:
                p.add_line_break()
                continue
            r = p.add_run()
            r.text = text
            f = r.font
            f.size = Pt(pd["size"])
            f.bold = bool(pd.get("bold")) or bool(is_bold)
            colour(f.color, pd.get("bold_colour", pd["colour"]) if is_bold else pd["colour"])
            rPr = r._r.get_or_add_rPr()
            if pd.get("spc"):
                rPr.set("spc", str(int(pd["spc"] * 100)))
            if pd.get("caps"):
                rPr.set("cap", "all")
    return tb


def para(text, size, col, **kw):
    runs = runs_from_markup(text) if isinstance(text, str) else text
    d = dict(runs=runs, size=size, colour=col)
    d.update(kw)
    return d


def line(shapes, x1, y1, x2, y2, col, width_mm, name):
    c = shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Mm(x1), Mm(y1), Mm(x2), Mm(y2))
    c.name = name
    colour(c.line.color, col)
    c.line.width = Mm(width_mm)
    return c


def cover_crop(img_path, box_w, box_h, custom=None):
    """Fractions to crop so the image covers box_w x box_h (CSS background-size: cover)."""
    w, h = Image.open(img_path).size
    if custom:  # (scale of box width, anchor x 0..1, anchor y 0..1)
        scale, ax, ay = custom
        shown_w = 1 / scale
        shown_h = min(1.0, box_h / (scale * box_w * h / w))
        l = (1 - shown_w) * ax
        t = (1 - shown_h) * ay
        return (l, t, 1 - shown_w - l, 1 - shown_h - t)
    box_a, img_a = box_w / box_h, w / h
    if img_a > box_a:
        keep = box_a / img_a
        return ((1 - keep) / 2, 0, (1 - keep) / 2, 0)
    keep = img_a / box_a
    return (0, (1 - keep) / 2, 0, (1 - keep) / 2)


def _arial(bold):
    """Liberation Sans has Arial's metrics; used only to measure line wraps."""
    import subprocess
    from PIL import ImageFont
    spec = "Arial:bold" if bold else "Arial"
    path = subprocess.run(["fc-match", "-f", "%{file}", spec], capture_output=True, text=True).stdout.strip()
    return path


def wrapped_lines(markup, size_pt, width_mm):
    """Count the lines a paragraph wraps to at width_mm, measuring each word in Arial metrics."""
    from PIL import ImageFont
    scale = 20  # measure at 20x for precision
    fonts = {b: ImageFont.truetype(_arial(b), int(size_pt * scale)) for b in (False, True)}
    words = []
    for text, bold in runs_from_markup(keep_models(markup)):
        if bold is None:
            continue
        for w in re.findall(r"\S+\s*", text):
            words.append((w, bold))
    limit = width_mm / .3528 * scale  # width in points * scale
    lines, cur = 1, 0.0
    for w, bold in words:
        ww = fonts[bold].getlength(w.rstrip())
        sp = fonts[bold].getlength(" ") if w.endswith(" ") else 0
        if cur and cur + ww > limit:
            lines += 1
            cur = 0.0
        cur += ww + sp
    return lines


def framed_photo(no, path, box_w, box_h, custom):
    """Save the photo cropped to the frame ratio (img/scenes/ppt/story-NN.jpg), so PowerPoint and
    LibreOffice show the same crop without relying on srcRect."""
    l, t, r, b = cover_crop(path, box_w, box_h, custom)
    im = Image.open(path).convert("RGB")
    w, h = im.size
    out_dir = os.path.join(HERE, "img", "scenes", "ppt")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, f"story-{no:02d}.jpg")
    im.crop((round(l * w), round(t * h), round(w - r * w), round(h - b * h))).save(out, quality=90)
    return out


# ----------------------------------------------------------------- theme and layout frame
def apply_theme(prs):
    part = prs.slide_master.part.part_related_by(RT.THEME)
    root = etree.fromstring(part.blob)
    ns = {"a": A_NS}
    root.set("name", "Advantech Success Stories")
    clr = root.find(".//a:clrScheme", ns)
    clr.set("name", "Advantech Success Stories")
    for tag, val in THEME.items():
        el = clr.find(f"a:{tag}", ns)
        for child in list(el):
            el.remove(child)
        el.append(a("srgbClr", val=val))
    fs = root.find(".//a:fontScheme", ns)
    fs.set("name", "Arial")
    for which in ("majorFont", "minorFont"):
        fs.find(f"a:{which}/a:latin", ns).set("typeface", "Arial")
    blob = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
    if hasattr(part, "_element"):
        part._element = etree.fromstring(blob)
    else:
        part._blob = blob


def build_frame(prs):
    """Draw the repeated page frame on a scratch slide, then move it onto the Blank layout."""
    layout = prs.slide_layouts[6]
    layout.name = "Success Stories page"
    scratch = prs.slides.add_slide(layout)
    sh = scratch.shapes
    textbox(sh, 18, 9.5, 120, 12, "Page title", [para("Success Stories", 27, "title", bold=True)])
    rule = poly(sh, [(18, 24.7), (85.6, 24.7), (89.6, 20.3), (197, 20.3)], "Header rule", close=False)
    rule.fill.background()
    colour(rule.line.color, "rule")
    rule.line.width = Mm(.35)
    # move every shape to the layout, re-pointing any picture at the layout part
    tree = layout.shapes._spTree
    for shp in list(scratch.shapes):
        el = shp._element
        blip = el.find(".//" + qn("a:blip"))
        if blip is not None:
            image_part = scratch.part.related_part(blip.get(qn("r:embed")))
            blip.set(qn("r:embed"), layout.part.relate_to(image_part, RT.IMAGE))
        tree.append(el)
    # drop the scratch slide
    sldIdLst = prs.slides._sldIdLst
    sldId = sldIdLst[-1]
    prs.part.drop_rel(sldId.rId)
    sldIdLst.remove(sldId)
    return layout


# ----------------------------------------------------------------- story
def story(slide, no, top, side):
    s = build.STORIES[no]
    sh = slide.shapes
    x0, w = 18.0, 179.0
    tag = f"Story {no:02d}"

    # card base, photo, fade
    base = poly(sh, chamfer_rect(x0, top, w, CARD_H, CHAMFER), f"{tag} card")
    solid(base, "navy")
    pw = w * PHOTO_FRAC
    if side == "pr":
        px, corners = x0 + w - pw, "tr br"
    else:
        px, corners = x0, "tl bl"
    photo = poly(sh, chamfer_rect(px, top, pw, CARD_H, CHAMFER, corners), f"{tag} scene photo")
    path = os.path.join(HERE, "img", "scenes", f"{s['photo'] or 'fpo'}.jpg")
    custom = (1.65, 1.0, 1.0) if s.get("crop") else None
    picture_fill(slide, photo, framed_photo(no, path, pw, CARD_H, custom), (0, 0, 0, 0))
    fade = poly(sh, chamfer_rect(x0, top, w, CARD_H, CHAMFER), f"{tag} card fade")
    gradient(fade, [(0, "navy", None), (46, "navy", None), (57, "card2", 85), (78, "card2", 25), (100, "card2", 10)],
             0 if side == "pr" else 180)
    if not s["photo"]:
        tx = x0 + w - 4 - 30 if side == "pr" else x0 + 4
        tk = textbox(sh, tx, top + CARD_H - 6.5, 30, 4, f"{tag} photo placeholder note",
                     [para("[[TK: scene photo]]", 7, "white", align=PP_ALIGN.CENTER)], anchor=MSO_ANCHOR.MIDDLE)
        tk.fill.solid()
        tk.fill.fore_color.rgb = RGBColor(0, 0, 0)
        srgb = tk._element.spPr.find(qn("a:solidFill")).find(qn("a:srgbClr"))
        srgb.append(a("alpha", val="45000"))

    # card text
    cx = x0 + 6.5 if side == "pr" else x0 + w - 6.5 - 92
    ty = top + 6.5
    textbox(sh, cx, ty, 7, 4.2, f"{tag} number", [para(f"{no:02d}", 9, "white", bold=True, spc=1.1)], anchor=MSO_ANCHOR.MIDDLE)
    line(sh, cx + 7.6, ty + .1, cx + 7.6, ty + 4.1, "divider", .3, f"{tag} label divider")
    textbox(sh, cx + 10.6, ty, 80, 4.2, f"{tag} category",
            [para(s["cat"], 9, "cyan", bold=True, spc=1.1, caps=True)], anchor=MSO_ANCHOR.MIDDLE)
    title_top = ty + 4.2 + 3.2
    textbox(sh, cx, title_top, 92, 15, f"{tag} title", [para(s["title"], 18, "white", bold=True, line=20.2)])
    textbox(sh, cx, title_top + 14.3 + 2.8, 92, 17, f"{tag} intro", [para(s["intro"], 10, "white", line=15)])

    # SOLUTIONS / BENEFITS
    ly = top + CARD_H + 4.5

    def bar(y, label):
        r = sh.add_shape(MSO_SHAPE.RECTANGLE, Mm(x0), Mm(y), Mm(84), Mm(4.6))
        r.name = f"{tag} {label.lower()} bar"
        gradient(r, [(0, "bar", None), (85, "bar", 0)], 0)
        tf = r.text_frame
        tf.margin_left, tf.margin_right, tf.margin_top, tf.margin_bottom = Mm(1.6), 0, 0, 0
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        run = p.add_run()
        run.text = label
        run.font.size, run.font.bold = Pt(7.5), True
        colour(run.font.color, "head")
        run._r.get_or_add_rPr().set("spc", "105")

    bar(ly, "SOLUTIONS")
    sol_y = ly + 4.6 + 1.6
    sol_lines = wrapped_lines(s["solution"], 9.8, 84)
    textbox(sh, x0, sol_y, 84, sol_lines * 5.0 + 1, f"{tag} solution",
            [para(keep_models(s["solution"]), 9.8, "text", bold_colour="model", line=14.2)])
    ben_y = sol_y + sol_lines * 5.0 + 3.0
    bar(ben_y, "BENEFITS")
    textbox(sh, x0, ben_y + 4.6 + 1.6, 84, 12, f"{tag} benefits",
            [para(keep_models(b), 9.8, "text", bold_colour="model", line=14.2, bullet=True, after=1.5)
             for b in s["benefits"]])

    # system diagram: SVG units from build.diagram mapped onto the right column
    col_x, col_w, col_h = x0 + 84 + 7, 88.0, 45.0
    k = min(col_w / 260, col_h / 134)
    ox = col_x + (col_w - 260 * k) / 2
    oy = ly + (col_h - 134 * k) / 2

    def X(u):
        return ox + u * k

    def Y(u):
        return oy + u * k

    def label(cx_u, baseline_u, size_u, text, col, bold=True, width_u=80, name="label"):
        size_pt = size_u * k / .3528
        top_u = baseline_u - .92 * size_u
        textbox(sh, X(cx_u - width_u / 2), Y(top_u), width_u * k, size_u * 1.3 * k, f"{tag} {name}",
                [para(text, round(size_pt, 1), col, bold=bold, align=PP_ALIGN.CENTER)])

    def pill(cx_u, cy_u, text):
        w_u = max(20, build._w(text, 6.8) + 8)
        r = sh.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Mm(X(cx_u - w_u / 2)), Mm(Y(cy_u - 4.6)), Mm(w_u * k), Mm(9.2 * k))
        r.name = f"{tag} port {text}"
        r.adjustments[0] = .5
        solid(r, "line")
        tf = r.text_frame
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.word_wrap = False
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        run = p.add_run()
        run.text = text
        run.font.size, run.font.bold = Pt(round(6.8 * k / .3528, 1)), True
        colour(run.font.color, "white")

    def node(cx_u, cy_u, ic, r_u, name):
        o = sh.add_shape(MSO_SHAPE.OVAL, Mm(X(cx_u - r_u)), Mm(Y(cy_u - r_u)), Mm(2 * r_u * k), Mm(2 * r_u * k))
        o.name = f"{tag} {name} circle"
        solid(o, "circle")
        pic = sh.add_picture(os.path.join(HERE, "img", "icons", f"{ic}.png"),
                             Mm(X(cx_u - 7.5)), Mm(Y(cy_u - 7.5)), Mm(15 * k), Mm(15 * k))
        pic.name = f"{tag} {name} icon"

    px_u, pw_u = 88, 76
    lw_mm = 1.2 * k
    up_ic, up_label, up_if = s["up"]
    prod_path = os.path.join(HERE, "img", "products", f"{s['model']}.png")
    iw, ih = Image.open(prod_path).size
    dw_u = min(pw_u, 44 * iw / ih)          # displayed width inside the 76 x 44 product box
    dh_u = dw_u * ih / iw
    line(sh, X(px_u + dw_u / 2 + 3), Y(22), X(206), Y(22), "line", lw_mm, f"{tag} uplink line")
    pill(166, 22, up_if)
    node(218, 22, up_ic, 12, up_label)
    label(218, 45, 8, up_label, "text", name="uplink label")
    prod = sh.add_picture(prod_path, Mm(X(px_u - dw_u / 2)), Mm(Y(1 + (44 - dh_u) / 2)), Mm(dw_u * k), Mm(dh_u * k))
    prod.name = f"{tag} product {s['model']}"
    label(px_u, 54, 10, s["model"], "head", name="model")
    label(px_u, 63, 7, s["role"], "grey", bold=False, name="role")
    n = len(s["periph"])
    xs = build.PERIPH_X[n]
    bus = 76
    line(sh, X(px_u), Y(67), X(px_u), Y(bus), "line", lw_mm, f"{tag} trunk line")
    line(sh, X(min(xs + [px_u])), Y(bus), X(max(xs + [px_u])), Y(bus), "line", lw_mm, f"{tag} bus line")
    for x_u, (ic, lab, iface) in zip(xs, s["periph"]):
        line(sh, X(x_u), Y(bus), X(x_u), Y(98), "line", lw_mm, f"{tag} {lab} line")
        pill(x_u, 88, iface)
        node(x_u, 108, ic, 11, lab)
        label(x_u, 129, 8, lab, "text", name=f"{lab} label")


def learn_more(slide, a_no, b_no):
    sh = slide.shapes
    line(sh, 18, 240, 197, 240, "rule2", .3, "Learn more rule")
    textbox(sh, 18, 243, 60, 5.5, "Learn more heading", [para("Learn more", 11, "learn", bold=True)])
    for i, no in enumerate((a_no, b_no)):
        x = 18 + i * (179 + 8) / 2
        q = sh.add_picture(os.path.join(HERE, "img", "qr", f"story-{no:02d}.png"), Mm(x), Mm(250), Mm(17), Mm(17))
        q.name = f"Story {no:02d} QR (sample)"
        title = build.plain(build.STORIES[no]["title"])
        textbox(sh, x + 20.5, 250, 68, 17, f"Story {no:02d} QR caption", [
            para([(f"{no:02d}  ", True), (title, False)], 9.5, "text", bold=True, bold_colour="head", line=12.5),
            para("Scan for the full story (sample QR, no link yet)", 8, "grey", line=11),
        ], anchor=MSO_ANCHOR.MIDDLE)


def strip_styles(parts):
    """Remove <p:style> so shapes don't pick up the theme's shadow effect; fills, lines and
    text colours are all set explicitly."""
    for part in parts:
        for el in part.shapes._spTree.iter(qn("p:sp"), qn("p:cxnSp")):
            st = el.find(qn("p:style"))
            if st is not None:
                el.remove(st)


NBH = "\u2011"  # non-breaking hyphen keeps model names such as "MIC-730AI" on one line


def keep_models(text):
    return re.sub(r"\b([A-Z]{2,4})-([0-9A-Z]{2,})", lambda m: m.group(1) + NBH + m.group(2), text)


def footer(slide, i):
    """Logo, image credit and page number; mirrored on even pages as in the A4 sample."""
    sh = slide.shapes
    credit = "Scene and product images from Advantech reference materials, for layout only"
    logo = os.path.join(HERE, "img", "logo-trim.png")
    lw, lh = Image.open(logo).size
    logo_w = 5.8 * lw / lh
    even = i % 2 == 0
    pic = sh.add_picture(logo, Mm(197 - logo_w if even else 18), Mm(278), height=Mm(5.8))
    pic.name = "Advantech logo"
    textbox(sh, 28 if even else 70, 279.6, 116, 4, "Image credit",
            [para(credit, 7.5, "grey", align=PP_ALIGN.LEFT if even else PP_ALIGN.RIGHT)])
    textbox(sh, 18 if even else 187, 278.6, 10, 5.5, "Page number",
            [para(f"{i:02d}", 12, "title", bold=True, align=PP_ALIGN.LEFT if even else PP_ALIGN.RIGHT)])


def main():
    prs = Presentation()
    prs.slide_width, prs.slide_height = Mm(210), Mm(297)
    apply_theme(prs)
    layout = build_frame(prs)
    for i, (theme, (a_no, b_no), side) in enumerate(build.PAGES, start=1):
        slide = prs.slides.add_slide(layout)
        textbox(slide.shapes, 120, 14.6, 77, 6.5, "Page theme",
                [para(theme, 13, "title", bold=True, align=PP_ALIGN.RIGHT)])
        story(slide, a_no, 30, side)
        story(slide, b_no, 135, side)
        learn_more(slide, a_no, b_no)
        footer(slide, i)
    strip_styles([layout] + list(prs.slides))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    prs.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
