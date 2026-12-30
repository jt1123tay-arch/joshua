"""
ARK-1252 60-second feature film: 14 shots rendered with Cycles.

    python film.py --shot s06 --out frames            # one shot, all frames (skips frames already on disk)
    python film.py --shot all --out frames
    python film.py --shot s06 --out prev --at 0.1,0.5,0.9 --samples 6 --res 640x360    # previews

Every shot also writes <out>/<shot>/anchors.json: 2D positions of 3D points, used by the text overlay.
"""
import argparse, json, math, os, random, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector
import product, studio
from product import S, W, D, H, ANCHORS, FX, FZ, AU, AZ, LAN_X, Kit, mat, rrect, circle, face_matrix

FPS = 24
SHOTS = [("s01", 96), ("s02", 96), ("s03", 96), ("s04", 120), ("s05", 72), ("s06", 144), ("s07", 72), ("s08", 72),
         ("s09", 120), ("s10", 72), ("s11", 96), ("s12", 144), ("s13", 144), ("s14", 84)]

# ---------------------------------------------------------------- helpers
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
lerp = lambda a, b, t: a + (b - a) * t
def ss(t): t = clamp(t); return t * t * (3 - 2 * t)
def sss(t): t = clamp(t); return t ** 3 * (t * (6 * t - 15) + 10)
def eo(t): return 1 - (1 - clamp(t)) ** 3
def seg(t, a, b, e=ss): return e((t - a) / (b - a))
def orbit(az, el, dist, tgt):
    az, el = math.radians(az), math.radians(el)
    return Vector(tgt) + dist * Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
def mix(a, b, t): return tuple(lerp(x, y, t) for x, y in zip(a, b))
def estr(name, v): bpy.data.materials[name].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = v
def hide(ob, h=True):
    ob.hide_render = h
    for c in ob.children_recursive: c.hide_render = h

class Shot:
    """Base: a scene with studio, product and a camera; subclasses implement setup() and frame(t, u)."""
    lens, fstop, internals, clip = 60, None, False, False
    wcol, wstr, cyc = (0.80, 0.86, 0.94), 0.55, (0.60, 0.66, 0.74)
    lights = 1.0
    cyc_az = 0          # the sweep is turned so its wall always faces the camera
    spp = 1.0           # sample multiplier
    def __init__(self, sc, dur):
        self.sc, self.dur = sc, dur
        self.M = product.materials()
        self.anch = {k: v for k, v in ANCHORS.items()}
        self.extra = {}                                   # name -> callable returning a world position
        self.bg = studio.world(sc, self.wcol, self.wstr)
        self.G, self.k = product.build(self.M, internals=self.internals, din_clip=self.clip)
        self.root = self.G["root"]
        self.cam = studio.camera(sc, self.lens, self.fstop)
        if self.cyc: studio.cyclorama(sc, self.cyc).rotation_euler[2] = math.radians(self.cyc_az)
        if self.lights: studio.studio_lights(sc, self.lights)
        self.setup()
    def setup(self): pass
    def look(self, az, el, dist, tgt, sx=0.0, sy=0.0, lens=None, focus=None, roll=0.0):
        studio.aim(self.cam, orbit(az, el, dist, tgt), tgt, roll, focus)
        self.cam.data.shift_x, self.cam.data.shift_y = sx, sy
        if lens: self.cam.data.lens = lens
    def light(self, n): return bpy.data.objects[n]
    def outline(self, name, face, pts, col=(0.0, 0.11, 1.0), w=0.85, n=0.45):
        m = mat("glow_" + name, (0.02, 0.1, 0.3), emit=col, estr=0.0)
        self.M["glow_" + name] = m
        old, self.k.group = self.k.group, self.G["ports"]
        o = self.k.stroke(face, pts, w, "glow_" + name, n=n, closed=True, name="glow"); self.k.group = old
        o.visible_shadow = False
        return o
    def outline_set(self, name, v, objs):
        estr("glow_" + name, 1.5 * v)
        for o in objs: o.hide_render = v < 0.01
    def anchors(self):
        bpy.context.view_layer.update(); out = {}
        mw = self.root.matrix_world
        pts = {n: mw @ (Vector(p) * S) for n, p in self.anch.items()}
        pts.update({n: f() for n, f in self.extra.items()})
        for n, p in pts.items():
            q = world_to_camera_view(self.sc, self.cam, p); out[n] = [round(q.x, 5), round(1 - q.y, 5), round(q.z, 3)]
        return out

