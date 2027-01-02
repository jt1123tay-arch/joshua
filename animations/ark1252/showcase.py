"""
ARK-1252 rotating showcase (Blender / bpy, Cycles).

The ARK-1252 sits like a CPU in the middle of a circuit board. Four animated
application scenes stand on "chips" at the corners, linked to it by light pulses
running along the traces. The view goes round once and loops seamlessly. On the way it stops and
moves in at every set of ports and at every scene (see TOUR); the device turns over to show its underside.

    python showcase.py --out DIR --track                       # timing and port positions for the overlay
    python showcase.py --out DIR --still 0,900 --samples 32
    python showcase.py --out DIR --frames all --samples 64     # every frame; skips those already there
    python showcase_overlay.py --frames DIR --out ark1252_showcase.mp4

A GPU is used when there is one (--device). ark1252_kaggle.ipynb runs all of this on Kaggle.

Everything is modelled in millimetres (1 Blender unit = 100 mm). The ARK-1252 body
and port positions follow the dimension drawings in the datasheet (60 x 141 x 173 mm), the
colours of the ports the photos on the product page (USB 3.2 = USB 6 and 7, see the datasheet dated 31-Dec-2026).
"""
import argparse, math, os, random, sys
import bpy
import numpy as np
from mathutils import Vector, Matrix

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--frames", default="", help="A-B or all")
ap.add_argument("--step", type=int, default=1)
ap.add_argument("--first", type=int, default=0, help="with --step: skip this many frames first, to share the work")
ap.add_argument("--still", default="", help="comma separated frame numbers")
ap.add_argument("--samples", type=int, default=32)
ap.add_argument("--res", default="1080x1080")
ap.add_argument("--pace", type=float, default=1.0, help="stretch or shorten every stop, e.g. 1.2 = 20%% longer")
ap.add_argument("--fps", type=int, default=60)
ap.add_argument("--device", default="auto", choices=("auto", "gpu", "optix", "cuda", "cpu"),
                help="auto: GPU if one works, else CPU; gpu: stop if none works")
ap.add_argument("--track", action="store_true", help="write the on-screen port positions and the timing to DIR/track.json")
ap.add_argument("--cad", default="", help="part meshes of the real device (.npz); without it the model drawn below is used")
ap.add_argument("--open", type=float, default=-1, help="debug: how far the device is taken apart, 0..1")
ap.add_argument("--blend", default="")
ap.add_argument("--cam", default="", help="debug: azimuth,elevation,distance,tx,ty,tz[,lens] (deg, mm)")
args = ap.parse_args()

FPS = args.fps
# The stops, in order. Name, seconds standing still, degrees turned past the front view, camera elevation,
# distance (mm), the point looked at, in mm: towards the viewer, to the viewer's right, up; and the f-number.
TOUR = [("wide",       2.0, -35, 32, 1500, (0, 0, 64), 2.0),
        ("front",      7.4,   0, 14,  870, (82, 0, 111), 2.0),
        ("robot",      1.5,  38, 24,  590, (178, -23, 70), 1.2),       # applications: close to the scene, the device out of focus behind it
        ("top",        2.4,  90, 53,  500, (0, 0, 256), 2.0),        # from the side on which the print can be read
        ("bottom",     1.5,  90, 53,  605, (0, 0, 256), 2.0),        # the same side, the device turned over
        ("traffic",    1.5, 130, 24,  590, (178, -16, 70), 1.2),
        ("rear",       2.0, 180, 16,  900, (82, 0, 111), 2.0),
        ("amr",        1.5, 222, 24,  590, (178, -10, 70), 1.2),
        ("inspection", 1.5, 316, 24,  590, (178, 3, 70), 1.2),
        ("inside",     7.8, 320, 17, 1000, (82, 8, 454), 2.0),       # taken apart, the main board comes out and turns over
        ("open",       2.7, 323, 24, 1430, (0, 26, 158), 2.0),       # the board is back in place, heat flows, the device closes
        ("specs",      3.4, 325, 24, 1850, (0, 0, 170), 2.0)]        # the closed device below a table
if not args.cad:
    TOUR = [q for q in TOUR if q[0] != "inside"]
SHORT = dict(inside=1.6, top=1.05, specs=1.1)      # seconds to the next stop where there is little to turn; 2.1 elsewhere
STRAIGHT = ("top", "specs")               # no easing back on the way to the next stop
BACK = dict(amr=0.85)                      # how far the camera eases back on the way to the next stop (share of the distance); 0.16 elsewhere
NEARER = dict(top=1.07, bottom=0.87)              # focus behind or in front of the point looked at (share of the distance)
def build_tour():
    """[(arrive, leave, next arrival, stop, next stop)] in seconds, and the total length"""
    out, t = [], 0.0
    for i, a in enumerate(TOUR):
        b = TOUR[(i + 1) % len(TOUR)]; turned = (b[2] - a[2]) % 360
        go = t + a[1] * args.pace; nxt = go + max(SHORT.get(a[0], 2.1), 1.875 * turned / 64)      # never faster than 64 degrees/s
        out.append((t, go, nxt, a, b)); t = nxt
    return out, t
LEGS, TOTAL = build_tour()
N = int(round(TOTAL * FPS))               # frames in one loop: 0 .. N-1
CYCLES = max(1, round(TOTAL / 12))        # the scenes were timed for a 12 s loop, so they run this many times
S = 0.01                                  # mm -> Blender units
TAU = 2 * math.pi
random.seed(12)
HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(args.out, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ================================================================= materials
def mat(name, base, metal=0.0, rough=0.5, coat=0.0, emit=None, es=0.0, alpha=1.0, spec=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"].inputs
    b["Base Color"].default_value = (*base, 1)
    b["Metallic"].default_value = metal; b["Roughness"].default_value = rough
    b["Coat Weight"].default_value = coat; b["Coat Roughness"].default_value = 0.08
    b["Specular IOR Level"].default_value = spec
    b["Alpha"].default_value = alpha
    if emit:
        b["Emission Color"].default_value = (*emit, 1); b["Emission Strength"].default_value = es
    return m

M = dict(
    # board
    mask=mat("solder_mask", (0.004, 0.026, 0.095), rough=0.5, spec=0.28),
    fr4=mat("fr4", (0.42, 0.40, 0.20), rough=0.6),
    copper=mat("trace", (0.018, 0.17, 0.46), rough=0.45, spec=0.35),
    gold=mat("gold", (1.0, 0.70, 0.28), metal=1.0, rough=0.24),
    tin=mat("tin", (0.72, 0.73, 0.75), metal=1.0, rough=0.28),
    silk=mat("silkscreen", (0.86, 0.89, 0.92), rough=0.6),
    hole=mat("hole", (0.004, 0.004, 0.005), rough=0.9),
    ic=mat("ic", (0.018, 0.019, 0.022), rough=0.45),
    ictext=mat("ic_marking", (0.33, 0.35, 0.38), rough=0.6),
    cap=mat("mlcc", (0.50, 0.36, 0.22), rough=0.45),
    can=mat("elcap", (0.68, 0.70, 0.73), metal=0.9, rough=0.25),
    choke=mat("choke", (0.10, 0.105, 0.115), rough=0.55),
    ceramic=mat("package", (0.70, 0.735, 0.77), rough=0.42),
    # inside of the ARK-1252
    pcb=mat("ark_pcb", (0.006, 0.045, 0.022), rough=0.42, spec=0.4),
    cpu=mat("cpu", (0.62, 0.64, 0.67), metal=0.9, rough=0.22),
    die=mat("die", (0.09, 0.15, 0.27), metal=0.9, rough=0.10),
    substrate=mat("cpu_substrate", (0.008, 0.050, 0.055), rough=0.35, spec=0.5),
    underfill=mat("cpu_underfill", (0.012, 0.013, 0.016), rough=0.5),
    brass=mat("brass", (0.80, 0.58, 0.28), metal=1.0, rough=0.3),
    heatpad=mat("heatpad", (0.55, 0.57, 0.60), metal=0.9, rough=0.35),
    card=mat("card", (0.010, 0.014, 0.018), rough=0.4, spec=0.4),
    # ARK-1252
    ark=mat("ark_black", (0.018, 0.0185, 0.020), metal=0.35, rough=0.42),
    arkfin=mat("ark_fin", (0.030, 0.031, 0.033), metal=0.75, rough=0.36),
    silver=mat("ark_silver", (0.78, 0.79, 0.81), metal=1.0, rough=0.30),
    portmetal=mat("portmetal", (0.52, 0.53, 0.55), metal=1.0, rough=0.32),
    black=mat("black", (0.008, 0.008, 0.009), rough=0.5),
    usbblue=mat("usbblue", (0.015, 0.11, 0.62), rough=0.4),
    logo=mat("logo_blue", (0.006, 0.028, 0.15), rough=0.4),
    white=mat("white", (0.85, 0.86, 0.87), rough=0.45),
    jackg=mat("jack_line_out", (0.74, 0.76, 0.66), rough=0.35),
    jackp=mat("jack_mic", (0.86, 0.30, 0.30), rough=0.35),
    teal=mat("teal", (0.004, 0.105, 0.135), rough=0.4),
    plug=mat("plug_green", (0.045, 0.235, 0.165), rough=0.45),
    pwr=mat("pwr_led", (0.9, 0.9, 0.9), emit=(1, 1, 1), es=1.5),
    ledg=mat("led_green", (0.05, 0.3, 0.05), emit=(0.15, 1.0, 0.2), es=5),
    leda=mat("led_amber", (0.3, 0.15, 0.02), emit=(1.0, 0.45, 0.04), es=5),
    # scenes
    navy=mat("navy", (0.010, 0.050, 0.17), rough=0.38, coat=0.3),
    blue=mat("blue", (0.012, 0.17, 0.52), rough=0.38, coat=0.3),
    orange=mat("orange", (0.92, 0.25, 0.018), rough=0.4, coat=0.3),
    yellow=mat("yellow", (0.92, 0.58, 0.03), rough=0.42, coat=0.2),
    grey=mat("grey", (0.36, 0.38, 0.41), rough=0.45),
    dark=mat("darkgrey", (0.05, 0.054, 0.062), rough=0.45),
    alu=mat("alu", (0.62, 0.64, 0.67), metal=1.0, rough=0.33),
    belt=mat("belt", (0.028, 0.030, 0.034), rough=0.65),
    floor=mat("shopfloor", (0.50, 0.535, 0.565), rough=0.5),
    lane=mat("lane_paint", (0.012, 0.20, 0.55), rough=0.5),
    carton=mat("carton", (0.56, 0.36, 0.185), rough=0.75),
    tape=mat("tape", (0.74, 0.56, 0.36), rough=0.5),
    skin=mat("skin", (0.62, 0.38, 0.26), rough=0.6),
    grass=mat("grass", (0.16, 0.36, 0.13), rough=0.85),
    leaf=mat("leaf", (0.055, 0.25, 0.075), rough=0.8),
    trunk=mat("trunk", (0.20, 0.115, 0.06), rough=0.8),
    asphalt=mat("asphalt", (0.060, 0.065, 0.075), rough=0.8),
    glass=mat("glass", (0.03, 0.10, 0.19), rough=0.08, coat=0.6),
    fence=mat("fence_panel", (0.55, 0.75, 0.9), rough=0.05, alpha=0.16),
    lamp=mat("lamp_white", (1, 1, 1), emit=(0.92, 0.97, 1.0), es=6),
    cyan=mat("cyan_light", (0.1, 0.6, 0.8), emit=(0.10, 0.72, 1.0), es=4),
    red=mat("red_light", (0.5, 0.02, 0.02), emit=(1.0, 0.05, 0.03), es=3),
    redoff=mat("red_off", (0.22, 0.015, 0.012), rough=0.3),
    amberoff=mat("amber_off", (0.28, 0.13, 0.01), rough=0.3),
)

# =========================================================== geometry helper
class Geo:
    """Collects primitives (mm) and builds one object per bevel width."""
    def __init__(self):
        self.g = {}

    def add(self, V, F, m, b=0.0, X=None):
        vs, fs, ms = self.g.setdefault(round(b, 3), ([], [], []))
        o = len(vs)
        vs.extend((X @ Vector(v)) if X is not None else Vector(v) for v in V)
        fs.extend(tuple(o + i for i in f) for f in F)
        ms.extend([m] * len(F))
        return self

    def box(self, c, s, m, b=0.0, X=None):
        x, y, z = c; a, d, h = s[0] / 2, s[1] / 2, s[2] / 2
        V = [(x + i * a, y + j * d, z + k * h) for k in (-1, 1) for j in (-1, 1) for i in (-1, 1)]
        F = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
        return self.add(V, F, m, b, X)

    def prism(self, pts, z0, z1, m, b=0.0, X=None):
        if sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1])) < 0:
            pts = pts[::-1]
        n = len(pts)
        V = [(x, y, z0) for x, y in pts] + [(x, y, z1) for x, y in pts]
        F = [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
        F += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        return self.add(V, F, m, b, X)

    def cyl(self, c, r, h, m, axis="Z", n=24, b=0.0, r2=None, X=None):
        r2 = r if r2 is None else r2
        V = [(r * math.cos(TAU * i / n), r * math.sin(TAU * i / n), -h / 2) for i in range(n)]
        V += [(r2 * math.cos(TAU * i / n), r2 * math.sin(TAU * i / n), h / 2) for i in range(n)]
        F = [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
        F += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        R = {"Z": Matrix.Identity(4), "X": Matrix.Rotation(math.pi / 2, 4, "Y"),
             "Y": Matrix.Rotation(-math.pi / 2, 4, "X")}[axis]
        T = Matrix.Translation(c) @ R
        return self.add(V, F, m, b, X @ T if X is not None else T)

    def ball(self, c, r, m, n=16, X=None, half=False):
        rx, ry, rz = r if isinstance(r, tuple) else (r, r, r)
        k = n // 2; lat = [(-90 if not half else 0) + (180 if not half else 90) * j / k for j in range(k + 1)]
        V = [(c[0] + rx * math.cos(math.radians(a)) * math.cos(TAU * i / n),
              c[1] + ry * math.cos(math.radians(a)) * math.sin(TAU * i / n),
              c[2] + rz * math.sin(math.radians(a))) for a in lat for i in range(n)]
        F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)
             for j in range(k) for i in range(n)]
        return self.add(V, F, m, 0.0, X)

    def tube(self, a, b, r, m, n=12, r2=None):
        a, b = Vector(a), Vector(b); d = b - a
        X = Matrix.Translation((a + b) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        return self.cyl((0, 0, 0), r, d.length, m, n=n, r2=r2, X=X)

    def build(self, name, parent=None, smooth=True):
        obs = []
        for b, (V, F, ms) in self.g.items():
            me = bpy.data.meshes.new(name)
            me.from_pydata([tuple(v * S) for v in V], [], F)
            slots = []
            for m in ms:
                if m not in slots:
                    slots.append(m); me.materials.append(M[m])
            me.polygons.foreach_set("material_index", [slots.index(m) for m in ms])
            ob = bpy.data.objects.new(f"{name}_{b}", me); sc.collection.objects.link(ob)
            if b > 0:
                me.shade_smooth()
                bv = ob.modifiers.new("bevel", "BEVEL")
                bv.width = b * S; bv.segments = 2; bv.limit_method = "ANGLE"
                bv.angle_limit = math.radians(35); bv.harden_normals = True
            elif smooth:
                me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(35))
            ob.parent = parent
            obs.append(ob)
        return obs

