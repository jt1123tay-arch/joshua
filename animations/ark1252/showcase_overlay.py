"""
Finish the ARK-1252 showcase: add the title and the callouts for ports and scenes
to the rendered frames and encode a looping MP4.

    python showcase_overlay.py --frames DIR --out ark1252_showcase.mp4 [--clean]

DIR holds the frames f_*.png and track.json, both written by showcase.py.
"""
import argparse, glob, json, multiprocessing, os, re, shutil, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("--frames", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--clean", action="store_true", help="no text or callouts")
ap.add_argument("--master", action="store_true", help="with --clean: nearly lossless, to add the text and encode later")
ap.add_argument("--still", type=int, default=-1, help="write one composited frame (frame number) as an image")
ap.add_argument("--crf", type=int, default=16)
ap.add_argument("--corner", choices=("left", "right"), default="right", help="bottom corner for the logo")
ap.add_argument("--span", default="", help="A-B: encode only these frames, as one part of the video")
args = ap.parse_args()

NAVY, SLATE, ACCENT = (8, 34, 84), (50, 67, 96), (0, 98, 184)
# Facts come from the ARK-1252 datasheet dated 12-Jun-2026 (marked Preliminary); Intel 18A from Intel's launch of Core Series 3.
TITLE, SUB = "ARK-1252", "Intel\u00ae Core\u2122 Series 3 DIN-rail fanless box PC"
HERO = ("Up to", "41", "TOPS", "AI performance (INT8)")     # top right
LOGO = (224, 56)                                            # width, distance from the bottom edge
# Callouts: stop in TOUR (showcase.py), seconds after arriving, seconds after leaving (negative: before),
# side of the screen, baseline y, ports in track.json, port and edge the line points at (0 bottom, 1 right,
# 2 top, 3 left for upright ports), count or None, label, detail lines. Without ports there is no line.
CALLOUTS = [
    ("front", -0.5, 0.3, "R", 268, "usb", 1, 1, 8, "USB", ["7\u00d7 Type-A, 1\u00d7 Type-C"]),
    ("front", 1.2, 0.3, "L", 384, "lan", 0, 3, 3, "LAN", ["2\u00d7 2.5GbE, 1\u00d7 GbE"]),
    ("front", 2.6, 0.3, "R", 384, "display", 0, 1, 3, "displays", ["HDMI, DP and USB-C"]),
    ("front", 3.9, 0.3, "L", 268, "dio", 0, 3, 1, "DIO", ["8-bit programmable"]),
    ("robot", -0.7, 0.5, "L", 268, None, 0, 0, None, "Robot cell", ["Optional CANbus", "and iDoor expansion"]),
    ("traffic", -0.7, 0.5, "R", 268, None, 0, 0, None, "Smart traffic", ["Rated for \u221220 to 60 \u00b0C,", "with an M.2 slot for 5G"]),
    ("rear", -0.5, 0.4, "R", 268, "din", 0, 1, None, "DIN rail", ["Bracket included"]),
    ("amr", -0.7, 0.5, "R", 268, None, 0, 0, None, "AMR logistics", ["M.2 slots for 5G, Wi-Fi", "and NVMe storage"]),
    ("top", -0.5, 0.4, "L", 268, "com", 0, 0, 4, "COM", ["2\u00d7 RS-232/422/485", "2\u00d7 RS-422/485"]),
    ("top", 0.1, 0.4, "R", 268, "dc", 0, 2, None, "12\u201328 V", ["Wide-range DC input"]),
    ("inspection", -0.7, 0.5, "L", 268, None, 0, 0, None, "AI inspection", ["Optional PoE on LAN1", "and LAN2 for cameras"]),
    ("chips", 0.05, 0.05, "L", 268, "cpu", 0, 3, None, "Intel\u00ae Core\u2122 Series 3", ["Built on Intel 18A", "Up to 6 cores, Xe3 graphics"]),
    ("chips", 2.45, 0.05, "R", 640, "memory", 0, 1, None, "DDR5-6400", ["CSODIMM, up to 64 GB"]),
    ("chips", 3.05, 0.05, "R", 268, "nvme", 0, 2, None, "NVMe", ["M.2 2280, PCIe Gen4"]),
    ("back", 0.0, 0.0, "L", 384, "modem", 0, 2, None, "5G or iDoor", ["M.2 B-key slot"]),
    ("back", 0.6, 0.0, "R", 268, "wifi", 0, 2, None, "Wi-Fi or AI", ["M.2 E-key slot"]),
    ("open", 0.0, 0.2, "R", 268, "fins", 0, 1, None, "Fanless", ["CPU heat goes straight", "into the aluminum body"]),
]

FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
def font(size, bold):
    return ImageFont.truetype(os.path.join(FONTS, "InterDisplay-Bold.otf" if bold else "Inter-Medium.otf"), size)

files = sorted(glob.glob(os.path.join(args.frames, "f_*[0-9].png")))
number = [int(re.search(r"f_(\d+)", os.path.basename(f)).group(1)) for f in files]
track = json.load(open(os.path.join(args.frames, "track.json")))
FPS, TOTAL, STOPS = track["fps"], track["frames"], track["stops"]
W, H = Image.open(files[0]).size; k = W / 1080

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
title = layer(draw_title)

def draw_logo():
    """the company logo in a bottom corner, unchanged, on a soft shadow so that it also stands out on the blue board"""
    im = Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "advantech_logo.png")).convert("RGB")
    w = round(LOGO[0] * k); h = round(w * im.height / im.width); x = round(62 * k) if args.corner == "left" else W - round(62 * k) - w; y = H - round(LOGO[1] * k) - h
    shade = Image.new("L", (W, H), 0); ImageDraw.Draw(shade).rectangle((x, y + 3 * k, x + w, y + h + 3 * k), fill=90)
    shade = np.asarray(shade.filter(ImageFilter.GaussianBlur(9 * k))).astype(np.float32)[..., None] / 255
    a = np.zeros((H, W, 1), np.float32); a[y:y + h, x:x + w] = 1
    rgb = np.zeros((H, W, 3), np.float32); rgb[y:y + h, x:x + w] = np.asarray(im.resize((w, h), Image.LANCZOS))
    return rgb, a, shade * (1 - a)

