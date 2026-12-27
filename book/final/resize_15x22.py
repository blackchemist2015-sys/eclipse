"""Re-impose the book on a smaller page (from A4) for colour printing.

python3 resize_15x22.py <in.docx> <out.docx> [width_mm height_mm proportional]

"proportional": every picture is scaled by the same factor as the text block (figures keep their
size relative to the page, none is enlarged or capped), and the page-number style of each
section (e.g. Hindi digits) is kept as in the source.

- every section: page 150 x 220 mm (landscape section 220 x 150), mirrored margins with a binding gutter
- cover page: full-bleed picture scaled to the new page
- every inline picture scaled down (aspect kept) to fit the text block of its section
- tables, cell widths and indents scaled to the new text width
- page numbers in Western digits throughout (as in the contents table)
"""
import re
import sys
import zipfile

MM = 56.6929          # twips per mm
EMU_MM = 36000        # EMU per mm
PW, PH = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (150, 220)
PROP = len(sys.argv) > 5 and sys.argv[5] == "proportional"
TOP, BOTTOM, INSIDE, OUTSIDE, GUTTER = (18, 18, 15, 14, 5) if PW >= 150 else (16, 16, 14, 12, 4)
import os
OUTSIDE = float(os.environ.get("OUTSIDE_MM", OUTSIDE))     # nudge the text width if a layout engine stalls
HDR, FTR = (9, 9) if PW >= 150 else (8, 8)
OLD_W, OLD_H, OLD_M = 210.0, 297.0, 1247 / 56.6929     # A4 source with equal margins
OLD_TW = 11906 - 2 * 1247                       # old A4 text width, twips
NEW_TW = round((PW - INSIDE - OUTSIDE - GUTTER) * MM)
K = NEW_TW / OLD_TW                             # width factor for tables and indents

src, out = sys.argv[1], sys.argv[2]
zin = zipfile.ZipFile(src)
x = zin.read("word/document.xml").decode()
settings = zin.read("word/settings.xml").decode()

tw = lambda mm: str(round(mm * MM))


def new_sect(s):
    land = 'w:orient="landscape"' in s
    if 'w:top="0"' in s and 'w:left="0"' in s:            # cover section: no margins
        mar = '<w:pgMar w:top="0" w:right="0" w:bottom="0" w:left="0" w:header="0" w:footer="0" w:gutter="0"/>'
    else:
        mar = (f'<w:pgMar w:top="{tw(TOP)}" w:right="{tw(OUTSIDE)}" w:bottom="{tw(BOTTOM)}" '
               f'w:left="{tw(INSIDE)}" w:header="{tw(HDR)}" w:footer="{tw(FTR)}" w:gutter="{tw(GUTTER)}"/>')
    sz = (f'<w:pgSz w:w="{tw(PH)}" w:h="{tw(PW)}" w:orient="landscape"/>' if land
          else f'<w:pgSz w:w="{tw(PW)}" w:h="{tw(PH)}"/>')
    s = re.sub(r"<w:pgSz [^>]*/>", sz, s)
    s = re.sub(r"<w:pgMar [^>]*/>", mar, s)
    if not PROP:
        s = re.sub(r"<w:pgNumType [^>]*/>", "", s)          # page numbers in Western digits (1, 2, 3)
    return s, land


# ---------------------------------------------------------------- sections and the text block of each
sects = list(re.finditer(r"<w:sectPr[ >].*?</w:sectPr>", x, flags=re.S))
bounds, pieces, pos = [], [], 0
for m in sects:
    s, land = new_sect(m.group(0))
    cover = 'w:top="0"' in s and 'w:left="0"' in s
    pieces.append(x[pos:m.start()])
    pieces.append(s)
    pos = m.end()
    bounds.append((m.end(), land, cover))
pieces.append(x[pos:])
x = "".join(pieces)
# recompute section ends on the new string
ends = [m.end() for m in re.finditer(r"<w:sectPr[ >].*?</w:sectPr>", x, flags=re.S)]
info = [(e, b[1], b[2]) for e, b in zip(ends, bounds)]


def block(land, cover):
    if cover:
        return PW * EMU_MM, PH * EMU_MM
    w, h = (PH, PW) if land else (PW, PH)
    bw = (w - INSIDE - OUTSIDE - GUTTER) * EMU_MM
    bh = (h - TOP - BOTTOM - 14) * EMU_MM            # room for header/footer lines and a caption
    return bw, bh


def section_of(i):
    for e, land, cover in info:
        if i < e:
            return land, cover
    return info[-1][1], info[-1][2]


# ---------------------------------------------------------------- pictures
def fit(m):
    d = m.group(0)
    land, cover = section_of(m.start())
    bw, bh = block(land, cover)
    ext = re.search(r'<wp:extent cx="(\d+)" cy="(\d+)"/>', d)
    cx, cy = int(ext.group(1)), int(ext.group(2))
    if cover:
        ncx, ncy = int(bw), int(bh)                       # full bleed (A4 → 15×22 stretches ≤ 4 %)
    elif PROP:
        w, h = (PH, PW) if land else (PW, PH)
        ow, oh = (OLD_H, OLD_W) if land else (OLD_W, OLD_H)
        s = min((w - INSIDE - OUTSIDE - GUTTER) / (ow - 2 * OLD_M), (h - TOP - BOTTOM) / (oh - 2 * OLD_M))
        s = min(s, bw / cx, bh / cy)                       # never past the text block
        ncx, ncy = int(cx * s), int(cy * s)
    else:
        s = min(1.0, bw / cx, bh / cy)
        ncx, ncy = int(cx * s), int(cy * s)
    d = d.replace(ext.group(0), f'<wp:extent cx="{ncx}" cy="{ncy}"/>')
    d = re.sub(r'(<a:xfrm>.*?<a:ext )cx="\d+" cy="\d+"', rf'\1cx="{ncx}" cy="{ncy}"', d, count=1, flags=re.S)
    return d


x = re.sub(r"<w:drawing>.*?</w:drawing>", fit, x, flags=re.S)

# ---------------------------------------------------------------- tables and indents
def scale_attr(tag, attr):
    global x
    x = re.sub(rf'(<w:{tag} [^>]*?w:{attr}=")(\d+)(")',
               lambda m: f"{m.group(1)}{round(int(m.group(2)) * K)}{m.group(3)}", x)


for tag in ("gridCol",):
    scale_attr(tag, "w")
x = re.sub(r'(<w:(?:tblW|tcW|tblInd) [^>]*?w:w=")(\d+)("[^>]*?w:type="dxa")',
           lambda m: f"{m.group(1)}{round(int(m.group(2)) * K)}{m.group(3)}", x)
for a in ("left", "right", "start", "end", "hanging", "firstLine"):
    x = re.sub(rf'(<w:ind [^>]*?w:{a}=")(\d+)(")',
               lambda m: f"{m.group(1)}{round(int(m.group(2)) * K)}{m.group(3)}", x)

# ---------------------------------------------------------------- mirrored margins for binding
if "<w:mirrorMargins/>" not in settings:
    settings = settings.replace("<w:defaultTabStop", "<w:mirrorMargins/><w:defaultTabStop", 1)

with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zout:
    for it in zin.infolist():
        data = zin.read(it.filename)
        if it.filename == "word/document.xml":
            data = x.encode()
        elif it.filename == "word/settings.xml":
            data = settings.encode()
        zout.writestr(it, data)
print("text width", round(NEW_TW / MM, 1), "mm; factor", round(K, 3), "->", out)