def rrect(w, h, r, n=5, cx=0, cy=0):
    pts = []
    for qx, qy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + qx * (w / 2 - r) + r * math.cos(a), cy + qy * (h / 2 - r) + r * math.sin(a)))
    return pts

def empty(name, loc=(0, 0, 0), rz=0.0, parent=None, scale=1.0):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e)
    e.location = Vector(loc) * S; e.rotation_euler = (0, 0, math.radians(rz)); e.scale = (scale,) * 3
    e.parent = parent
    return e

FONTS = os.path.join(HERE, "fonts")
FONT_B = bpy.data.fonts.load(os.path.join(FONTS, "Inter-Bold.otf"))
FONT_M = bpy.data.fonts.load(os.path.join(FONTS, "Inter-SemiBold.otf"))

def text(body, size, m, X, parent=None, align="CENTER", font=None, spacing=1.0):
    """X: matrix in mm; the text lies in its local XY plane, facing +Z."""
    cu = bpy.data.curves.new("txt", "FONT"); cu.body = body
    cu.size = size * S; cu.align_x = align; cu.align_y = "CENTER"; cu.space_character = spacing
    cu.font = font or FONT_B
    cu.materials.append(M[m])
    ob = bpy.data.objects.new("txt_" + body, cu); sc.collection.objects.link(ob)
    X = X.copy(); X.translation = X.translation * S
    ob.parent = parent; ob.matrix_basis = X
    return ob

def T(x, y, z):
    return Matrix.Translation((x, y, z))
def Rz(d):
    return Matrix.Rotation(math.radians(d), 4, "Z")

# ================================================================= animation
ANIM = []     # callables f(tau) run for every frame; tau in [0, 1)
KEYS = []     # (object or socket, data path)
def animate(ob, *paths):
    for p in paths:
        KEYS.append((ob, p))

def smooth(t):
    t = max(0.0, min(1.0, t)); return t * t * t * (t * (6 * t - 15) + 10)
def lerp(a, b, t):
    return a + (b - a) * t

# =============================================================== circuit board
HB, CH, TH = 216.0, 42.0, 5.0              # half size, corner chamfer, thickness
PC, PH, PZ = 134.0, 62.0, 9.0              # scene chip centre, half size, top height
SCENE_S = PH / 55.0                        # scenes are modelled on a 110 mm square
DX, DY, DZ = 45.0, 92.0, 8.0               # centre package half sizes, top height

board = [(-HB + CH, -HB), (HB - CH, -HB), (HB, -HB + CH), (HB, HB - CH),
         (HB - CH, HB), (-HB + CH, HB), (-HB, HB - CH), (-HB, -HB + CH)]
g = Geo()
g.prism(board, -TH, -TH + 1.4, "mask")
g.prism([(x * 0.9985, y * 0.9985) for x, y in board], -TH + 1.4, -1.4, "fr4")
g.prism(board, -1.4, 0, "mask")

OCC = np.zeros((2 * int(HB) + 2, 2 * int(HB) + 2), bool)     # 1 mm keep-out raster
def keep(x0, y0, x1, y1, pad=1.5):
    a = lambda v: int(max(0, min(OCC.shape[0], round(v + HB))))
    OCC[a(min(x0, x1) - pad):a(max(x0, x1) + pad), a(min(y0, y1) - pad):a(max(y0, y1) + pad)] = True
def is_free(x0, y0, x1, y1, pad=1.0):
    a = lambda v: int(max(0, min(OCC.shape[0], round(v + HB))))
    if min(x0, y0) < -HB + 4 or max(x1, y1) > HB - 4:
        return False
    if max(abs(x0), abs(x1)) + max(abs(y0), abs(y1)) > 2 * HB - CH - 6:
        return False
    return not OCC[a(x0 - pad):a(x1 + pad), a(y0 - pad):a(y1 + pad)].any()

keep(-DX - 7, -DY - 7, DX + 7, DY + 7)
for sx in (-1, 1):
    for sy in (-1, 1):
        keep(sx * PC - PH - 7, sy * PC - PH - 7, sx * PC + PH + 7, sy * PC + PH + 7)

def ring(gg, x, y, r, ri, m="gold", n=20):
    V, F = [], []
    for i in range(n):
        c, s = math.cos(TAU * i / n), math.sin(TAU * i / n)
        V += [(x + r * c, y + r * s, 0.12), (x + ri * c, y + ri * s, 0.12)]
        j = (i + 1) % n; F.append((2 * i, 2 * j, 2 * j + 1, 2 * i + 1))
    gg.add(V, F, m)
    gg.add([(x + ri * math.cos(TAU * i / n), y + ri * math.sin(TAU * i / n), 0.10) for i in range(n)],
           [tuple(range(n))], "hole")

# mounting holes, screws and feet at the chamfered corners
for sx in (-1, 1):
    for sy in (-1, 1):
        x, y = sx * (HB - 9), sy * (HB - CH - 14)
        ring(g, x, y, 5.2, 2.6, n=28); keep(x - 6, y - 6, x + 6, y + 6)
        x, y = sx * (HB - CH - 14), sy * (HB - 9)
        ring(g, x, y, 5.2, 2.6, n=28); keep(x - 6, y - 6, x + 6, y + 6)
        g.cyl((sx * 150, sy * 150, -TH - 6), 7, 12, "alu", n=6)

# IC packages carrying the scenes and the ARK-1252 (gull-wing leads all round)
def package(gg, cx, cy, hx, hy, top, pitch=6.0):
    gg.prism(rrect(2 * hx, 2 * hy, 5, cx=cx, cy=cy), 1.2, top, "ceramic", b=0.7)
    for ax in (0, 1):
        L, W = (hx, hy) if ax == 0 else (hy, hx)
        n = int((2 * L - 14) // pitch)
        for i in range(n + 1):
            u = (i - n / 2) * pitch
            for sgn in (-1, 1):
                for off, z, sz, sh in ((1.6, 4.6, 3.6, 0.8), (3.2, 2.6, 0.9, 4.6), (4.6, 0.45, 3.4, 0.8)):
                    p = (cx + u, cy + sgn * (W + off), z) if ax == 0 else (cx + sgn * (W + off), cy + u, z)
                    s = (2.4, sz, sh) if ax == 0 else (sz, 2.4, sh)
                    gg.box(p, s, "gold")
package(g, 0, 0, DX, DY, DZ)
for sx in (-1, 1):
    for sy in (-1, 1):
        package(g, sx * PC, sy * PC, PH, PH, PZ)

# a line of light round each platform, on while its application is shown
RIM = {}                                                         # stop -> strength of the light
for stop_, sx, sy in (("inspection", 1, -1), ("robot", -1, -1), ("traffic", -1, 1), ("amr", 1, 1)):
    m = M["rim_" + stop_] = mat("rim_" + stop_, (0.55, 0.60, 0.65), rough=0.4, emit=(0.045, 0.56, 1.0))
    RIM[stop_] = m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]; animate(RIM[stop_], "default_value")
    gr = Geo(); o, i_ = (rrect(2 * q, 2 * q, c, cx=sx * PC, cy=sy * PC) for q, c in ((PH - 0.8, 4.2), (PH - 2.5, 2.5))); n = len(o)
    V = [(*q, PZ + z) for ps, z in ((o, 0.02), (o, 0.5), (i_, 0.5), (i_, 0.02)) for q in ps]
    gr.add(V, [(a * n + j, a * n + (j + 1) % n, (a + 1) * n + (j + 1) % n, (a + 1) * n + j) for a in range(3) for j in range(n)], "rim_" + stop_)
    gr.build("rim_" + stop_, smooth=False)

# ---------------------------------------------------------------- data buses
def offset_path(pts, d):
    out = []
    for i, p in enumerate(pts):
        n = []
        for a, b in ((i - 1, i), (i, i + 1)):
            if a >= 0 and b < len(pts):
                v = Vector(pts[b]) - Vector(pts[a]); v.normalize(); n.append(Vector((-v.y, v.x)))
        m = (n[0] + n[-1]).normalized(); out.append(Vector(p) + m * d / max(0.3, m.dot(n[0])))
    return out

def ribbon(V, F, SV, pts, w, z, s0=0.0):
    L, R = offset_path(pts, w / 2), offset_path(pts, -w / 2); o = len(V); s = s0
    for i, p in enumerate(pts):
        if i:
            s += (Vector(p) - Vector(pts[i - 1])).length
        V += [(L[i].x * S, L[i].y * S, z * S), (R[i].x * S, R[i].y * S, z * S)]; SV += [s, s]
        if i:
            a = o + 2 * i; F.append((a - 2, a - 1, a + 1, a))

def pulse_mat(name, col, lam=74.0, cycles=9):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nd, lk = nt.nodes, nt.links.new
    b = nd["Principled BSDF"]
    b.inputs["Base Color"].default_value = (col[0] * 0.25, col[1] * 0.25, col[2] * 0.25, 1)
    b.inputs["Roughness"].default_value = 0.35
    at = nd.new("ShaderNodeAttribute"); at.attribute_name = "s"
    def math_(op, a, v):
        n = nd.new("ShaderNodeMath"); n.operation = op; lk(a, n.inputs[0])
        if v is not None:
            n.inputs[1].default_value = v
        return n
    d = math_("DIVIDE", at.outputs["Fac"], lam)
    ph = math_("SUBTRACT", d.outputs[0], 0.0)
    fr = math_("FRACT", ph.outputs[0], None)
    pw = math_("POWER", fr.outputs[0], 5.0)
    mu = math_("MULTIPLY_ADD", pw.outputs[0], 3.6); mu.inputs[2].default_value = 0.32
    b.inputs["Emission Color"].default_value = (*col, 1)
    lk(mu.outputs[0], b.inputs["Emission Strength"])
    sock = ph.inputs[1]
    ANIM.append(lambda t: setattr(sock, "default_value", t * cycles)); animate(sock, "default_value")
    return m
M["bus"] = pulse_mat("bus", (0.06, 0.62, 1.0))
M["bus2"] = pulse_mat("bus2", (1.0, 0.42, 0.05), lam=92.0, cycles=7)

for key, lines in (("bus", (0, 1, 2, 4)), ("bus2", (3,))):
    V, F, SV = [], [], []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for k in lines:
                o = (k - 2) * 4.2
                # out of the long side of the centre package, up to the scene chip's inner edge
                ribbon(V, F, SV, [(sx * (DX + 6.5), sy * (24 - o)), (sx * (104 + o * 0.4), sy * (24 - o)),
                                  (sx * (PC - 4 + o), sy * (50 - o * 0.2)), (sx * (PC - 4 + o), sy * (PC - PH - 6.5))],
                       1.9, 0.16, s0=k * 13)
                # out of the short side, across to the chip's other inner edge
                ribbon(V, F, SV, [(sx * (24 - o), sy * (DY + 6.5)), (sx * (24 - o), sy * (116 - o * 0.4)),
                                  (sx * (46 - o * 0.2), sy * (PC + 14 - o)), (sx * (PC - PH - 6.5), sy * (PC + 14 - o))],
                       1.9, 0.16, s0=k * 13 + 30)
    me = bpy.data.meshes.new(key); me.from_pydata(V, [], F); me.materials.append(M[key])
    at = me.attributes.new("s", "FLOAT", "POINT"); at.data.foreach_set("value", SV)
    sc.collection.objects.link(bpy.data.objects.new(key, me))
for sx in (-1, 1):
    for sy in (-1, 1):
        keep(sx * DX, sy * 12, sx * 112, sy * 36); keep(sx * 90, sy * 20, sx * (PC + 9), sy * 72)
        keep(sx * 12, sy * DY, sx * 38, sy * 124); keep(sx * 20, sy * 112, sx * 72, sy * (PC + 27))

