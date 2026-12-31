"""
Finish the ARK-1252 showcase: put the rendered region back on the backdrop plate,
add the title and the captions, and encode a looping MP4.

    python showcase_overlay.py --frames DIR --out ark1252_showcase.mp4 [--clean]
"""
import argparse, glob, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("--frames", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--clean", action="store_true", help="no title or captions")
ap.add_argument("--fps", type=float, default=24)
ap.add_argument("--still", type=int, default=-1, help="write one composited frame (index in the list) as an image")
ap.add_argument("--crf", type=int, default=16)
args = ap.parse_args()

CROP = (0.022, 0.195, 0.978, 0.925)          # same as in showcase.py
NAVY, SLATE, ACCENT = (8, 34, 84), (74, 92, 120), (0, 104, 190)
# Facts come from the ARK-1252 datasheet dated 12-Jun-2026 (marked Preliminary).
TITLE, SUB = "ARK-1252", "Intel\u00ae Core\u2122 Series 3 DIN-rail fanless box PC"
CAPS = [("AI inspection", "Up to 41 TOPS, with optional PoE on two LAN ports"),
        ("Robot cell control", "4\u00d7 COM, 8-bit DIO and optional CANbus"),
        ("Smart traffic", "Fanless, \u221220 to 60 \u00b0C, with an M.2 slot for 5G"),
        ("AMR logistics", "12\u201328 V DC input, with M.2 slots for 5G and Wi-Fi")]

def font(size, bold):
    p = "/usr/share/fonts/opentype/inter/" + ("InterDisplay-Bold.otf" if bold else "Inter-Medium.otf")
    return ImageFont.truetype(p, size) if os.path.exists(p) else ImageFont.load_default(size)

files = sorted(glob.glob(os.path.join(args.frames, "f_*.png")))
total = len(files)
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

def frame(n):
    im = np.asarray(Image.open(files[n]).convert("RGB")).astype(np.float32)
    im = merge(im)
    if not args.clean:
        im = im * (1 - title[1]) + title[0] * title[1]
        for i, (rgb, a) in enumerate(caps):
            v = alpha(n / total, i)
            if v > 0:
                im = im * (1 - a * v) + rgb * a * v
    return np.clip(im + DITHER, 0, 255).astype(np.uint8)

if args.still >= 0:
    Image.fromarray(frame(args.still)).save(args.out)
else:
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(args.fps),
                          "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", str(args.crf), "-pix_fmt", "yuv420p",
                          "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-vf", "scale=out_color_matrix=bt709",
                          "-movflags", "+faststart", args.out], stdin=subprocess.PIPE)
    for n in range(total):
        p.stdin.write(frame(n).tobytes())
    p.stdin.close(); p.wait(); print("wrote", args.out, total, "frames")
