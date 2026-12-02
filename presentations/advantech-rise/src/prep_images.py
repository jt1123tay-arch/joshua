import sys
from PIL import Image, ImageDraw
src = sys.argv[1]
out = sys.argv[2]
photo = Image.open(src).convert("RGB")   # 2400x510 panorama
NAVY = (0, 43, 85)        # 002B55
NAVY_TOP = (0, 30, 62)    # 001E3E

def tint(img, color, a):
    return Image.blend(img, Image.new("RGB", img.size, color), a)

def hgrad_mask(w, h, a0, a1, stop):
    # alpha a0 at x=0 falling to a1 at x=stop*w, then a1
    m = Image.new("L", (w, h))
    px = m.load()
    s = int(w * stop)
    for x in range(w):
        t = min(x / s, 1.0) if s else 1.0
        v = int(255 * (a0 + (a1 - a0) * t))
        for y in range(h):
            px[x, y] = v
    return m

# 1) Cover / dark background 2667x1500 (13.333in x 7.5in @200dpi)
W, H = 2667, 1500
bg = Image.new("RGB", (W, H))
d = ImageDraw.Draw(bg)
for y in range(H):
    t = y / H
    c = tuple(int(NAVY_TOP[i] + (NAVY[i] - NAVY_TOP[i]) * t) for i in range(3))
    d.line([(0, y), (W, y)], fill=c)
ph = photo.resize((W, int(510 * W / 2400)), Image.LANCZOS)   # 2667x567
ph = tint(ph, NAVY, 0.30)
# darken left side so presenter text stays readable
dark = Image.new("RGB", ph.size, NAVY)
ph = Image.composite(dark, ph, hgrad_mask(ph.width, ph.height, 0.65, 0.0, 0.45))
# fade photo top edge into the navy
fade = Image.new("L", ph.size, 255)
fd = ImageDraw.Draw(fade)
F = 190
for y in range(F):
    fd.line([(0, y), (ph.width, y)], fill=int(255 * (y / F) ** 1.6))
bg.paste(ph, (0, H - ph.height), fade)
bg.save(f"{out}/cover_bg.png")

# 2) Band image for slide 2 (aspect 12.133 x 2.2)
aspect = 12.133 / 2.2
ch = int(2400 / aspect)
top = (510 - ch) // 2
band = photo.crop((0, top, 2400, top + ch))
band = tint(band, NAVY, 0.15)
band = Image.composite(Image.new("RGB", band.size, NAVY), band,
                       hgrad_mask(band.width, band.height, 0.92, 0.0, 0.62))
band.save(f"{out}/band.jpg", quality=92)
print("ok", bg.size, band.size)
