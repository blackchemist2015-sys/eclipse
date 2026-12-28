"""Correct three texts on the back of the Flow cover, directly on the artwork.

python3 cover_text_fix.py <flow.jpg> <out.png> [title,blurb,number]

1. title, line 2: «والنهار يتحول لليل» -> «والنهار يتحول إلى ليل»
2. blurb, line 2: «وثلاث و عشرين» -> «وثلاثا وعشرين» (no tanween mark: it would touch the line above)
3. figure count: «٢٢٣» -> «٢٢٧»
The old lettering is removed by inpainting from the surrounding sky; the new lettering is drawn in
Noto Sans Arabic Bold (closest to the cover type), at 4x and scaled down, in the colours sampled
row by row from the lettering it replaces (gold gradient for the title and the number).
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts", "NotoSansArabic-Bold.ttf")
SS = 4


def ink_mask(a, box, th):
    x0, y0, x1, y1 = box
    L = a[y0:y1, x0:x1].mean(2)
    return L > th


def row_colours(a, box, th):
    """colour of the lettering in each row (bright core: upper quartile of the ink pixels), gaps filled"""
    x0, y0, x1, y1 = box
    sub = a[y0:y1, x0:x1].astype(float)
    m = sub.mean(2) > th
    cols = np.full((y1 - y0, 3), np.nan)
    for r in range(y1 - y0):
        if m[r].sum() > 3:
            px = sub[r][m[r]]
            k = px.mean(1) >= np.percentile(px.mean(1), 60)
            cols[r] = px[k].mean(0)
    ok = ~np.isnan(cols[:, 0])
    for c in range(3):
        cols[:, c] = np.interp(np.arange(len(cols)), np.where(ok)[0], cols[ok, c])
    return cols


def erase(a, box, th, grow=3):
    x0, y0, x1, y1 = box
    mask = np.zeros(a.shape[:2], np.uint8)
    m = ink_mask(a, box, th).astype(np.uint8) * 255
    mask[y0:y1, x0:x1] = m
    mask = cv2.dilate(mask, np.ones((2 * grow + 1, 2 * grow + 1), np.uint8))
    bgr = cv2.cvtColor(a, cv2.COLOR_RGB2BGR)
    out = cv2.inpaint(bgr, mask, 7, cv2.INPAINT_TELEA)
    return cv2.cvtColor(out, cv2.COLOR_BGR2RGB)


def size_for(ch_h, glyph="ا"):
    """font size (px) whose glyph rises ch_h pixels above the baseline"""
    f = ImageFont.truetype(FONT, 400)
    t = f.getbbox(glyph, anchor="ls", direction="rtl", language="ar")[1]
    return ch_h * 400 / -t


def draw(img, txt, size, xy, anchor, colours=None, rows=None, fill=(243, 243, 241), shadow=True, max_w=None):
    """draw txt with its baseline anchor at xy (final pixels); gradient colours map onto image rows `rows`"""
    W, H = img.size
    f = ImageFont.truetype(FONT, int(round(size * SS)))
    m = Image.new("L", (W * SS // 2, H * SS // 4), 0)       # work on a crop window around the anchor
    ox, oy = xy[0] - W // 4, xy[1] - H // 8
    ImageDraw.Draw(m).text(((xy[0] - ox) * SS, (xy[1] - oy) * SS), txt, font=f, fill=255, anchor=anchor,
                           direction="rtl", language="ar")
    m = m.resize((m.width // SS, m.height // SS), Image.LANCZOS)
    if max_w:                                             # condense horizontally about the anchor if too wide
        bb = m.getbbox()
        k = min(1.0, max_w / (bb[2] - bb[0]))
        if k < 1:
            ax = xy[0] - ox
            nw = round(m.width * k)
            m2 = m.resize((nw, m.height), Image.LANCZOS)
            m = Image.new("L", m.size, 0)
            m.paste(m2, (round(ax - ax * k), 0))
    rgb = np.zeros((m.height, m.width, 3), np.uint8)
    if colours is None:
        rgb[:] = fill
    else:
        y = np.arange(m.height) + oy
        idx = np.clip(y - rows[0], 0, len(colours) - 1)
        rgb[:] = colours[idx][:, None, :].astype(np.uint8)
    lay = Image.fromarray(rgb).convert("RGBA")
    lay.putalpha(m)
    if shadow:
        sh = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        sh.putalpha(m.filter(ImageFilter.GaussianBlur(2)).point(lambda v: int(v * 0.6)))
        img.alpha_composite(sh, (ox + 2, oy + 3))
    img.alpha_composite(lay, (ox, oy))


def main(src, out, only=None):
    want = lambda k: only is None or k in only
    a = np.asarray(Image.open(src).convert("RGB")).copy()
    # measured on the artwork: ink top, baseline, ink bottom of each line
    tbox = (1290, 190, 1760, 268)            # title line 2: top 195, baseline 239
    gold = row_colours(a, tbox, 95)
    nbox = (1208, 660, 1278, 699)            # «٢٢٣»: top 665, baseline 694
    ngold = row_colours(a, nbox, 95)
    if want("title"):
        a = erase(a, tbox, 70, grow=4)
    if want("blurb"):
        a = erase(a, (1550, 343, 1697, 380), 70, grow=2)     # «وثلاث و عشرين»
    if want("number"):
        a = erase(a, nbox, 60, grow=3)

    img = Image.fromarray(a).convert("RGBA")
    if want("title"):
        draw(img, "والنهار يتحول إلى ليل", size_for(239 - 195), ((1308 + 1735) // 2, 239), "ms", gold, (190, 268))
    if want("blurb"):
        draw(img, "وثلاثا وعشرين", size_for(364 - 346), (1693, 364), "rs", shadow=False, max_w=1693 - 1555)
    if want("number"):
        draw(img, "٢٢٧", size_for(694 - 665, "٢"), ((1214 + 1272) // 2, 694), "ms", ngold, (660, 699))
    img.convert("RGB").save(out)
    print("->", out)


if __name__ == "__main__":
    # optional third argument: comma list of title,blurb,number (default: all three)
    main(sys.argv[1], sys.argv[2], sys.argv[3].split(",") if len(sys.argv) > 3 else None)
