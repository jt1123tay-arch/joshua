"""Clean, high-resolution nameplate from the official logo file."""
import os
from PIL import Image, ImageFilter
H = os.path.dirname(os.path.abspath(__file__)); im = Image.open(H + "/assets/advantech_logo.png").convert("L")
im = im.crop((14, 6, 346, 67))                         # trim the wide blue margins
k = 6; big = im.resize((im.width * k, im.height * k), Image.LANCZOS).filter(ImageFilter.GaussianBlur(3.5))
lo, hi = big.getextrema(); mid = (lo + hi) / 2
mask = big.point(lambda v: max(0, min(255, int((v - mid) * 5 + 128))))
out = Image.composite(Image.new("RGB", big.size, (236, 238, 242)), Image.new("RGB", big.size, (34, 42, 104)), mask)
out.save(H + "/assets/label.png")
