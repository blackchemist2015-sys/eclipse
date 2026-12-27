"""Set the document's default type size (docDefaults), in half-points.

python3 default_size.py <in.docx> <out.docx> <half_points>
"""
import re, shutil, sys, zipfile
src, dst, hp = sys.argv[1], sys.argv[2], sys.argv[3]
z = zipfile.ZipFile(src)
s = z.read("word/styles.xml").decode()
d = re.search(r"<w:rPrDefault>.*?</w:rPrDefault>", s, re.S).group(0)
d2 = re.sub(r'(<w:szCs? w:val=")\d+"', rf'\g<1>{hp}"', d)
s = s.replace(d, d2)
o = zipfile.ZipFile(dst + ".tmp", "w", zipfile.ZIP_DEFLATED)
for it in z.infolist():
    o.writestr(it, s.encode() if it.filename == "word/styles.xml" else z.read(it.filename))
o.close(); shutil.move(dst + ".tmp", dst)
print("default size", int(hp) / 2, "pt ->", dst)
