"""Tighten the 15x22 edition to a target page count: smaller body type, tighter leading and paragraph gaps,
optionally a height cap on figures so short text can share their page.

python3 compact.py <in.docx> <out.docx> <font_scale> <line_scale> <gap_scale> [max_fig_mm] [top_bottom_mm header_mm]

  font_scale  multiplies every run size except headings ≥ 20 pt (and the docDefault 13 pt)
  line_scale  multiplies every w:line (auto line spacing); never below 240 (single)
  gap_scale   multiplies spacing before/after of paragraphs
  max_fig_mm  figures taller than this are scaled down proportionally (cover page excluded)
  top_bottom_mm, header_mm  new top/bottom margins and header/footer distance (cover section untouched)
"""
import re
import shutil
import sys
import zipfile

src, dst = sys.argv[1], sys.argv[2]
FS, LS, GS = (float(v) for v in sys.argv[3:6])
MAXH = float(sys.argv[6]) * 36000 if len(sys.argv) > 6 and float(sys.argv[6]) > 0 else None      # EMU
TB, HF = (round(float(v) * 1440 / 25.4) for v in sys.argv[7:9]) if len(sys.argv) > 8 else (None, None)


def margins(m):
    tag = m.group(0)
    if TB is None or 'w:top="0"' in tag:
        return tag
    for k, v in (("top", TB), ("bottom", TB), ("header", HF), ("footer", HF)):
        tag = re.sub(rf'w:{k}="\d+"', f'w:{k}="{v}"', tag)
    return tag


def half_points(m):
    v = int(m.group(2))
    if v >= 40:                         # chapter titles, cover lettering: leave
        return m.group(0)
    return f'{m.group(1)}"{max(14, round(v * FS))}"'


def line(m):
    v = int(m.group(1))
    return f'w:line="{max(240, round(v * LS))}"'


def gap(m):
    return f'{m.group(1)}="{round(int(m.group(2)) * GS)}"'


def fig(m):
    blk = m.group(0)
    e = re.search(r'<wp:extent cx="(\d+)" cy="(\d+)"', blk)
    cx, cy = int(e.group(1)), int(e.group(2))
    if MAXH is None or cy <= MAXH or cy > 200 * 36000:      # > 200 mm tall: the full-page cover, leave it
        return blk
    k = MAXH / cy
    nx, ny = round(cx * k), round(cy * k)
    blk = re.sub(rf'cx="{cx}" cy="{cy}"', f'cx="{nx}" cy="{ny}"', blk)
    return blk


def fix(xml, body):
    xml = re.sub(r'(<w:(?:sz|szCs) w:val=)"(\d+)"', half_points, xml)
    xml = re.sub(r'w:line="(\d+)"', line, xml)
    xml = re.sub(r'(w:(?:before|after))="(\d+)"', gap, xml)
    if body:
        xml = re.sub(r'<w:pgMar [^>]*/>', margins, xml)
        xml = re.sub(r'<w:drawing>.*?</w:drawing>', fig, xml, flags=re.S)
    return xml


zin = zipfile.ZipFile(src)
zout = zipfile.ZipFile(dst + ".tmp", "w", zipfile.ZIP_DEFLATED)
for it in zin.infolist():
    data = zin.read(it.filename)
    if it.filename in ("word/document.xml", "word/styles.xml"):
        data = fix(data.decode("utf8"), it.filename == "word/document.xml").encode("utf8")
    zout.writestr(it, data)
zout.close()
shutil.move(dst + ".tmp", dst)
