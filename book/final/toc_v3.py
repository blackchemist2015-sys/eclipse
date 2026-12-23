"""Rebuild the static contents table from the headings; fill page numbers from a JSON list if given.
python3 toc_v3.py in.docx out.docx [pages.json]"""
import copy, json, sys
import docx
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
AR = "٠١٢٣٤٥٦٧٨٩"
d = docx.Document(sys.argv[1]); body = d.element.body
def text(el): return "".join(t.text or "" for t in el.iter(W + "t"))
def style(el):
    ps = el.find(W + "pPr/" + W + "pStyle"); return ps.get(W + "val") if ps is not None else ""
heads = [(style(e), text(e).strip()) for e in body if e.tag == W + "p" and style(e) in ("Heading1", "Heading2")]
pages = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else None
if pages: assert len(pages) == len(heads), (len(pages), len(heads))
tbl = [e for e in body if e.tag == W + "tbl"][0]
rows = tbl.findall(W + "tr")
first_h2 = next(h for s, h in heads if s == "Heading2")
t1 = copy.deepcopy(rows[0])
t2 = copy.deepcopy(next(r for r in rows if text(r).startswith(first_h2)))
for r in rows: tbl.remove(r)
for k, (st, h) in enumerate(heads):
    r = copy.deepcopy(t1 if st == "Heading1" else t2)
    tcs = r.findall(W + "tc")
    ts = list(tcs[0].iter(W + "t")); ts[0].text = h
    for t in ts[1:]: t.text = ""
    pg = "".join(AR[int(c)] for c in str(pages[k])) if pages else "٠٠٠"
    ts = list(tcs[1].iter(W + "t")); ts[0].text = pg
    for t in ts[1:]: t.text = ""
    tbl.append(r)
d.save(sys.argv[2]); print(len(heads), "entries")