# ---------------------------------------------------------------- opening
class S01(Shot):
    """Macro glide along the brushed bezel, a light band crossing the nameplate."""
    lens, fstop, lights, wstr, cyc, cyc_az, spp = 80, 0.5, 0.45, 0.30, (0.30, 0.35, 0.42), -22, 1.5
    def setup(self):
        self.sw = studio.area(self.sc, (-2, 0.9, 1.7), (-2, 0.05, .6), 0.35, 42, (.93, .97, 1), 1.6, "sweep")
    def frame(self, t, u):
        x = lerp(-0.72, -0.18, ss(u))
        tgt = (x, 0.07, 0.585)
        self.look(lerp(-30, -14, ss(u)), lerp(34, 25, ss(u)), lerp(2.0, 2.45, ss(u)), tgt)
        sx = lerp(-2.3, 1.7, ss(u * 1.02)); self.sw.location = (sx, 0.95, 1.65)
        self.sw.rotation_euler = (Vector((sx, .06, .6)) - self.sw.location).to_track_quat("-Z", "Y").to_euler()

class S02(Shot):
    """Hero orbit; title sits above the unit."""
    lens, cyc_az = 62, -45
    def frame(self, t, u):
        e = eo(u * 1.05)
        self.look(lerp(-62, -34, e), lerp(12, 21, e), lerp(4.6, 6.7, e), (0, .62, .30), sy=lerp(0.02, 0.075, e))
        estr("pwrled", 2.2 * seg(t, 1.2, 1.7))

# ---------------------------------------------------------------- 01 edge AI
def pcb_traces(shot, n=46, seed=5):
    """Light paths running from the CPU package over the board."""
    rnd = random.Random(seed); out = []
    M = shot.M; M["trace"] = mat("trace", (0.0, 0.05, 0.15), emit=(0.04, 0.42, 1.0), estr=9)
    old, shot.k.group = shot.k.group, shot.G["board"]
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        ca, sa = math.cos(a), math.sin(a)
        if abs(ca) / 18.4 > abs(sa) / 13.4: x, y = 4 + math.copysign(18.4, ca), 72 + 13.0 * sa / max(abs(sa), .001) * abs(sa)
        else: x, y = 4 + 18 * ca, 72 + math.copysign(13.4, sa)
        pts = [(x, y)]; hx = abs(ca) / 18.4 > abs(sa) / 13.4
        dx, dy = (math.copysign(1, ca), 0) if hx else (0, math.copysign(1, sa))
        for s_ in range(rnd.choice((2, 3, 3))):
            L = rnd.uniform(6, 17); x += dx * L; y += dy * L; pts.append((x, y))
            L = rnd.uniform(3, 9); t_ = rnd.choice((-1, 1))
            if dx: x += dx * L; y += t_ * L
            else: y += dy * L; x += t_ * L
            pts.append((x, y))
        keep = [pts[0]]
        for q in pts[1:]:
            if not (-60 < q[0] < 63 and 18 < q[1] < 120): break
            keep.append(q)
        if len(keep) < 3: continue
        pts = keep
        o = shot.k.stroke('T', pts, 0.55, "trace", n=37.25, name="trace")
        o.visible_shadow = False
        o["ph"] = rnd.random(); o["sp"] = rnd.uniform(0.55, 0.95); out.append(o)
    shot.k.group = old
    return out

def run_traces(tr, t, on=1.0):
    for o in tr:
        c = o.data; p = (t * o["sp"] + o["ph"]) % 1.5
        a, b = clamp(p - 0.5), clamp(p)
        c.bevel_factor_start, c.bevel_factor_end = a, b
        o.hide_render = (b - a) < 0.01 or t < 0 or on <= 0.01

class S03(Shot):
    """Heatsink lifts, bezel slides off: the board appears."""
    internals, lens, cyc_az = True, 58, -28
    def frame(self, t, u):
        e = sss((t - 0.35) / 2.6)
        self.G["sink"].location = (0, 0, 0.92 * e)
        self.G["bezel"].location = (0, -0.62 * sss((t - 0.15) / 2.0), 0)
        self.look(lerp(-34, -24, ss(u)), lerp(21, 33, ss(u)), lerp(6.5, 7.1, ss(u)), (0, .50, lerp(.35, .60, ss(u))), sx=-0.15 * ss(u * 1.3))
        self.extra = {"die": lambda: self.root.matrix_world @ (Vector((4, 72, 39)) * S), "sink_c": lambda: Vector((.86, .7, .52 + self.G["sink"].location.z))}

class S04(Shot):
    """Close on the processor: light paths run out over the board."""
    internals, lens, fstop, lights, wstr, cyc, spp = True, 62, 0.5, 0.30, 0.16, (0.10, 0.13, 0.18), 1.25
    def setup(self):
        hide(self.G["sink"]); hide(self.G["bezel"])
        self.tr = pcb_traces(self)
        self.M["dieglow"] = m = mat("dieglow", (0.42, 0.47, 0.56), metal=1, rough=0.12, emit=(0.05, 0.36, 1.0), estr=0)
        for o in self.G["board"].children:
            if o.name.startswith("cpu_die"): o.data.materials[0] = m
        l = bpy.data.lights.new("cpu_l", "POINT"); l.color = (0.15, 0.5, 1); l.shadow_soft_size = 0.12; l.energy = 0
        self.pl = bpy.data.objects.new("cpu_l", l); self.sc.collection.objects.link(self.pl); self.pl.location = (0.04, .72, .56); self.pl.visible_glossy = False          # no mirror image of the lamp on the board
        self.extra = {"die": lambda: Vector((0.04, .72, .39))}
    def frame(self, t, u):
        e = ss(u)
        self.look(lerp(-22, 12, e), lerp(52, 38, e), lerp(3.0, 2.25, eo(u)), (0.04, .74, .37), sx=-0.16)
        g = seg(t, 0.3, 1.1); pulse = 0.85 + 0.15 * math.sin(t * 5)
        estr("dieglow", 1.5 * g * pulse); self.pl.data.energy = 5.5 * g * pulse
        run_traces(self.tr, t - 0.7)

