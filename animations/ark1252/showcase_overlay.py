"""
Finish the ARK-1252 showcase: put the rendered region back on the backdrop plate,
add the title, the scene captions and the I/O callouts, and encode a looping MP4.

    python showcase_overlay.py --frames DIR --out ark1252_showcase.mp4 [--clean]
"""
import argparse, glob, json, os, re, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("--frames", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--clean", action="store_true", help="no text or callouts")
ap.add_argument("--fps", type=float, default=24)
ap.add_argument("--still", type=int, default=-1, help="write one composited frame (frame number) as an image")
ap.add_argument("--crf", type=int, default=16)
args = ap.parse_args()

CROP = (0.022, 0.195, 0.978, 0.925)          # same as in showcase.py
NAVY, SLATE, ACCENT = (8, 34, 84), (74, 92, 120), (0, 104, 190)
# Facts come from the ARK-1252 datasheet dated 12-Jun-2026 (marked Preliminary).
TITLE, SUB = "ARK-1252", "Intel\u00ae Core\u2122 Series 3 DIN-rail fanless box PC"
HERO = ("Up to", "41", "TOPS", "AI performance (INT8)")     # top right
CAPS = [("AI inspection", "Optional PoE on LAN1 and LAN2 for cameras"),
        ("Robot cell control", "Optional CANbus and iDoor expansion"),
        ("Smart traffic", "Rated for \u221220 to 60 \u00b0C, with an M.2 slot for 5G"),
        ("AMR logistics", "M.2 slots for 5G, Wi-Fi and NVMe storage")]
# I/O callouts: when (fraction of the loop), side of the screen, baseline y, ports in track.json,
# port and edge the line points at (0 bottom, 1 right, 2 top, 3 left), count or None, label, detail lines
CALLOUTS = [
    ((-0.065, 0.115), "L", 268, "usb", 0, 2, 8, "USB", ["7\u00d7 Type-A, 1\u00d7 Type-C"]),
    ((-0.050, 0.115), "L", 384, "lan", 0, 3, 3, "LAN", ["2\u00d7 2.5GbE, 1\u00d7 GbE"]),
    ((0.165, 0.340), "R", 268, "dio", 0, 1, 1, "DIO", ["8-bit programmable"]),
    ((0.180, 0.340), "R", 384, "display", 0, 1, 3, "displays", ["HDMI, DP and USB-C"]),
    ((0.400, 0.600), "R", 268, "com", 0, 0, 4, "COM", ["2\u00d7 RS-232/422/485", "2\u00d7 RS-422/485"]),
    ((0.415, 0.600), "L", 268, "dc", 0, 1, None, "12\u201328 V", ["Wide-range DC input"]),
    ((0.650, 0.825), "R", 268, "din", 0, 2, None, "DIN rail", ["Bracket included"]),
    ((0.675, 0.865), "L", 268, "fins", 0, 3, None, "Fanless", ["Aluminum housing"]),
]

def font(size, bold):
    p = "/usr/share/fonts/opentype/inter/" + ("InterDisplay-Bold.otf" if bold else "Inter-Medium.otf")
    return ImageFont.truetype(p, size) if os.path.exists(p) else ImageFont.load_default(size)

files = sorted(glob.glob(os.path.join(args.frames, "f_*.png")))
total = len(files)
number = [int(re.search(r"f_(\d+)", os.path.basename(f)).group(1)) for f in files]
track = {} if args.clean else json.load(open(os.path.join(args.frames, "track.json")))
N = 288 if args.clean else len(track["lan"])   # frames in one loop
plate = np.asarray(Image.open(os.path.join(args.frames, "plate.png")).convert("RGB")).astype(np.float32)
H, W = plate.shape[:2]; k = W / 1080

# The rendered region sits in the plate. Its soft shadow is a few grey levels deep at the region's edge,
# so that difference is carried outwards and faded instead of being cut off. The model itself stays
# 39 px or more inside the region.
Y0, Y1, X0, X1 = round(CROP[1] * H) + 3, round(CROP[3] * H) - 3, round(CROP[0] * W) + 3, round(CROP[2] * W) - 3
yy, xx = np.arange(H), np.arange(W)
yc, xc = np.clip(yy, Y0, Y1 - 1), np.clip(xx, X0, X1 - 1)
dist = np.hypot((yy - yc)[:, None], (xx - xc)[None])
fade = np.clip(1 - dist / (95 * k), 0, 1)[..., None]; fade = fade * fade * (3 - 2 * fade)
inner = np.minimum(np.minimum(yy - Y0, Y1 - 1 - yy)[:, None], np.minimum(xx - X0, X1 - 1 - xx)[None])
mask = np.clip(inner / (16 * k), 0, 1)[..., None]
STRIP, SIG = max(4, round(12 * k)), 14 * k
ker = np.exp(-0.5 * (np.arange(-int(3 * SIG), int(3 * SIG) + 1) / SIG) ** 2); ker /= ker.sum()

def merge(im):
    d = im[Y0:Y1, X0:X1] - plate[Y0:Y1, X0:X1]; h, w = d.shape[:2]; n = len(ker) // 2
    sm = lambda v: np.stack([np.convolve(np.pad(v[:, c], n, "edge"), ker, "valid") for c in range(3)], 1)
    ring = np.zeros((h, w, 3), np.float32)
    ring[:, 0], ring[:, -1] = sm(d[:, :STRIP].mean(1)), sm(d[:, -STRIP:].mean(1))
    ring[0], ring[-1] = sm(d[:STRIP].mean(0)), sm(d[-STRIP:].mean(0))
    iy, ix = np.broadcast_to((yc - Y0)[:, None], (H, W)).copy(), np.broadcast_to((xc - X0)[None], (H, W)).copy()
    band = (inner >= 0) & (inner < 16 * k)            # inside the feather: use the nearest edge point
    gaps = np.stack([iy, h - 1 - iy, ix, w - 1 - ix]); near = gaps.argmin(0)
    iy[band & (near == 0)] = 0; iy[band & (near == 1)] = h - 1
    ix[band & (near == 2)] = 0; ix[band & (near == 3)] = w - 1
    return (plate + ring[iy, ix] * fade) * (1 - mask) + im * mask

DITHER = np.random.default_rng(1).random((H, W, 1), np.float32)     # keeps the smooth backdrop free of banding

def layer(draw_fn):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); draw_fn(ImageDraw.Draw(im))
    a = np.asarray(im).astype(np.float32); return a[..., :3], a[..., 3:] / 255
