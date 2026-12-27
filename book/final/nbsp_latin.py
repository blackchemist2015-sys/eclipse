"""Keep each Latin term in parentheses on one line with the Arabic word before it.

python3 nbsp_latin.py <in.docx> <out.docx>

Every space in a run that holds only a Latin term in parentheses, e.g. « (Universal Time, UT)»,
becomes a no-break space. Invisible on the page, and it keeps LibreOffice from stalling: at some
text widths (seen at 110 mm) a justified Arabic line that breaks inside such a run loops forever.
"""
import re
import shutil
import sys
import zipfile

src, dst = sys.argv[1], sys.argv[2]
zin = zipfile.ZipFile(src)
x = zin.read("word/document.xml").decode("utf8")
LATIN = re.compile(r"[\s\u00a0]*\([A-Za-z][^()\u0600-\u06ff]*\)[\s\u00a0]*[.,،؛:]?")
n = 0


def tie(m):
    global n
    t = m.group(2)
    if LATIN.fullmatch(t) and " " in t:
        n += 1
        t = t.replace(" ", "\u00a0")
    return m.group(1) + t + m.group(3)


x = re.sub(r"(<w:t(?: [^>]*)?>)([^<]*)(</w:t>)", tie, x)
zout = zipfile.ZipFile(dst + ".tmp", "w", zipfile.ZIP_DEFLATED)
for it in zin.infolist():
    data = zin.read(it.filename)
    if it.filename == "word/document.xml":
        data = x.encode("utf8")
    zout.writestr(it, data)
zout.close()
shutil.move(dst + ".tmp", dst)
print(n, "Latin terms kept on one line")
