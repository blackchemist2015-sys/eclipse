"""Turn the static contents table of the author's master into live page references, nothing else.

python3 toc_fields.py <in.docx> <out.docx> [laid_out_pages.json]

Each Heading 1/2 gets a bookmark _TocMnnn; the number in the matching contents row becomes a
PAGEREF field to it, keeping the run's own formatting (so it still shows in the section's digit
style). Word recomputes every number with Ctrl+A, F9, or when printing with "update fields".
Row titles that no longer match their heading are corrected to the heading's text. The cached
number shown before the update is the one given in the JSON list if supplied, else the old one.
"""
import json
import re
import shutil
import sys
import zipfile

src, dst = sys.argv[1], sys.argv[2]
pages = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else None
EAST = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")

zin = zipfile.ZipFile(src)
x = zin.read("word/document.xml").decode("utf8")
ci = x.find(">المحتويات<")
t0, t1 = x.find("<w:tbl>", ci), x.find("</w:tbl>", ci) + len("</w:tbl>")
tbl, after = x[t0:t1], x[t1:]

# bookmarks on the headings after the table
k = 0
titles = []


def mark(m):
    global k
    p = m.group(0)
    if not re.search(r'<w:pStyle w:val="Heading[12]"/>', p):
        return p
    titles.append("".join(re.findall(r"<w:t[^>]*>([^<]*)", p)).strip())
    i = p.index("</w:pPr>") + len("</w:pPr>") if "</w:pPr>" in p else p.index(">") + 1
    p = p[:i] + f'<w:bookmarkStart w:id="{8000 + k}" w:name="_TocM{k:03d}"/>' + p[i:]
    p = p[:-len("</w:p>")] + f'<w:bookmarkEnd w:id="{8000 + k}"/></w:p>'
    k += 1
    return p


after = re.sub(r"<w:p[ >].*?</w:p>", mark, after, flags=re.S)
rows = re.findall(r"<w:tr[ >].*?</w:tr>", tbl, re.S)
assert len(rows) == len(titles), (len(rows), len(titles))

fixed = []
for n, (row, head) in enumerate(zip(rows, titles)):
    cells = re.findall(r"<w:tc>.*?</w:tc>", row, re.S)
    new = row
    title_txt = "".join(re.findall(r"<w:t[^>]*>([^<]*)", cells[0])).strip()
    if title_txt != head:
        c0 = re.sub(r"(<w:t[^>]*>)[^<]*(</w:t>)", lambda m: m.group(1) + head + m.group(2), cells[0], count=1)
        new = new.replace(cells[0], c0)
        fixed.append((title_txt, head))
    last = cells[-1]
    r = re.search(r"<w:r>(<w:rPr>.*?</w:rPr>)?<w:t[^>]*>([^<]*)</w:t></w:r>", last, re.S)
    rpr = r.group(1) or ""
    old = r.group(2).strip()
    val = str(pages[n]).translate(EAST) if pages and pages[n] else old
    fld = (f"<w:r>{rpr}<w:fldChar w:fldCharType=\"begin\"/></w:r>"
           f"<w:r>{rpr}<w:instrText xml:space=\"preserve\"> PAGEREF _TocM{n:03d} \\h </w:instrText></w:r>"
           f"<w:r>{rpr}<w:fldChar w:fldCharType=\"separate\"/></w:r>"
           f"<w:r>{rpr}<w:t>{val}</w:t></w:r>"
           f"<w:r>{rpr}<w:fldChar w:fldCharType=\"end\"/></w:r>")
    new = new.replace(last, last.replace(r.group(0), fld))
    tbl = tbl.replace(row, new, 1)

x = x[:t0] + tbl + after
zout = zipfile.ZipFile(dst + ".tmp", "w", zipfile.ZIP_DEFLATED)
for it in zin.infolist():
    data = zin.read(it.filename)
    if it.filename == "word/document.xml":
        data = x.encode("utf8")
    zout.writestr(it, data)
zout.close()
shutil.move(dst + ".tmp", dst)
print(f"{len(rows)} rows linked; titles corrected: {fixed}")
