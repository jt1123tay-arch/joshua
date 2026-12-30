"""
ARK-1252 product model for Blender (bpy), dimensioned from the datasheet
(173 x 60 x 141 mm) and measured from the official front / side photographs.

Everything is built in millimetres and scaled by S (1 Blender unit = 100 mm).
The unit lies flat like the product photos:
    X = width   (-86.5 left ... +86.5 right, seen from the front)
    Y = depth   (0 = front face ... 141 = back)
    Z = height  (0 = bottom ... 60 = fin tips)

Each outer face has its own (u, v, n) frame, n pointing outwards:
    'F' front : u = x,           v = z
    'A' left  : u = 141 - y,     v = z     (DC in, COM 1-4, SW)
    'B' right : u = y,           v = z     (iDoor cover)
    'T' top   : u = x,           v = y     n measured from z = 0

The internal board is illustrative: the underside follows a photo of a real
unit, the CPU side does not.
"""
import math, os
import bpy, bmesh
from mathutils import Matrix, Vector

S = 0.01
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
FONTB = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
W, D, H = 173.0, 141.0, 60.0

FRAMES = {
    'F': (Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0))), Vector((0, 0, 0))),
    'A': (Matrix(((0, 0, -1), (-1, 0, 0), (0, 1, 0))), Vector((-W / 2, D, 0))),
    'B': (Matrix(((0, 0, 1), (1, 0, 0), (0, 1, 0))), Vector((W / 2, 0, 0))),
    'T': (Matrix(((1, 0, 0), (0, 1, 0), (0, 0, 1))), Vector((0, 0, 0))),
    'U': (Matrix(((1, 0, 0), (0, -1, 0), (0, 0, -1))), Vector((0, 0, 0))),   # underside: u=x, v=-y, n=-z
}

def face_matrix(face, u=0, v=0, n=0):
    R, o = FRAMES[face]
    p = R @ Vector((u, v, n)) + o
    return Matrix.Translation(p * S) @ (R.to_4x4() @ Matrix.Scale(S, 4))

