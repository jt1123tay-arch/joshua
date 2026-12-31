"""
Finish the ARK-1252 showcase: add the title, the scene captions and the I/O callouts
to the rendered frames and encode a looping MP4.

    python showcase_overlay.py --frames DIR --out ark1252_showcase.mp4 [--clean]

DIR holds the frames f_*.png and track.json, both written by showcase.py.
"""
import argparse, glob, json, multiprocessing, os, re, shutil, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("--frames", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--clean", action="store_true", help="no text or callouts")
ap.add_argument("--still", type=int, default=-1, help="write one composited frame (frame number) as an image")
ap.add_argument("--crf", type=int, default=16)
args = ap.parse_args()

NAVY, SLATE, ACCENT = (8, 34, 84), (50, 67, 96), (0, 98, 184)
# Facts come from the ARK-1252 datasheet dated 12-Jun-2026 (marked Preliminary).
TITLE, SUB = "ARK-1252", "Intel\u00ae Core\u2122 Series 3 DIN-rail fanless box PC"
HERO = ("Up to", "41", "TOPS", "AI performance (INT8)")     # top right
CAPS = [("AI inspection", "Optional PoE on LAN1 and LAN2 for cameras"),
        ("Robot cell control", "Optional CANbus and iDoor expansion"),
        ("Smart traffic", "Rated for \u221220 to 60 \u00b0C, with an M.2 slot for 5G"),
        ("AMR logistics", "M.2 slots for 5G, Wi-Fi and NVMe storage")]
# I/O callouts: when, side of the screen, baseline y, ports in track.json, port and edge the line
# points at (0 bottom, 1 right, 2 top, 3 left), count or None, label, detail lines.
# When: ("stop", a, b) = from a seconds after the view stops in front until b seconds after it moves on;
#       ("turn", a, b) = while the view turns from a to b degrees past the front.
CALLOUTS = [
    (("stop", -0.55, 0.20), "R", 268, "usb", 1, 1, 8, "USB", ["7\u00d7 Type-A, 1\u00d7 Type-C"]),
    (("stop", -0.30, 0.25), "L", 384, "lan", 0, 3, 3, "LAN", ["2\u00d7 2.5GbE, 1\u00d7 GbE"]),
    (("stop", -0.05, 0.30), "R", 384, "display", 0, 1, 3, "displays", ["HDMI, DP and USB-C"]),
    (("stop", 0.20, 0.35), "L", 268, "dio", 0, 3, 1, "DIO", ["8-bit programmable"]),
    (("turn", 84, 180), "R", 268, "com", 0, 0, 4, "COM", ["2\u00d7 RS-232/422/485", "2\u00d7 RS-422/485"]),
    (("turn", 90, 180), "L", 268, "dc", 0, 1, None, "12\u201328 V", ["Wide-range DC input"]),
    (("turn", 188, 262), "R", 268, "din", 0, 2, None, "DIN rail", ["Bracket included"]),
    (("turn", 198, 305), "L", 268, "fins", 0, 3, None, "Fanless", ["Aluminum housing"]),
]
CAP_AT = (-45, 45, 135, 225)                 # degrees past the front at which each scene faces the viewer

FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
def font(size, bold):
    return ImageFont.truetype(os.path.join(FONTS, "InterDisplay-Bold.otf" if bold else "Inter-Medium.otf"), size)

files = sorted(glob.glob(os.path.join(args.frames, "f_*[0-9].png")))
number = [int(re.search(r"f_(\d+)", os.path.basename(f)).group(1)) for f in files]
track = json.load(open(os.path.join(args.frames, "track.json")))
FPS, SECONDS, (STOP, GO), VIEW = track["fps"], track["seconds"], track["hold"], np.array(track["view"])
W, H = Image.open(files[0]).size; k = W / 1080

def span(when):
    """(start, length) of a callout in seconds"""
    kind, a, b = when
    if kind == "stop":
        a, b = STOP + a, GO + b
    else:
        a, b = np.interp((a, b), VIEW[:, 0], np.arange(len(VIEW)) / FPS)
    return a, b - a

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

def alpha(f, i):
    """caption i shows while scene i faces the viewer, and never during the close-up"""
    turned, near = VIEW[f]; d = abs((turned - CAP_AT[i] + 180) % 360 - 180)
    return float(np.clip((44 - d) / 9, 0, 1) * np.clip(1 - near / 0.35, 0, 1))

def ease(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)

SS = 2                                        # callouts are drawn at twice the size for clean edges
F_NUM, F_LAB, F_DET = font(round(58 * k * SS), True), font(round(42 * k * SS), True), font(round(24 * k * SS), False)
LINE, GLOW = (0, 126, 224), (96, 208, 255)
def callouts(f):
    """RGBA layer with every callout that is active in frame f"""
    im = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0)); used = False
    for when, side, y, key, port, edge, count, label, detail in CALLOUTS:
        t0, length = span(when); u = (f / FPS - t0) % SECONDS      # seconds since the callout started
        if u >= length:
            continue
        a = ease(u / 0.26) * ease((length - u) / 0.26); used = True
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        quads = [[(x * W * SS, q * H * SS) for x, q in quad] for quad in track[key][f]]
        shown = max(1, min(len(quads), int((u - 0.14) / 0.62 * len(quads)) + 1))
        for i, q in enumerate(quads[:shown]):                         # frames pop up one after another
            pop = ease((u - 0.14 - i / len(quads) * 0.62) / 0.24) if len(quads) > 1 else 1.0
            if key != "fins":
                d.polygon(q, fill=(*GLOW, int(46 + 144 * (1 - pop))))
            d.line(q + q[:2], fill=(*GLOW, 255), width=round(2.6 * k * SS), joint="curve")
        # text block, sliding in a little
        slide = (1 - ease(u / 0.48)) * 18 * k * SS * (-1 if side == "L" else 1)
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
        g = ease((u - 0.06) / 0.42); px, py = ex + (ax - ex) * g, ym + (ay - ym) * g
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
    if not args.clean:
        f = number[n]
        im = im * (1 - title[1]) + title[0] * title[1]
        for i, (rgb, a) in enumerate(caps):
            v = alpha(f, i)
            if v > 0:
                im = im * (1 - a * v) + rgb * a * v
        c = callouts(f)
        if c:
            im = im * (1 - c[1]) + c[0]
    return np.clip(im + DITHER, 0, 255).astype(np.uint8)

def ffmpeg():
    if shutil.which("ffmpeg"):
        return "ffmpeg"
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()

if args.still >= 0:
    Image.fromarray(frame(number.index(args.still))).save(args.out)
else:
    step = number[1] - number[0]                      # a preview may hold every second frame only
    if number != list(range(0, len(VIEW), step)):
        raise SystemExit(f"frames are missing: found {len(number)}, expected {len(range(0, len(VIEW), step))}")
    p = subprocess.Popen([ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS / step),
                          "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", str(args.crf), "-pix_fmt", "yuv420p",
                          "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-vf", "scale=out_color_matrix=bt709",
                          "-movflags", "+faststart", args.out], stdin=subprocess.PIPE)
    with multiprocessing.get_context("fork").Pool() as pool:
        for im in pool.imap(frame, range(len(files)), chunksize=4):
            p.stdin.write(im.tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit("ffmpeg failed")
    print("wrote", args.out, len(files), "frames")