# ------------------------------------------------------------- big components
def chip(gg, x, y, w, h, label="", pins=True, z=2.4, rot=0):
    gg.box((x, y, z / 2 + 0.3), (w, h, z), "ic", b=0.25)
    gg.cyl((x - w / 2 + 2, y + h / 2 - 2, z + 0.32), 0.7, 0.06, "ictext", n=12)
    if pins:
        for i in range(int((w - 2) // 1.8)):
            u = x - w / 2 + 1.6 + i * 1.8
            for sgn in (-1, 1):
                gg.box((u, y + sgn * (h / 2 + 0.8), 0.5), (0.8, 1.9, 0.7), "tin")
        for i in range(int((h - 2) // 1.8)):
            u = y - h / 2 + 1.6 + i * 1.8
            for sgn in (-1, 1):
                gg.box((x + sgn * (w / 2 + 0.8), u, 0.5), (1.9, 0.8, 0.7), "tin")
    if label:
        text(label, min(w / len(label) * 1.25, 3.4), "ictext", T(x, y, z + 0.36) @ Rz(rot), font=FONT_M)
    keep(x - w / 2 - 2, y - h / 2 - 2, x + w / 2 + 2, y + h / 2 + 2)

def module(gg, x, y, w, h, z, chips, label, rot):
    """small daughter board (CSODIMM / M.2) lying in a socket; gold fingers on the -x side"""
    gg.box((x, y, z), (w, h, 1.2), "mask", b=0.15)
    gg.box((x - w / 2 - 1.2, y, z / 2 + 0.7), (4.4, h + 5, z + 1.6), "ic", b=0.3)
    for i in range(int(h // 1.5) - 1):
        gg.box((x - w / 2 + 1.9, y - h / 2 + 1.6 + i * 1.5, z + 0.62), (2.2, 0.8, 0.08), "gold")
    for cx, cy, cw, ch in chips:
        gg.box((x + cx, y + cy, z + 1.2), (cw, ch, 1.3), "ic", b=0.2)
    text(label, 3.0, "silk", T(x + w / 2 - 2.6, y, z + 0.66) @ Rz(rot), font=FONT_M)
    keep(x - w / 2 - 4, y - h / 2 - 3, x + w / 2 + 2, y + h / 2 + 3)

# right strip: memory. left strip: M.2 slots. front: edge fingers. back: power stage.
module(g, 178, 0, 34, 74, 4.0, [(1.5, yy, 11, 12) for yy in (-27, -11, 11, 27)] + [(1, 0, 4, 6)], "DDR5 CSODIMM", 90)
module(g, -174, -17, 44, 24, 3.4, [(-9, 0, 12, 14), (6, 0, 12, 14)], "M.2 NVMe", 90)
module(g, -174, 20, 44, 30, 3.4, [(-8, -6, 13, 11), (-8, 7, 13, 9), (8, 0, 14, 18)], "M.2 5G / AI", 90)
for i in range(25):
    x = (i - 12) * 4.0
    g.box((x, -HB + 6.0, 0.10), (2.6, 11.0, 0.2), "gold")
keep(-54, -HB, 54, -HB + 13)
chip(g, 0, -178, 24, 24, "EDGE AI")
chip(g, 0, 138, 17, 17, "PMIC")
for x in (-40, -24, 24, 40):
    y = 196
    g.box((x, y, 4.2), (12, 12, 8), "choke", b=0.8); keep(x - 7, y - 7, x + 7, y + 7)
for x in (-8, 8):
    g.cyl((x, 193, 6.2), 5.6, 12, "can", n=28, b=0.5); g.box((x, 193, 0.6), (12, 12, 1.2), "ic", b=0.2)
    g.box((x + 2.9, 193, 12.24), (3.4, 7.6, 0.06), "ic"); keep(x - 7, 186, x + 7, 200)
chip(g, 0, 168, 15, 11, "", rot=180)

# ---------------------------------------------------------------- silkscreen
LABELS = [("AI INSPECTION", 1, -1), ("ROBOT CELL", -1, -1), ("SMART TRAFFIC", -1, 1), ("AMR LOGISTICS", 1, 1)]
for lbl, sx, sy in LABELS:
    x, y = sx * (PC - 30), sy * (HB - 9.5)
    text(lbl, 9.2, "silk", T(x, y, 0.15) @ Rz(0 if sy < 0 else 180), spacing=1.06)
    keep(x - 42, y - 5, x + 42, y + 5)
text("ARK-1252", 11.5, "silk", T(0, -148, 0.15), spacing=1.03); keep(-34, -155, 34, -141)

# ------------------------------------------------------ small parts and traces
def small_part(gg):
    k = random.random(); x, y = random.uniform(-HB, HB), random.uniform(-HB, HB); r = random.random() < 0.5
    if k < 0.10:
        w, h = 9.0, 7.0
        if not is_free(x - 7, y - 6, x + 7, y + 6):
            return
        gg.box((x, y, 1.3), (w, h, 2.0), "ic", b=0.2)
        for i in range(4):
            for sgn in (-1, 1):
                gg.box((x - 3 + i * 2, y + sgn * 4.3, 0.5), (0.9, 2.0, 0.6), "tin")
        keep(x - 5, y - 6, x + 5, y + 6)
    elif k < 0.15:
        if not is_free(x - 5, y - 5, x + 5, y + 5):
            return
        gg.cyl((x, y, 4.0), 3.6, 7.4, "can", n=24, b=0.4); keep(x - 4, y - 4, x + 4, y + 4)
    else:
        n = random.choice((1, 2, 3, 4)); p = 3.4
        w, h = (n * p, 6) if r else (6, n * p)
        if not is_free(x - w / 2 - 1, y - h / 2 - 1, x + w / 2 + 1, y + h / 2 + 1):
            return
        body = random.choice(("cap", "cap", "ic", "dark"))
        for i in range(n):
            o = (i - (n - 1) / 2) * p
            c = (x + o, y) if r else (x, y + o)
            a = (1.9, 2.6, 1.5) if r else (2.6, 1.9, 1.5)
            gg.box((*c, 0.8), a, body)
            for sgn in (-1, 1):
                e = (c[0], c[1] + sgn * 1.75, 0.8) if r else (c[0] + sgn * 1.75, c[1], 0.8)
                gg.box(e, (1.95, 0.95, 1.6) if r else (0.95, 1.95, 1.6), "tin")
        keep(x - w / 2, y - h / 2, x + w / 2, y + h / 2)

TV, TF, TS = [], [], []
DIRS = [Vector((math.cos(i * math.pi / 4), math.sin(i * math.pi / 4))) for i in range(8)]
def try_trace():
    n = random.choice((1, 1, 2, 3, 4, 6)); k = random.randrange(8)
    p = Vector((random.uniform(-HB, HB), random.uniform(-HB, HB))); pts = [p]
    for _ in range(random.choice((1, 2, 2, 3))):
        p = p + DIRS[k % 8] * random.uniform(10, 60); pts.append(p); k += random.choice((-1, 1))
    lines = [offset_path(pts, (i - (n - 1) / 2) * 2.5) for i in range(n)]
    cells = set()
    for ln in lines:
        for a, b in zip(ln, ln[1:]):
            for j in range(int((b - a).length / 0.8) + 2):
                q = a.lerp(b, min(1.0, j * 0.8 / max((b - a).length, 0.1)))
                if max(abs(q.x), abs(q.y)) > HB - 5 or abs(q.x) + abs(q.y) > 2 * HB - CH - 8:
                    return
                cells.add((int(round(q.x + HB)), int(round(q.y + HB))))
    if any(OCC[c] for c in cells):
        return
    for ln in lines:
        ribbon(TV, TF, TS, ln, 1.0, 0.07)
        for e in (ln[0], ln[-1]):
            ring(g, e.x, e.y, 1.15, 0.5, n=12)
    for x, y in cells:
        OCC[max(0, x - 1):x + 2, max(0, y - 1):y + 2] = True
for tries, parts_ in ((5200, 420), (9000, 160), (4000, 0)):
    for _ in range(tries):
        try_trace()
    for _ in range(parts_):
        small_part(g)
me = bpy.data.meshes.new("traces"); me.from_pydata([tuple(v) for v in TV], [], TF); me.materials.append(M["copper"])
sc.collection.objects.link(bpy.data.objects.new("traces", me))
g.build("board")

# =================================================================== ARK-1252
ARK_S = 1.17                                                     # stylised: larger than the scenes
ark = empty("ARK-1252", (0, -70.5 * ARK_S, DZ), scale=ARK_S)     # x -30..30, y 0 (front)..141, z 0..173
def fp(u, v):
    return u - 30.0, 173.0 - v
LANV = (60.7, 84.8, 108.6)
SIDE = Matrix(((0, 0, 1, 0), (0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 0, 1)))      # reads downwards on the +X face
PART = {}                                                        # groups that come apart, see explode()
MID, FACE = (5.8, 70.0, 89.0), math.radians(-(90 - 40) + 7)      # centre of the board (mm); heading that shows the processor side to the viewer
CARDS = ("cpu", "memory", "nvme", "modem", "wifi")                      # on the board and moving with it
PIVOT = [empty("board_place", MID, parent=ark)]; PIVOT[0].rotation_euler.z = FACE
PIVOT += [empty("board_tilt", parent=PIVOT[0])]; PIVOT += [empty("board_spin", parent=PIVOT[1])]
PART["board"] = empty("part_board", tuple(-q for q in MID), parent=PIVOT[2])
def part(k):
    if k not in PART:
        PART[k] = empty("part_" + k, parent=PART["board"] if k in CARDS else ark)
    return PART[k]

def din_clip(a):
    a.box((0, 142.2, 92), (42, 2.4, 48.5), "alu", b=0.3)
    a.box((0, 145.6, 113.5), (42, 5.6, 2.2), "alu", b=0.3); a.box((0, 148.2, 110.6), (42, 1.8, 7), "alu", b=0.3)
    a.box((0, 146.0, 70.4), (42, 6.4, 2.0), "alu", b=0.3)
    for x, z in ((-8, 96), (8, 96), (0, 88)):
        a.cyl((x, 143.7, z), 2.6, 0.8, "tin", "Y", n=20)

def as_photographed(k, V, F, mi, names):
    """colours that the CAD file lacks or has wrong, from the photos on the product page"""
    mi = mi.copy(); c = V[F].mean(1); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    def put(sel, m):
        mi[sel] = names.index(m)
    was = lambda m: mi == names.index(m)
    if k == "front_30":                                              # the print is engraved 0.1 mm deep
        put((n[:, 1] < -0.99) & (abs(c[:, 1] - 0.1) < 0.02), "white")
    elif k == "top_31":
        put((n[:, 2] > 0.99) & (abs(c[:, 2] - 172.9) < 0.02), "white")
    elif k == "board_14":                                            # LAN3, USB 5 and 6: only USB 6 is USB 3.2
        put(was("usbblue") & (c[:, 0] < -3.7), "black")
    elif k in ("board_8", "board_9"):                                # LAN1 and 2, USB 1 to 4
        put(was("usbblue"), "black")
    elif k in ("board_16", "board_17"):                              # COM1 and 2
        put(was("dark"), "teal")
    elif k.startswith("cable_"):                                     # COM3 and 4
        put(was("usbblue"), "black")
    elif k in ("board_15", "board_18"):                              # remote switch and DC in
        put(was("dark"), "black"); put(was("portmetal"), "plug")
    return mi

def cad_model(path):
    """the real device: meshes named <group>_<number>, already in the frame of ark"""
    d = np.load(path); names = [str(q) for q in d["materials"]] + ["teal", "plug"]
    for k in sorted(q[:-2] for q in d.files if q.endswith("_v")):
        if k.startswith("cpu_") and "chip_rgb" in d:
            continue                                             # the processor has a picture of its face, see processor()
        same = dict(board_8=24, board_9=48).get(k)                 # the connectors of LAN1 and 2 are plain in the file: use the one of LAN3
        V, F, mi = (d[("board_14" if same else k) + q] for q in ("_v", "_f", "_m"))
        V = V + np.array((0, 0, same or 0), np.float32); mi = as_photographed(k, V, F, mi, names)
        me = bpy.data.meshes.new(k); me.vertices.add(len(V)); me.vertices.foreach_set("co", (V * S).astype(np.float32).ravel())
        me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel())
        me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3, dtype=np.int32))
        used = np.unique(mi)
        for q in used:
            me.materials.append(M[names[q]])
        me.update(calc_edges=True); me.polygons.foreach_set("material_index", np.searchsorted(used, mi).astype(np.int32))
        me.validate(); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(28))
        ob = bpy.data.objects.new("cad_" + k, me); sc.collection.objects.link(ob); ob.parent = part(k.rsplit("_", 1)[0])
    din = Geo(); din_clip(din); din.build("din_clip", part("clip"))      # from the drawing: the CAD file leaves it out
    cards(); small_parts(d)
    if "chip_rgb" in d:
        processor(d["chip_rgb"], d["chip_finish"], d["chip_light"])

def processor(rgb, finish, light, own=0.72):
    """the processor as a plate with a picture of the real one; finish: red = metal, green = roughness.
    The picture also shines by itself (own = how much), in the colours that the view transform turns back into the picture.
    On the board its top points to the front panel, like the package in the CAD file."""
    def image(name, px, color):
        h, w = px.shape[:2]; im = bpy.data.images.new(name, w, h, float_buffer=px.dtype != np.uint8); px = px / 255 if px.dtype == np.uint8 else px; im.colorspace_settings.name = color
        out = np.ones((h, w, 4), np.float32); out[..., :3] = px[::-1]; im.pixels.foreach_set(out.ravel()); im.update(); im.pack()
        n = nd.new("ShaderNodeTexImage"); n.image = im; n.extension = "EXTEND"; return n.outputs["Color"]
    m = mat("chip", (1, 1, 1), coat=0.25); M["chip"] = m; nt = m.node_tree; nd, lk = nt.nodes, nt.links.new; b = nd["Principled BSDF"].inputs
    dim = nd.new("ShaderNodeVectorMath"); dim.operation = "SCALE"; dim.inputs["Scale"].default_value = 1 - own
    lk(image("chip_face", rgb, "sRGB"), dim.inputs[0]); lk(dim.outputs[0], b["Base Color"])
    sep = nd.new("ShaderNodeSeparateColor"); lk(image("chip_finish", finish, "Non-Color"), sep.inputs[0])
    lk(sep.outputs["Red"], b["Metallic"]); lk(sep.outputs["Green"], b["Roughness"])
    hot("chip", lambda op, p, h: op("MULTIPLY", h, 1.6)); m = M["chip"]; m.cycles.emission_sampling = "NONE"
    nt = m.node_tree; nd, lk = nt.nodes, nt.links.new; to = nd["Material Output"].inputs["Surface"]; lit = nd["Principled BSDF"].outputs[0]
    glow = nd.new("ShaderNodeEmission"); lk(image("chip_light", np.minimum(light, 4), "Linear Rec.709"), glow.inputs["Color"]); glow.inputs["Strength"].default_value = own
    both = nd.new("ShaderNodeAddShader"); lk(lit, both.inputs[0]); lk(glow.outputs[0], both.inputs[1]); lk(both.outputs[0], to)
    (y0, y1), (z0, z1), (x0, x1) = (65.4, 100.4), (62.3, 87.4), (6.9, 7.7)
    V = [(x, y, z) for x in (x0, x1) for y, z in ((y0, z0), (y1, z0), (y1, z1), (y0, z1))]
    F = [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me = bpy.data.meshes.new("chip"); me.from_pydata([tuple(q * S for q in v) for v in V], [], F); me.materials.append(m)
    uv = me.uv_layers.new(name="UVMap").data
    for i, l in enumerate(me.loops):
        _, y, z = V[l.vertex_index]; uv[i].uv = ((z - z0) / (z1 - z0), (y1 - y) / (y1 - y0))
    ob = bpy.data.objects.new("chip", me); sc.collection.objects.link(ob); ob.parent = part("cpu")

def small_parts(d):
    """chips, chokes and capacitors on the board: the CAD file leaves them out, so these are generic, not the real layout"""
    rnd = random.Random(7); g = Geo()
    taken = {1: [], -1: []}                                       # rectangles y0, y1, z0, z1 in use on each side
    for k in (q[:-2] for q in d.files if q.startswith("board_") and q.endswith("_v")):
        V = d[k + "_v"]
        if k == "board_0" or not len(V):
            continue
        for sd, hit in ((1, V[:, 0].max() > 6.7), (-1, V[:, 0].min() < 4.9)):
            if hit:
                taken[sd].append((V[:, 1].min() - 1, V[:, 1].max() + 1, V[:, 2].min() - 1, V[:, 2].max() + 1))
    taken[1] += [(64.4, 101.4, 61.3, 88.4), (44, 134, 117, 142), (44, 118, 8, 46), (2, 31, 9, 160)]; taken[-1] += [(48, 134, 102, 128), (48, 86, 131, 157), (24, 32, 9, 160)]
    for sd in taken:                                              # screw holes
        taken[sd] += [(y - 5, y + 5, z - 5, z + 5) for y, z in ((53, 61), (53, 89), (115.5, 61), (115.5, 89), (33.5, 15), (33.5, 158), (132, 15), (132, 158))]
    def place(sd, y, z, w, h, t, m, b=0.1, gap=0.5):
        r_ = (y - w / 2 - gap, y + w / 2 + gap, z - h / 2 - gap, z + h / 2 + gap)
        if r_[0] < 4 or r_[1] > 136 or r_[2] < 11 or r_[3] > 160 or any(r_[0] < q[1] and r_[1] > q[0] and r_[2] < q[3] and r_[3] > q[2] for q in taken[sd]):
            return False
        taken[sd].append(r_); x = 6.6 + t / 2 if sd > 0 else 5.0 - t / 2
        g.box((x, y, z), (t, w, h), m, b=b); return True
    def capacitor(sd, y, z, up):
        w, h = (0.9, 1.7) if up else (1.7, 0.9)
        if place(sd, y, z, w, h, 0.7, "cap", b=0.0, gap=0.25):
            x = 6.6 + 0.36 if sd > 0 else 5.0 - 0.36
            for q in (-1, 1):
                g.box((x, y + (0 if up else q * 0.7), z + (q * 0.7 if up else 0)), (0.76, 0.94 if up else 0.4, 0.4 if up else 0.94), "tin")
    for i in range(5):                                            # processor supply: chokes with their switches
        place(1, 66 + i * 8.4, 101, 6.8, 6.8, 2.4, "choke", b=0.5); place(1, 66 + i * 8.4, 94.6, 4.2, 3.6, 0.8, "ic")
    for i in range(17):
        capacitor(1, 66.5 + i * 2.05, 90.6, True); capacitor(1, 66.5 + i * 2.05, 58.6, True)
    for i in range(11):
        capacitor(1, 61.6, 64.5 + i * 2.05, False); capacitor(1, 104.4, 64.5 + i * 2.05, False)
    chips = [(1, 40, 72, 9, 9), (1, 40, 96, 7, 7), (1, 40, 118, 7, 7), (1, 126, 72, 8, 8), (1, 126, 96, 6, 9), (1, 90, 151, 7, 7), (1, 60, 151, 6, 6), (1, 126, 40, 7, 7), (1, 38, 36, 5, 5),
             (-1, 82, 74, 14, 14), (-1, 45, 82, 9, 9), (-1, 45, 60, 7, 7), (-1, 110, 72, 8, 8), (-1, 104, 146, 7, 7), (-1, 60, 90, 6, 6), (-1, 108, 26, 9, 9), (-1, 46, 25, 7, 7), (-1, 40, 116, 6, 6)]
    for sd, y, z, w, h in chips:
        if place(sd, y, z, w, h, 0.95, "ic", b=0.12):
            for side in range(4):
                for q in range(int(w // 2.4)):
                    o = -w / 2 + 1.4 + q * 2.4; far = w / 2 + 1.7
                    capacitor(sd, *((y + o, z - far, True), (y + o, z + far, True), (y - far, z + o, False), (y + far, z + o, False))[side])
    for _ in range(420):
        capacitor(rnd.choice((1, -1)), rnd.uniform(33, 134), rnd.uniform(12, 158), rnd.random() < 0.5)
    g.build("small_parts", PART["board"])

def cards():
    """chips on the plug-in cards: the CAD file has plain cards and no memory module, so these are generic"""
    g = Geo(); y0, z0, x = 80.9, 25.4, 9.3                        # memory module, standard outline 69.6 x 30 mm
    g.box((x, y0, z0), (1.2, 69.6, 30.0), "card", b=0.1)
    for y in (-26, -13.2, 13.2, 26):
        g.box((x + 1.1, y0 + y, z0 - 2.5), (1.0, 10.2, 13.6), "ic", b=0.15)
    g.box((x + 0.95, y0, z0 - 3), (0.7, 6, 6), "ic", b=0.1); g.box((x + 0.95, y0 + 0.5, z0 + 6.5), (0.7, 4, 3), "ic", b=0.1)
    for i in range(16):
        g.box((x + 0.8, y0 - 30 + 4 * i, z0 + 9.2), (0.4, 1.4, 0.8), "cap")
    for i in range(65):
        if i not in (31, 32):
            g.box((x + 0.62, y0 - 32.4 + i * 1.0, z0 + 13.6), (0.08, 0.6, 2.4), "gold")
    g.build("memory_module", part("memory"))
    g = Geo(); x = 11.3; z = 129.6                                 # NVMe drive
    g.box((x + 0.45, 69.5, z), (0.9, 9, 9), "ic", b=0.12); g.box((x + 0.45, 82.5, z), (0.9, 7.5, 11), "ic", b=0.12)
    for y in (97.5, 113.5):
        g.box((x + 0.45, y, z), (0.9, 13.5, 17.5), "ic", b=0.12)
    for i in range(9):
        g.box((x + 0.2, 62.0, z - 8 + 2 * i), (0.4, 0.8, 1.3), "cap")
    g.build("nvme_chips", part("nvme"))
    g = Geo(); x = -2.4                                             # cellular modem and Wi-Fi card, under metal lids
    g.box((x - 0.55, 77.5, 115.1), (1.1, 37, 19.5), "tin", b=0.3); g.box((x - 0.5, 112, 115.1), (1.0, 20, 16), "ic", b=0.12)
    for i in range(4):
        g.cyl((x - 0.5, 126.2, 108 + 4.7 * i), 1.3, 1.0, "gold", "X", n=20)
    g.build("modem_chips", part("modem"))
    g = Geo(); g.box((x - 0.55, 67.0, 144.0), (1.1, 13.5, 16), "tin", b=0.3)
    for z in (139.5, 148.5):
        g.cyl((x - 0.5, 77.6, z), 1.3, 1.0, "gold", "X", n=20)
    g.build("wifi_chips", part("wifi"))

# how far every group travels when the device is taken apart (mm: right, back, up)
MOVE = dict(heatsink=(92, 0, 0), clip=(92, 0, 0), screw_rear=(92, 16, 0), standoff=(92, 0, 0), strip=(20, -78, 0), front=(-16, -62, 0),
            left=(-92, 0, 0), top=(-72, 0, 42), screw_top=(-72, 0, 53), cable=(-26, 0, 24), screw_bottom=(0, -62, -26), rivet=(0, 0, -30),
            spring=(64, 0, 0))
OUT = dict(memory=(0, 0, -12), nvme=(0, 9, 0), modem=(0, 9, 0), wifi=(0, 9, 0))      # cards, pulled out of their sockets
FORTH = (45, -53.6, 225)                                         # the board: towards the viewer and up
POP, CHIP = (611, -80, 83), (7.3, 82.9, 74.85)                   # the processor: way towards the camera of the stop "inside"; its centre
FLIP = 3.2                                                       # the board turns over so long before it goes back (s)
TILT = math.radians(12)                                          # leaning back towards the camera above
LIFT = 46                                                        # the opened device floats above the board (mm)
CPU = [float(q) for q in np.load(args.cad)["cpu"]] if args.cad else None      # where the processor touches the heat sink (mm)
HOT = []                                                         # sockets that follow the heat, 0..1
def hot(name, body):
    """a copy of a material that can glow; body(nodes, link, position, heat) returns the emission strength socket"""
    m = M[name] = M[name].copy(); nt = m.node_tree; nd, lk = nt.nodes, nt.links.new
    heat = nd.new("ShaderNodeValue"); heat.outputs[0].default_value = 0.0; HOT.append(heat.outputs[0]); animate(heat.outputs[0], "default_value")
    pos = nd.new("ShaderNodeSeparateXYZ"); lk(nd.new("ShaderNodeTexCoord").outputs["Object"], pos.inputs[0])
    b = nd["Principled BSDF"].inputs; b["Emission Color"].default_value = (1.0, 0.20, 0.025, 1)
    def op(kind, *a):
        n = nd.new("ShaderNodeMath"); n.operation = kind
        for q, v in enumerate(a):
            if isinstance(v, (int, float)):
                n.inputs[q].default_value = v
            else:
                lk(v, n.inputs[q])
        return n.outputs[0]
    lk(body(op, pos.outputs, heat.outputs[0]), b["Emission Strength"])

def spread(op, p, h):
    """heat in the aluminum: starts at the processor, reaches further as it warms up, weaker towards the fin tips"""
    dy, dz = op("SUBTRACT", p[1], CPU[1] * S), op("SUBTRACT", p[2], CPU[2] * S)
    d = op("SQRT", op("ADD", op("MULTIPLY", dy, dy), op("MULTIPLY", dz, dz)))
    r = op("DIVIDE", d, op("MULTIPLY_ADD", h, 0.50, 0.06))
    tip = op("SUBTRACT", 1.0, op("MULTIPLY", op("SUBTRACT", p[0], 0.10), 2.2))
    return op("MULTIPLY", op("MULTIPLY", op("EXPONENT", op("MULTIPLY", op("MULTIPLY", r, r), -1.0)), op("MAXIMUM", tip, 0.35)), op("MULTIPLY", h, 0.75))

def heat_flow():
    """streaks from the processor to the heat sink while the two are apart"""
    m = bpy.data.materials.new("heat_flow"); m.use_nodes = True; nt = m.node_tree; nd, lk = nt.nodes, nt.links.new
    b = nd["Principled BSDF"].inputs; b["Base Color"].default_value = (1, 0.3, 0.05, 1); b["Emission Color"].default_value = (1.0, 0.27, 0.035, 1)
    heat = nd.new("ShaderNodeValue"); HOT.append(heat.outputs[0]); animate(heat.outputs[0], "default_value")
    run = nd.new("ShaderNodeValue"); animate(run.outputs[0], "default_value"); ANIM.append(lambda t: setattr(run.outputs[0], "default_value", t * 16))
    pos = nd.new("ShaderNodeSeparateXYZ"); lk(nd.new("ShaderNodeTexCoord").outputs["Object"], pos.inputs[0])
    def op(kind, *a):
        n = nd.new("ShaderNodeMath"); n.operation = kind
        for q, v in enumerate(a):
            if isinstance(v, (int, float)):
                n.inputs[q].default_value = v
            else:
                lk(v, n.inputs[q])
        return n.outputs[0]
    ph = op("FRACT", op("SUBTRACT", op("ADD", op("DIVIDE", pos.outputs[0], 0.30), op("MULTIPLY", pos.outputs[1], 3.7)), run.outputs[0]))
    a = op("MULTIPLY", op("POWER", ph, 2.2), heat.outputs[0])
    lk(a, b["Alpha"]); lk(op("MULTIPLY", a, 5.0), b["Emission Strength"]); M["flow"] = m
    gg = Geo(); x0, x1 = CPU[0] + 2, CPU[0] + MOVE["heatsink"][0] - 3
    for y in (-13, -4.4, 4.4, 13):
        for z in (-8.5, 0, 8.5):
            gg.cyl(((x0 + x1) / 2, CPU[1] + y, CPU[2] + z), 0.75, x1 - x0, "flow", "X", n=10)
    obs = gg.build("heat_flow", part("flow"))
    for ob in obs:                                               # hidden unless the device is open
        animate(ob, "hide_render"); FLOW.append(ob)
FLOW = []

def openness(f):
    """in frame f, each 0..1: how far the device is apart, how warm it is, how far the board has come out;
    how far the board has turned (radians, always onwards); how far the processor has come off the board"""
    lap, s_ = divmod(f / N, 1.0); s_ *= TOTAL; at = {l[3][0]: (l[0], l[1]) for l in LEGS}
    t0, go = at["open"]; ti, gi = at.get("inside", (t0 + 0.55, t0)); flip = gi - FLIP
    e = smooth((s_ - ti + 1.9) / 1.4) * (1 - smooth((s_ - go + 0.1) / 1.5))
    heat = smooth((s_ - gi - 1.25) / 1.4) * (1 - smooth((s_ - go - 0.3) / 1.6))
    out = smooth((s_ - ti + 1.15) / 1.2) * (1 - smooth((s_ - gi + 0.05) / 1.35)) if "inside" in at else 0.0
    turn = FACE * smooth((s_ - ti + 1.0) / 1.15) - math.pi * smooth((s_ - flip) / 1.0) - (math.pi + FACE) * smooth((s_ - gi + 0.05) / 1.3)
    pop = smooth((s_ - ti + 0.5) / 0.95) * (1 - smooth((s_ - flip + 2.75) / 0.85)) if "inside" in at else 0.0
    return e, heat, out, turn - TAU * lap if "inside" in at else 0.0, pop
ROLL, RISE = math.radians(143), 120                              # puts the underside square to the camera of the stop "bottom"
def stand(f, e=0.0):
    """the device on the board; e: how far it is opened, which lifts it; between "top" and "bottom" it rises and turns over"""
    s_ = (f / N % 1.0) * TOTAL; at = {l[3][0]: l[1] for l in LEGS}; t0, t1 = at["top"], at["bottom"]        # when these stops end
    up = smooth((s_ - t0) / 0.85) * (1 - smooth((s_ - t1 - 0.35) / 1.0))
    a = ROLL * smooth((s_ - t0 - 0.12) / 0.95) * (1 - smooth((s_ - t1) / 1.0)); c = Vector((0, 70.5, 86.5)) * ARK_S
    ark.rotation_euler = (0, a, 0)
    ark.location = (Vector((0, 0, DZ + c.z + LIFT * e + RISE * up)) - Matrix.Rotation(a, 3, "Y") @ c) * S
def explode(e, h, out=0.0, turn=0.0, pop=0.0):
    for k, ob in PART.items():
        if k in CARDS:
            ob.location = Vector(OUT.get(k, (0, 0, 0))) * out * S
        elif k != "board":
            ob.location = Vector(MOVE.get(k, (0, 0, 0))) * e * S
    PIVOT[0].location = (Vector(MID) + Vector(FORTH) * out) * S
    PIVOT[1].rotation_euler.y = -TILT * out; PIVOT[2].rotation_euler.z = turn - FACE
    r_ = Matrix.Rotation(-math.pi / 2 * pop, 3, "X"); cpu = part("cpu")      # upright for the viewer once it is off the board
    cpu.rotation_euler.x = -math.pi / 2 * pop; cpu.location = (Vector(POP) * pop + Vector(CHIP) - r_ @ Vector(CHIP)) * S
    for q in HOT:
        q.default_value = h
    for ob in FLOW:
        ob.hide_render = e < 0.97 or h < 0.01 or out > 0.02

def drawn_model():
    global bez, frames, cutter
    a = Geo()
    a.box((-7.4, 73.9, 86.5), (44.6, 118.2, 172), "ark", b=0.6)       # electronics housing
    a.box((0, 136.8, 86.5), (60, 8.4, 173), "ark", b=0.9)            # rear end of the heat sink
    a.box((-10.8, 78, 0), (21.2, 82.8, 0.8), "arkfin", b=0.3)        # iDoor bay, underneath
    for i in range(23):                                              # fins, right-hand side only
        a.box((22.5, 19.0 + i * 4.95, 86.5), (15, 2.1, 172), "arkfin", b=0.35)
    a.box((14.0, 74, 86.5), (3, 118, 172.4), "arkfin")
    # silver machined edges and the brushed side strip with the logo
    a.box((30.1, 7.7, 86.5), (0.5, 14.4, 172), "silver", b=0.12)
    for c, s in (((0, 0.5, 172.6), (60, 1.2, 0.9)), ((0, 0.5, 0.4), (60, 1.2, 0.9)),
                 ((-29.7, 0.5, 86.5), (0.8, 1.2, 173)), ((29.7, 0.5, 86.5), (0.9, 1.2, 173)),
                 ((0, 7.5, 172.95), (59.4, 14.2, 0.35)), ((-29.95, 7.5, 86.5), (0.3, 14.6, 172))):
        a.box(c, s, "silver")
    a.box((30.38, 8.3, fp(0, 24)[1]), (0.12, 7.4, 36), "logo")
    text("ADVANTECH", 5.9, "white", T(30.5, 8.3, fp(0, 24)[1]) @ SIDE, ark, spacing=0.98)
    text("ARK-1252", 6.6, "black", T(30.5, 8.3, fp(0, 61.5)[1]) @ SIDE, ark)

    # front bezel with real openings
    OPEN = []
    for v in LANV:
        OPEN += [(11.1, v, 9.0, 12.4), (22.2, v, 5.9, 13.0), (31.0, v, 5.9, 13.0)]
    OPEN += [(22.2, 130.2, 5.9, 13.0), (31.6, 130.2, 3.2, 9.0), (19.9, 152.0, 5.4, 16.2), (31.6, 152.0, 6.0, 15.2)]
    bez = Geo().box((0, 7.6, 86.5), (59.6, 14.4, 172.4), "ark").build("bezel", ark, smooth=False)[0]
    fr = Geo()
    for v in LANV:
        x, z = fp(19.8, v); fr.box((x, 0.2, z), (30.2, 0.9, 17.2), "portmetal")
    for u, v, w, h in OPEN[-4:]:
        if w != 3.2:
            x, z = fp(u, v); fr.box((x, 0.2, z), (w + 2.0, 0.9, h + 2.0), "portmetal")
    frames = fr.build("port_frames", ark, smooth=False)[0]
    cut = Geo()
    for u, v, w, h in OPEN:
        x, z = fp(u, v); cut.box((x, 4.0, z), (w, 12.0, h), "black")
    cutter = cut.build("cutter", ark, smooth=False)[0]; cutter.hide_render = True; cutter.hide_viewport = False
    cutter.data.materials.clear(); cutter.data.materials.append(M["black"])
    for ob in (bez, frames):
        bo = ob.modifiers.new("ports", "BOOLEAN"); bo.object = cutter; bo.solver = "EXACT"; bo.use_self = True
        bo.material_mode = "TRANSFER"
    for u, v, w, h in OPEN:                                          # connector tongues / contacts
        x, z = fp(u, v)
        if w == 9.0:
            a.box((x + 1.5, 7.5, z), (5.0, 6.0, 11), "portmetal")
            for k in range(8):
                a.box((x - 3.7, 5.5, z - 3.6 + k * 1.02), (0.7, 7, 0.4), "gold")
            for dz, m in ((5.2, "ledg"), (-5.2, "leda")):
                a.box((fp(5.9, 0)[0], -0.2, z + dz), (1.5, 0.5, 2.6), m)
        else:
            blue_ = (u, v) in ((31.0, LANV[2]), (22.2, 130.2))
            a.box((x - (1.1 if w == 5.9 else 0), 6.2, z), (1.9 if w == 5.9 else 1.0, 9.5, h - 2.4),
                  "usbblue" if blue_ else "dark")
    a.box((fp(41.8, 0)[0], 0.32, 86.5), (0.35, 0.2, 168), "black")   # panel seam
    x, z = fp(31.6, 13.4)
    a.cyl((x, -0.4, z), 4.6, 1.6, "black", "Y", n=32); a.cyl((x, -1.3, z), 3.4, 0.6, "dark", "Y", n=32)
    a.cyl((x, -1.65, z), 1.2, 0.3, "pwr", "Y", n=20)
    for v, m in ((26.8, "jackg"), (40.8, "jackp")):
        x, z = fp(28.4, v); a.cyl((x, -1.4, z), 3.7, 3.6, m, "Y", n=28); a.cyl((x, -3.25, z), 1.8, 0.2, "black", "Y", n=20)
    for v in (9.8, 139.0):
        x, z = fp(9.8, v); a.cyl((x, 0.25, z), 3.1, 0.5, "black", "Y", n=24)

    def de9(gg, X):
        """DE-9 in its own frame: long axis along X, facing +Z"""
        gg.prism(rrect(31, 12.5, 3), 0, 0.9, "portmetal", X=X)
        D = [(-8.6, 4.1), (8.6, 4.1), (7.2, -4.1), (-7.2, -4.1)]
        gg.prism(D, 0.9, 5.2, "portmetal", X=X); gg.prism([(p * 0.88, q * 0.8) for p, q in D], 5.2, 5.35, "black", X=X)
        for k in range(5):
            gg.cyl((-5.5 + k * 2.75, 1.4, 5.4), 0.55, 0.4, "gold", n=8, X=X)
        for k in range(4):
            gg.cyl((-4.1 + k * 2.75, -1.4, 5.4), 0.55, 0.4, "gold", n=8, X=X)
        for q in (-12.5, 12.5):
            gg.cyl((q, 0, 2.9), 2.6, 4.2, "portmetal", n=6, X=X)
    x, z = fp(9.8, 33.9)
    FRONT = Matrix(((0, 1, 0, 0), (0, 0, -1, 0), (-1, 0, 0, 0), (0, 0, 0, 1)))    # local +Z -> -Y, local X -> -Z
    de9(a, T(x, 0.3, z) @ FRONT)
    # top panel: DC in, COM1-4, switch
    a.box((-10, 78, 173.05), (39.6, 125, 0.3), "ark", b=0.1)
    for u in (10.6, 28.6):
        for d in (51.9, 86.9):
            de9(a, T(u - 30, d, 173.1) @ Rz(90))
    a.box((0.8, 118.9, 175.6), (9, 26, 5), "black", b=0.4)
    for k in (-1, 0, 1):
        a.box((0.8, 118.9 + k * 5.1, 178.12), (5, 3.6, 0.1), "tin")
    a.box((1.0, 26.5, 174.6), (9, 12.5, 3), "black", b=0.3)
    for k in range(4):
        a.box((1.0, 22 + k * 3, 176.15), (4, 1.9, 0.12), "tin")
    for d in (7.4, 26.0, 130.0):
        a.cyl((-24, d, 173.35), 2.6, 0.5, "tin", n=20)
    UP = Rz(90)
    text("COM", 3.2, "white", T(-10.6, 69.4, 173.3) @ UP, ark, font=FONT_M)
    text("DC IN 12-28V", 2.6, "white", T(8.6, 118.9, 173.3) @ UP, ark, font=FONT_M)
    # rear: DIN-rail clip and screws; left: flat cover with screws
    a.box((0, 142.2, 92), (42, 2.4, 48.5), "alu", b=0.3)
    a.box((0, 145.6, 113.5), (42, 5.6, 2.2), "alu", b=0.3); a.box((0, 148.2, 110.6), (42, 1.8, 7), "alu", b=0.3)
    a.box((0, 146.0, 70.4), (42, 6.4, 2.0), "alu", b=0.3)
    for x, z in ((-8, 96), (8, 96), (0, 88)):
        a.cyl((x, 143.7, z), 2.6, 0.8, "tin", "Y", n=20)
    for z in (8, 165):
        a.cyl((-24, 141.2, z), 2.6, 0.5, "tin", "Y", n=20)
    for y in (24, 130):
        for z in (10, 163):
            a.cyl((-30.1, y, z), 2.6, 0.5, "tin", "X", n=20)
    a.build("ark", ark)

if args.cad:
    hot("arkfin", spread); hot("heatpad", spread)
    for q in ("cpu", "die", "substrate", "underfill"):
        hot(q, lambda op, p, h: op("MULTIPLY", h, 2.4))
    heat_flow()
    cad_model(args.cad)
    for q in PART.values():
        animate(q, "location")
    animate(PIVOT[0], "location"); animate(part("cpu"), "rotation_euler")
    for q in PIVOT[1:]:
        animate(q, "rotation_euler")
else:
    drawn_model()
DOWN = Matrix(((0, 1, 0, 0), (0, 0, -1, 0), (-1, 0, 0, 0), (0, 0, 0, 1)))      # front print, reads downwards
for lbl, u, v in () if args.cad else (("DIO", 18.6, 33.9), ("USB 1/2", 36.8, LANV[0]), ("USB 3/4", 36.8, LANV[1]), ("USB 5/6", 36.8, LANV[2]),
                  ("USB 7", 26.9, 130.2), ("Type-C", 36.8, 130.2), ("DP", 25.4, 152.0), ("HDMI", 37.2, 152.0), ("LAN", 2.6, LANV[1])):
    x, z = fp(u, v); text(lbl, 2.6, "white", T(x, 0.2, z) @ DOWN, part("front"), font=FONT_M)

animate(ark, "location", "rotation_euler")

# ================================================================ scene props
def person(gg, x, y, rz, top="blue", hat="yellow", s=1.0):
    X = T(x, y, 0) @ Rz(rz) @ Matrix.Scale(s, 4)
    for sx in (-1, 1):
        gg.box((sx * 2.0, 0, 7), (3.2, 3.6, 14), "navy", b=0.8, X=X)
        gg.box((sx * 2.0, -0.8, 0.9), (3.4, 5.4, 1.8), "dark", b=0.6, X=X)
        gg.box((sx * 5.2, -1.0, 19), (2.3, 2.8, 10.5), top, b=0.8, X=X)
        gg.ball((sx * 5.2, -1.4, 13.2), 1.4, "skin", n=10, X=X)
    gg.box((0, 0, 19.2), (8.4, 4.8, 11.4), top, b=1.4, X=X)
    gg.box((0, -2.45, 19.2), (8.5, 0.3, 1.3), "yellow", X=X); gg.box((0, 2.45, 19.2), (8.5, 0.3, 1.3), "yellow", X=X)
    gg.ball((0, 0, 28.4), 3.1, "skin", X=X)
    gg.ball((0, 0, 29.0), (3.6, 3.8, 3.3), hat, X=X, half=True); gg.cyl((0, -0.6, 29.1), 4.1, 0.5, hat, n=20, X=X)

def tower(gg, x, y, z, lit="g"):
    gg.cyl((x, y, z + 3), 0.8, 6, "alu", n=10)
    for i, (m_on, m_off, k) in enumerate((("ledg", "leaf", "g"), ("leda", "amberoff", "a"), ("red", "redoff", "r"))):
        gg.cyl((x, y, z + 7.6 + i * 3.6), 2.3, 3.4, m_on if lit == k else m_off, n=18)
    gg.cyl((x, y, z + 17.4), 2.3, 1.0, "dark", n=18)

def floor_plate(gg, m="floor"):
    gg.prism(rrect(105, 105, 4), 0.0, 0.8, m, b=0.2)

def scene_root(name, sx, sy):
    return empty(name, (sx * PC, sy * PC, PZ), rz=0 if sy < 0 else 180, scale=SCENE_S)

def moving(name, geo, parent):
    e = empty(name, parent=parent); geo.build(name, e); animate(e, "location", "rotation_euler"); return e

Z0 = 0.8

# --------------------------------------------------- 1. AI visual inspection
R1 = scene_root("scene_inspection", 1, -1); g = Geo(); floor_plate(g)
BY, BZ = -14.0, 17.0                                   # belt centre line and surface height
g.box((0, BY, BZ - 1.2), (100, 21, 2.4), "belt", b=0.5)
for sy in (-1, 1):
    g.box((0, BY + sy * 11.6, BZ - 1.6), (100, 2.0, 5.0), "alu", b=0.3)
    for x in (-36, -13, 13, 36):
        g.box((x, BY + sy * 11, 7.5), (2.4, 2.4, 14), "alu", b=0.2)
for sx in (-1, 1):                                     # tunnels hide parts entering / leaving
    g.box((sx * 42.5, BY, BZ + 7), (17, 31, 23), "white", b=1.2)
    g.box((sx * 42.5, BY, BZ + 12), (17.2, 31.2, 2.4), "blue", b=0.1)
    g.box((sx * 33.95, BY, BZ + 4.6), (0.3, 19, 9.2), "hole")
g.box((0, BY + 16.5, 30), (4, 4, 58), "alu", b=0.3); g.box((0, BY - 0.5, 57), (5, 36, 4), "alu", b=0.3)
g.box((0, BY, 47), (10, 10, 17), "blue", b=0.8); g.box((0, BY, 53), (10.4, 10.4, 2), "white", b=0.2)
g.cyl((0, BY, 36.5), 3.9, 6, "black", n=28, b=0.3)
g.cyl((0, BY, 33.2), 7.4, 1.6, "dark", n=32, b=0.2); g.cyl((0, BY, 32.3), 6.6, 0.3, "lamp", n=32)
g.box((-34, 34, 23), (22, 18, 44), "white", b=0.8); g.box((-34, 24.9, 23), (18, 0.4, 38), "ceramic", b=0.1)
g.box((-34, 24.6, 33), (12, 0.4, 8), "glass"); g.box((-27, 24.6, 22), (1, 0.6, 6), "dark"); tower(g, -34, 34, 45)
person(g, 38, 22, 200)
g.build("inspection", R1)
g = Geo(); g.box((0, 0, 0), (50, 3, 31), "dark", b=0.8); g.box((0, 3.4, -4), (6, 4, 12), "dark", b=0.3)
g.cyl((0, 5, -19), 1.8, 40, "alu", n=16); g.cyl((0, 5, -37.6), 8, 1.4, "dark", n=28, b=0.2)
mon = empty("monitor", (4, 31, 39.4), rz=14, parent=R1); g.build("monitor", mon)

# inspection screen: a drawn camera image, PASS / NG switching with the part under the camera
def screen_image(name, ng):
    from PIL import Image, ImageDraw, ImageFont
    W, H = 720, 432; im = Image.new("RGB", (W, H), (8, 20, 44)); d = ImageDraw.Draw(im)
    def f(sz):
        return ImageFont.truetype(os.path.join(FONTS, "Inter-Bold.otf"), sz)
    col = (255, 72, 48) if ng else (60, 230, 120)
    d.rectangle((24, 24, 452, 408), fill=(24, 40, 70))
    for i in range(24, 452, 36):
        d.line((i, 24, i, 408), fill=(32, 52, 88))
    d.ellipse((120, 98, 356, 334), fill=(255, 120, 40) if ng else (190, 205, 225))
    d.ellipse((196, 174, 280, 258), fill=(24, 40, 70))
    if ng:
        d.line((150, 150, 210, 190, 196, 236), fill=(60, 10, 0), width=9); d.rectangle((134, 134, 226, 250), outline=(255, 230, 60), width=6)
    d.rectangle((98, 76, 378, 356), outline=col, width=9)
    d.rounded_rectangle((478, 24, 696, 128), 14, fill=col); s = "NG" if ng else "PASS"
    d.text((587, 76), s, fill=(6, 14, 30), font=f(62), anchor="mm")
    for i, w in enumerate((190, 130, 165, 95, 150)):
        d.rounded_rectangle((478, 166 + i * 50, 696, 188 + i * 50), 8, fill=(24, 44, 82))
        d.rounded_rectangle((478, 166 + i * 50, 478 + w, 188 + i * 50), 8, fill=(40, 150, 240))
    p = os.path.join(args.out, f"{name}_{os.getpid()}.tex.png"); im.save(p); img = bpy.data.images.load(p); img.pack(); os.remove(p)
    return img
sm = bpy.data.materials.new("screen"); sm.use_nodes = True; nt = sm.node_tree
imgs = []
for ng in (False, True):
    n = nt.nodes.new("ShaderNodeTexImage"); n.image = screen_image("ng" if ng else "pass", ng); imgs.append(n)
mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
nt.links.new(imgs[0].outputs["Color"], mx.inputs[6]); nt.links.new(imgs[1].outputs["Color"], mx.inputs[7])
pb = nt.nodes["Principled BSDF"]; pb.inputs["Base Color"].default_value = (0.01, 0.01, 0.012, 1); pb.inputs["Roughness"].default_value = 0.25
nt.links.new(mx.outputs[2], pb.inputs["Emission Color"]); pb.inputs["Emission Strength"].default_value = 1.5
me = bpy.data.meshes.new("screen")
me.from_pydata([(x * S, -1.62 * S, z * S) for x, z in ((-23.5, -14), (23.5, -14), (23.5, 14), (-23.5, 14))], [], [(0, 1, 2, 3)])
uv = me.uv_layers.new(); uv.data.foreach_set("uv", (0, 0, 1, 0, 1, 1, 0, 1)); me.materials.append(sm)
ob = bpy.data.objects.new("screen", me); sc.collection.objects.link(ob); ob.parent = mon

# light cone under the camera
cm = bpy.data.materials.new("cone"); cm.use_nodes = True; nt = cm.node_tree
em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.25, 0.75, 1, 1)
tr = nt.nodes.new("ShaderNodeBsdfTransparent"); ad = nt.nodes.new("ShaderNodeAddShader")
nt.links.new(em.outputs[0], ad.inputs[0]); nt.links.new(tr.outputs[0], ad.inputs[1])
nt.links.new(ad.outputs[0], nt.nodes["Material Output"].inputs["Surface"]); M["cone"] = cm
g = Geo(); n = 40
g.add([(6.4 * math.cos(TAU * i / n), BY + 6.4 * math.sin(TAU * i / n), 32) for i in range(n)]
      + [(9.6 * math.cos(TAU * i / n), BY + 9.6 * math.sin(TAU * i / n), BZ + 0.2) for i in range(n)],
      [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], "cone")
g.build("cone", R1)

PARTS, BELT_CYC = 4, 3                                 # parts on the belt, belt laps per loop
SPAN = 84.0
parts = []
for k in range(PARTS):
    g = Geo(); c = "orange" if k == 2 else "can"
    g.cyl((0, 0, 2.6), 6.2, 5.2, c, n=32, b=0.5); g.cyl((0, 0, 5.3), 2.3, 0.16, "hole", n=24)
    for q in range(6):
        g.cyl((4.2 * math.cos(q * TAU / 6), 4.2 * math.sin(q * TAU / 6), 5.26), 0.6, 0.1, "dark", n=10)
    parts.append(moving(f"part{k}", g, R1))
    for ch in parts[-1].children:                      # no streak when a part wraps round inside the tunnels
        ch.cycles.use_motion_blur = False
sg, cs = mx.inputs[0], em.inputs["Strength"]
def inspection(t):
    under = 0; near = 99
    for k, p in enumerate(parts):
        x = ((k / PARTS + t * BELT_CYC + 0.5) % 1.0 - 0.5) * SPAN
        p.location = Vector((x, BY, BZ)) * S
        if -2.0 <= x < 19.0:                            # screen keeps the last result until the next part
            under = k
        near = min(near, abs(x))
    sg.default_value = 1.0 if under == 2 else 0.0
    cs.default_value = 0.10 + 0.55 * max(0.0, 1 - near / 5.5)
ANIM.append(inspection); animate(sg, "default_value"); animate(cs, "default_value")

# --------------------------------------------------------------- 2. robot cell
R2 = scene_root("scene_robot", -1, -1); g = Geo(); floor_plate(g)
RB = Vector((4, 6, Z0))
for c, s in (((0, -46, Z0), (96, 1.6, 0.3)), ((0, 46, Z0), (96, 1.6, 0.3)), ((-47.2, 0, Z0), (1.6, 93.6, 0.3)), ((47.2, 0, Z0), (1.6, 93.6, 0.3))):
    g.box(c, s, "yellow")
g.cyl((RB.x, RB.y, Z0 + 1), 13, 2, "dark", n=40, b=0.4); g.cyl((RB.x, RB.y, Z0 + 7), 8.2, 11, "grey", n=36, b=0.6)
PICK, DROP = Vector((-29, -20, 19.6)), Vector((32, -17, 20.6))     # carton centre, picked / stacked
for sy in (-1, 1):                                     # roller conveyor
    g.box((-30.5, PICK.y + sy * 9.5, 12.6), (39, 1.8, 4), "blue", b=0.3)
    for x in (-46, -15):
        g.box((x, PICK.y + sy * 9.5, 6), (2, 2, 11), "alu", b=0.2)
for i in range(10):
    g.cyl((-48 + i * 3.9, PICK.y, 13.0), 1.5, 17.6, "alu", "Y", n=14)
g.box((DROP.x, DROP.y, 2.6), (26, 26, 1.2), "tape", b=0.2); g.box((DROP.x, DROP.y, 4.4), (26, 26, 1.0), "tape", b=0.2)
for i in (-1, 0, 1):
    g.box((DROP.x + i * 10.5, DROP.y, 3.4), (3.6, 26, 1.4), "carton")
def carton(gg, c, s):
    gg.box(c, s, "carton", b=0.35); gg.box((c[0], c[1], c[2]), (s[0] + 0.15, 1.8, s[2] + 0.15), "tape")
for dx in (-6.2, 6.2):
    for dy in (-6.2, 6.2):
        carton(g, (DROP.x + dx, DROP.y + dy, 9.9), (11.8, 11.8, 9.8))
g.box((33, 37, 15), (22, 14, 28), "white", b=0.8); g.box((33, 29.9, 19), (14, 0.4, 8), "glass"); g.box((33, 29.9, 8), (14, 0.4, 4), "ceramic")
tower(g, 39, 37, 29)
for x in (-48, -24, 0, 24, 48):                        # safety fence at the back
    g.box((x, 49.5, 19), (1.8, 1.8, 37), "yellow", b=0.2)
for x in (-36, -12, 12, 36):
    g.box((x, 49.5, 20), (22, 0.5, 31), "fence")
g.box((0, 49.5, 37), (98, 1.8, 1.8), "yellow", b=0.2)
g.build("robot_cell", R2)

L1, L2, LT, SH = 35.0, 33.0, 15.0, 27.0                # upper arm, forearm, tool length, shoulder height
yaw = empty("yaw", RB, parent=R2); animate(yaw, "rotation_euler")
g = Geo(); g.cyl((0, 0, 16), 7.6, 8, "white", n=36, b=0.6); g.cyl((0, 0, 20.6), 7.7, 1.2, "blue", n=36)
g.box((0, 0, 24), (10, 10, 10), "white", b=2.2); g.cyl((0, 0, SH), 6.4, 15, "white", "Y", n=32, b=0.8)
for sy in (-1, 1):
    g.cyl((0, sy * 7.6, SH), 5.2, 0.9, "blue", "Y", n=32, b=0.2)
g.build("arm_base", yaw)
def link_geo(L, r0, r1, w):
    gg = Geo(); gg.tube((0, 0, 0), (0, 0, L), r0 * 0.78, "white", n=28, r2=r1 * 0.78)
    gg.cyl((0, 0, L), r1, w, "white", "Y", n=32, b=0.7)
    for sy in (-1, 1):
        gg.cyl((0, sy * (w / 2 + 0.3), L), r1 * 0.8, 0.8, "blue", "Y", n=28, b=0.2)
    return gg
upper = empty("upper", (0, 0, SH), parent=yaw); link_geo(L1, 5.8, 5.0, 12).build("upper", upper)
fore = empty("fore", (0, 0, L1), parent=upper); link_geo(L2, 4.6, 3.8, 9.5).build("fore", fore)
wrist = empty("wrist", (0, 0, L2), parent=fore)        # local +Z = tool direction
g = Geo(); g.cyl((0, 0, 4), 3.3, 6, "white", n=28, b=0.4); g.cyl((0, 0, 7.6), 3.6, 1.4, "blue", n=28, b=0.2)
g.box((0, 0, 10), (8, 8, 3), "dark", b=0.5)
for sx in (-1, 1):
    for sy in (-1, 1):
        g.cyl((sx * 3, sy * 3, 13), 1.5, 4, "black", n=16, r2=1.9)
g.build("gripper", wrist)
for e in (upper, fore, wrist):
    animate(e, "rotation_euler")
g = Geo(); carton(g, (0, 0, 0), (11.8, 11.8, 9.8)); load = moving("load", g, R2)

def tool_path(t):
    """(tool tip xyz, carton centre) for a pick and place there and back; t in [0,1) = one full cycle"""
    up = 25.0; half = t % 0.5 / 0.5; a, b = (PICK, DROP) if t < 0.5 else (DROP, PICK)
    seq = ((0.00, a, up), (0.13, a, 0), (0.21, a, 0), (0.34, a, up), (0.60, b, up), (0.73, b, 0), (0.81, b, 0), (0.94, b, up), (1.0, b, up))
    for (t0, p0, h0), (t1, p1, h1) in zip(seq, seq[1:]):
        if half <= t1:
            u = smooth((half - t0) / (t1 - t0)); break
    if p0 is p1:
        q = Vector((p0.x, p0.y, p0.z + lerp(h0, h1, u)))
    else:                                              # swing around the base, not through it
        ra, rb_ = p0 - RB, p1 - RB; aa = math.atan2(ra.y, ra.x); ab = math.atan2(rb_.y, rb_.x)
        an = lerp(aa, ab, u); rr = lerp(ra.xy.length, rb_.xy.length, u)
        q = Vector((RB.x + rr * math.cos(an), RB.y + rr * math.sin(an), lerp(p0.z, p1.z, u) + up))
    held = 0.17 <= half <= 0.77
    c = q.copy() if held else (a if half < 0.17 else b).copy()
    return q + Vector((0, 0, 4.9)), c
def robot(t):
    tip, c = tool_path((t + 0.06) % 1.0)
    v = tip + Vector((0, 0, LT)) - RB; an = math.atan2(v.y, v.x); r, h = v.xy.length, v.z - SH
    D = min(math.hypot(r, h), L1 + L2 - 0.5)
    ca = math.acos(max(-1, min(1, (L1 * L1 + D * D - L2 * L2) / (2 * L1 * D))))
    q1 = math.pi / 2 - math.atan2(h, r) - ca           # from vertical, towards +X
    q2 = math.pi - math.acos(max(-1, min(1, (L1 * L1 + L2 * L2 - D * D) / (2 * L1 * L2))))
    yaw.rotation_euler = (0, 0, an); upper.rotation_euler = (0, q1, 0)
    fore.rotation_euler = (0, q2, 0); wrist.rotation_euler = (0, math.pi - q1 - q2, 0)
    load.location = c * S; load.rotation_euler = (0, 0, 0)
ANIM.append(robot)

# ------------------------------------------------------ 3. smart transportation
R3 = scene_root("scene_traffic", -1, 1); g = Geo(); floor_plate(g, "grass")
RH, RR, RW = 34.5, 17.0, 18.0                          # ring road: half size, corner radius, width
def ring_road(gg, w0, w1, z, m, n=10):
    A = rrect(2 * RH + 2 * w0, 2 * RH + 2 * w0, RR + w0, n); B = rrect(2 * RH + 2 * w1, 2 * RH + 2 * w1, RR + w1, n); k = len(A)
    gg.add([(*p, z) for p in A] + [(*p, z) for p in B], [(i, k + i, k + (i + 1) % k, (i + 1) % k) for i in range(k)], m)
ring_road(g, -RW / 2 - 2, RW / 2 + 2, Z0 + 0.10, "ceramic"); ring_road(g, -RW / 2, RW / 2, Z0 + 0.22, "asphalt")
per = 4 * (2 * RH - 2 * RR) + TAU * RR
def on_ring(s, off=0.0):
    """position and heading on the ring road, anticlockwise from the middle of the front side"""
    s = (s - (RH - RR)) % per; L = 2 * (RH - RR); q = per / 4; side = int(s // q); u = s - side * q
    r = RR + off
    if u < math.pi / 2 * RR:
        a = u / RR - math.pi / 2; p = Vector((RH - RR + r * math.cos(a), -(RH - RR) + r * math.sin(a))); h = a + math.pi / 2
    else:
        p = Vector((RH + off, -(RH - RR) + u - math.pi / 2 * RR)); h = math.pi / 2
    R = Matrix.Rotation(side * math.pi / 2, 2)
    return R @ p, h + side * math.pi / 2
nd = 26
for i in range(nd):
    p, h = on_ring(i * per / nd + 4)
    if not (abs(p.x) < 8 and p.y < 0):
        g.box((0, 0, Z0 + 0.30), (5, 0.8, 0.08), "white", X=T(p.x, p.y, 0) @ Matrix.Rotation(h, 4, "Z"))
for i in range(5):
    g.box((0, -RH - RW / 2 + 2.2 + i * 3.4, Z0 + 0.32), (9, 1.8, 0.08), "white")
g.box((8.0, -RH, Z0 + 0.32), (1.2, RW - 2, 0.08), "white")
def building(gg, x, y, w, d, h, m="white"):
    gg.box((x, y, Z0 + h / 2), (w, d, h), m, b=0.6); fl = int((h - 4) // 6)
    for i in range(fl):
        z = Z0 + 5 + i * 6
        gg.box((x, y, z), (w + 0.4, d - 3, 3.2), "glass"); gg.box((x, y, z), (w - 3, d + 0.4, 3.2), "glass")
    gg.box((x + w * 0.15, y, Z0 + h + 1.2), (w * 0.4, d * 0.4, 2.4), "grey", b=0.2)
building(g, -7, 8, 17, 15, 44); building(g, 9.5, 10, 12, 13, 27, "ceramic")
def tree(gg, x, y, s=1.0):
    gg.cyl((x, y, Z0 + 3 * s), 0.9 * s, 6 * s, "trunk", n=10)
    gg.ball((x, y, Z0 + 10 * s), (4.4 * s, 4.4 * s, 5.4 * s), "leaf", n=14)
for x, y, s in ((-13, -11, 1.0), (-5, -14, 0.8), (12, -12, 1.0), (47, 47, 0.8), (-47, -46.5, 0.8), (-47.5, 46, 0.9), (4, -6, 0.7)):
    tree(g, x, y, s)
# signal gantry with cameras over the road, and the roadside cabinet
px, py = -15.0, -48.5                                 # traffic runs clockwise, towards -X here
g.cyl((px, py, Z0 + 21), 1.2, 42, "grey", n=16); g.tube((px, py, Z0 + 40), (px, -20, Z0 + 40), 1.0, "grey")
for k, y in enumerate((-31.5, -41.0)):
    g.box((px, y, Z0 + 34.4), (3.4, 5.0, 12), "dark", b=0.5)
    for j, m in enumerate(("redoff", "amberoff", "ledg")):
        g.cyl((px + 1.8, y, Z0 + 38 - j * 3.6), 1.4, 0.4, m, "X", n=18)
g.box((px + 1.5, -26, Z0 + 42.8), (8, 3.6, 3.6), "white", b=0.4); g.cyl((px + 6, -26, Z0 + 42.8), 1.4, 1.6, "black", "X", n=18)
g.box((px - 11, py + 0.3, Z0 + 8), (12, 6.4, 16), "white", b=0.6); g.box((px - 11, py - 3.0, Z0 + 8), (10, 0.3, 13), "ceramic", b=0.05)
g.box((px - 11, py - 3.2, Z0 + 12), (5, 0.3, 2.4), "blue")
g.build("traffic", R3)
def car(m, L=17.0, W=8.0, bus=False):
    gg = Geo()
    if bus:
        gg.box((0, 0, 7.4), (L, W, 11.4), m, b=1.2); gg.box((0, 0, 9.0), (L + 0.3, W - 1.6, 4.4), "glass", b=0.1)
        gg.box((-0.6, 0, 9.0), (L - 4, W + 0.3, 4.4), "glass", b=0.1); gg.box((-3, 0, 13.6), (9, 5, 1.2), "ceramic", b=0.3)
    else:
        gg.box((0, 0, 3.6), (L, W, 3.8), m, b=1.1)
        gg.prism([(-7, 5.2), (4.2, 5.2), (1.6, 8.6), (-5.4, 8.6)], -W / 2 + 0.7, W / 2 - 0.7, "glass", b=0.5, X=Matrix.Rotation(math.pi / 2, 4, "X"))
        gg.box((-1.9, 0, 8.7), (6.4, W - 2.2, 0.5), m, b=0.2)
    for sx in (-1, 1):
        for sy in (-1, 1):
            gg.cyl((sx * L * 0.30, sy * (W / 2 - 0.5), 1.9), 1.9, 1.5, "black", "Y", n=20)
        gg.box((L / 2 + 0.02, sx * W * 0.32, 4.0), (0.3, 1.6, 1.0), "lamp"); gg.box((-L / 2 - 0.02, sx * W * 0.32, 4.0), (0.3, 1.6, 1.0), "red")
    return gg
cars = [(moving("car_orange", car("orange"), R3), 0.02), (moving("citybus", car("white", 29, 9.4, True), R3), 0.36),
        (moving("car_blue", car("blue"), R3), 0.60), (moving("car_white", car("white"), R3), 0.76)]
def traffic(t):
    for ob, o in cars:
        s_ = -(o + t * 2) * per; p, h = on_ring(s_); h += math.pi
        if ob.name == "citybus":                           # chord through both axles so long bodies follow the bend
            a_, _ = on_ring(s_ + 9); b_, _ = on_ring(s_ - 9)
            p = (a_ + b_) / 2; d = b_ - a_; h2 = math.atan2(d.y, d.x); h = h + (h2 - h + math.pi) % TAU - math.pi
        ob.location = Vector((p.x, p.y, Z0 + 0.25)) * S
        prev = ob.rotation_euler.z; h = prev + (h - prev + math.pi) % TAU - math.pi     # keep the angle continuous
        ob.rotation_euler = (0, 0, h)
ANIM.append(traffic)

# ----------------------------------------------------------- 4. AMR logistics
R4 = scene_root("scene_amr", 1, 1); g = Geo(); floor_plate(g)
LANES = (-30.0, -4.0)
for y in LANES:
    g.box((0, y, Z0 + 0.06), (84, 1.4, 0.2), "lane")
    for x in (-34, 34):
        for c, s in (((x, y - 12, 0), (27, 1, 0.2)), ((x, y + 12, 0), (27, 1, 0.2)), ((x - 13, y, 0), (1, 23, 0.2)), ((x + 13, y, 0), (1, 23, 0.2))):
            g.box((c[0], c[1], Z0 + 0.05), s, "white")
rnd = random.Random(5)
for x in (-47, -16, 15, 46):                           # pallet rack
    for y in (30, 46):
        g.box((x, y, 27), (2, 2, 52), "blue", b=0.2)
for lv in (3, 19, 35):
    for y in (30, 46):
        g.box((-0.5, y, lv), (94, 1.6, 2.6), "orange", b=0.2)
    g.box((-0.5, 38, lv + 1), (92, 15, 0.8), "alu")
    for bay in (-31.5, -0.5, 30.5):
        x = bay - 13
        while x < bay + 8:
            w = rnd.uniform(8, 13); h = rnd.uniform(8, 12.5)
            if x + w > bay + 14:
                break
            if rnd.random() < 0.88:
                if rnd.random() < 0.22:
                    g.box((x + w / 2, 38, lv + 1.5 + h / 2), (w - 0.8, 12, h), rnd.choice(("blue", "white")), b=0.5)
                else:
                    carton(g, (x + w / 2, 38, lv + 1.5 + h / 2), (w - 0.8, 12.5, h))
            x += w
person(g, 0, 16, 25, top="orange", hat="white")
g.build("warehouse", R4)
def amr(load_kind):
    gg = Geo()
    gg.prism(rrect(28, 19, 5), 1.6, 8.4, "white", b=0.7); gg.prism(rrect(28.4, 19.4, 5.2), 3.4, 4.6, "cyan")
    gg.prism(rrect(24, 16, 3), 8.4, 9.6, "dark", b=0.3); gg.prism(rrect(25, 16, 4), 0.6, 1.6, "black")
    gg.box((14.0, 0, 6.4), (0.6, 9, 1.5), "black", b=0.1); gg.cyl((11, 0, 10.4), 2.0, 2.2, "black", n=20, b=0.2)
    if load_kind == "totes":
        for i in (0, 1):
            gg.box((-3, 0, 13.0 + i * 7), (16, 13, 6.4), "blue", b=0.7); gg.box((-3, 0, 16.0 + i * 7), (17, 14, 1.2), "navy", b=0.2)
    else:
        carton(gg, (-6.5, 0, 14.8), (9.5, 12, 10)); carton(gg, (3.2, 1, 13.2), (8.5, 10, 7))
    return gg
amrs = [(moving("amr1", amr("totes"), R4), LANES[0], 0.0), (moving("amr2", amr("cartons"), R4), LANES[1], 0.5)]
def logistics(t):
    for ob, y, o in amrs:
        u = (t + o + 0.08) % 1.0
        if u < 0.38:
            x, h = lerp(-34, 34, smooth(u / 0.38)), 0
        elif u < 0.5:
            x, h = 34, math.pi * smooth((u - 0.38) / 0.12)
        elif u < 0.88:
            x, h = lerp(34, -34, smooth((u - 0.5) / 0.38)), math.pi
        else:
            x, h = -34, math.pi * (1 + smooth((u - 0.88) / 0.12))
        ob.location = Vector((x, y, Z0)) * S; ob.rotation_euler = (0, 0, h)
ANIM.append(logistics)

# LAN activity LEDs
ak = M["leda"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
ANIM.append(lambda t: setattr(ak, "default_value", 6.0 if math.sin(TAU * 17 * t) + math.sin(TAU * 29 * t + 1) > 0 else 0.6))
animate(ak, "default_value")

# ============================================================== camera + light
bg = mat("backdrop", (0.62, 0.70, 0.80), rough=0.55, spec=0.3); M["bg"] = bg
Geo().box((0, 0, -TH - 12.5), (60000, 60000, 1), "bg").build("floor")
rig = empty("rig"); animate(rig, "rotation_euler")
cd = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam
cam.parent = rig; cd.lens = 85; cd.clip_end = 600
def aim(ob, az, el, dist, tgt):
    """place ob in the rig frame (rig +X points at the viewer), looking at tgt (mm)"""
    a_, e_ = math.radians(az), math.radians(el); tgt = Vector(tgt)
    p = tgt + Vector((math.cos(a_) * math.cos(e_), math.sin(a_) * math.cos(e_), math.sin(e_))) * dist
    ob.location = p * S; ob.rotation_euler = (tgt - p).to_track_quat("-Z", "Y").to_euler()
cd.dof.use_dof = True; cd.dof.aperture_fstop = 2.0
animate(cam, "location", "rotation_euler"); animate(cd.dof, "focus_distance", "aperture_fstop")
def view(f):
    """camera for frame f: degrees turned, elevation, distance, target, f-number, focus as a share of the distance"""
    lap, s = divmod(f / N, 1.0); s *= TOTAL
    t0, go, nxt, a, b = next(l for l in LEGS if s < l[2] or l is LEGS[-1])
    u = smooth((s - go) / (nxt - go)); w_ = 0 if a[0] in STRAIGHT else math.sin(math.pi * u) ** 2
    end = a[2] + (b[2] - a[2]) % 360
    dist = a[4] * (b[4] / a[4]) ** u * (1 + BACK.get(a[0], 0.16) * w_)     # even zoom speed, easing back a little between stops
    mid = w_ if a[0] in BACK else 0                        # far back: the whole scene in the middle of the picture
    return (360 * lap + lerp(a[2], end, u), lerp(a[3], b[3], u), dist, [lerp(lerp(p, q, u), c, mid) for p, q, c in zip(a[5], b[5], (0, 0, 84))],
            lerp(a[6], b[6], u), lerp(NEARER.get(a[0], 1), NEARER.get(b[0], 1), u))
def camera(f):
    a_, el, dist, tgt, cd.dof.aperture_fstop, near = view(f); rig.rotation_euler = (0, 0, math.radians(-90 - a_))
    aim(cam, 0, el, dist, tgt); cd.dof.focus_distance = lerp(min(dist, 1400) * near, 282, openness(f)[4] if args.cad and args.open < 0 else 0) * S
def rims(f):
    """the light round the platform of the application that is shown"""
    s = (f / N % 1.0) * TOTAL
    for t0, go, _, a, _ in LEGS:
        if a[0] in RIM:
            RIM[a[0]].default_value = 4.2 * smooth((s - t0 + 0.75) / 0.6) * (1 - smooth((s - go - 0.1) / 0.6))

def area(name, az, el, dist, w, h, power, color=(1, 1, 1), tgt=(0, 0, 60)):
    ld = bpy.data.lights.new(name, "AREA"); ld.shape = "RECTANGLE"; ld.size = w * S; ld.size_y = h * S
    ld.energy = power; ld.color = color
    ob = bpy.data.objects.new(name, ld); sc.collection.objects.link(ob); ob.parent = rig; aim(ob, az, el, dist, tgt)
area("key", -52, 48, 900, 520, 520, 1500, (1.0, 0.965, 0.92))
area("rim", 140, 30, 800, 620, 240, 800, (0.80, 0.90, 1.0))
area("side", 78, 26, 760, 260, 620, 420, (0.86, 0.93, 1.0))
w = bpy.data.worlds.new("world"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.70, 0.82, 1.0, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55

# ============================================================== bake keyframes
bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
want = sorted({int(f) for f in args.still.split(",")}) if args.still else list(range(-1, N + 1))
want = sorted({f + d for f in want for d in (-1, 0, 1)}) if args.still else want
if not args.still:                                     # start one frame early so angles stay continuous
    for fn in ANIM:
        fn((-2 / N * CYCLES) % 1.0)
for f in want:
    camera(f); rims(f); t = f / N * CYCLES; apart = (args.open, args.open) if args.open >= 0 else openness(f) if args.cad else (0.0,)
    stand(f, apart[0])
    if args.cad:
        explode(*apart)
    for fn in ANIM:
        fn(t % 1.0)
    for ob, y, o in amrs:                              # the AMRs keep turning the same way
        ob.rotation_euler.z += TAU * ((t + o + 0.08) // 1)
    for ob, p in KEYS:
        ob.keyframe_insert(p, frame=f)

# ================================================================ render setup
r = sc.render; r.engine = "CYCLES"; c = sc.cycles
r.resolution_x, r.resolution_y = (int(v) for v in args.res.split("x")); r.fps = FPS
c.samples = args.samples; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.03
c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_prefilter = "ACCURATE"
c.use_light_tree = False                                # three lights only: a fifth faster without it
for m in bpy.data.materials:                           # small glowing parts need not be sampled as lights
    m.cycles.emission_sampling = "NONE"
c.max_bounces = 4; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.transparent_max_bounces = 8
c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4.0
r.use_persistent_data = True; r.use_motion_blur = True; r.motion_blur_shutter = 0.5
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = 0.25
r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGB"
if args.cam:
    v = [float(q) for q in args.cam.split(",")]
    for q in (rig, cam):
        q.animation_data_clear()
    rig.rotation_euler = (0, 0, 0); aim(cam, v[0], v[1], v[2], v[3:6]); cd.dof.use_dof = False
    if len(v) > 6:
        cd.lens = v[6]
if args.track:                                         # timing, and corners of every port, per frame, for the overlay
    import json
    from bpy_extras.object_utils import world_to_camera_view
    def front(u, v, w_, h_, y=-0.3):
        x, z = fp(u, v); return [(x + i * w_ / 2, y, z + j * h_ / 2) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    def top(x, d, w_, h_, z):
        return [(x + i * w_ / 2, d + j * h_ / 2, z) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    typec = front(31.6, 130.2, 4.6, 10.4)
    PORTS = dict(
        lan=[front(11.1, v, 10.4, 13.8) for v in LANV],
        usb=[front(u, v, 7.4, 14.4) for v in LANV for u in (22.2, 31.0)] + [front(22.2, 130.2, 7.4, 14.4), typec],
        display=[front(31.6, 152.0, 7.6, 16.8), front(19.9, 152.0, 7.0, 17.8), typec],
        dio=[front(9.8, 33.9, 13.5, 32, -1.0)],
        com=[top(u - 30.7, d, 11.4, 31.6, 174.2) for u in (28.6, 10.6) for d in (51.9, 86.9)],
        dc=[top(3.1, 119.0, 12.8, 25.6, 173.2) if args.cad else top(0.8, 118.9, 9.6, 26.6, 178.2)],
        din=[[(x, 143.6, z) for x, z in ((21, 67.7), (-21, 67.7), (-21, 116.3), (21, 116.3))]],
        fins=[[(30, y, z) for y, z in ((18, 1), (129, 1), (129, 172), (18, 172))]],
        audio=[front(28.5, v, 9.6, 9.6, -2.6) for v in (26.9, 40.9)], power=[front(31.5, 13.5, 10.6, 10.6, -0.6)],
        switch=[top(2.7, 26.7, 13.0, 13.2, 173.3)], idoor=[[(x, y, -0.2) for x, y in ((-21.4, 36.6), (-21.4, 119.4), (-0.2, 119.4), (-0.2, 36.6))]],
        back=[[(x, 141.2, z) for x, z in ((30, 0), (-30, 0), (-30, 173), (30, 173))]],
        body=[[(x, y, z) for x in (-30, 30) for y in (0, 141) for z in (0, 173)]])
    SCENES = dict(app_robot=(R2, (RB.x, RB.y, 72)), app_traffic=(R3, (4, 2, 64)), app_amr=(R4, (0, 4, 72)), app_inspection=(R1, (0, 0, 76)),      # just above every scene: its card points there
                  pin_traffic=(R3, (47, 47, 14)))      # the tree that the device does not hide in the opening view
    PORTS.update({k: [[top_]] for k, (_, top_) in SCENES.items()})
    def card(x, y0, y1, z0, z1):                       # on the board, corners as seen from its +x or -x side
        return [[(x, y, z) for y, z in ((y0, z0), (y1, z0), (y1, z1), (y0, z1))]]
    HOLDER = dict(fins="heatsink", **{k: k for k in CARDS})
    if args.cad:
        PORTS.update(cpu=card(7.72, 65.15, 100.65, 62.05, 87.65), memory=card(11, 46.1, 115.7, 10.4, 40.4), nvme=card(12.4, 52.5, 132.5, 118.6, 140.6),
                     modem=card(-3.6, 132.1, 52.1, 104.1, 126.1), wifi=card(-3.6, 82.1, 52.1, 133.0, 155.0))
    track = {k: [] for k in PORTS}
    track.update(fps=FPS, frames=N, stops={l[3][0]: [round(l[0], 4), round(l[1], 4)] for l in LEGS})
    if "inside" in track["stops"]:                     # one side of the board, then the other
        a, b = track["stops"]["inside"]; track["stops"].update(chips=[a, round(b - FLIP, 4)], back=[round(b - FLIP + 0.9, 4), b])
    print(f"{TOTAL:.1f} s, {N} frames, stops: " + ", ".join(f"{l[3][0]} {l[0]:.1f}-{l[1]:.1f}" for l in LEGS))
    for f in range(N):
        sc.frame_set(f)
        for k, quads in PORTS.items():
            X = (SCENES[k][0] if k in SCENES else PART[HOLDER[k]] if HOLDER.get(k) in PART and args.cad else ark).matrix_world
            pts = [[world_to_camera_view(sc, cam, X @ (Vector(c_) * S)) for c_ in q] for q in quads]
            track[k].append([[(round(p.x, 5), round(1 - p.y, 5)) for p in q] for q in pts])
    json.dump(track, open(f"{args.out}/track.json", "w")); sys.exit(0)
if args.blend:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.blend))

def pick_device(want):
    """switch Cycles to the first backend that really renders: a driver can list a GPU and still fail"""
    prefs = bpy.context.preferences.addons["cycles"].preferences
    full = r.resolution_percentage, c.samples, r.filepath
    for kind in dict(auto=("OPTIX", "CUDA"), gpu=("OPTIX", "CUDA"), optix=("OPTIX",), cuda=("CUDA",), cpu=())[want]:
        try:
            prefs.compute_device_type = kind; devs = prefs.get_devices_for_type(kind)
            for d in devs:
                d.use = d.type == kind
            if not prefs.has_active_device():
                print(f"{kind}: no usable device", flush=True); continue
            c.device = "GPU"; c.denoising_use_gpu = True
            r.resolution_percentage = 10; c.samples = 1; r.filepath = f"{args.out}/probe_{os.getpid()}.png"
            sc.frame_set(0); bpy.ops.render.render(write_still=True)
            im = bpy.data.images.load(r.filepath); px = np.array(im.pixels[:]).reshape(-1, 4)[:, :3]
            bpy.data.images.remove(im); os.remove(r.filepath)
            if px.mean() < 0.05:
                raise RuntimeError("the test image came out black")
            return f"{kind}: " + ", ".join(d.name for d in devs if d.use)
        except Exception as e:
            print(f"{kind} failed: {e}", flush=True)
        finally:
            r.resolution_percentage, c.samples, r.filepath = full
    if want not in ("auto", "cpu"):
        sys.exit("No working GPU. In Kaggle: Settings > Accelerator > GPU T4 x2, then run again.")
    prefs.compute_device_type = "NONE"; c.device = "CPU"; c.denoising_quality = "BALANCED"; return "CPU"
print("Rendering on", pick_device(args.device), flush=True)

if args.still:
    for f in (int(q) for q in args.still.split(",")):
        sc.frame_set(f); r.filepath = f"{args.out}/still_{f:04d}.png"; bpy.ops.render.render(write_still=True)
elif args.frames:
    a_, b_ = (0, N - 1) if args.frames == "all" else (int(q) for q in args.frames.split("-"))
    for f in range(a_ + args.first, b_ + 1, args.step):
        p = f"{args.out}/f_{f:04d}.png"
        if os.path.exists(p):                          # resume an interrupted render
            continue
        sc.frame_set(f); r.filepath = p + ".part.png"; bpy.ops.render.render(write_still=True)
        os.replace(r.filepath, p)                      # a frame that exists is complete
