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
BLEED = 3.0
# COVER_DPI: a number, or "native" = the art's own resolution (no resampling, nothing thrown away)
DPI_ENV = os.environ.get("COVER_DPI", "300")
DPI = 300.0 if DPI_ENV == "native" else float(DPI_ENV)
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
if DPI_ENV == "native":
    DPI = mm_px * 25.4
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

def write_pdf(img, path):
    """one-page PDF with the picture stored losslessly (Flate), page = trim + bleed,
    TrimBox 3 mm inside it and BleedBox = MediaBox, as printers expect"""
    import zlib
    w_pt, h_pt = img.width * 72 / DPI, img.height * 72 / DPI
    b = BLEED * 72 / 25.4
    data = zlib.compress(img.convert("RGB").tobytes(), 9)
    box = lambda x0, y0, x1, y1: f"[{x0:.3f} {y0:.3f} {x1:.3f} {y1:.3f}]"
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        (f"<< /Type /Page /Parent 2 0 R /MediaBox {box(0, 0, w_pt, h_pt)} /BleedBox {box(0, 0, w_pt, h_pt)} "
         f"/TrimBox {box(b, b, w_pt - b, h_pt - b)} /Resources << /XObject << /Im0 4 0 R >> >> "
         f"/Contents 5 0 R >>").encode(),
        (f"<< /Type /XObject /Subtype /Image /Width {img.width} /Height {img.height} /ColorSpace /DeviceRGB "
         f"/BitsPerComponent 8 /Filter /FlateDecode /Length {len(data)} >>\nstream\n").encode() + data + b"\nendstream",
    ]
    content = f"q {w_pt:.3f} 0 0 {h_pt:.3f} 0 0 cm /Im0 Do Q".encode()
    objs.append(f"<< /Length {len(content)} >>\nstream\n".encode() + content + b"\nendstream")
    out, offs = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"), []
    for i, o in enumerate(objs, 1):
        offs.append(len(out))
        out += f"{i} 0 obj\n".encode() + o + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += b"".join(f"{o:010d} 00000 n \n".encode() for o in offs)
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    with open(path, "wb") as fh:
        fh.write(out)


W = px(BLEED + TRIM_W + SPINE + TRIM_W + BLEED)
H = px(TRIM_H + 2 * BLEED)
cover = Image.fromarray(np.clip(full, 0, 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)
cover = cover.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))

os.makedirs(OUT, exist_ok=True)
pdf = os.path.join(OUT, f"غلاف_Flow{TAG}_للطباعة.pdf")
write_pdf(cover, pdf)
cover.save(os.path.join(OUT, f"غلاف_Flow{TAG}_{round(DPI)}dpi.png"), dpi=(DPI, DPI))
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