def draw_title(d):
    d.text((60 * k, 118 * k), TITLE, font=font(round(76 * k), True), fill=NAVY, anchor="ls")
    d.text((63 * k, 160 * k), SUB, font=font(round(27 * k), False), fill=SLATE, anchor="ls")
    x = W - 62 * k; big = font(round(76 * k), True); small = font(round(27 * k), False)       # right-aligned
    d.text((x, 118 * k), HERO[2], font=big, fill=NAVY, anchor="rs"); x -= d.textlength(HERO[2] + " ", font=big)
    d.text((x, 118 * k), HERO[1], font=big, fill=ACCENT, anchor="rs"); x -= d.textlength(HERO[1], font=big) + 14 * k
    d.text((x, 118 * k), HERO[0], font=small, fill=SLATE, anchor="rs")
    d.text((W - 63 * k, 160 * k), HERO[3], font=small, fill=SLATE, anchor="rs")
def draw_cap(i):
    def f(d):
        head, line = CAPS[i]; x = W / 2
        d.text((x, 1010 * k), head, font=font(round(37 * k), True), fill=ACCENT, anchor="ms")
        d.text((x, 1048 * k), line, font=font(round(25 * k), False), fill=SLATE, anchor="ms")
    return f
title = layer(draw_title); caps = [layer(draw_cap(i)) for i in range(4)]

def alpha(t, i):
    """caption i is centred on the moment scene i faces the viewer (t = i/4), with a short fade"""
    d = abs((t - i / 4 + 0.5) % 1 - 0.5)
    return float(np.clip((0.118 - d) / 0.022, 0, 1))

def ease(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)