class S05(Shot):
    """Memory module slides in, then the unit closes up again."""
    internals, lens, cyc_az = True, 58, 24
    def setup(self):
        self.dimm = [o for o in self.G["board"].children if o.name.split(".")[0] in ("dimm_pcb", "dimm_chip", "dimm_pin")]
        self.base = [o.location.copy() for o in self.dimm]
        self.extra = {"dimm": lambda: self.dimm[0].matrix_world.translation.copy()}
    def frame(self, t, u):
        d = 1 - sss((t - 0.05) / 0.95)
        for o, b in zip(self.dimm, self.base): o.location = b + Vector((0, .34 * d, .30 * d))
        c = 1 - sss((t - 1.35) / 1.25)
        self.G["sink"].location = (0, 0, 1.75 * c); self.G["bezel"].location = (0, -1.1 * c, 0)
        hide(self.G["sink"], t < 1.2); hide(self.G["bezel"], t < 1.2)
        e = ss(seg(t, 0.9, 2.9))
        self.look(lerp(18, 28, ss(u)), lerp(46, 22, e), lerp(3.9, 6.0, e), (0, lerp(.86, .6, e), lerp(.40, .33, e)), sx=-0.17)

# ---------------------------------------------------------------- 02 connectivity
class S06(Shot):
    """Low dolly past the front panel; ports light up group by group."""
    lens, fstop = 50, 0.9
    def setup(self):
        z = FZ(523); b = lambda x, zc, w, h, r=.8: rrect(x, zc, w, h, r, 4)
        self.sets = {
            "dio": [self.outline("dio", 'F', rrect(FX(296), FZ(487), 33.5, 13.6, 2.4, 6))],
            "lan": [self.outline("lan", 'F', b(x, z + 7.4, 15.4, 13.4)) for x in LAN_X],
            "usb": [self.outline("usb", 'F', b(x, z + 22.4, 15.2, 15.6)) for x in LAN_X] + [self.outline("usb", 'F', b(FX(1161), FZ(365.5), 15.2, 7.8))],
            "typec": [self.outline("typec", 'F', b(FX(1161), FZ(283.5), 11.2, 5.2, 2.4))],
            "video": [self.outline("video", 'F', b(FX(1356), FZ(283), 16.6, 7.4)), self.outline("video", 'F', b(FX(1357), FZ(386), 18.8, 7.4))],
        }
    T = {"dio": (0.5, 1.6), "lan": (1.35, 2.75), "usb": (2.45, 3.9), "typec": (3.6, 6.2), "video": (4.4, 6.2)}
    def frame(self, t, u):
        e = lerp(u, ss(u), 0.75)
        x = lerp(-0.62, 0.60, e)
        studio.aim(self.cam, (x * 1.18, lerp(-2.45, -2.6, e), 0.62), (x * 0.92, 0, 0.255))
        self.cam.data.shift_y = 0.085
        for n, (a, b) in self.T.items():
            v = seg(t, a, a + .3) * (1 - seg(t, b - .05, b + .3)); self.outline_set(n, v, self.sets[n])
        estr("ledlink", 5 * seg(t, 1.4, 1.6)); estr("pwrled", 2.0)

class S07(Shot):
    """Swing round to the terminal side: COM 1-4 and DC input."""
    lens, cyc_az = 60, -66
    def setup(self):
        self.sets = {"com": [self.outline("com", 'A', rrect(AU(px), AZ(py), 33.0, 13.0, 2.4, 6)) for px, py in ((643, 231), (388, 231), (645, 358), (390, 358))],
                     "dc": [self.outline("dc", 'A', rrect(AU(157), AZ(212.5), 28.2, 11.2, 1.0, 4), n=3.4)]}
        studio.area(self.sc, (-5.5, 1.0, 2.6), (-.8, .7, .3), 2.6, 90, (1, 1, 1), 2.0, "side_fill")
    def frame(self, t, u):
        e = eo(u * 1.02)
        self.look(lerp(-38, -79, e), lerp(20, 11, e), lerp(5.4, 4.7, e), (lerp(-.2, -.5, e), .7, .30), sy=0.07 * e, sx=lerp(-.05, 0.0, e))
        self.outline_set("com", seg(t, 0.8, 1.1) * (1 - seg(t, 1.9, 2.2)), self.sets["com"])
        self.outline_set("dc", seg(t, 1.8, 2.1), self.sets["dc"])

