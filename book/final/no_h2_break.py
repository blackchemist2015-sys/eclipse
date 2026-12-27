"""Let section headings (Heading2) follow on the same page instead of always starting a new one.

python3 no_h2_break.py <in.docx> <out.docx>
"""
import re, shutil, sys, zipfile
src, dst = sys.argv[1], sys.argv[2]
z = zipfile.ZipFile(src)
x = z.read("word/document.xml").decode()
n = 0
def f(m):
    global n
    p = m.group(0)
    if '<w:pStyle w:val="Heading2"/>' in p and "<w:pageBreakBefore/>" in p:
        n += 1
        p = p.replace("<w:pageBreakBefore/>", "", 1)
    return p
x = re.sub(r"<w:pPr>.*?</w:pPr>", f, x, flags=re.S)
o = zipfile.ZipFile(dst + ".tmp", "w", zipfile.ZIP_DEFLATED)
for it in z.infolist():
    o.writestr(it, x.encode() if it.filename == "word/document.xml" else z.read(it.filename))
o.close(); shutil.move(dst + ".tmp", dst)
print(n, "section headings no longer force a new page")