logo = draw_logo()

def ease(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)

SS = 2                                        # callouts are drawn at twice the size for clean edges
F_NUM, F_LAB, F_DET = font(round(58 * k * SS), True), font(round(42 * k * SS), True), font(round(24 * k * SS), False)
LINE, GLOW = (0, 126, 224), (96, 208, 255)
EACH = 0.16                                   # seconds between ports while counting up

def leader(d, q, edge, side, x, yb, width, block, u):
    ax, ay = (q[edge][0] + q[(edge + 1) % 4][0]) / 2, (q[edge][1] + q[(edge + 1) % 4][1]) / 2
    ym = yb - 16 * k * SS; sx = x + width + 14 * k * SS if side == "L" else x - 14 * k * SS
    ex = max(sx, x + block) + 12 * k * SS if side == "L" else sx - 26 * k * SS      # clear of the detail lines
    g = ease((u - 0.06) / 0.42); px, py = ex + (ax - ex) * g, ym + (ay - ym) * g
    d.line([(sx, ym), (ex, ym), (px, py)], fill=(*LINE, 255), width=round(2.2 * k * SS), joint="curve")
    rr = 4.6 * k * SS; d.ellipse((px - rr, py - rr, px + rr, py + rr), fill=(*LINE, 255), outline=(255, 255, 255, 255), width=round(1.4 * k * SS))

def callouts(f):
    """RGBA layer with every callout that is active in frame f"""
    im = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0)); used = False
    for stop, start, end, side, y, key, port, edge, count, label, detail in CALLOUTS:
        if stop not in STOPS or (key and key not in track):          # not in this version of the video
            continue
        t0 = STOPS[stop][0] + start; length = STOPS[stop][1] + end - t0
        u = (f / FPS - t0) % (TOTAL / FPS)                         # seconds since the callout started
        if u >= length:
            continue
        a = ease(u / 0.26) * ease((length - u) / 0.26); used = True
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        quads = [[(x * W * SS, q * H * SS) for x, q in quad] for quad in track[key][f]] if key else []
        shown = max(1, min(len(quads), int((u - 0.14) / EACH) + 1))
        for i, q in enumerate(quads[:shown]):                         # frames pop up one after another
            pop = ease((u - 0.14 - i * EACH) / 0.24) if len(quads) > 1 else ease((u - 0.1) / 0.4) if key == "cpu" else 1.0
            if key != "fins":
                d.polygon(q, fill=(*GLOW, int((0 if key == "cpu" else 46) + 144 * (1 - pop))))
                d.line(q + q[:2], fill=(*GLOW, 255), width=round(2.6 * k * SS), joint="curve")
        # text block, sliding in a little
        slide = (1 - ease(u / 0.48)) * 18 * k * SS * (-1 if side == "L" else 1)
        num = f"{shown if count == len(quads) else count}\u00d7" if count else ""
        wn = d.textlength(f"{count}\u00d7 ", font=F_NUM) if count else 0
        width = wn + d.textlength(label, font=F_LAB)
        block = max([width] + [2 * SS * k + d.textlength(line, font=F_DET) for line in detail])
        x = (62 * k * SS if side == "L" else min(762 * k * SS, W * SS - 62 * k * SS - block)) + slide; yb = y * k * SS
        d.text((x + wn - d.textlength(" ", font=F_NUM), yb), num, font=F_NUM, fill=ACCENT, anchor="rs"); d.text((x + wn, yb), label, font=F_LAB, fill=NAVY if key else ACCENT, anchor="ls")
        for i, line in enumerate(detail):
            d.text((x + 2 * SS * k, yb + (33 + 29 * i) * k * SS), line, font=F_DET, fill=SLATE, anchor="ls")
        if key:                               # leader line: level out of the label, then straight to the port
            leader(d, quads[port], edge, side, x, yb, width, block, u)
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
        im = im * (1 - logo[2]) * (1 - logo[1]) + logo[0] * logo[1]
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
    a, b = (int(q) for q in args.span.split("-")) if args.span else (0, TOTAL - 1)
    if number != list(range(a, b + 1, step)):
        raise SystemExit(f"frames are missing: found {len(number)}, expected {len(range(a, b + 1, step))}")
    coding = ["medium", "-crf", "6", "-pix_fmt", "yuv444p"] if args.master else ["slow", "-crf", str(args.crf), "-pix_fmt", "yuv420p"]
    p = subprocess.Popen([ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS / step),
                          "-i", "-", "-c:v", "libx264", "-preset", *coding,
                          "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-vf", "scale=out_color_matrix=bt709",
                          "-movflags", "+faststart", args.out], stdin=subprocess.PIPE)
    with multiprocessing.get_context("fork").Pool() as pool:
        for im in pool.imap(frame, range(len(files)), chunksize=4):
            p.stdin.write(im.tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit("ffmpeg failed")
    print("wrote", args.out, len(files), "frames")
