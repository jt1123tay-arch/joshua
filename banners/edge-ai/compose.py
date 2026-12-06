import sys, json
import numpy as np
import cv2
from PIL import Image, ImageFilter, ImageDraw

import os
S = os.path.dirname(os.path.abspath(__file__))
P = S + '/photos'

orig = Image.open(S + '/orig.png').convert('RGB')
W, H = orig.size
A = np.asarray(orig).astype(np.float32)

# ---------- 1. erase old machines ----------
old_rects = [  # x0,y0,x1,y1 (old AI-rendered machines + their reflections)
    (462, 632, 786, 756),   # AIR
    (142, 698, 558, 842),   # ARK
    (604, 746, 922, 848),   # DS
    (840, 628, 1204, 752),  # EPC
    (970, 738, 1312, 859),  # UNO
    (1242, 572, 1496, 767), # MIC
]
mask = Image.new('L', (W, H), 0)
d = ImageDraw.Draw(mask)
for r in old_rects:
    d.rectangle(r, fill=255)
# keep the labels untouched
labels = [(545, 600, 660, 630), (966, 594, 1102, 624), (1415, 768, 1542, 801),
          (278, 843, 427, 877), (722, 848, 840, 882), (1106, 860, 1292, 892)]
for r in labels:
    d.rectangle(r, fill=0)
M = np.asarray(mask) > 0


def push_pull(img, known):
    """Smooth fill of unknown pixels from known ones (multi-resolution)."""
    w = known.astype(np.float32)
    v = img * w[..., None]
    pyr = [(v, w)]
    while min(pyr[-1][1].shape) > 4:
        v, w = pyr[-1]
        h2, w2 = v.shape[0] // 2 * 2, v.shape[1] // 2 * 2
        v = v[:h2, :w2]; w = w[:h2, :w2]
        v = (v[0::2, 0::2] + v[1::2, 0::2] + v[0::2, 1::2] + v[1::2, 1::2])
        w = (w[0::2, 0::2] + w[1::2, 0::2] + w[0::2, 1::2] + w[1::2, 1::2])
        pyr.append((v, w))
    v, w = pyr[-1]
    cur = v / np.maximum(w, 1e-6)[..., None]
    for v, w in reversed(pyr[:-1]):
        up = cv2.resize(cur.astype(np.float32), (v.shape[1], v.shape[0]), interpolation=cv2.INTER_LINEAR)
        wn = np.clip(w, 0, 1)[..., None]
        known_val = v / np.maximum(w, 1e-6)[..., None]
        cur = known_val * wn + up * (1 - wn)
    return cur


filled = push_pull(A, ~M)
# light blur inside the hole for smoothness, then subtle grain
import cv2
fb = cv2.GaussianBlur(filled.astype(np.float32), (0, 0), 3)
rng = np.random.default_rng(1)
fb = fb + rng.normal(0, 1.2, fb.shape)
soft = np.asarray(mask.filter(ImageFilter.GaussianBlur(2))).astype(np.float32)[..., None] / 255
base = A * (1 - soft) + fb * soft
canvas = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert('RGBA')
canvas.save(S + '/erased.png')


# ---------- 2. load product cut-outs ----------
def load(name, white_bg=False):
    im = Image.open(P + '/' + name).convert('RGBA')
    if white_bg:
        a = np.asarray(im).astype(np.int16).copy()
        rgb = a[..., :3]
        # flood-fill near-white from the borders
        from collections import deque
        h, w = rgb.shape[:2]
        white = (rgb.min(2) > 238)
        bg = np.zeros((h, w), bool)
        q = deque()
        for x in range(w):
            for y in (0, h - 1):
                if white[y, x] and not bg[y, x]:
                    bg[y, x] = True; q.append((y, x))
        for y in range(h):
            for x in (0, w - 1):
                if white[y, x] and not bg[y, x]:
                    bg[y, x] = True; q.append((y, x))
        while q:
            y, x = q.popleft()
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < h and 0 <= nx < w and white[ny, nx] and not bg[ny, nx]:
                    bg[ny, nx] = True; q.append((ny, nx))
        alpha = (~bg).astype(np.uint8) * 255
        al = Image.fromarray(alpha).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.7))
        im.putalpha(al)
    bb = im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
    return im.crop(bb)


products = {
    'AIR-055':    load('AIR-055_1.png'),
    'ARK-2252':   load('ARK-2252_3.jpg', white_bg=True),
    'DS-011':     load('DS-011_4.png'),
    'EPC-T4219':  load('EPC-T4219_4.png'),
    'MIC-780':    load('MIC-780_9.png'),
    'UNO-2484V3': load('UNO-2484V3_5.png'),
}

layout = json.load(open(S + '/layout.json'))


def place(canvas, im, left, bottom, width):
    h = round(im.height * width / im.width)
    im = im.resize((width, h), Image.LANCZOS)
    top = bottom - h
    a = np.asarray(im.getchannel('A')).astype(np.float32) / 255
    # --- contact shadow: footprint = lowest opaque rows of each column
    sh = Image.new('L', (W, H), 0)
    sd = ImageDraw.Draw(sh)
    cols = np.where(a.max(0) > 0.5)[0]
    pts = []
    for x in cols[::2]:
        ys = np.where(a[:, x] > 0.5)[0]
        pts.append((left + x, top + ys.max()))
    for (x, y) in pts:
        sd.ellipse((x - 6, y - 5, x + 6, y + 4), fill=150)
    sh = sh.filter(ImageFilter.GaussianBlur(7))
    shadow = Image.new('RGBA', (W, H), (20, 30, 55, 0))
    shadow.putalpha(sh.point(lambda v: int(v * 0.55)))
    canvas = Image.alpha_composite(canvas, shadow)
    # --- glossy floor reflection
    refl_h = int(h * 0.30)
    arr = np.asarray(im).astype(np.float32)
    yb = np.full(width, -1)
    for x in range(width):
        ys = np.where(a[:, x] > 0.5)[0]
        if len(ys): yb[x] = ys.max()
    span = h - int(yb[yb >= 0].min()) + refl_h + 2
    R = np.zeros((span, width, 4), np.float32)
    off = int(yb[yb >= 0].min())
    for x in range(width):
        if yb[x] < 0: continue
        k = np.arange(refl_h)
        src = yb[x] - k
        ok = src >= 0
        dst = yb[x] + 1 + k - off
        col = arr[src[ok], x].copy()
        col[:, 3] *= np.linspace(0.18, 0.0, refl_h)[ok]
        R[dst[ok], x] = col
    flip = Image.fromarray(R.clip(0, 255).astype(np.uint8), 'RGBA').filter(ImageFilter.GaussianBlur(1.2))
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    layer.paste(flip, (left, top + off), flip)
    canvas = Image.alpha_composite(canvas, layer)
    # --- product
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    layer.paste(im, (left, top), im)
    canvas = Image.alpha_composite(canvas, layer)
    return canvas, (left, top, left + width, bottom)


boxes = {}
for item in layout:  # drawn back to front
    canvas, boxes[item['name']] = place(canvas, products[item['name']], item['left'], item['bottom'], item['width'])

# re-apply the label text on top (from the original, label pixels only)
lab = Image.new('L', (W, H), 0)
ld = ImageDraw.Draw(lab)
for r in labels:
    ld.rectangle(r, fill=255)
origA = orig.convert('RGBA')
canvas = Image.composite(origA, canvas, lab) if layout and layout[0].get('restore_labels') else canvas

out = canvas.convert('RGB')
out.save(S + '/result.png')
print(json.dumps(boxes))
