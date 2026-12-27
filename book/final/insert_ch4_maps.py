"""Insert the four extra chapter-4 maps into the book and renumber the chapter's figures.

python3 insert_ch4_maps.py <in.docx> <out.docx>

Each map goes after the caption named below, as a copy of the chapter's own figure and caption
paragraphs (same spacing, fonts and colours); its width is that of the other chapter-4 maps, so
the maps keep their size relative to the page. Captions «شكل N-٤» and the pictures' names and
titles are then renumbered in order.
"""
import io
import os
import re
import shutil
import sys
import zipfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "..", "figures", "ch4x")
E = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
W_EMU = 3957260                      # width of the chapter's maps

# (after the caption that contains ..., image file, caption text)
MAPS = [
    ("موقع ظل القمر الساعة ١٤:٠٠ بتوقيت مصر", "fig_4x_01_arab_world_track.png",
     "رحلة ظل القمر فوق العالم العربي: موقع مركز الظل كل ربع ساعة بتوقيت مصر (محسوب)."),
    ("مدة الكلية في المدن المصرية الواقعة داخل المسار", "fig_4x_02_duration_nile.png",
     "خطوط تساوي مدة الكلية في وادي النيل والصحراء المصرية (محسوبة)."),
    ("توقيت بداية الكلية في المدن المصرية مرتبة زمنيًا", "fig_4x_03_c2_isochrones.png",
     "خطوط بداية الكلية بتوقيت مصر داخل مسار الكلية (محسوبة)."),
    ("ارتفاع الشمس واتجاهها لحظة الذروة في المدن المصرية", "fig_4x_04_sun_altitude.png",
     "ارتفاع الشمس فوق الأفق لحظة ذروة الكسوف في مصر (محسوب)."),
]


def main(src, dst):
    z = zipfile.ZipFile(src)
    x = z.read("word/document.xml").decode()
    rels = z.read("word/_rels/document.xml.rels").decode()
    ct = z.read("[Content_Types].xml").decode()
    new_files = {}

    # template: figure + caption paragraphs of «شكل ٥-٤»
    i = x.find("شكل ٥-٤: ")
    a = x.rfind("<w:p ", 0, x.rfind("<w:drawing>", 0, i))
    b = x.find("</w:p>", i) + 6
    tpl = x[a:b]
    tpl = tpl.replace("<w:lastRenderedPageBreak/>", "")
    rid_n = max(int(v) for v in re.findall(r'Id="rId(\d+)"', rels)) + 1
    docpr = max(int(v) for v in re.findall(r'<wp:docPr id="(\d+)"', x)) + 1
    img_n = max(int(v) for v in re.findall(r"media/image(\d+)\.", rels)) + 1

    for k, (after, fn, cap) in enumerate(MAPS):
        im = Image.open(os.path.join(FIG, fn)).convert("RGB")
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=92, dpi=(220, 220))
        media = f"media/image{img_n + k}.jpeg"
        new_files["word/" + media] = buf.getvalue()
        rid = f"rId{rid_n + k}"
        rels = rels.replace("</Relationships>", f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/'
                            f'officeDocument/2006/relationships/image" Target="{media}"/></Relationships>')
        cy = round(W_EMU * im.height / im.width)
        p = tpl
        p = re.sub(r'cx="\d+" cy="\d+"', f'cx="{W_EMU}" cy="{cy}"', p)
        p = re.sub(r'r:embed="rId\d+"', f'r:embed="{rid}"', p)
        p = re.sub(r'<wp:docPr id="\d+" name="[^"]*" descr="[^"]*" title="[^"]*"/>',
                   f'<wp:docPr id="{docpr + k}" name="fig٠-٤" descr="{cap}" title="شكل ٠-٤"/>', p)
        p = re.sub(r'w14:paraId="[0-9A-F]+"', lambda m, c=iter(range(100)): f'w14:paraId="7E4A{k:02X}{next(c):02X}"', p)
        p = p.replace("شكل ٥-٤: ", "شكل ٠-٤: ")
        p = p.replace("موقع ظل القمر الساعة ١٢:٠٠ بتوقيت مصر (محسوب).", cap)
        j = x.find(">" + after)              # the caption's text run, not the picture's descr attribute
        assert j > 0, after
        end = x.find("</w:p>", j) + 6
        x = x[:end] + p + x[end:]

    # renumber chapter 4
    c0 = x.find(">الفصل الرابع<")
    c1 = x.find(">الفصل الخامس<")
    part = x[c0:c1]
    n = iter(range(1, 200))
    part = re.sub(r"شكل [٠-٩]+-٤: ", lambda m: f"شكل {str(next(n)).translate(E)}-٤: ", part)
    # each picture takes the number of the caption that follows it
    def fix_pic(m):
        nxt = re.search(r"شكل ([٠-٩]+)-٤: ", part[m.end():])
        if nxt is None:                      # the next chapter's opening picture
            return m.group(0)
        num = nxt.group(1)
        d = re.sub(r'name="fig[٠-٩]+-٤"', f'name="fig{num}-٤"', m.group(0))
        return re.sub(r'title="شكل [٠-٩]+-٤"', f'title="شكل {num}-٤"', d)
    part = re.sub(r"<wp:docPr [^>]*/>", fix_pic, part)
    x = x[:c0] + part + x[c1:]
    print("chapter 4 figures:", next(n) - 1)

    if 'Extension="jpeg"' not in ct:
        ct = ct.replace("<Default ", '<Default Extension="jpeg" ContentType="image/jpeg"/><Default ', 1)
    o = zipfile.ZipFile(dst + ".tmp", "w", zipfile.ZIP_DEFLATED)
    for it in z.infolist():
        d = z.read(it.filename)
        if it.filename == "word/document.xml":
            d = x.encode()
        elif it.filename == "word/_rels/document.xml.rels":
            d = rels.encode()
        elif it.filename == "[Content_Types].xml":
            d = ct.encode()
        o.writestr(it, d)
    for name, d in new_files.items():
        o.writestr(name, d)
    o.close()
    shutil.move(dst + ".tmp", dst)
    print("->", dst)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