class S08(Shot):
    """Three monitors driven from HDMI, DP and USB-C."""
    lens, wstr = 46, 0.5
    def setup(self):
        k, M = self.k, self.M; k.group = None
        M["mon"] = mat("mon", (0.02, 0.021, 0.023), rough=0.35); M["cable"] = mat("cable", (0.012, 0.10, 0.42), rough=0.4)
        self.scr = []; self.cables = []
        spec = [(-352, 455, 20, "ui1.png"), (0, 540, 0, "ui2.png"), (352, 455, -20, "ui3.png")]; ms = 0.66
        ports = [(FX(1161), FZ(283.5)), (FX(1357), FZ(386)), (FX(1356), FZ(283))]
        for i, (x, y, rz, tex) in enumerate(spec):
            e = bpy.data.objects.new(f"mon{i}", None); self.sc.collection.objects.link(e); k.group = e
            k.box('F', 0, 262, 520, 300, -14, 0, "mon", bevel=5, name="mon_body")
            me = bpy.data.meshes.new("scr"); w, h = 504, 283.5
            me.from_pydata([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [], [(0, 1, 2, 3)])
            uv = me.uv_layers.new()
            for q, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[q].uv = c
            m = product.image_mat(f"scr{i}", os.path.join(product.HERE, "assets", tex), rough=0.25, emit=0.01); me.materials.append(m)
            b = m.node_tree.nodes["Principled BSDF"]
            for l in list(b.inputs["Base Color"].links): m.node_tree.links.remove(l)
            b.inputs["Base Color"].default_value = (.01, .01, .012, 1)
            k.add(bpy.data.objects.new("scr", me), face_matrix('F', 0, 264, 0.4)); self.scr.append(m)
            k.box('T', 0, 26, 60, 12, 8, 200, "mon", bevel=2, name="mon_neck"); k.box('T', 0, 20, 220, 150, 0, 8, "mon", bevel=3, name="mon_foot")
            k.group = None; e.location = (x * S, y * S, 0); e.rotation_euler = (0, 0, math.radians(rz)); e.scale = (ms,) * 3
            # cable: out of the port, down to the floor, round the unit, to the monitor foot
            px, pz = ports[i]; side = -1 if i == 0 else 1
            out_x = {0: -128, 1: 132, 2: 150}[i]
            P = [(px, -2, pz), (px, -26 - 6 * i, pz), (px + side * 12, -48 - 9 * i, 5), (out_x * .75, -58 - 10 * i, 2.4), (out_x, -10, 2.4), (out_x, 170, 2.4), (x * .8 if x else 70, 330, 2.4), (x, y - 10, 2.4)]
            cu = bpy.data.curves.new("cable", "CURVE"); cu.dimensions = "3D"; sp = cu.splines.new("NURBS"); sp.points.add(len(P) - 1)
            for q, p in enumerate(P): sp.points[q].co = (*(Vector(p) * S), 1)
            sp.use_endpoint_u = True; sp.order_u = 4; cu.resolution_u = 14; cu.bevel_depth = 0.022; cu.bevel_resolution = 3; cu.materials.append(M["cable"])
            o = bpy.data.objects.new("cable", cu); self.sc.collection.objects.link(o); self.cables.append(o)
            w_, h_ = ((9.6, 4.6), (17, 6.6), (15.4, 6.2))[i]
            k.box('F', px, pz, w_ + 1.5, h_ + 1.4, 0.2, 17, "plastic", bevel=1.0, name="plug")
            self.extra[f"mon{i}"] = (lambda e_=e: e_.matrix_world @ Vector((0, -.02, 4.16)))
    def frame(self, t, u):
        self.look(lerp(10, 4, ss(u)), lerp(10, 11.5, ss(u)), lerp(13.9, 13.4, eo(u)), (0.0, 2.6, 1.22), sx=0.012, sy=0.018)
        for i, m in enumerate(self.scr):
            v = seg(t, 0.35 + .28 * i, 0.75 + .28 * i); fl = 1.0 if v >= 1 else (0.6 + .4 * math.sin(t * 60))
            m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.15 * v * fl
            self.cables[i].data.bevel_factor_end = max(0.02, seg(t, -0.5 + .28 * i, 0.55 + .28 * i))

# ---------------------------------------------------------------- 03 built for the cabinet
UP = Matrix.Rotation(math.radians(90), 4, "Y")            # flat -> upright, terminal side up, fins to the right

def cabinet(shot, wide=700, wall=(0.62, 0.67, 0.73)):
    k, M, sc = shot.k, shot.M, shot.sc; k.group = None; rnd = random.Random(3)
    M["wall"] = mat("wall", wall, rough=0.55); M["duct"] = mat("duct", (0.42, 0.45, 0.49), rough=0.5); M["tb"] = mat("tb", (0.36, 0.38, 0.41), rough=0.45)
    M["wire"] = mat("wire", (0.010, 0.14, 0.62), rough=0.38); M["pale"] = mat("pale", (0.62, 0.64, 0.66), rough=0.45); M["navy"] = mat("navy", (0.01, 0.05, 0.16), rough=0.4)
    yw = 158
    k.box('T', 0, yw + 2, wide * 2, 4, -700, 700, "wall", name="backplate")
    def rail(z):
        k.box('T', 0, yw - 1, wide * 2, 1.2, z - 13.5, z + 13.5, "zinc", name="rail")
        for s in (-1, 1):
            k.box('T', 0, yw - 4.6, wide * 2, 7.6, z + s * 13.5 - .6, z + s * 13.5 + .6, "zinc", name="rail_web")
            k.box('T', 0, yw - 8.2, wide * 2, 1.2, z + s * 15.6 - 2.1, z + s * 15.6 + 2.1, "zinc", bevel=0.3, name="rail_lip")
        for i in range(-24, 25): k.poly('F', rrect(i * 27, z, 15, 6, 3, 5), -(yw - 1.0), -(yw - 1.75), "dark", name="slot")
    def duct(z, h=44):
        k.box('T', 0, yw - 30, wide * 2, 60, z - h / 2, z - h / 2 + 2, "duct"); k.box('T', 0, yw - 61, wide * 2, 2.4, z - h / 2 - 1, z + h / 2 + 1, "duct", bevel=0.8)
        me_items = int(wide * 2 / 12)
        for i in range(me_items):
            for s in (-1, 1): k.box('T', -wide + 6 + i * 12, yw - 30, 7.2, 58, z + s * h / 2 - 1, z + s * h / 2 + 1, "duct", name="finger")
    rail(0); duct(152); duct(-152)
    def module(x, w, h, d, m="pale", accent="navy"):
        y1 = yw - 8.8
        k.box('T', x, y1 - d / 2, w - .5, d, -h / 2, h / 2, m, bevel=1.2, name="mod"); k.box('T', x, y1 - d - 6, w - .5, 14, -h * .28, h * .28, m, bevel=1.2, name="mod_nose")
        k.box('T', x, y1 - d - 13.6, w * .55, 1.6, -h * .1, h * .1, accent, bevel=0.6, name="mod_face")
        for s in (-1, 1):
            k.cyl('F', x, s * h * .39, min(3, w * .2), -(y1 - d), -(y1 - d) + 0.3, "dark", name="mod_screw")
            p0 = Vector((x, y1 - d + 6, s * h / 2)); wire(p0, Vector((x + rnd.uniform(-5, 5), yw - 34, s * 132)))
    def wire(a, b, r=1.5):
        cu = bpy.data.curves.new("wire", "CURVE"); cu.dimensions = "3D"; sp = cu.splines.new("BEZIER"); sp.bezier_points.add(1); L = (b - a).length * .45
        for q, (p, dr) in enumerate(((a, 1), (b, -1))):
            bp = sp.bezier_points[q]; sg = math.copysign(1, a.z); bp.co = p * S; bp.handle_left = (p - Vector((0, 0, sg * dr * L)) * 1) * S if q == 0 else (p - Vector((0, 0, sg * L))) * S
            bp.handle_right = (p + Vector((0, 0, sg * L))) * S
        cu.bevel_depth = r * S; cu.bevel_resolution = 2; cu.resolution_u = 8; cu.materials.append(M["wire"])
        o = bpy.data.objects.new("wire", cu); sc.collection.objects.link(o); return o
    return module, wire

class S09(Shot):
    """The unit clips onto a DIN rail in a control cabinet."""
    clip, cyc, lens, lights, wstr = True, None, 52, 0, 0.75
    def setup(self):
        mod, wire = cabinet(self)
        for i in range(3): mod(-100 - i * 18, 17.5, 88, 52)
        for i in range(9): mod(112 + i * 8.2, 8.0, 70, 40, "tb", "pale")
        mod(226, 56, 122, 98, "duct")
        studio.area(self.sc, (-4.5, -5.5, 4.5), (0, .6, 0), 3.4, 300, (1, .985, .96), 3.0, "key"); studio.area(self.sc, (5, -3.4, 2.4), (0, .6, 0), 1.2, 170, (.9, .95, 1), 4.0, "side")
        self.extra = {"rail": lambda: Vector((-.95, 1.5, 0)), "unit": lambda: Vector((0, 0, 0))}
    CLICK = 2.45
    def frame(self, t, u):
        a = sss((t - 0.05) / 1.75); snap = seg(t, 1.80, self.CLICK, lambda q: clamp(q) ** 2.2)
        rec = math.exp(-max(0, t - self.CLICK) * 16) * math.sin(max(0, t - self.CLICK) * 60) * 0.006 if t > self.CLICK else 0
        tilt = math.radians(-9) * (1 - snap); y = lerp(-3.0, 0.03, a) * (1 - snap) + 0.0 * snap - rec
        piv = Vector((0, 1.47, 0.20))                                     # upper rail edge
        base = Matrix.Translation((-0.30, 0, 0)) @ UP
        self.root.matrix_world = Matrix.Translation((0, y, 0)) @ Matrix.Translation(piv) @ Matrix.Rotation(tilt, 4, "X") @ Matrix.Translation(-piv) @ base
        e = ss(u); self.look(lerp(35, 27, e), lerp(9, 6, e), lerp(7.0, 5.9, e), (0.10, .5, 0.02), sx=lerp(-.10, -.16, e))
        on = seg(t, self.CLICK + .25, self.CLICK + .5); estr("pwrled", 3.0 * on); estr("ledlink", 5 * on)

class S10(Shot):
    """Slow orbit for the dimension lines (drawn in the overlay)."""
    lens, cyc_az = 62, 31
    def setup(self):
        hw = W / 2
        self.anch.update({"fbl": (-hw, 0, 0), "fbr": (hw, 0, 0), "ftl": (-hw, 0, H), "ftr": (hw, 0, H), "bbr": (hw, D, 0), "btr": (hw, D, H), "bbl": (-hw, D, 0), "btl": (-hw, D, H),
                          "w0": (-hw, -16, 0), "w1": (hw, -16, 0), "d0": (hw + 16, 0, 0), "d1": (hw + 16, D, 0), "h0": (-hw - 12, 0, 0), "h1": (-hw - 12, 0, H)})
    def frame(self, t, u):
        self.look(lerp(27, 35, ss(u)), 24, lerp(6.9, 6.6, ss(u)), (0, .6, .26), sx=-0.135)
        estr("pwrled", 2.0)

class S11(Shot):
    """Upright unit, air rising through the fins."""
    lens, cyc_az = 60, 62
    def setup(self):
        self.root.matrix_world = Matrix.Translation((-0.30, 0, W / 2 * S)) @ UP
        self.rib = []; rnd = random.Random(8); m = bpy.data.materials.new("air"); m.use_nodes = True; nt = m.node_tree
        b = nt.nodes["Principled BSDF"]; g = nt.nodes.new("ShaderNodeNewGeometry"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); mr = nt.nodes.new("ShaderNodeMapRange"); cr = nt.nodes.new("ShaderNodeValToRGB")
        nt.links.new(g.outputs["Position"], sep.inputs[0]); nt.links.new(sep.outputs["Z"], mr.inputs["Value"]); mr.inputs["From Min"].default_value = 0.0; mr.inputs["From Max"].default_value = 2.1
        nt.links.new(mr.outputs[0], cr.inputs[0]); e = cr.color_ramp.elements; e[0].color = (0.05, 0.36, 1, 1); e[1].color = (1, 0.55, 0.26, 1); q = cr.color_ramp.elements.new(.55); q.color = (.62, .72, .95, 1)
        nt.links.new(cr.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1.5; b.inputs["Alpha"].default_value = 0.42; b.inputs["Specular IOR Level"].default_value = 0; b.inputs["Base Color"].default_value = (0, 0, 0, 1)
        tp = bpy.data.curves.new("taper", "CURVE"); tp.dimensions = "2D"; s_ = tp.splines.new("POLY"); s_.points.add(4)
        for i, (x, y) in enumerate(((0, 0), (.3, .45), (.7, 1), (.93, .7), (1, 0))): s_.points[i].co = (x, y, 0, 1)
        to = bpy.data.objects.new("taper", tp); self.sc.collection.objects.link(to); to.hide_render = True
        for i in range(22):
            yc = (D - (12.1 + 5.0 * i) - 2.5) * S; cu = bpy.data.curves.new("air", "CURVE"); cu.dimensions = "3D"; sp = cu.splines.new("NURBS"); n = 9; sp.points.add(n - 1)
            ph = rnd.random() * 6
            for q in range(n):
                f = q / (n - 1); z = lerp(-.02, 2.35, f); over = clamp((f - .74) / .26)
                sp.points[q].co = (0.292 + .10 * over * math.sin(ph + f * 5), yc + .07 * over * math.sin(ph * 2 + f * 6), z, 1)
            sp.use_endpoint_u = True; sp.order_u = 4; cu.resolution_u = 10; cu.bevel_depth = 0.0105; cu.bevel_resolution = 1; cu.taper_object = to; cu.taper_radius_mode = "MULTIPLY" if False else "OVERRIDE"
            cu.use_map_taper = True; cu.materials.append(m); o = bpy.data.objects.new("air", cu); self.sc.collection.objects.link(o); o.visible_shadow = False
            o["ph"] = rnd.random(); o["sp"] = rnd.uniform(.42, .6); self.rib.append(o)
        self.extra = {"finmid": lambda: Vector((.3, .7, .9))}
    def frame(self, t, u):
        self.look(lerp(74, 58, ss(u)), lerp(9, 12, ss(u)), lerp(7.4, 8.0, ss(u)), (0.05, .66, 1.04), sx=-0.16)
        for o in self.rib:
            p = ((t * o["sp"] + o["ph"]) % 1.0) * 1.42; a, b = clamp(p - .42), clamp(p); o.data.bevel_factor_start, o.data.bevel_factor_end = a, b
            o.hide_render = (b - a) < .02
        estr("pwrled", 2.0)

# ---------------------------------------------------------------- 04 expansion
class S12(Shot):
    """Upside down, cover off: three M.2 cards hover over the board."""
    internals, lens, cyc_az = True, 58, -38
    def setup(self):
        self.flip = Matrix.Translation((0, 1.41, .60)) @ Matrix.Rotation(math.pi, 4, "X")
        self.root.matrix_world = self.flip                                  # rests on the fins, underside up, front at the back
        self.root.matrix_world = Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Translation((0, -1.41, 0)) @ self.flip
        self.cards = []
        P = lambda px, py: (87.0 - (px - 30) / 7.15, (917 - py) / 7.15 + 1.0)
        for nm, w, l, kind, (sx, sy) in (("B", 30, 52, "can", P(803, 634)), ("E", 22, 30, "can", P(980, 634)), ("M", 22, 80, "ssd", P(415, 640))):
            c = product.m2_card(self.k, w, l, kind, "m2_" + nm); c.parent = self.root
            c.matrix_local = Matrix.Translation(Vector((sx, sy, 32.0)) * S) @ Matrix.Rotation(math.pi, 4, "Y"); c["z"] = 32.0 * S; self.cards.append(c)
            self.extra["m2" + nm] = (lambda c_=c, l_=l: c_.matrix_world @ (Vector((0, l_ * .62, 2.5)) * S))
        self.out_i = self.outline("idoor", 'B', rrect(AU(569.5), AZ(292), 81.0, 19.0, 0.5, 3), w=0.9, n=0.3)
    def frame(self, t, u):
        c = sss((t - 0.1) / 1.5); cv = self.G["cover"]; cv.location = (0, 1.5 * c * 0.0, -1.5 * c); hide(cv, c > .985)
        cv.rotation_euler = (math.radians(-28) * c, 0, 0)
        for i, o in enumerate(self.cards):
            a = eo((t - 1.0 - .32 * i) / 1.3); lift = lerp(1.6, 0.42 + .05 * i, a) - .10 * ss((t - 3.0) / 3.0); o.location.z = o["z"] - lift; hide(o, a <= 0.001)
        e = ss(u); self.look(lerp(-28, -48, e), lerp(30, 38, e), lerp(7.5, 7.2, e), (0, .72, .60), sx=-0.17, sy=-0.012)
        self.outline_set("idoor", seg(t, 3.7, 4.1), [self.out_i])
    def anchors(self): return super().anchors()

# ---------------------------------------------------------------- 05 remote management
class S13(Shot):
    """A row of units on a rail: the in-band link of one drops, the out-of-band channel stays up."""
    clip, cyc, lens, lights, wcol, wstr = True, None, 42, 0, (0.30, 0.42, 0.62), 0.16
    XS = (-2.1, -1.05, 0.0, 1.05, 2.1)
    def setup(self):
        cabinet(self, 900, (0.16, 0.20, 0.27))
        coll = bpy.data.collections.new("unit"); objs = [self.root] + list(self.root.children_recursive)
        for o in objs:
            for c in list(o.users_collection): c.objects.unlink(o)
            coll.objects.link(o)
        self.root.matrix_world = Matrix.Translation((-0.30, 0, 0)) @ UP
        for i, x in enumerate(self.XS):
            e = bpy.data.objects.new(f"inst{i}", None); e.instance_type = "COLLECTION"; e.instance_collection = coll; e.location = (x, 0, 0); self.sc.collection.objects.link(e)
        studio.area(self.sc, (-5, -5, 4.0), (0, .6, 0), 3.0, 210, (.80, .89, 1), 3.0, "key"); studio.area(self.sc, (5.5, -2.6, 2.4), (0, .6, 0), 1.0, 120, (.6, .78, 1), 4.0, "side")
        studio.area(self.sc, (0, -1.5, 4.2), (0, 1, 0), 6.0, 60, (.6, .78, 1), .6, "top")
        self.M["inb"] = mat("inb", (0, 0, 0), emit=(0.01, 0.24, 1.0), estr=2.6); self.M["oob"] = mat("oob", (0, 0, 0), emit=(1.0, 0.27, 0.01), estr=2.6)
        self.M["inbd"] = mat("inbd", (0.03, 0.05, 0.09), emit=(0.02, 0.10, 0.30), estr=.7); self.M["oobd"] = mat("oobd", (0.06, 0.04, 0.02), emit=(0.35, 0.12, 0.01), estr=.6); self.M["inbx"] = mat("inbx", (0.05, 0.06, 0.08), emit=(.2, .22, .26), estr=.25)
        self.lines = []
        hub = Vector((1.5, -0.45, 2.42))
        for i, x in enumerate(self.XS):
            for kind, dx in (("inb", -.10), ("oob", .12)):
                p0 = Vector((x + dx, -.02, .885)); P = [p0, p0 + Vector((0, -.12, .30)), Vector((lerp(x, hub.x, .3) + dx, -.40, 1.35)), Vector((hub.x + (x - hub.x) * .22 + dx * .8, hub.y, hub.z - .42)), hub + Vector(((x - hub.x) * .10 + dx * .6, 0, 0))]
                def mk(m, r):
                    cu = bpy.data.curves.new("link", "CURVE"); cu.dimensions = "3D"; sp = cu.splines.new("NURBS"); sp.points.add(4)
                    for q, p in enumerate(P): sp.points[q].co = (*p, 1)
                    sp.use_endpoint_u = True; sp.order_u = 4; cu.resolution_u = 16; cu.bevel_depth = r; cu.bevel_resolution = 1; cu.materials.append(self.M[m]); o = bpy.data.objects.new("link", cu); self.sc.collection.objects.link(o); o.visible_shadow = False; return o
                self.lines.append((i, kind, mk(kind + "d", .007), [mk(kind, .014) for _ in range(2)]))
        self.extra = {f"u{i}": (lambda x_=x: Vector((x_, 0, .95))) for i, x in enumerate(self.XS)}; self.extra["hub"] = lambda: hub.copy()
        self.extra["u3b"] = lambda: Vector((self.XS[3], 0, -.95))
    DROP = 2.2
    def frame(self, t, u):
        e = ss(u); self.look(lerp(-13, 7, e), lerp(4, 6, e), lerp(9.4, 8.7, e), (0, .3, .52), sy=0.0)
        for i, kind, base, pulses in self.lines:
            down = kind == "inb" and i == 3 and t > self.DROP
            base.data.materials[0] = self.M["inbx" if down else kind + "d"]
            grow = eo((t - .1 - i * .08) / .8); base.data.bevel_factor_end = max(.01, grow)
            if kind == "oob": sp, direction = .55, -1
            else: sp, direction = .7, 1
            for q, o in enumerate(pulses):
                p = (t * sp + i * .21 + q * .5 + (.13 if kind == "oob" else 0)) % 1.0; p = p * 1.2 - .1
                if direction < 0: p = 1 - p
                o.data.bevel_factor_start, o.data.bevel_factor_end = clamp(p - .09), clamp(p + .09)
                focus = kind == "oob" and i != 3 and t > self.DROP
                o.hide_render = down or t < .9 or (kind == "oob" and t < 1.4) or clamp(p + .09) - clamp(p - .09) < .01
        estr("pwrled", 3.0); estr("ledlink", 5)

# ---------------------------------------------------------------- end card
class S14(Shot):
    lens, cyc_az = 62, 30
    def frame(self, t, u):
        e = ss(u); self.look(lerp(33, 27, e), lerp(17, 19, e), lerp(8.0, 7.7, e), (0, .6, .30), sx=-0.20); estr("pwrled", 2.2); estr("ledlink", 5)

CLS = dict(s01=S01, s02=S02, s03=S03, s04=S04, s05=S05, s06=S06, s07=S07, s08=S08, s09=S09, s10=S10, s11=S11, s12=S12, s13=S13, s14=S14)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--shot", default="all"); ap.add_argument("--out", required=True); ap.add_argument("--samples", type=int, default=9)
    ap.add_argument("--res", default="1280x720"); ap.add_argument("--at", default="", help="preview: comma separated positions 0..1"); ap.add_argument("--force", action="store_true"); ap.add_argument("--anchors-only", action="store_true")
    ap.add_argument("--blend", default="", help="save the scene of the (single) shot as a .blend and exit")
    a = ap.parse_args(); res = tuple(int(x) for x in a.res.split("x")); todo = [s for s in SHOTS if a.shot == "all" or s[0] in a.shot.split(",")]
    for name, n in todo:
        d = os.path.join(a.out, name); os.makedirs(d, exist_ok=True); sc = studio.reset(); studio.render_setup(sc, res, a.samples, FPS)
        shot = CLS[name](sc, n / FPS); anchors = {}; sc.cycles.samples = round(a.samples * shot.spp)
        if a.blend: shot.frame(0, 0); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.blend)); return
        fr = range(n) if not a.at else [round(float(x) * (n - 1)) for x in a.at.split(",")]
        t0 = time.time(); done = 0
        for f in range(n) if not a.at else fr:
            shot.frame(f / FPS, f / (n - 1)); anchors[f] = shot.anchors()
        if not a.at: json.dump(anchors, open(os.path.join(d, "anchors.json"), "w"))
        if a.anchors_only: continue
        for f in fr:
            p = os.path.join(d, f"f_{f:04d}.png")
            if os.path.exists(p) and not a.force: continue
            shot.frame(f / FPS, f / (n - 1)); sc.cycles.seed = f % 7; sc.render.filepath = p + ".tmp.png"; bpy.ops.render.render(write_still=True); os.replace(p + ".tmp.png", p); done += 1
        print(f"SHOT {name} {done} frames {time.time() - t0:.0f}s", flush=True)

if __name__ == "__main__":
    main()