# ------------------------------------------------------------------ materials
def mat(name, base, metal=0.0, rough=0.5, coat=0.0, emit=None, estr=0.0, bump=None, alpha=None, spec=0.5, trans=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Specular IOR Level"].default_value = spec
    b.inputs["Transmission Weight"].default_value = trans
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = estr
    if alpha is not None:
        b.inputs["Alpha"].default_value = alpha
    if bump:
        scale, strength, dist = bump
        g = nt.nodes.new("ShaderNodeNewGeometry")
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale
        nz.inputs["Detail"].default_value = 2
        tc = nt.nodes.new("ShaderNodeTexCoord")
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = strength
        bp.inputs["Distance"].default_value = dist
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

def brushed(name="brushed"):
    """Brushed aluminium: grain runs along X on the top, along Z on the legs."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; L = nt.links.new; N = nt.nodes.new
    b = nt.nodes["Principled BSDF"]
    b.inputs["Metallic"].default_value = 1.0
    b.inputs["Base Color"].default_value = (0.80, 0.81, 0.83, 1)
    tc = N("ShaderNodeTexCoord"); sep = N("ShaderNodeSeparateXYZ"); L(tc.outputs["Normal"], sep.inputs[0])
    ab = N("ShaderNodeMath"); ab.operation = "ABSOLUTE"
    outs = []
    # object coordinates are the curve's local frame: x = width, y = height, z = depth
    for sc_ in ((0.6, 26, 26), (26, 0.6, 26)):
        mp = N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = sc_
        nz = N("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.35; nz.inputs["Detail"].default_value = 5
        L(tc.outputs["Object"], mp.inputs["Vector"]); L(mp.outputs["Vector"], nz.inputs["Vector"])
        outs.append(nz.outputs["Fac"])
    L(sep.outputs["X"], ab.inputs[0])
    mix = N("ShaderNodeMix"); mix.data_type = "FLOAT"
    L(ab.outputs[0], mix.inputs[0]); L(outs[0], mix.inputs[2]); L(outs[1], mix.inputs[3])
    mr = N("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.3; mr.inputs["From Max"].default_value = 0.7
    mr.inputs["To Min"].default_value = 0.24; mr.inputs["To Max"].default_value = 0.46
    L(mix.outputs[0], mr.inputs["Value"]); L(mr.outputs[0], b.inputs["Roughness"])
    bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.10; bp.inputs["Distance"].default_value = 0.0006
    L(mix.outputs[0], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
    return m

def image_mat(name, path, rough=0.4, emit=0.0, spec=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    im = nt.nodes.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(path, check_existing=True)
    nt.links.new(im.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough; b.inputs["Specular IOR Level"].default_value = spec
    if emit:
        nt.links.new(im.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emit
    return m

def materials():
    M = {}
    M["powder"] = mat("powder", (0.017, 0.018, 0.020), rough=0.50, bump=(1.9, 0.30, 0.0022))
    M["anod"] = mat("anod", (0.016, 0.017, 0.019), metal=0.35, rough=0.42, bump=(3.0, 0.10, 0.0012))
    M["brushed"] = brushed()
    M["portmetal"] = mat("portmetal", (0.74, 0.75, 0.76), metal=1, rough=0.30)
    M["chrome"] = mat("chrome", (0.80, 0.81, 0.82), metal=1, rough=0.12)
    M["dark"] = mat("dark", (0.006, 0.006, 0.007), rough=0.6)
    M["plastic"] = mat("plastic", (0.014, 0.014, 0.016), rough=0.42)
    M["usbblue"] = mat("usbblue", (0.020, 0.145, 0.62), rough=0.38)
    M["comblue"] = mat("comblue", (0.010, 0.105, 0.19), rough=0.45)
    M["gold"] = mat("gold", (0.95, 0.68, 0.28), metal=1, rough=0.22)
    M["pin"] = mat("pin", (0.85, 0.80, 0.68), metal=1, rough=0.2)
    M["term"] = mat("term", (0.045, 0.24, 0.13), rough=0.45)
    M["ink"] = mat("ink", (0.86, 0.87, 0.88), rough=0.6)
    M["inkdark"] = mat("inkdark", (0.018, 0.025, 0.06), rough=0.5)
    M["audiog"] = mat("audiog", (0.50, 0.68, 0.30), rough=0.35)
    M["audiop"] = mat("audiop", (0.80, 0.25, 0.25), rough=0.35)
    M["lens"] = mat("lens", (0.33, 0.34, 0.35), rough=0.18, coat=0.4)
    M["pwrled"] = mat("pwrled", (0.55, 0.57, 0.6), rough=0.2, emit=(0.10, 0.45, 1.0), estr=0.0)
    M["ledlink"] = mat("ledlink", (0.05, 0.22, 0.13), rough=0.25, emit=(0.08, 1.0, 0.25), estr=0.0)
    M["ledact"] = mat("ledact", (0.30, 0.31, 0.32), rough=0.25, emit=(1.0, 0.45, 0.04), estr=0.0)
    M["pcb"] = mat("pcb", (0.010, 0.115, 0.060), rough=0.34, coat=0.35)
    M["chip"] = mat("chip", (0.020, 0.020, 0.022), rough=0.45)
    M["die"] = mat("die", (0.42, 0.47, 0.56), metal=1, rough=0.10)
    M["substrate"] = mat("substrate", (0.012, 0.06, 0.045), rough=0.35, coat=0.3)
    M["can"] = mat("can", (0.66, 0.67, 0.68), metal=1, rough=0.33)
    M["copper"] = mat("copper", (0.85, 0.42, 0.20), metal=1, rough=0.25)
    M["cream"] = mat("cream", (0.75, 0.72, 0.62), rough=0.5)
    M["zinc"] = mat("zinc", (0.60, 0.62, 0.64), metal=1, rough=0.36)
    return M

# ------------------------------------------------------------------ geometry
class Kit:
    def __init__(self, M, coll=None):
        self.M = M
        self.coll = coll or bpy.context.scene.collection
        self.group = None

    def add(self, ob, matrix, name=None):
        self.coll.objects.link(ob)
        ob.matrix_world = matrix
        if self.group is not None:
            ob.parent = self.group            # groups sit at the origin when the kit is built
        return ob

    def poly(self, face, pts, n0, n1, m, holes=(), bevel=0.0, name="poly", res=2):
        """Filled outline (with holes) extruded from n0 to n1. pts in (u, v) mm."""
        cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "2D"; cu.fill_mode = "BOTH"
        for ring in (pts, *holes):
            sp = cu.splines.new("POLY"); sp.points.add(len(ring) - 1)
            for i, (a, b) in enumerate(ring):
                sp.points[i].co = (a, b, 0, 1)
            sp.use_cyclic_u = True
        half = abs(n1 - n0) / 2
        cu.extrude = max(half - bevel, 0.0)
        cu.bevel_depth = bevel; cu.bevel_resolution = res
        cu.offset = -bevel
        cu.materials.append(self.M[m] if isinstance(m, str) else m)
        return self.add(bpy.data.objects.new(name, cu), face_matrix(face, 0, 0, (n0 + n1) / 2))

    def box(self, face, u, v, w, h, n0, n1, m, bevel=0.0, name="box"):
        me = bpy.data.meshes.new(name); bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(w, h, abs(n1 - n0)), verts=bm.verts)
        bm.to_mesh(me); bm.free()
        me.materials.append(self.M[m] if isinstance(m, str) else m)
        ob = self.add(bpy.data.objects.new(name, me), face_matrix(face, u, v, (n0 + n1) / 2))
        if bevel:
            bv = ob.modifiers.new("b", "BEVEL"); bv.width = bevel; bv.segments = 3; bv.limit_method = "ANGLE"
            for p in me.polygons: p.use_smooth = True
        return ob

    def cyl(self, face, u, v, r, n0, n1, m, seg=40, r2=None, bevel=0.0, name="cyl", rot=0.0):
        me = bpy.data.meshes.new(name); bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=abs(n1 - n0),
                              matrix=Matrix.Rotation(rot, 4, "Z"))
        bm.to_mesh(me); bm.free()
        me.materials.append(self.M[m] if isinstance(m, str) else m)
        ob = self.add(bpy.data.objects.new(name, me), face_matrix(face, u, v, (n0 + n1) / 2))
        if bevel:
            bv = ob.modifiers.new("b", "BEVEL"); bv.width = bevel; bv.segments = 3; bv.limit_method = "ANGLE"
        if seg > 8:
            for p in me.polygons: p.use_smooth = len(p.vertices) == 4
        return ob

    def tube(self, face, u, v, r_out, r_in, n0, n1, m, bevel=0.2, name="tube"):
        return self.poly(face, circle(u, v, r_out), n0, n1, m, holes=[circle(u, v, r_in)], bevel=bevel, name=name)

    def text(self, face, s, u, v, size, m="ink", n=0.03, font=FONT, align="CENTER", sx=1.0, rot=0.0, name="text"):
        cu = bpy.data.curves.new(name, "FONT"); cu.body = s; cu.size = size
        cu.font = bpy.data.fonts.load(font, check_existing=True)
        cu.align_x = align; cu.align_y = "CENTER"; cu.extrude = 0.012
        cu.materials.append(self.M[m])
        mw = face_matrix(face, u, v, n) @ Matrix.Rotation(rot, 4, "Z") @ Matrix.Diagonal((sx, 1, 1, 1))
        return self.add(bpy.data.objects.new(name, cu), mw)

    def stroke(self, face, pts, w, m="ink", n=0.03, closed=False, name="stroke"):
        """Flat printed line of width w through pts."""
        cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
        sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
        for i, (a, b) in enumerate(pts):
            sp.points[i].co = (a, b, 0, 1)
        sp.use_cyclic_u = closed
        cu.bevel_depth = w / 2; cu.bevel_resolution = 1
        cu.materials.append(self.M[m])
        return self.add(bpy.data.objects.new(name, cu), face_matrix(face, 0, 0, n) @ Matrix.Diagonal((1, 1, 0.08, 1)))

def circle(u, v, r, seg=48, a0=0.0, a1=360.0):
    n = seg if abs(a1 - a0) >= 360 else seg + 1
    return [(u + r * math.cos(math.radians(a0 + (a1 - a0) * i / seg)), v + r * math.sin(math.radians(a0 + (a1 - a0) * i / seg))) for i in range(n)]

def rrect(u, v, w, h, r, seg=6):
    """Rounded rectangle centred on (u, v); r may be a 4-tuple (tr, tl, bl, br)."""
    rs = r if isinstance(r, (tuple, list)) else (r,) * 4
    out = []
    for (sx, sy, a0), rr in zip(((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)), rs):
        cx, cy = u + sx * (w / 2 - rr), v + sy * (h / 2 - rr)
        if rr <= 0:
            out.append((u + sx * w / 2, v + sy * h / 2)); continue
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            out.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return out

def round_poly(pts, r, seg=5):
    """Round the corners of a convex polygon."""
    out = []; n = len(pts)
    for i in range(n):
        p0, p1, p2 = (Vector(pts[(i - 1) % n]), Vector(pts[i]), Vector(pts[(i + 1) % n]))
        d0, d2 = (p0 - p1).normalized(), (p2 - p1).normalized()
        a, b = p1 + d0 * r, p1 + d2 * r
        for k in range(seg + 1):
            t = k / seg
            q = a * (1 - t) ** 2 + p1 * 2 * t * (1 - t) + b * t * t
            out.append((q.x, q.y))
    return out

def dshape(u, v, w_top, w_bot, h, r=1.4):
    return round_poly([(u + w_top / 2, v + h / 2), (u - w_top / 2, v + h / 2),
                       (u - w_bot / 2, v - h / 2), (u + w_bot / 2, v - h / 2)], r)

# ------------------------------------------------------------------ pieces
def usb_a(k, face, u, v, blue=False, n=0.0, w=13.0, h=5.8):
    k.box(face, u, v, w, h, n - 14, n - 13.4, "dark", name="usb_back")
    # walls of the metal shell
    for du, dv, ww, hh in ((0, h / 2, w, .3), (0, -h / 2, w, .3), (w / 2, 0, .3, h), (-w / 2, 0, .3, h)):
        k.box(face, u + du, v + dv, ww, hh, n - 13.5, n - .1, "can", name="usb_shell")
    k.box(face, u, v - 0.55, 11.0, 1.9, n - 12, n - 1.1, "usbblue" if blue else "plastic", bevel=0.25, name="usb_tongue")
    for i in range(4):
        k.box(face, u - 3.6 + 2.4 * i, v + 0.55, 1.0, 0.25, n - 9, n - 1.6, "gold", name="usb_pin")

def lan_usb_block(k, u, z0, blue_top=False, idx=0):
    """Stacked USB / USB / RJ45 with one bright metal faceplate."""
    w, h = 16.9, 30.0
    zc = z0 + h / 2
    u1, u2 = z0 + 26.6, z0 + 18.2
    rj = [(-6.55, 12.3), (-5.6, 13.0), (5.6, 13.0), (6.55, 12.3), (6.55, 4.6), (3.3, 4.6), (3.3, 2.9), (2.4, 2.9), (2.4, 1.9),
          (-2.4, 1.9), (-2.4, 2.9), (-3.3, 2.9), (-3.3, 4.6), (-6.55, 4.6)]
    rj = [(u + a, z0 + b) for a, b in rj]
    led = [rrect(u + s * 6.45, z0 + 2.55, 3.6, 2.4, 0.3, 3) for s in (-1, 1)]
    k.poly('F', rrect(u, zc, w, h, 0.3, 3), -1.2, 0.05, "portmetal",
           holes=[rrect(u, u1, 13.0, 5.8, 0.2, 2), rrect(u, u2, 13.0, 5.8, 0.2, 2), rj, *led], bevel=0.08, name="lan_plate")
    for zz in (z0 + 22.4, z0 + 14.1):
        k.box('F', u, zz, 14.8, 0.35, 0.0, 0.22, "portmetal", bevel=0.1, name="lan_rib")
    usb_a(k, 'F', u, u1, blue_top); usb_a(k, 'F', u, u2, False)
    # RJ45 cavity
    k.box('F', u, z0 + 7.5, 13.4, 11.6, -14, -13.4, "dark", name="rj_back")
    for du, dv, ww, hh in ((0, 5.9, 13.6, .5), (0, -5.9, 13.6, .5), (6.8, 0, .4, 12), (-6.8, 0, .4, 12)):
        k.box('F', u + du, z0 + 7.4 + dv, ww, hh, -13.6, -1.1, "dark", name="rj_wall")
    k.box('F', u, z0 + 11.4, 7.4, 1.0, -11, -2.2, "plastic", name="rj_comb")
    for i in range(8):
        k.box('F', u - 3.57 + 1.02 * i, z0 + 10.6, 0.35, 0.35, -11, -3.0, "gold", name="rj_pin")
    k.box('F', u - 6.45, z0 + 2.55, 3.4, 2.2, -1.0, 0.0, "ledlink" if idx == 2 else "lens", bevel=0.2, name=f"led_link{idx}")
    k.box('F', u + 6.45, z0 + 2.55, 3.4, 2.2, -1.0, 0.0, "lens", bevel=0.2, name=f"led_act{idx}")

def standoff(k, face, u, v, m="chrome"):
    k.poly(face, [(u + 2.65 * math.cos(a), v + 2.65 * math.sin(a)) for a in [math.radians(30 + 60 * i) for i in range(6)]],
           0, 5.2, m, holes=[circle(u, v, 1.45, 24)], bevel=0.25, name="standoff")
    k.cyl(face, u, v, 1.5, 0, 3.6, "zinc", seg=24, name="standoff_core")

def db9(k, face, u, v, male=True, insert="comblue"):
    k.poly(face, rrect(u, v, 31.0, 6.8, 2.4), 0.0, 0.7, "portmetal", bevel=0.15, name="db9_flange")
    k.poly(face, dshape(u, v, 17.0, 19.4, 10.6, 2.0), 0.0, 1.8, "chrome", holes=[dshape(u, v, 14.6, 16.8, 8.4, 1.6)], bevel=0.35, name="db9_collar")
    if male:
        k.poly(face, dshape(u, v, 16.2, 18.4, 9.8, 1.9), 0.0, 6.0, "chrome", holes=[dshape(u, v, 15.2, 17.4, 8.9, 1.7)], bevel=0.22, name="db9_shell")
        k.poly(face, dshape(u, v, 15.4, 17.6, 9.1, 1.7), 0.0, 1.0, insert, name="db9_insert")
        for row, nn, dv in ((4, 4, 1.42), (5, 5, -1.42)):
            for i in range(nn):
                k.cyl(face, u + (i - (nn - 1) / 2) * 2.77, v + dv, 0.5, 0.8, 5.0, "pin", seg=12, bevel=0.2, name="db9_pin")
    else:
        holes = [circle(u + (i - (nn - 1) / 2) * 2.77, v + dv, 0.72, 16) for nn, dv in ((4, 1.42), (5, -1.42)) for i in range(nn)]
        k.poly(face, dshape(u, v, 13.6, 15.6, 7.6, 1.7), 0.0, 6.0, "chrome", holes=[dshape(u, v, 12.8, 14.8, 6.9, 1.5)], bevel=0.22, name="db9_shell")
        k.poly(face, dshape(u, v, 12.9, 14.9, 7.0, 1.5), 1.0, 5.8, "plastic", holes=holes, bevel=0.1, name="db9_insert")
        k.poly(face, dshape(u, v, 12.8, 14.8, 6.9, 1.5), 0.5, 1.6, "dark", name="db9_dark")
    for s in (-1, 1):
        standoff(k, face, u + s * 12.7, v)

def screw(k, face, u, v, m="anod", r=2.7):
    k.tube(face, u, v, r + 0.35, r - 0.1, -0.2, 0.12, m, bevel=0.1, name="screw_rim")
    k.cyl(face, u, v, r, -0.6, 0.0, m, bevel=0.3, name="screw")
    for a in (0.35, 0.35 + math.pi / 2):
        o = k.box(face, u, v, r * 1.15, 0.65, 0.0, 0.03, "dark", name="screw_cross")
        o.matrix_world = face_matrix(face, u, v, 0.015) @ Matrix.Rotation(a, 4, "Z")

def knockout(k, face, u, v, r=3.45):
    k.stroke(face, circle(u, v, r, 40, 110, 430), 0.42, "dark", n=0.0, name="knockout")

def icon_power(k, face, u, v, r=1.35):
    k.stroke(face, circle(u, v, r, 28, 122, 418), 0.30, name="icon")
    k.stroke(face, [(u, v + 0.3), (u, v + r * 1.35)], 0.30, name="icon")

def icon_audio(k, u, v):
    k.cyl('F', u, v, 0.55, 0, 0.04, "ink", seg=20, name="icon")
    k.stroke('F', [(u, v), (u + 1.5, v)], 0.28, name="icon")
    k.poly('F', [(u + 1.2, v + 0.55), (u + 1.9, v), (u + 1.2, v - 0.55)], 0, 0.04, "ink", name="icon")
    for r in (1.05, 1.65):
        k.stroke('F', circle(u, v, r, 14, 35, 145), 0.26, name="icon"); k.stroke('F', circle(u, v, r, 14, 215, 325), 0.26, name="icon")

def icon_mic(k, u, v):
    k.stroke('F', rrect(u, v + 0.35, 1.05, 2.3, 0.52, 8), 0.26, closed=True, name="icon")
    k.stroke('F', circle(u, v + 0.2, 1.15, 18, 180, 360), 0.26, name="icon")
    k.stroke('F', [(u, v - 0.95), (u, v - 1.7)], 0.26, name="icon"); k.stroke('F', [(u - 0.7, v - 1.75), (u + 0.7, v - 1.75)], 0.26, name="icon")

FX = lambda px: (px - 768) / 8.879           # front photo -> mm
FZ = lambda py: (561 - py) / 8.77
AU = lambda px: px / 7.26                    # side photos -> mm
AZ = lambda py: (434 - py) / 7.26

# anchor points for callouts (mm, model space)
LAN_X = [FX(542), FX(756), FX(971.5)]
ANCHORS = {
    "dio": (FX(297), -6, FZ(487)), "lan1": (LAN_X[0], 0, FZ(455)), "lan2": (LAN_X[1], 0, FZ(455)), "lan3": (LAN_X[2], 0, FZ(455)),
    "usb12": (LAN_X[0], 0, FZ(326)), "usb34": (LAN_X[1], 0, FZ(326)), "usb56": (LAN_X[2], 0, FZ(326)),
    "usbc": (FX(1161), 0, FZ(283)), "usb7": (FX(1161), 0, FZ(366)), "hdmi": (FX(1356), 0, FZ(283)), "dp": (FX(1357), 0, FZ(386)),
    "com1": (-W / 2 - 5, D - AU(643), AZ(231)), "com2": (-W / 2 - 5, D - AU(388), AZ(231)),
    "com3": (-W / 2 - 5, D - AU(645), AZ(358)), "com4": (-W / 2 - 5, D - AU(390), AZ(358)),
    "dcin": (-W / 2 - 4, D - AU(157), AZ(212)), "idoor": (W / 2, AU(570), AZ(293)),
    "fins": (0, 70, 60), "center": (0, D / 2, H / 2),
}

def build(M, coll=None, internals=False, din_clip=False, name="ark"):
    """Returns dict of group empties: root, sink (heatsink), bezel, body, cover (bottom), board."""
    coll = coll or bpy.context.scene.collection
    k = Kit(M, coll); G = {}
    root = bpy.data.objects.new(name, None); coll.objects.link(root); G["root"] = root
    for g in ("sink", "bezel", "body", "cover", "board", "ports"):
        e = bpy.data.objects.new(f"{name}_{g}", None); coll.objects.link(e); e.parent = root; G[g] = e

    # ---- heatsink: base slab, back block, 23 fins with rounded ends
    k.group = G["sink"]
    k.poly('A', rrect(D / 2 - 7.5 + 0.0, 42.9, D - 15, 4.4, 0.3, 2), -(W - 0.6), -0.6 + 0.3, "anod", bevel=0.15, name="sink_base")
    prof = lambda w: rrect(0, 52.4, w, 15.2, (4.2, 4.2, 0, 0), 8)
    def fin(y0, y1):
        k.poly('F', prof(W - 0.6), -y1, -y0, "anod", bevel=0.28, name="fin")
    fin(D - 8.0, D - 0.1)
    for i in range(23):
        yc = D - (12.1 + 5.0 * i); fin(yc - 0.92, yc + 0.92)
    if internals:   # contact pedestal on the underside
        k.box('T', 4, 72, 40, 34, 38.3, 41, "zinc", bevel=0.5, name="pedestal")

    # ---- brushed bezel (arch) + plain upper strip
    k.group = G["bezel"]
    r = 6.0; t = 2.05
    outer = [(W / 2, 0)] + [(W / 2 - r + r * math.cos(a), H - r + r * math.sin(a)) for a in [math.radians(9 * i) for i in range(11)]]
    outer += [(-x, z) for x, z in reversed(outer)]
    ri = r - t
    inner = [(W / 2 - t, 0)] + [(W / 2 - t - ri + ri * math.cos(a), H - t - ri + ri * math.sin(a)) for a in [math.radians(9 * i) for i in range(11)]]
    inner += [(-x, z) for x, z in reversed(inner)]
    k.poly('F', outer + inner[::-1], -15.0, 0.0, "brushed", bevel=0.45, res=3, name="bezel")
    k.poly('F', rrect(0, 49.85, W - 2 * t - 0.2, 16.2, (3.7, 3.7, 0.2, 0.2), 6), -2.2, -0.9, "powder", bevel=0.2, name="upper_strip")
    screw(k, 'A', AU(968), AZ(390), "portmetal", 2.7); screw(k, 'B', AU(53), AZ(388), "portmetal", 2.7)
    # nameplate on the bezel top: reads from the front, starts at the left end
    y_n = 8.6
    me = bpy.data.meshes.new("label")
    lw, lh = 34.8, 6.4
    me.from_pydata([(-lw / 2 - 0.0, -lh / 2, 0), (lw / 2, -lh / 2, 0), (lw / 2, lh / 2, 0), (-lw / 2, lh / 2, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[i].uv = c
    me.materials.append(image_mat("label_" + name, os.path.join(HERE, "assets", "label.png"), rough=0.5, spec=0.25))
    k.add(bpy.data.objects.new("label", me), face_matrix('T', FX(60) + lw / 2, y_n, H + 0.04))
    k.text('T', "ARK-1252", FX(388), y_n - 0.1, 5.9, "inkdark", n=H + 0.03, font=FONTB, align="LEFT", sx=1.42, name="model_name")

    # ---- sheet-metal body
    k.group = G["body"]
    io_h = 41.0
    blocks = [rrect(x, FZ(523) + 15.0, 17.1, 30.2, 0.3, 3) for x in LAN_X]
    hdmi_o = round_poly([(-7.0, 2.6), (-7.0, -1.2), (-5.4, -2.6), (5.4, -2.6), (7.0, -1.2), (7.0, 2.6)], 0.4)
    hdmi = [(FX(1356) + a, FZ(283) - b) for a, b in hdmi_o]            # wide side down, tapered top
    dp = round_poly([(FX(1284), FZ(364)), (FX(1284), FZ(408)), (FX(1430), FZ(408)), (FX(1430), FZ(376)), (FX(1418), FZ(364))], 0.5)
    usbc = rrect(FX(1161), FZ(283.5), 9.0, 3.1, 1.5, 8); usb7 = rrect(FX(1161), FZ(365.5), 13.2, 5.8, 0.7, 4)
    pwr = circle(FX(117), FZ(285), 4.55)
    k.poly('F', rrect(0, 0.3 + io_h / 2, W - 2 * t - 0.5, io_h, (0.6, 0.6, 0.2, 0.2), 4), -1.4, 0.0, "powder",
           holes=[*blocks, hdmi, dp, usbc, usb7, pwr], bevel=0.22, name="io_panel")
    # side A / B / back / bottom
    dl = D - 15.0
    dcin = rrect(AU(157), AZ(212.5), 25.8, 8.9, 0.2, 2); sw = rrect(AU(826.5), AZ(211), 11.6, 8.2, 0.2, 2)
    k.poly('A', rrect(0.6 + (dl - 1.2) / 2, 20.2, dl - 1.0, 40.2, 0.4, 3), -1.4, 0.0, "powder", holes=[dcin, sw], bevel=0.2, name="side_a")
    k.poly('B', rrect(15 + 0.6 + (dl - 1.2) / 2, 20.2, dl - 1.0, 40.2, 0.4, 3), -1.4, 0.0, "powder", bevel=0.2, name="side_b")
    k.box('T', 0, D - 0.8, W - 1.0, 1.4, 0.2, 40.4, "powder", name="back")
    if din_clip:
        # generic DIN-rail bracket on the back (shape not taken from a drawing)
        k.box('T', 0, D + 1.4, 58, 2.8, 9, 51, "zinc", bevel=0.5, name="clip_plate")
        for sx_ in (-1, 1):      # hooks above and below the 35 mm rail once the unit is upright
            k.box('T', sx_ * 20.2, D + 5.6, 4.0, 5.8, 12, 48, "zinc", bevel=0.4, name="clip_hook")
            k.box('T', sx_ * 17.4, D + 7.6, 3.4, 1.8, 12, 48, "zinc", bevel=0.4, name="clip_lip")

    k.group = G["cover"]
    k.box('T', 0, 15 + dl / 2 - 6, W - 1.2, dl + 11, 0.0, 1.2, "powder", bevel=0.3, name="bottom")

    # ---- ports and printing, front
    k.group = G["ports"]
    for i, x in enumerate(LAN_X):
        lan_usb_block(k, x, FZ(523), blue_top=(i == 2), idx=i)
    ux, uz = FX(1161), FZ(365.5)
    k.poly('F', rrect(ux, uz, 13.2, 5.8, 0.7, 4), -1.2, 0.1, "chrome", holes=[rrect(ux, uz, 12.5, 5.1, 0.5, 4)], bevel=0.05, name="usb7_rim")
    usb_a(k, 'F', ux, uz, True, n=-0.1, w=12.5, h=5.1)
    cx, cz = FX(1161), FZ(283.5)
    k.poly('F', rrect(cx, cz, 9.0, 3.1, 1.5, 8), -8, -0.1, "chrome", holes=[rrect(cx, cz, 8.4, 2.5, 1.22, 8)], bevel=0.05, name="usbc_shell")
    k.box('F', cx, cz, 9, 3, -8.6, -8, "dark", name="usbc_back"); k.box('F', cx, cz, 6.7, 0.7, -8, -1.2, "plastic", bevel=0.2, name="usbc_tongue")
    for pts, nm in ((hdmi, "hdmi"), (dp, "dp")):
        cu_ = sum(p[0] for p in pts) / len(pts); cv_ = sum(p[1] for p in pts) / len(pts)
        inner_ = [(cu_ + (a - cu_) * 0.93, cv_ + (b - cv_) * 0.86) for a, b in pts]
        k.poly('F', pts, -11, -0.15, "chrome", holes=[inner_], bevel=0.05, name=nm + "_shell")
        k.poly('F', pts, -11.6, -11, "dark", name=nm + "_back")
        k.box('F', cu_, cv_ + 0.55, 10.6 if nm == "hdmi" else 11.6, 1.3, -11, -1.6, "plastic", bevel=0.2, name=nm + "_tongue")
    px_, pz_ = FX(117), FZ(285)
    k.cyl('F', px_, pz_, 4.2, -3, 0.25, "plastic", bevel=0.4, name="pwr_btn"); k.cyl('F', px_, pz_, 4.6, -4, -3, "dark", name="pwr_well")
    k.cyl('F', px_, pz_, 1.35, 0, 0.45, "pwrled", bevel=0.25, name="pwr_led")
    icon_power(k, 'F', px_, FZ(351))
    for px, m, ic in ((236, "audiog", icon_audio), (361, "audiop", icon_mic)):
        k.tube('F', FX(px), FZ(316), 3.75, 1.75, 0.0, 4.0, m, bevel=0.45, name="audio"); k.cyl('F', FX(px), FZ(316), 1.8, 0, 0.8, "dark", name="audio_in")
        ic(k, FX(px), FZ(241))
    db9(k, 'F', FX(296), FZ(487), male=False)
    knockout(k, 'F', FX(86), FZ(475)); knockout(k, 'F', FX(1243), FZ(475))
    ts = 3.25
    for s, px, py in (("DIO", 297, 413), ("USB 1/2", 541, 242), ("USB 3/4", 755, 242), ("USB 5/6", 970, 242), ("Type-C", 1160, 242),
                      ("USB 7", 1160, 322), ("HDMI", 1353, 242), ("DP", 1355, 346), ("1", 541, 543), ("LAN", 755, 543), ("3", 968, 543)):
        k.text('F', s, FX(px), FZ(py), ts)
    for a, b in ((562, 728), (783, 947)):
        k.box('F', FX((a + b) / 2), FZ(543), (b - a) / 8.879, 0.26, 0, 0.03, "ink", name="lan_line")

    # ---- side A
    for px, py, m in ((643, 231, "comblue"), (388, 231, "comblue"), (645, 358, "plastic"), (390, 358, "plastic")):
        db9(k, 'A', AU(px), AZ(py), True, m)
    for y_, l, r_ in ((168, "2", "1"), (302, "4", "3")):
        k.text('A', l, AU(388), AZ(y_), 2.9); k.text('A', "COM", AU(515), AZ(y_), 2.9); k.text('A', r_, AU(643), AZ(y_), 2.9)
        for a, b in ((406, 488), (542, 625)):
            k.box('A', AU((a + b) / 2), AZ(y_), (b - a) / 7.26, 0.22, 0, 0.03, "ink", name="com_line")
    u0, v0 = AU(157), AZ(212.5)
    cav = rrect(u0, v0 + 0.2, 15.6, 6.4, 0.6, 3)
    k.poly('A', rrect(u0, v0, 25.6, 8.7, 0.3, 3), -9, 3.0, "term", holes=[cav, circle(u0 - 10.2, v0, 1.5, 24), circle(u0 + 10.2, v0, 1.5, 24)], bevel=0.2, name="dc_body")
    k.box('A', u0, v0, 24, 8, -9.6, -7.5, "dark", name="dc_back")
    for s in (-1, 1): k.tube('A', u0 + s * 10.2, v0, 2.0, 1.2, 2.8, 3.3, "chrome", bevel=0.1, name="dc_insert")
    for i in range(3): k.box('A', u0 + (i - 1) * 5.0, v0, 1.0, 1.0, -8, 1.6, "pin", bevel=0.2, name="dc_pin")
    k.text('A', "DC IN 12-28V", AU(153), AZ(167), 2.75)
    k.text('A', "+", AU(118), AZ(281), 4.0); k.text('A', "\u2212", AU(154), AZ(281), 4.0)
    gu, gv = AU(191), AZ(283)
    k.stroke('A', [(gu, gv + 1.3), (gu, gv - 0.1)], 0.24); k.stroke('A', [(gu - 1.1, gv - 0.1), (gu + 1.1, gv - 0.1)], 0.24)
    k.stroke('A', [(gu - 0.7, gv - 0.55), (gu + 0.7, gv - 0.55)], 0.2); k.stroke('A', circle(gu, gv - 0.1, 1.45, 14, 0, 180), 0.2)
    u1, v1 = AU(826.5), AZ(211)
    k.poly('A', rrect(u1, v1, 11.4, 8.0, 0.2, 2), -9, 1.2, "term", holes=[rrect(u1, v1 + 0.2, 9.6, 5.6, 0.2, 2)], bevel=0.15, name="sw_body")
    k.box('A', u1, v1, 10.5, 7, -9.6, -7, "term", name="sw_back")
    for i in range(4): k.box('A', u1 + (i - 1.5) * 2.4, v1, 0.6, 0.6, -8, 0.2, "pin", name="sw_pin")
    k.text('A', "SW", AU(828), AZ(168), 2.75); k.text('A', "R / G / P / W", AU(828), AZ(260), 2.6)
    knockout(k, 'A', AU(66), AZ(321), 3.0); knockout(k, 'A', AU(847), AZ(321), 3.0)
    k.tube('A', AU(157), AZ(350), 2.6, 0.5, 0, 0.5, "plastic", name="grommet")
    screw(k, 'A', AU(78), AZ(392)); screw(k, 'A', AU(835), AZ(392))

    # ---- side B: iDoor cover outline, bumpers, screws
    uB, vB = AU(569.5), AZ(292)
    k.stroke('B', rrect(uB, vB, 81.0, 19.0, 0.5, 3), 0.5, "dark", n=0.0, closed=True, name="idoor_seam")
    for px in (241, 893): k.cyl('B', AU(px), AZ(296), 2.9, 0, 2.6, "plastic", bevel=0.8, name="bumper")
    for px in (177, 958): knockout(k, 'B', AU(px), AZ(317), 3.0)
    screw(k, 'B', AU(190), AZ(388)); screw(k, 'B', AU(945), AZ(388))

    if internals:
        build_board(k, G["board"])
    k.group = None
    return G, k

def build_board(k, group):
    """PCB at z = 35.5..37 mm. Top (CPU side) illustrative; underside follows the unit photo."""
    import random
    rnd = random.Random(12)
    k.group = group
    x0, x1, y0, y1 = -64.0, 67.0, 14.0, 124.0
    zt, zb = 37.0, 35.4
    k.poly('T', rrect((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, 1.5, 4), zb, zt, "pcb",
           holes=[circle(x, y, 1.7, 20) for x in (x0 + 5, x1 - 5) for y in (y0 + 5, y1 - 5)], name="pcb")
    for x in (x0 + 5, x1 - 5):
        for y in (y0 + 5, y1 - 5):
            k.tube('T', x, y, 3.0, 1.7, zt, zt + 0.06, "gold", bevel=0.0, name="pad"); k.cyl('T', x, y, 2.7, zt + 0.06, zt + 1.7, "zinc", bevel=0.5, name="pcb_screw")
    # CPU package
    k.box('T', 4, 72, 36, 26, zt, zt + 1.0, "substrate", bevel=0.15, name="cpu_sub")
    k.box('T', 0.5, 72, 17, 11.5, zt + 1.0, zt + 1.75, "die", bevel=0.08, name="cpu_die")
    k.box('T', 14.2, 72, 7.2, 9.5, zt + 1.0, zt + 1.75, "die", bevel=0.08, name="cpu_die2")
    for i in range(12):
        for yy in (61.2, 82.8):
            k.box('T', -10.5 + i * 2.6, yy, 1.1, 0.7, zt + 1.0, zt + 1.4, "cream", name="cpu_cap")
    for s in (-1, 1):
        for t_ in (-1, 1):
            k.cyl('T', 4 + s * 23, 72 + t_ * 17, 3.1, zt, zt + 2.4, "zinc", bevel=0.4, name="cpu_post")
    # SODIMM socket + module
    sx, sy = 2, 107
    k.box('T', sx, sy - 13.6, 72, 5.5, zt, zt + 4.0, "plastic", bevel=0.3, name="dimm_socket")
    for s in (-1, 1): k.box('T', sx + s * 35.6, sy + 1, 1.6, 26, zt, zt + 3.2, "can", bevel=0.3, name="dimm_arm")
    k.box('T', sx, sy + 1.5, 69.6, 28.5, zt + 2.0, zt + 3.1, "pcb", name="dimm_pcb")
    for i in range(4): k.box('T', sx - 25.5 + i * 17, sy + 3.5, 11.5, 13.5, zt + 3.1, zt + 4.1, "chip", bevel=0.15, name="dimm_chip")
    for i in range(34): k.box('T', sx - 33 + i * 2.0, sy - 10.3, 1.2, 2.6, zt + 3.1, zt + 3.14, "gold", name="dimm_pin")
    # VRM and assorted parts
    for i in range(5): k.box('T', -33, 52 + i * 9.0, 7.4, 7.4, zt, zt + 3.8, "chip", bevel=0.7, name="choke")
    for i in range(5): k.box('T', -42.5, 52 + i * 9.0, 5, 5.4, zt, zt + 0.95, "chip", bevel=0.1, name="fet")
    for i in range(6): k.cyl('T', -24.5, 52 + i * 7.4, 2.3, zt, zt + 4.2, "can", bevel=0.3, seg=24, name="cap")
    for x, y, w, h, z in ((44, 66, 10, 10, 1.0), (45, 84, 7, 7, 1.0), (-52, 30, 9, 9, 1.1), (-34, 30, 6, 8, 1.0), (28, 34, 12, 12, 1.2), (52, 40, 8, 8, 1.0), (4, 32, 7, 7, 0.9)):
        k.box('T', x, y, w, h, zt, zt + z, "chip", bevel=0.12, name="ic")
    used = [(4, 72, 27, 23), (sx, sy, 38, 19), (-33, 70, 16, 26)]
    # tiny passives: merged into two meshes
    for m, n_ in (("cream", 230), ("chip", 170)):
        me = bpy.data.meshes.new("smd"); bm = bmesh.new(); c = 0
        while c < n_:
            x, y = rnd.uniform(x0 + 4, x1 - 4), rnd.uniform(y0 + 4, y1 - 4)
            if any(abs(x - a) < w and abs(y - b) < h for a, b, w, h in used): continue
            x, y = round(x / 1.8) * 1.8, round(y / 1.8) * 1.8
            r_ = bmesh.ops.create_cube(bm, size=1.0); a, b = (1.5, 0.8) if rnd.random() < .5 else (0.8, 1.5)
            bmesh.ops.scale(bm, vec=(a, b, 0.55), verts=r_["verts"]); bmesh.ops.translate(bm, vec=(x, y, zt + 0.27), verts=r_["verts"]); c += 1
        bm.to_mesh(me); bm.free(); me.materials.append(k.M[m]); k.add(bpy.data.objects.new("smd", me), Matrix.Scale(S, 4))
    # ---- underside, from the photo (seen from below, front edge at the bottom, iDoor on the left)
    P = lambda px, py: (87.0 - (px - 30) / 7.15, 0 + (917 - py) / 7.15 + 1.0)      # photo px -> model x, y
    def under(px0, py0, px1, py1, h, m, bevel=0.2, nm="u", z=zb):
        (xa, ya), (xb, yb) = P(px0, py0), P(px1, py1)
        return k.box('T', (xa + xb) / 2, (ya + yb) / 2, abs(xa - xb), abs(ya - yb), z - h, z, m, bevel=bevel, name=nm)
    for a, b in ((383, 525), (563, 700), (720, 880)): under(a, 755, b, 818, 30, "can", 0.3, "lan_can")
    under(115, 770, 285, 832, 14, "can", 0.3, "hdmi_can")
    bx, by = P(388, 408); k.cyl('T', bx, by, 8.2, zb - 5, zb, "can", bevel=0.5, name="battery")
    ix, iy = P(962, 222); k.tube('T', ix, iy, 7.0, 2.6, zb - 7, zb, "copper", bevel=2.0, name="toroid")
    for px, py in ((925, 308), (948, 375)): x, y = P(px, py); k.cyl('T', x, y, 4.0, zb - 12, zb, "can", bevel=0.4, name="ecap")
    for px, py in ((590, 225), (590, 265)): x, y = P(px, py); k.cyl('T', x, y, 2.6, zb - 7, zb, "can", bevel=0.3, name="pcap")
    under(1052, 150, 1140, 295, 11, "term", 0.4, "dc_term")
    for a, b, c, d in ((225, 365, 270, 410), (205, 467, 256, 502), (433, 690, 477, 722), (245, 705, 305, 735), (360, 682, 402, 726), (1007, 335, 1050, 370)):
        under(a, b, c, d, 1.0, "chip", 0.1, "u_ic")
    under(258, 536, 320, 598, 5, "cream", 0.3, "u_conn"); under(930, 678, 970, 770, 7, "cream", 0.3, "u_conn"); under(180, 198, 220, 268, 7, "cream", 0.3, "u_conn")
    under(305, 152, 352, 182, 6, "cream", 0.3, "can_conn"); under(370, 152, 416, 182, 6, "cream", 0.3, "can_conn")
    # M.2 sockets
    under(733, 617, 872, 650, 4.0, "plastic", 0.2, "m2b_socket"); under(902, 617, 1055, 650, 4.0, "plastic", 0.2, "m2e_socket")

def m2_card(k, w, l, kind="ssd", name="m2"):
    """M.2 card in its own local frame: x across, y along (connector at y=0), z up. Returns the empty."""
    e = bpy.data.objects.new(name, None); k.coll.objects.link(e)
    old = k.group; k.group = e
    k.box('T', 0, l / 2, w, l, 0, 0.8, "pcb", name="m2_pcb")
    for i in range(int(w / 1.0) - 2):
        k.box('T', -w / 2 + 1.5 + i, 1.2, 0.55, 2.4, 0.8, 0.84, "gold", name="m2_pin")
    if kind == "ssd":
        k.box('T', 0, 17, 15, 13, 0.8, 2.2, "chip", bevel=0.15); k.box('T', 0, 38, 14, 18, 0.8, 2.2, "chip", bevel=0.15); k.box('T', 0, 60, 14, 18, 0.8, 2.2, "chip", bevel=0.15)
    else:
        k.box('T', 0, l / 2 + 2.5, w - 1.6, l - 8, 0.8, 2.8, "can", bevel=0.3)
    k.group = old
    return e
