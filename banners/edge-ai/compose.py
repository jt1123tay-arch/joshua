"""Rebuild the Edge AI banner with real Advantech product photos.

1. clean plate: erase the AI-rendered machines, their reflections and the labels,
   and rebuild the floor as a smooth fitted surface
2. place the official product photos (same front-left 3/4 angle) with contact
   shadows and glossy-floor reflections
3. lift each model label out of the original (alpha un-mixing) and set it next
   to its product
"""
import os, json
import numpy as np
import cv2
from PIL import Image, ImageFilter, ImageDraw

S = os.path.dirname(os.path.abspath(__file__))
P = S + '/photos'

orig = Image.open(S + '/orig.png').convert('RGB')
W, H = orig.size
A = np.asarray(orig).astype(np.float32)


def push_pull(img, known):
    """Smooth multi-resolution fill of unknown pixels from known ones."""
    w = known.astype(np.float32)
    v = img * w[..., None]
    pyr = [(v, w)]
    while min(pyr[-1][1].shape) > 4:
        v, w = pyr[-1]
        h2, w2 = v.shape[0] // 2 * 2, v.shape[1] // 2 * 2
        v = v[:h2, :w2]; w = w[:h2, :w2]
        v = v[0::2, 0::2] + v[1::2, 0::2] + v[0::2, 1::2] + v[1::2, 1::2]
        w = w[0::2, 0::2] + w[1::2, 0::2] + w[0::2, 1::2] + w[1::2, 1::2]
        pyr.append((v, w))
    v, w = pyr[-1]
    cur = v / np.maximum(w, 1e-6)[..., None]
    for v, w in reversed(pyr[:-1]):
        up = cv2.resize(cur.astype(np.float32), (v.shape[1], v.shape[0]), interpolation=cv2.INTER_LINEAR)
        wn = np.clip(w, 0, 1)[..., None]
        cur = (v / np.maximum(w, 1e-6)[..., None]) * wn + up * (1 - wn)
    return cur


# ---------------------------------------------------------------- 1. clean plate
old_rects = [  # old machines, extended downwards over their floor reflections
    (462, 632, 786, 790), (142, 698, 558, 880), (604, 746, 922, 885),
    (840, 628, 1204, 790), (970, 738, 1312, 895), (1242, 572, 1496, 800),
]
labels = {  # label boxes in the original image
    'AIR-055': (543, 598, 662, 632), 'EPC-T4219': (964, 592, 1104, 626),
    'MIC-780': (1413, 766, 1544, 803), 'ARK-2252': (276, 841, 429, 879),
    'DS-011': (720, 846, 842, 884), 'UNO-2484V3': (1104, 858, 1294, 894),
}
hole = Image.new('L', (W, H), 0)
d = ImageDraw.Draw(hole)
for r in old_rects + list(labels.values()):
    d.rectangle(r, fill=255)
M = np.asarray(hole) > 0

# local fill under each label (used as the background for un-mixing the text)
lab_mask = np.zeros((H, W), bool)
for (x0, y0, x1, y1) in labels.values():
    lab_mask[y0:y1 + 1, x0:x1 + 1] = True
label_bg = push_pull(A, ~lab_mask)

# fitted floor for the lower band: smooth polynomial in (x, y) from clean pixels
Y0 = 640
yy, xx = np.mgrid[Y0:H, 0:W]
known = ~M[Y0:H]
sub = (slice(None, None, 3), slice(None, None, 3))
xs = xx[sub][known[sub]] / W; ys = (yy[sub][known[sub]] - Y0) / (H - Y0)


def basis(x, y):
    cols = []
    for i in range(6):
        for j in range(5):
            if i + j <= 6:
                cols.append((x ** i) * (y ** j))
    return np.stack(cols, -1)


B = basis(xs, ys)
floor = np.zeros((H - Y0, W, 3), np.float32)
Bf = basis(xx / W, (yy - Y0) / (H - Y0)).reshape(-1, B.shape[1])
for c in range(3):
    t = A[Y0:H, :, c][sub][known[sub]]
    coef, *_ = np.linalg.lstsq(B, t, rcond=None)
    floor[..., c] = (Bf @ coef).reshape(H - Y0, W)

plate = A.copy()
blend = np.clip((np.arange(Y0, H) - 690) / 40.0, 0, 1)[:, None, None]  # 690..730 ramp
plate[Y0:H] = A[Y0:H] * (1 - blend) + floor * blend
# anything still marked as hole above the ramp: fill from surroundings
M2 = M.copy()
M2[730:] = False
known2 = ~M2
filled = push_pull(plate, known2)
filled = cv2.GaussianBlur(filled.astype(np.float32), (0, 0), 2.5)
soft = cv2.GaussianBlur(M2.astype(np.float32), (0, 0), 3)[..., None]
plate = plate * (1 - soft) + filled * soft
# replace the lower band entirely (it also removes the old reflection streaks)
plate[730:] = floor[730 - Y0:]
rng = np.random.default_rng(7)
plate += rng.normal(0, 0.9, plate.shape)
canvas = Image.fromarray(np.clip(plate, 0, 255).astype(np.uint8)).convert('RGBA')



# ---------------------------------------------------------------- 2. products
def load(name, white_bg=False):
    im = Image.open(P + '/' + name).convert('RGBA')
    if white_bg:  # flood-fill the white studio background from the borders
        rgb = np.asarray(im)[..., :3]
        white = (rgb.min(2) > 238).astype(np.uint8)
        h, w = white.shape
        ff = white.copy()
        m = np.zeros((h + 2, w + 2), np.uint8)
        for (x, y) in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]:
            if ff[y, x] == 1:
                cv2.floodFill(ff, m, (x, y), 2)
        alpha = Image.fromarray(((ff != 2) * 255).astype(np.uint8))
        im.putalpha(alpha.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.7)))
    bb = im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
    return im.crop(bb)


