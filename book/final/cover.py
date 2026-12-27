"""Print cover for «كسوف القرن» (15 x 22 cm, right-bound Arabic book): front | spine | back laid flat.

python3 cover.py <front.jpg> <out_dir> [spine_mm] [notext]

Flat layout seen from outside, for a book bound on the right: FRONT on the left, then the spine,
then the BACK on the right. 3 mm bleed on every outer edge. 300 dpi.
Writes  غلاف_كسوف_القرن_للطباعة.pdf  (print file, no marks) and  غلاف_معاينة_بالأدلة.png  (guides).
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FRONT_SRC, OUT = sys.argv[1], sys.argv[2]
SPINE = float(sys.argv[3]) if len(sys.argv) > 3 else 15.0     # 302 pages on ~100 µm paper
TEXT = not (len(sys.argv) > 4 and sys.argv[4] == "notext")    # "notext": artwork only (pass the cleaned front)
DPI = 300
TRIM_W, TRIM_H, BLEED = 150.0, 220.0, 3.0
px = lambda mm: round(mm * DPI / 25.4)

W = px(BLEED + TRIM_W + SPINE + TRIM_W + BLEED)
H = px(BLEED + TRIM_H + BLEED)
X_SPINE0 = px(BLEED + TRIM_W)                 # left fold
X_SPINE1 = px(BLEED + TRIM_W + SPINE)         # right fold
FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts")
KUFI_B = os.path.join(FONTS, "NotoKufiArabic-Bold.ttf")
NASKH = os.path.join(FONTS, "NotoNaskhArabic-Regular.ttf")
NASKH_B = os.path.join(FONTS, "NotoNaskhArabic-Bold.ttf")
SANS_B = os.path.join(FONTS, "NotoSansArabic-Bold.ttf")
GOLD, WHITE, SOFT = (232, 184, 92), (255, 255, 255), (214, 222, 236)

font = lambda path, pt: ImageFont.truetype(path, round(pt * DPI / 72), layout_engine=ImageFont.Layout.RAQM)

# ---------------------------------------------------------------- front panel (left), cover art fills it + bleed
front = Image.open(FRONT_SRC).convert("RGB")
fw, fh = px(BLEED + TRIM_W), H
# scale to the panel width and lift the art 2.5 mm so the lines at the foot clear the trim;
# the uniform dark ground at the foot is continued into the bleed
s = fw / front.width
art = front.resize((fw, round(front.height * s)), Image.LANCZOS)
top = fh - art.height - px(2.5)
front = Image.new("RGB", (fw, fh))
front.paste(art, (0, top))
gap = fh - (top + art.height)
strip = art.crop((0, art.height - px(3), fw, art.height)).resize((fw, 1), Image.BOX).resize((fw, gap + px(3)))
front.paste(strip.filter(ImageFilter.GaussianBlur(px(1.5))), (0, fh - gap - px(1)))

# ---------------------------------------------------------------- background for spine and back:
# continue the colours of the front's spine edge, row by row, so the sky flows across the spine
edge = front.crop((fw - px(6), 0, fw, fh)).resize((1, fh), Image.BOX)
bg = edge.resize((W - fw, fh), Image.NEAREST).filter(ImageFilter.GaussianBlur(px(6)))
# darken gently towards the outer edge of the back so the text stays legible
shade = Image.linear_gradient("L").rotate(90).resize((W - fw, fh))
bg = Image.composite(bg, Image.new("RGB", bg.size, (8, 14, 30)), shade.point(lambda v: 150 + v * 105 // 255))

cover = Image.new("RGB", (W, H))
cover.paste(front, (0, 0))
cover.paste(bg, (fw, 0))
d = ImageDraw.Draw(cover)


def rtl(xr, y, text, f, fill, anchor="ra"):
    d.text((xr, y), text, font=f, fill=fill, anchor=anchor, direction="rtl", language="ar")


def wrap(text, f, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f, direction="rtl", language="ar") <= width:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


if TEXT:
    # ---------------------------------------------------------------- spine
    sp_w = X_SPINE1 - X_SPINE0
    spine = Image.new("RGBA", (H, sp_w), (0, 0, 0, 0))        # drawn horizontally, then rotated
    sd = ImageDraw.Draw(spine)
    ft, fa = font(KUFI_B, min(20, SPINE * 1.25)), font(NASKH_B, min(11, SPINE * 0.72))
    cy = sp_w // 2
    sd.text((px(BLEED + 22), cy), "كسوف القرن", font=ft, fill=GOLD, anchor="lm", direction="rtl", language="ar")
    sd.text((H - px(BLEED + 22), cy), "أسامة فتحي إمام", font=fa, fill=WHITE, anchor="rm", direction="rtl",
            language="ar")
    r = round(sp_w * 0.22)                                       # small eclipsed sun between title and author
    mx = H // 2 + px(18)
    sd.ellipse((mx - r - 6, cy - r - 6, mx + r + 6, cy + r + 6), fill=(255, 236, 190, 120))
    sd.ellipse((mx - r, cy - r, mx + r, cy + r), fill=(6, 8, 14, 255))
    spine = spine.rotate(-90, expand=True)                       # reads top to bottom
    cover.paste(spine, (X_SPINE0, 0), spine)

    # ---------------------------------------------------------------- back panel (right)
    BX0, BX1 = X_SPINE1 + px(14), W - px(BLEED + 14)               # text block, 14 mm from fold and trim
    bw = BX1 - BX0
    y = px(BLEED + 22)
    rtl(BX1, y, "ست دقائق من الليل", font(KUFI_B, 21), GOLD)
    y += px(12)
    rtl(BX1, y, "في عزّ الظهر", font(KUFI_B, 21), GOLD)
    y += px(17)

    BLURB = [
        "في ظهيرة الإثنين الثاني من أغسطس ٢٠٢٧ يعبر ظل القمر صعيد مصر، فيختفي قرص الشمس ست دقائق وعشرين "
        "ثانية فوق الأقصر، وتظهر الهالة الفضية، وتلمع الكواكب في وضح النهار. ولن يقع بعد هذا الكسوف كسوف كلي "
        "أطول منه حتى عام ٢١١٤.",
        "وهذا الكتاب دليل علمي عربي متكامل لهذا الحدث: يشرح علم الكسوف وتاريخه في العالم وفي مصر، ويقدّم مواعيد "
        "محسوبة بالثانية لمدن مصر والعالم العربي، وخرائط مفصلة لمسار الظل، وإرشادات للرصد الآمن والتصوير، وتجارب "
        "علمية للطلاب والمعلمين، وأطلسًا لكسوفات الشمس من ٢٠٢٤ إلى ٢٠٤٥.",
    ]
    fb = font(NASKH, 11.5)
    lh = px(7.4)
    for para in BLURB:
        for ln in wrap(para, fb, bw):
            rtl(BX1, y, ln, fb, SOFT)
            y += lh
        y += px(3)

    # key numbers
    y += px(3)
    FACTS = [("٦ د ٢٣ ث", "أطول مدة للكلية"), ("٢٥٩ كم", "عرض مسار الكلية"),
             ("٦ د ٢٠ ث", "الكلية في الأقصر"), ("٢٢٣", "شكلًا وخريطة")]
    cw = bw / 4
    fnum, flab = font(KUFI_B, 13), font(NASKH, 8.5)
    d.line((BX0, y - px(2), BX1, y - px(2)), fill=(232, 184, 92), width=3)
    for k, (num, lab) in enumerate(FACTS):
        cx = BX1 - cw * (k + 0.5)
        d.text((cx, y + px(3)), num, font=fnum, fill=GOLD, anchor="ma", direction="rtl", language="ar")
        d.text((cx, y + px(12)), lab, font=flab, fill=SOFT, anchor="ma", direction="rtl", language="ar")
    y += px(21)
    d.line((BX0, y, BX1, y), fill=(232, 184, 92), width=3)
    y += px(9)

    # quotation from the preface
    fq, fs = font(NASKH, 11), font(NASKH_B, 9.5)
    for ln in wrap("«مرجع يجمع بين دقة المعلومة ووضوح العرض، استعدادًا لرصد هذا الحدث الكوني التاريخي "
                   "وتوثيقه علميًا تحت سماء وطننا العربي»", fq, bw - px(8)):
        rtl(BX1 - px(4), y, ln, fq, WHITE)
        y += px(7)
    y += px(1.5)
    rtl(BX1 - px(4), y, "أ. د. حميد مجول النعيمي، رئيس الاتحاد العربي لعلوم الفضاء والفلك", fs, GOLD)

    # barcode / ISBN area (white, left-bottom of the back, near the spine) and author line
    bx0, by1 = BX0, H - px(BLEED + 14)
    d.rectangle((bx0, by1 - px(25), bx0 + px(45), by1), fill=WHITE)
    d.text((bx0 + px(22.5), by1 - px(12.5)), "ISBN", font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", px(3.2)), fill=(150, 150, 150), anchor="mm")
    rtl(BX1, by1 - px(10), "تأليف: د. أسامة فتحي إمام", font(NASKH_B, 12), WHITE, anchor="rs")

# ---------------------------------------------------------------- output
os.makedirs(OUT, exist_ok=True)
SUFFIX = "" if TEXT else "_بدون_نصوص"
pdf = os.path.join(OUT, f"غلاف_كسوف_القرن_للطباعة{SUFFIX}.pdf")
cover.save(pdf, "PDF", resolution=DPI, quality=95)

prev = cover.copy()
g = ImageDraw.Draw(prev)
bl = px(BLEED)
g.rectangle((bl, bl, W - bl, H - bl), outline=(0, 255, 255), width=4)             # trim
for xs in (X_SPINE0, X_SPINE1):
    g.line((xs, 0, xs, H), fill=(0, 255, 255), width=4)                            # folds
safe = px(BLEED + 5)
g.rectangle((safe, safe, X_SPINE0 - px(5), H - safe), outline=(255, 0, 255), width=3)
g.rectangle((X_SPINE1 + px(5), safe, W - safe, H - safe), outline=(255, 0, 255), width=3)
prev.thumbnail((2400, 2400))
prev.save(os.path.join(OUT, f"غلاف_معاينة_بالأدلة{SUFFIX}.png"))
cover.save(os.path.join(OUT, f"غلاف_كسوف_القرن{SUFFIX}_300dpi.png"))
print(f"{(W * 25.4 / DPI):.1f} x {(H * 25.4 / DPI):.1f} mm, spine {SPINE} mm ->", pdf)
