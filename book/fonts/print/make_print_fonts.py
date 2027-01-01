"""Build the fonts of the printed book from the Noto Arabic fonts in book/fonts.

python3 make_print_fonts.py            (writes the four .ttf files next to this script)

1. The tatweel (U+0640) is taken out of the character map, so LibreOffice justifies Arabic lines by
   widening the spaces, as Word does, instead of stretching words with kashidas.
2. The Noto Arabic fonts have no parentheses, dashes, plus sign, ellipsis, copyright sign ...; Word and
   LibreOffice then borrow each of them from some other font (in the PDF: DejaVu Sans, and a colour
   emoji font for the copyright sign). Those characters are copied in from Liberation Serif (into Naskh,
   the text face; it has the metrics of Times New Roman, the face of the Latin words in the book) and
   Liberation Sans (into Noto Sans Arabic, the heading face), scaled to the font's units, so every
   character of an Arabic line comes from one font.
"""
import os

from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
LIB = "/usr/share/fonts/truetype/liberation"
DEJAVU = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
CHARS = "()[]{}<>+=-–—―…©®™°±×÷/\\|*%‰#&@!?'\"‘’“”‚„•·§¶†‡′″~^_$€£¥¢"
CHARS += "≈≠≤≥∞√∆∑−"
ORNAMENTS = "❖◆◇●○■□▪▫▲▼►◄★☆✓✔✗✘"           # not in Liberation: taken from DejaVu Sans
PAIRS = {
    "NotoNaskhArabic-Regular.ttf": "LiberationSerif-Regular.ttf",
    "NotoNaskhArabic-Bold.ttf": "LiberationSerif-Bold.ttf",
    "NotoSansArabic-Regular.ttf": "LiberationSans-Regular.ttf",
    "NotoSansArabic-Bold.ttf": "LiberationSans-Bold.ttf",
}


def add_glyphs(dst, src, chars, tag):
    scale = dst["head"].unitsPerEm / src["head"].unitsPerEm
    have = dst.getBestCmap()
    scmap = src.getBestCmap()
    sgs = src.getGlyphSet()
    order = dst.getGlyphOrder()
    added = []
    for ch in chars:
        cp = ord(ch)
        if cp in have or cp not in scmap:
            continue
        sname = scmap[cp]
        rec = DecomposingRecordingPen(sgs)
        sgs[sname].draw(rec)
        pen = TTGlyphPen(None)
        rec.replay(TransformPen(pen, (scale, 0, 0, scale, 0, 0)))
        glyph = pen.glyph()
        name = f"{tag}.{sname}"
        order.append(name)
        dst["glyf"].glyphs[name] = glyph
        glyph.recalcBounds(dst["glyf"])
        adv = round(src["hmtx"][sname][0] * scale)
        dst["hmtx"].metrics[name] = (adv, getattr(glyph, "xMin", 0))
        for t in dst["cmap"].tables:
            if t.isUnicode():
                if t.format == 4 and cp > 0xFFFF:
                    continue
                t.cmap[cp] = name
        added.append(ch)
    dst.setGlyphOrder(order)
    dst["glyf"].glyphOrder = order
    if "post" in dst and dst["post"].formatType == 2.0:
        dst["post"].extraNames = []
        dst["post"].mapping = {}
    return added


def main():
    for name, latin in PAIRS.items():
        f = TTFont(os.path.join(SRC, name))
        for t in f["cmap"].tables:                     # 1. no tatweel
            t.cmap.pop(0x0640, None)
        got = add_glyphs(f, TTFont(os.path.join(LIB, latin)), CHARS, "lat")
        got += add_glyphs(f, TTFont(DEJAVU), ORNAMENTS, "orn")
        f["maxp"].numGlyphs = len(f.getGlyphOrder())
        out = os.path.join(HERE, name)
        f.save(out)
        print(name, "+", len(got), "characters:", "".join(got))


if __name__ == "__main__":
    main()