products = {
    'AIR-055':    load('AIR-055_1.png'),
    'ARK-2252':   load('ARK-2252_3.jpg', white_bg=True),
    'DS-011':     load('DS-011_4.png'),
    'EPC-T4219':  load('EPC-T4219_4.png'),
    'MIC-780':    load('MIC-780_7.png'),
    'UNO-2484V3': load('UNO-2484V3_5.png'),
}


EXPORT = S + '/pptx_assets'
os.makedirs(EXPORT, exist_ok=True)
canvas.save(EXPORT + '/background.png')


def place(canvas, im, cx, bottom, width, name=None):
    solo = Image.new('RGBA', (W, H), (0, 0, 0, 0))  # this product alone, for the PPTX
    h = round(im.height * width / im.width)
    im = im.resize((width, h), Image.LANCZOS)
    left, top = int(round(cx - width / 2)), bottom - h
    a = np.asarray(im.getchannel('A')).astype(np.float32) / 255
    arr = np.asarray(im).astype(np.float32)
    yb = np.full(width, -1)
    for x in range(width):
        ys = np.where(a[:, x] > 0.5)[0]
        if len(ys):
            yb[x] = ys.max()
    # contact shadow: soft blob along the footprint plus a wide ambient shadow
    sh = np.zeros((H, W), np.float32)
    for x in range(0, width, 2):
        if yb[x] >= 0:
            cv2.ellipse(sh, (left + x, top + int(yb[x]) - 1), (5, 4), 0, 0, 360, 1.0, -1)
    contact = cv2.GaussianBlur(sh, (0, 0), 3.5) * 0.55
    ambient = cv2.GaussianBlur(sh, (0, 0), 14) * 0.35
    sha = np.clip(contact + ambient, 0, 0.6)
    shadow = np.zeros((H, W, 4), np.uint8)
    shadow[..., :3] = (25, 35, 60)
    shadow[..., 3] = (sha * 255).astype(np.uint8)
    canvas = Image.alpha_composite(canvas, Image.fromarray(shadow, 'RGBA'))
    solo = Image.alpha_composite(solo, Image.fromarray(shadow, 'RGBA'))
    # glossy floor reflection, mirrored about each column's bottom edge
    refl_h = int(h * 0.32)
    off = int(yb[yb >= 0].min())
    R = np.zeros((h - off + refl_h + 2, width, 4), np.float32)
    fade = np.linspace(0.20, 0.0, refl_h)
    for x in range(width):
        if yb[x] < 0:
            continue
        k = np.arange(refl_h)
        src = yb[x] - k
        ok = src >= 0
        col = arr[src[ok], x].copy()
        col[:, 3] *= fade[ok]
        R[(yb[x] + 1 + k - off)[ok], x] = col
    flip = Image.fromarray(R.clip(0, 255).astype(np.uint8), 'RGBA').filter(ImageFilter.GaussianBlur(1.3))
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    layer.paste(flip, (left, top + off), flip)
    canvas = Image.alpha_composite(canvas, layer)
    solo = Image.alpha_composite(solo, layer)
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    layer.paste(im, (left, top), im)
    solo = Image.alpha_composite(solo, layer)
    if name:
        bb = solo.getchannel('A').point(lambda v: 255 if v > 2 else 0).getbbox()
        solo.crop(bb).save(f'{EXPORT}/{name}.png')
        pptx_items.append({'name': name, 'box': list(bb), 'product': [left, top, left + width, bottom]})
    return Image.alpha_composite(canvas, layer), (left, top, left + width, bottom)


# ---------------------------------------------------------------- 3. labels
def extract_label(name):
    x0, y0, x1, y1 = labels[name]
    p = A[y0:y1 + 1, x0:x1 + 1]
    bg = label_bg[y0:y1 + 1, x0:x1 + 1]
    navy = np.array([12, 32, 92], np.float32)
    a = np.clip(((bg - p) / np.maximum(bg - navy, 1)).max(2), 0, 1)
    a = np.where(a < 0.06, 0, a)
    F = (p - (1 - a[..., None]) * bg) / np.maximum(a[..., None], 1e-3)
    out = np.dstack([np.clip(F, 0, 255), a * 255]).astype(np.uint8)
    im = Image.fromarray(out, 'RGBA')
    bb = im.getchannel('A').getbbox()
    return im.crop(bb), (x0 + bb[0], y0 + bb[1])


layout = json.load(open(S + '/layout.json'))
boxes = {}
pptx_items = []
for item in sorted(layout, key=lambda it: it['bottom']):  # back to front
    canvas, boxes[item['name']] = place(canvas, products[item['name']], item['cx'], item['bottom'], item['width'], item['name'])

pptx_labels = []
for item in layout:
    lab, (lx, ly) = extract_label(item['name'])  # keep the original label position
    l, t, r, b = boxes[item['name']]
    if item.get('label') == 'above':
        lx, ly = int((l + r) / 2 - lab.width / 2), t - lab.height - item.get('label_gap', 10)
    elif item.get('label') == 'below':
        lx, ly = int((l + r) / 2 - lab.width / 2), b + item.get('label_gap', 14)
    pptx_labels.append({'name': item['name'], 'box': [lx, ly, lx + lab.width, ly + lab.height]})
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    layer.paste(lab, (lx, ly), lab)
    canvas = Image.alpha_composite(canvas, layer)

canvas.convert('RGB').save(S + '/edge-ai-banner_real-products.png')
json.dump({'size': [W, H], 'products': pptx_items, 'labels': pptx_labels},
          open(EXPORT + '/layers.json', 'w'), indent=1)
print(json.dumps(boxes))
