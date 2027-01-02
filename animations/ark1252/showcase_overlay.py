"""
Finish the ARK-1252 showcase: add the title, the callouts for the ports, a card on every
application scene and the table of specifications to the rendered frames and encode a looping MP4.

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
# Facts come from the ARK-1252 datasheet dated 31-Dec-2026 (marked Preliminary); Intel 18A from Intel's launch of Core Series 3.
TITLE, SUB = "ARK-1252", "Intel\u00ae Core\u2122 Series 3 DIN-rail fanless box PC"
HERO = ("Up to", "41", "TOPS", "AI performance (INT8)")     # top right
LOGO = (224, 56)                                            # width, distance from the bottom edge
# Applications: stop in TOUR (showcase.py), name, what the ARK-1252 brings. The card points at the scene and moves with it.
EYEBROW = "APPLICATION"
APPS = [
    ("robot", "Robot cell", ["2\u00d7 CANbus 2.0 (optional)", "for arms and drives"]),
    ("traffic", "Smart traffic", ["5G with nano-SIM (optional)", "Runs at \u221220 to 60 \u00b0C"]),
    ("amr", "AMR logistics", ["Wi-Fi module (optional)", "3 Grms vibration, 30 G shock"]),
    ("inspection", "AI inspection", ["15 W PoE for cameras", "on LAN1 and LAN2 (optional)"]),
]
# Callouts: stop, seconds after arriving, seconds after leaving (negative: before), side of the screen (L, R or
# C = centre), baseline y, ports in track.json, port and edge the line points at (0 bottom, 1 right, 2 top, 3 left for
# ports on the front; 0 right, 1 top, 2 left, 3 bottom for those on top), count or None, label, detail lines.
CALLOUTS = [
    ("front", -0.5, -2.7, "R", 268, "usb", 1, 1, 8, "USB", ["2\u00d7 USB 3.2 Gen 1", "5\u00d7 USB 2.0", "1\u00d7 Type-C (5 V, 3 A)"]),
    ("front", 0.9, -2.7, "L", 268, "lan", 0, 3, 3, "LAN", ["2\u00d7 2.5GbE (Intel i226-LM)", "1\u00d7 GbE (Intel i210-IT)", "Wake-on-LAN"]),
    ("front", 2.0, -2.7, "R", 434, "display", 0, 1, 3, "displays", ["HDMI 2.1, DP 1.4a, USB-C", "Each up to 4K at 60 Hz"]),
    ("front", 4.7, 0.3, "L", 268, "dio", 0, 3, 1, "DIO", ["8-bit programmable GPIO"]),
    ("front", 5.2, 0.3, "R", 384, "audio", 0, 1, 2, "audio", ["Line-out and mic-in", "Realtek ALC888S codec"]),
    ("front", 5.7, 0.3, "R", 268, "power", 0, 1, None, "Power button", []),
    ("rear", -0.5, 0.4, "R", 268, "din", 0, 1, None, "DIN rail", ["Bracket included", "Wall or VESA: optional"]),
    ("rear", 0.1, 0.4, "L", 268, "back", 0, 3, None, "60 mm slim", ["173 \u00d7 60 \u00d7 141 mm, 1.5 kg", "Aluminum housing"]),
    ("top", -0.5, 0.1, "C", 268, "com", 1, 2, 4, "COM", ["2\u00d7 RS-232/422/485", "2\u00d7 RS-232/485", "Auto flow control"]),
    ("top", 0.3, 0.1, "L", 268, "dc", 0, 1, None, "12\u201328 V", ["Wide-range DC input", "ATX or AT mode"]),
    ("top", 0.9, 0.1, "R", 268, "switch", 0, 1, None, "Remote switch", ["4-pin connector"]),
    ("bottom", -0.15, 0.3, "L", 268, "idoor", 0, 0, None, "iDoor", ["Bay for optional I/O modules,", "such as 2\u00d7 isolated RS-232"]),
    ("chips", 0.05, 0.05, "L", 268, "cpu", 0, 3, None, "Intel\u00ae Core\u2122 Series 3", ["Core 3 304 or Core 5 320", "Up to 6 cores, 4.6 GHz", "Xe3 graphics, up to 32 EUs", "Built on Intel 18A"]),
    ("chips", 2.45, 0.05, "R", 640, "memory", 0, 1, None, "DDR5-6400", ["1\u00d7 CSODIMM socket,", "up to 64 GB"]),
    ("chips", 3.05, 0.05, "R", 268, "nvme", 0, 2, None, "NVMe", ["M.2 2280 M-key,", "PCIe Gen4 x2"]),
    ("back", 0.0, 0.0, "L", 268, "modem", 0, 2, None, "5G or iDoor", ["M.2 2280 B-key, USB 3.2", "Nano-SIM holder"]),
    ("back", 0.6, 0.0, "R", 268, "wifi", 0, 2, None, "Wi-Fi or AI", ["M.2 2230 E-key,", "PCIe Gen4 x1, USB 2.0"]),
    ("open", 0.0, 0.2, "R", 268, "fins", 0, 1, None, "Fanless", ["CPU heat goes straight", "into the aluminum body"]),
]
# Table: stop, then columns of x, heading, lines.
TABLE = ("specs", [
    (62, "Software", ["Windows 11 LTSC", "Ubuntu 24.04", "AMI EFI BIOS", "SUSI API", "Trellix, Acronis"]),
    (312, "Security and management", ["TPM 2.0", "Watchdog timer", "EdgeBMC remote management", "WISE-DeviceOn", "WEDA for AI deployment"]),
    (712, "Power and environment", ["18 W idle, 62 W at full load", "\u221240 to 85 \u00b0C in storage", "95% humidity at 40 \u00b0C", "CE, FCC, UL, CB, CCC,", "BSMI, UKCA"])])

FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
def font(size, bold):
    return ImageFont.truetype(os.path.join(FONTS, "InterDisplay-Bold.otf" if bold else "Inter-Medium.otf"), size)

files = sorted(glob.glob(os.path.join(args.frames, "f_*[0-9].png")))
number = [int(re.search(r"f_(\d+)", os.path.basename(f)).group(1)) for f in files]
track = json.load(open(os.path.join(args.frames, "track.json")))
FPS, TOTAL, STOPS = track["fps"], track["frames"], track["stops"]
W, H = Image.open(files[0]).size; k = W / 1080

DITHER = np.random.default_rng(1).random((H, W, 1), np.float32)     # keeps the smooth backdrop free of banding

def ease(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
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
def clear_of_device():
    """how visible the title is in every frame: it makes way while the device is behind it"""
    hit = np.array([min(y for x, y in q[0]) * 1080 < 176 and min(x for x, y in q[0]) < 0.95 and max(x for x, y in q[0]) > 0.05 for q in track["body"]])
    hit = np.tile(hit, 3); at = np.flatnonzero(hit); f = np.arange(TOTAL, 2 * TOTAL); near = np.full(TOTAL, 1e9)
    for a, b in zip(at, at[1:]):              # not worth coming back for a moment
        hit[a:b] |= b - a < 2.8 * FPS
    at = np.flatnonzero(hit)
    if len(at):
        i = np.searchsorted(at, f); near = np.minimum(np.abs(f - at[np.minimum(i, len(at) - 1)]), np.abs(f - at[np.maximum(i - 1, 0)]))
    return [ease((t / FPS - 0.05) / 0.35) for t in near]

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

SS = 2                                        # callouts are drawn at twice the size for clean edges
F_NUM, F_LAB, F_DET = font(round(58 * k * SS), True), font(round(42 * k * SS), True), font(round(24 * k * SS), False)
LINE, GLOW = (0, 126, 224), (96, 208, 255)
EACH = 0.16                                   # seconds between ports while counting up
F_EYE, F_APP, F_CARD = font(round(23 * k * SS), True), font(round(54 * k * SS), True), font(round(26 * k * SS), False)     # application cards
F_PIN = F_HEAD = font(round(25 * k * SS), True)                 # names in the opening view, headings of the table
title_alpha = clear_of_device() if "body" in track else [1.0] * TOTAL

def card(im, tip, name, detail=(), eyebrow="", a=1.0, left=False):
    """a white card on the large canvas im, pointing down at tip; without an eyebrow a small one with the name only;
    left: to the left of the point, not centred on it"""
    z = k * SS; big = bool(eyebrow); f = F_APP if big else F_PIN; d = ImageDraw.Draw(im)
    px, py, arrow = (28, 24, 17) if big else (15, 9, 10)
    lines = ([(eyebrow, F_EYE, (255, 255, 255), 31, 2.4)] if big else []) + [(name, f, NAVY, 67 if big else 21, 0)] + [(q, F_CARD, SLATE, 34, 0) for q in detail]
    w = max(d.textlength(t, font=g) + sp * z * (len(t) - 1) + (24 * z if sp else 0) for t, g, _, _, sp in lines) + 2 * px * z
    h = (sum(q[3] for q in lines) + 2 * py + (8 if detail else 0)) * z
    x0 = min(max(tip[0] - (w - 22 * z if left else w / 2), 40 * z), W * SS - 40 * z - w); y1 = max(tip[1] - arrow * z, 40 * z + h); y0 = y1 - h; m = int(40 * z)
    ox, oy = int(x0) - m, int(y0) - m; lay = Image.new("RGBA", (int(w) + 2 * m, int(h) + 2 * m), (0, 0, 0, 0)); x0 -= ox; y0 -= oy; y1 -= oy; tx = tip[0] - ox
    edge = (30 if big else 22) * z; tx = min(max(tx, x0 + edge), x0 + w - edge); shape = Image.new("L", lay.size, 0); d = ImageDraw.Draw(shape)
    d.rounded_rectangle((x0, y0, x0 + w, y1), (16 if big else 10) * z, fill=255); d.polygon([(tx - arrow * 0.95 * z, y1 - 1), (tx + arrow * 0.95 * z, y1 - 1), (tx, y1 + arrow * z)], fill=255)
    dark = Image.new("L", lay.size, 0); dark.paste(shape, (0, round(5 * z))); dark = dark.filter(ImageFilter.GaussianBlur((12 if big else 6) * z)).point(lambda v: int(v * 0.42))
    lay.paste((6, 22, 52, 255), (0, 0), dark); body = Image.new("RGBA", lay.size, (255, 255, 255, 0)); body.putalpha(shape.point(lambda v: int(v * 0.96))); lay.alpha_composite(body)
    d = ImageDraw.Draw(lay); y = y0 + py * z
    for t, g, color, step, sp in lines:
        y += step * z; x = x0 + px * z if big else x0 + (w - d.textlength(t, font=g)) / 2
        if sp:                                # the eyebrow is a blue tag
            d.rounded_rectangle((x, y - 31 * z, x + d.textlength(t, font=g) + (sp * (len(t) - 1) + 24) * z, y + 5 * z), 7 * z, fill=ACCENT); x += 12 * z; y -= 3 * z
        for c in (t if sp else [t]):
            d.text((x, y - (4 * z if g is F_APP else 2 * z)), c, font=g, fill=color, anchor="ls"); x += d.textlength(c, font=g) + sp * z
    if a < 1:
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
    im.alpha_composite(lay, (max(0, ox), max(0, oy)), (max(0, -ox), max(0, -oy)))

def since(f, t0):
    return (f / FPS - t0) % (TOTAL / FPS)
def applications(im, f):
    """the card of the application that is shown; in the opening view a small one with the name on every scene"""
    used = False
    for i, (stop, name, detail) in enumerate(APPS):
        for s, start, end, full in ((stop, -0.75, 0.35, True), ("wide", 0.2 + 0.14 * i, 0.15, False)):
            hidden = not full and "pin_" + stop in track; key = ("pin_" if hidden else "app_") + stop       # behind the device: the part that shows
            if key not in track:
                continue
            x, y = track[key][f][0][0]; tip = (x * W * SS, y * H * SS)
            t0 = STOPS[s][0] + start; length = STOPS[s][1] + end - t0; u = since(f, t0)
            if u < length:
                a = ease(u / 0.3) * ease((length - u) / 0.3); up = (1 - ease(u / 0.45)) * 16 * k * SS; used = True
                card(im, (tip[0], tip[1] - up), name, detail if full else (), EYEBROW if full else "", a, hidden)
    return used
def table(im, f):
    """the table of specifications above the closed device, one column after another"""
    stop, columns = TABLE
    if stop not in STOPS:
        return False
    used = False; d0 = ImageDraw.Draw(im)
    for i, (x, heading, lines) in enumerate(columns):
        t0 = STOPS[stop][0] - 1.15 + 0.22 * i; length = STOPS[stop][1] + 0.3 - t0; u = since(f, t0)      # for as long as the device is clear of the text
        if u >= length:
            continue
        a = ease(u / 0.3) * ease((length - u) / 0.3); z = k * SS; y = 236 * z + (1 - ease(u / 0.5)) * 14 * z; used = True
        d0.text((x * z, y), heading, font=F_HEAD, fill=(*ACCENT, int(255 * a)), anchor="ls")
        for j, line in enumerate(lines):
            d0.text((x * z, y + (37 + 32 * j) * z), line, font=F_DET, fill=(*NAVY, int(255 * a)), anchor="ls")
    return used

def leader(d, q, edge, side, x, yb, width, block, u, lines):
    """the line from a label to the middle of an edge of its port: level out of the label, then straight to the port"""
    ax, ay = (q[edge][0] + q[(edge + 1) % 4][0]) / 2, (q[edge][1] + q[(edge + 1) % 4][1]) / 2
    if side == "C":                           # down from below the text
        sx, sy = x + block / 2, yb + (15 + 29 * lines) * k * SS; g = ease((u - 0.06) / 0.42); px, py = sx + (ax - sx) * g, sy + (ay - sy) * g
        d.line([(sx, sy), (px, py)], fill=(*LINE, 255), width=round(2.2 * k * SS)); dot(d, px, py); return
    ym = yb - 16 * k * SS; sx = x + width + 14 * k * SS if side == "L" else x - 14 * k * SS
    ex = max(sx, x + block) + 12 * k * SS if side == "L" else sx - 26 * k * SS      # clear of the detail lines ...
    if side == "L" and lines and ax < ex:                                       # ... also where it leans back over them
        t = min(0.6, (yb + (10 + 29 * lines) * k * SS - ym) / max(ay - ym, 1)); ex = max(ex, (x + block + 20 * k * SS - ax * t) / (1 - t))
    g = ease((u - 0.06) / 0.42); px, py = ex + (ax - ex) * g, ym + (ay - ym) * g
    d.line([(sx, ym), (ex, ym), (px, py)], fill=(*LINE, 255), width=round(2.2 * k * SS), joint="curve")
    dot(d, px, py)
def dot(d, px, py):
    rr = 4.6 * k * SS; d.ellipse((px - rr, py - rr, px + rr, py + rr), fill=(*LINE, 255), outline=(255, 255, 255, 255), width=round(1.4 * k * SS))

def callouts(f):
    """RGBA layer with every callout, card and table that is active in frame f"""
    im = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0)); used = False
    for stop, start, end, side, y, key, port, edge, count, label, detail in CALLOUTS:
        if stop not in STOPS or key not in track:                    # not in this version of the video
            continue
        t0 = STOPS[stop][0] + start; length = STOPS[stop][1] + end - t0
        u = (f / FPS - t0) % (TOTAL / FPS)                         # seconds since the callout started
        if u >= length:
            continue
        a = ease(u / 0.26) * ease((length - u) / 0.26); used = True
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        quads = [[(x * W * SS, q * H * SS) for x, q in quad] for quad in track[key][f]]
        shown = max(1, min(len(quads), int((u - 0.14) / EACH) + 1))
        for i, q in enumerate(quads[:shown]):                         # frames pop up one after another
            pop = ease((u - 0.14 - i * EACH) / 0.24) if len(quads) > 1 else ease((u - 0.1) / 0.4) if key == "cpu" else 1.0
            if key != "fins":
                d.polygon(q, fill=(*GLOW, int((0 if key == "cpu" else 14 if key == "back" else 46) + 144 * (1 - pop))))
                d.line(q + q[:2], fill=(*GLOW, 255), width=round(2.6 * k * SS), joint="curve")
        # text block, sliding in a little
        slide = (1 - ease(u / 0.48)) * 18 * k * SS * (-1 if side == "L" else 1)
        num = f"{shown if count == len(quads) else count}\u00d7" if count else ""
        wn = d.textlength(f"{count}\u00d7 ", font=F_NUM) if count else 0
        width = wn + d.textlength(label, font=F_LAB)
        block = max([width] + [2 * SS * k + d.textlength(line, font=F_DET) for line in detail])
        x = (62 * k * SS if side == "L" else (W * SS - block) / 2 if side == "C" else min(762 * k * SS, W * SS - 62 * k * SS - block)) + slide * (side != "C"); yb = y * k * SS
        d.text((x + wn - d.textlength(" ", font=F_NUM), yb), num, font=F_NUM, fill=ACCENT, anchor="rs"); d.text((x + wn, yb), label, font=F_LAB, fill=NAVY, anchor="ls")
        for i, line in enumerate(detail):
            d.text((x + 2 * SS * k, yb + (33 + 29 * i) * k * SS), line, font=F_DET, fill=SLATE, anchor="ls")
        leader(d, quads[port], edge, side, x, yb, width, block, u, len(detail))
        if a < 1:
            lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
        im.alpha_composite(lay)
    used = applications(im, f) | table(im, f) | used
    if not used:
        return None
    # premultiply before scaling down, so edges do not pick up black
    p = np.asarray(im).astype(np.float32); p[..., :3] *= p[..., 3:] / 255
    p = p.reshape(H, SS, W, SS, 4).mean((1, 3)); return p[..., :3], p[..., 3:] / 255

def frame(n):
    im = np.asarray(Image.open(files[n]).convert("RGB")).astype(np.float32)
    if not args.clean:
        f = number[n]
        im = im * (1 - title[1] * title_alpha[f]) + title[0] * title[1] * title_alpha[f]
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
