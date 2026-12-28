"""Fit the Flow-designed wraparound cover (16:9, front | spine | back) to the printed size:
15 x 22 cm trim, spine SPINE mm, 3 mm bleed, 300 dpi.

python3 fit_flow_cover.py <flow.jpg> <out_dir> [spine_mm] [trim_w_mm trim_h_mm]

The art keeps its width (front and back panels each become 150 + 3 mm); the spine is cut to the
spine width around its lettering; the missing height (the 16:9 art is too short for 22 cm) is
added as sky above (smooth colour of the top rows plus a fresh star field) and as a fade to dark
below, so no lettering is stretched or moved.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SRC, OUT = sys.argv[1], sys.argv[2]
SPINE = float(sys.argv[3]) if len(sys.argv) > 3 else 12.0
DPI, BLEED = 300, 3.0
TRIM_W, TRIM_H = (float(sys.argv[4]), float(sys.argv[5])) if len(sys.argv) > 5 else (150.0, 220.0)
TAG = ("" if (TRIM_W, TRIM_H) == (150.0, 220.0) else f"_{TRIM_W / 10:g}x{TRIM_H / 10:g}") + os.environ.get("COVER_TAG", "")
px = lambda mm: round(mm * DPI / 25.4)

im = np.asarray(Image.open(SRC).convert("RGB")).astype(float)
h, w, _ = im.shape
# the dark spine strip of the art: columns whose brightness is low and uniform near the middle
mid = w // 2
lum = im[:, mid - 150:mid + 150].mean(axis=(0, 2))
dark = np.where(lum < lum.min() + 12)[0] + mid - 150
s0, s1 = dark.min(), dark.max() + 1                       # spine strip in the art
FRONT = (0, s0)                                           # front panel incl. its outer bleed
BACK = (s1, w)
mm_px = (FRONT[1] - FRONT[0]) / (BLEED + TRIM_W)          # art pixels per mm
sp = round(SPINE * mm_px)
c = (s0 + s1) // 2
SPN = (c - sp // 2, c - sp // 2 + sp)
art = np.concatenate([im[:, FRONT[0]:FRONT[1]], im[:, SPN[0]:SPN[1]], im[:, BACK[0]:BACK[1]]], axis=1)
aw = art.shape[1]
need_h = round((TRIM_H + 2 * BLEED) * mm_px)
extra = need_h - h
top, bot = round(extra * 0.42), extra - round(extra * 0.42)
print(f"art {w}x{h}: front 0-{s0}, spine {s0}-{s1} -> {SPN}, back {s1}-{w}; {mm_px:.2f} px/mm; add {top} top, {bot} bottom")

rng = np.random.default_rng(2027)
# sky above: colour of the top rows, smoothed horizontally, slightly darker upward, plus stars
band = art[:12].mean(axis=0)
band = np.asarray(Image.fromarray(np.clip(band[None], 0, 255).astype(np.uint8)).resize((aw, 1)).filter(
    ImageFilter.GaussianBlur(6))).astype(float)[0]
t = np.linspace(0.88, 1.0, top)[:, None, None]
sky = band[None] * t + rng.normal(0, 1.5, (top, aw, 3))
spine_cols = np.zeros(aw, bool)
spine_cols[FRONT[1] - FRONT[0]:FRONT[1] - FRONT[0] + sp] = True
for _ in range(int(top * aw / 260)):
    y, x = rng.integers(0, top), rng.integers(0, aw)
    if spine_cols[x]:
        continue
    b = rng.choice([60, 90, 140, 210], p=[.5, .3, .15, .05])
    sky[y, x] = np.minimum(255, sky[y, x] + b)
# below: the bottom rows faded toward near-black; repeating them unchanged draws vertical streaks,
# so each new row is blurred sideways a little more (the streaks melt into a smooth gradient)
last = art[-3:].mean(axis=0)
seg = [(0, FRONT[1] - FRONT[0]), (FRONT[1] - FRONT[0], FRONT[1] - FRONT[0] + sp), (FRONT[1] - FRONT[0] + sp, aw)]


def hblur(row, r):
    """sideways box blur of one row, done per panel so the spine keeps its own colour"""
    if r == 0:
        return row
    out = row.copy()
    for x0, x1 in seg:
        piece = np.clip(row[x0:x1][None].repeat(3, 0), 0, 255).astype(np.uint8)
        out[x0:x1] = np.asarray(Image.fromarray(piece).filter(ImageFilter.BoxBlur(r))).astype(float)[1]
    return out


levels = [hblur(last, r) for r in (0, 4, 10, 20, 40, 70, 100)]
pos = (len(levels) - 1) * np.linspace(0, 1, bot) ** 0.6
lo = np.floor(pos).astype(int); hi = np.minimum(lo + 1, len(levels) - 1); wt = (pos - lo)[:, None, None]
L = np.stack(levels)
mir = L[lo] * (1 - wt) + L[hi] * wt
f = np.linspace(1.0, 0.35, bot)[:, None, None]
ground = mir * f + rng.normal(0, 1.5, (bot, aw, 3))
full = np.concatenate([sky, art, ground], axis=0)
# soften the two seams
for y in (top, top + h):
    a, b = y - 6, y + 6
    full[a:b] = np.asarray(Image.fromarray(np.clip(full[a - 10:b + 10], 0, 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(3))).astype(float)[10:-10]

W = px(BLEED + TRIM_W + SPINE + TRIM_W + BLEED)
H = px(TRIM_H + 2 * BLEED)
cover = Image.fromarray(np.clip(full, 0, 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)
cover = cover.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))

os.makedirs(OUT, exist_ok=True)
pdf = os.path.join(OUT, f"غلاف_Flow{TAG}_للطباعة.pdf")
cover.save(pdf, "PDF", resolution=DPI, quality=95)
cover.save(os.path.join(OUT, f"غلاف_Flow{TAG}_300dpi.png"))
prev = cover.copy()
g = ImageDraw.Draw(prev)
bl = px(BLEED)
g.rectangle((bl, bl, W - bl, H - bl), outline=(0, 255, 255), width=5)
for xs in (px(BLEED + TRIM_W), px(BLEED + TRIM_W + SPINE)):
    g.line((xs, 0, xs, H), fill=(0, 255, 255), width=5)
sf = px(BLEED + 5)
g.rectangle((sf, sf, px(BLEED + TRIM_W - 5), H - sf), outline=(255, 0, 255), width=4)
g.rectangle((px(BLEED + TRIM_W + SPINE + 5), sf, W - sf, H - sf), outline=(255, 0, 255), width=4)
prev.thumbnail((2400, 2400))
prev.save(os.path.join(OUT, f"غلاف_Flow{TAG}_معاينة_بالأدلة.png"))
print(f"{W * 25.4 / DPI:.1f} x {H * 25.4 / DPI:.1f} mm, upscale x{W / aw:.2f} ->", pdf)
