"""Write the page numbers a laid-out PDF gives into the cached results of the PAGEREF fields.

python3 set_toc_pages.py <in.docx> <refs.json> <out.docx>

refs.json comes from export_print_pdf.py (bookmark -> page shown by LibreOffice after recalculating the
references). The contents table of the .docx then shows the same numbers as the PDF before anyone
updates the fields in Word. Each number keeps its run's formatting (and so its digit style).
"""
import json
import re
import sys
import zipfile

src, refs_path, dst = sys.argv[1:4]
refs = json.load(open(refs_path))
zin = zipfile.ZipFile(src)
doc = zin.read("word/document.xml").decode("utf8")

FIELD = re.compile(
    r'(<w:instrText[^>]*>\s*PAGEREF\s+(\S+)[^<]*</w:instrText>.*?<w:fldChar w:fldCharType="separate"/>\s*</w:r>)'
    r'(.*?)(<w:r(?: [^>]*)?>(?:(?!<w:r[ >]).)*?<w:fldChar w:fldCharType="end"/>)', re.S)
n = miss = 0


def put(m):
    global n, miss
    head, name, result, tail = m.group(1), m.group(2), m.group(3), m.group(4)
    page = refs.get(name)
    if not page or not page.strip().isdigit() and not re.fullmatch(r"[\u0660-\u0669]+", page.strip()):
        miss += 1
        return m.group(0)
    texts = list(re.finditer(r"(<w:t(?: [^>]*)?>)([^<]*)(</w:t>)", result))
    if not texts:
        miss += 1
        return m.group(0)
    first = texts[0]
    old = first.group(2)
    new = page.strip()
    if re.search(r"[\u0660-\u0669]", old):                 # keep the digit style of the cached number
        new = new.translate(str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩"))
    else:
        new = new.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
    out = result[:first.start(2)] + new + result[first.end(2):]
    for t in reversed(texts[1:]):                          # a number split over several runs: keep one
        s, e = t.start(2) + len(new) - len(old), t.end(2) + len(new) - len(old)
        out = out[:s] + out[e:]
    n += 1
    return head + out + tail


doc = FIELD.sub(put, doc)
with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z:
    for info in zin.infolist():
        data = doc.encode("utf8") if info.filename == "word/document.xml" else zin.read(info.filename)
        z.writestr(info, data)
print("page references set:", n, "not found:", miss)