SS = 2                                        # callouts are drawn at twice the size for clean edges
F_NUM, F_LAB, F_DET = font(round(58 * k * SS), True), font(round(42 * k * SS), True), font(round(24 * k * SS), False)
LINE, GLOW = (0, 126, 224), (96, 208, 255)
def callouts(t, f):
    """RGBA layer with every callout that is active at loop position t"""
    im = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0)); used = False
    for (t0, t1), side, y, key, port, edge, count, label, detail in CALLOUTS:
        u = (t - t0) % 1.0                    # time since the callout started
        if u >= t1 - t0:
            continue
        a = ease(u / 0.022) * ease((t1 - t0 - u) / 0.022); used = True
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        quads = [[(x * W * SS, q * H * SS) for x, q in quad] for quad in track[key][f]]
        shown = max(1, min(len(quads), int((u - 0.012) / 0.052 * len(quads)) + 1))
        for i, q in enumerate(quads[:shown]):                         # frames pop up one after another
            pop = ease((u - 0.012 - i / len(quads) * 0.052) / 0.02) if len(quads) > 1 else 1.0
            if key != "fins":
                d.polygon(q, fill=(*GLOW, int(70 + 120 * (1 - pop))))
            d.line(q + q[:2], fill=(*GLOW, 255), width=round(2.6 * k * SS), joint="curve")
        # text block, sliding in a little
        slide = (1 - ease(u / 0.04)) * 18 * k * SS * (-1 if side == "L" else 1)
        num = f"{shown if count == len(quads) else count}\u00d7" if count else ""
        wn = d.textlength(f"{count}\u00d7 ", font=F_NUM) if count else 0
        width = wn + d.textlength(label, font=F_LAB)
        block = max([width] + [2 * SS * k + d.textlength(line, font=F_DET) for line in detail])
        x = (62 * k * SS if side == "L" else min(762 * k * SS, W * SS - 62 * k * SS - block)) + slide; yb = y * k * SS
        d.text((x + wn - d.textlength(" ", font=F_NUM), yb), num, font=F_NUM, fill=ACCENT, anchor="rs"); d.text((x + wn, yb), label, font=F_LAB, fill=NAVY, anchor="ls")
        for i, line in enumerate(detail):
            d.text((x + 2 * SS * k, yb + (33 + 29 * i) * k * SS), line, font=F_DET, fill=SLATE, anchor="ls")
        # leader line: level out of the label, then straight to the port
        q = quads[port]; ax, ay = (q[edge][0] + q[(edge + 1) % 4][0]) / 2, (q[edge][1] + q[(edge + 1) % 4][1]) / 2
        ym = yb - 16 * k * SS; sx = x + width + 14 * k * SS if side == "L" else x - 14 * k * SS
        ex = max(sx, x + block) + 12 * k * SS if side == "L" else sx - 26 * k * SS      # clear of the detail lines
        g = ease((u - 0.005) / 0.035); px, py = ex + (ax - ex) * g, ym + (ay - ym) * g
        d.line([(sx, ym), (ex, ym), (px, py)], fill=(*LINE, 255), width=round(2.2 * k * SS), joint="curve")
        rr = 4.6 * k * SS; d.ellipse((px - rr, py - rr, px + rr, py + rr), fill=(*LINE, 255), outline=(255, 255, 255, 255), width=round(1.4 * k * SS))
        if a < 1:
            lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
        im.alpha_composite(lay)
    if not used:
        return None
    # premultiply before scaling down, so edges do not pick up black
    p = np.asarray(im).astype(np.float32); p[..., :3] *= p[..., 3:] / 255
    p = p.reshape(H, SS, W, SS, 4).mean((1, 3)); return p[..., :3], p[..., 3:] / 255

def frame(n):
    im = np.asarray(Image.open(files[n]).convert("RGB")).astype(np.float32)
    im = merge(im)
    if not args.clean:
        t = number[n] / N
        im = im * (1 - title[1]) + title[0] * title[1]
        for i, (rgb, a) in enumerate(caps):
            v = alpha(t, i)
            if v > 0:
                im = im * (1 - a * v) + rgb * a * v
        c = callouts(t, number[n])
        if c:
            im = im * (1 - c[1]) + c[0]
    return np.clip(im + DITHER, 0, 255).astype(np.uint8)

if args.still >= 0:
    Image.fromarray(frame(number.index(args.still))).save(args.out)
else:
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(args.fps),
                          "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", str(args.crf), "-pix_fmt", "yuv420p",
                          "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-vf", "scale=out_color_matrix=bt709",
                          "-movflags", "+faststart", args.out], stdin=subprocess.PIPE)
    for n in range(total):
        p.stdin.write(frame(n).tobytes())
    p.stdin.close(); p.wait(); print("wrote", args.out, total, "frames")
