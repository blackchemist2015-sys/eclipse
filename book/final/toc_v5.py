"""Rebuild the contents table: one row per Heading 1/2, page numbers in Western digits as PAGEREF fields
pointing at a bookmark on each heading (Word and LibreOffice both recompute them from their own layout;
the cached value comes from pages.json when given).

python3 toc_v5.py in.docx out.docx [pages.json]"""
import copy
import json
import sys

import docx

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
XS = "{http://www.w3.org/XML/1998/namespace}space"
d = docx.Document(sys.argv[1])
body = d.element.body
text = lambda el: "".join(t.text or "" for t in el.iter(W + "t"))


def style(el):
    ps = el.find(W + "pPr/" + W + "pStyle")
    return ps.get(W + "val") if ps is not None else ""


heads = [e for e in body if e.tag == W + "p" and style(e) in ("Heading1", "Heading2")]
pages = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else None
if pages:
    assert len(pages) == len(heads), (len(pages), len(heads))

# bookmarks on the headings (replace older ones of ours)
ours = set()
for bm in list(body.iter(W + "bookmarkStart")):
    if bm.get(W + "name", "").startswith("_TocH"):
        ours.add(bm.get(W + "id"))
        bm.getparent().remove(bm)
for bm in list(body.iter(W + "bookmarkEnd")):
    if bm.get(W + "id") in ours:
        bm.getparent().remove(bm)
for k, h in enumerate(heads):
    bid = str(9000 + k)
    s = h.makeelement(W + "bookmarkStart", {W + "id": bid, W + "name": f"_TocH{k:03d}"})
    e = h.makeelement(W + "bookmarkEnd", {W + "id": bid})
    ppr = h.find(W + "pPr")
    (ppr.addnext if ppr is not None else (lambda el: h.insert(0, el)))(s)
    h.append(e)

tbl = [e for e in body if e.tag == W + "tbl"][0]
rows = tbl.findall(W + "tr")
first_h2 = next(text(h).strip() for h in heads if style(h) == "Heading2")
t1 = copy.deepcopy(rows[0])
t2 = copy.deepcopy(next(r for r in rows if text(r).startswith(first_h2)))
for r in rows:
    tbl.remove(r)


def field_runs(tmpl_run, bookmark, cached):
    out = []
    def mk(child):
        r = copy.deepcopy(tmpl_run)
        for c in list(r):
            if c.tag != W + "rPr":
                r.remove(c)
        rpr = r.find(W + "rPr")
        if rpr is not None:
            for c in list(rpr):
                if c.tag == W + "rtl":
                    rpr.remove(c)
        r.append(child)
        return r
    mkel = tmpl_run.makeelement
    out.append(mk(mkel(W + "fldChar", {W + "fldCharType": "begin"})))
    it = mkel(W + "instrText", {})
    it.text = f" PAGEREF {bookmark} \\h "
    it.set(XS, "preserve")
    out.append(mk(it))
    out.append(mk(mkel(W + "fldChar", {W + "fldCharType": "separate"})))
    t = mkel(W + "t", {})
    t.text = cached
    out.append(mk(t))
    out.append(mk(mkel(W + "fldChar", {W + "fldCharType": "end"})))
    return out


for k, h in enumerate(heads):
    r = copy.deepcopy(t1 if style(h) == "Heading1" else t2)
    tcs = r.findall(W + "tc")
    ts = list(tcs[0].iter(W + "t"))
    ts[0].text = text(h).strip()
    for t in ts[1:]:
        t.text = ""
    p = tcs[1].find(W + "p")
    runs = p.findall(W + "r")
    tmpl = copy.deepcopy(runs[0])
    for x in runs:
        p.remove(x)
    for fr in field_runs(tmpl, f"_TocH{k:03d}", str(pages[k]) if pages else "0"):
        p.append(fr)
    tbl.append(r)
d.save(sys.argv[2])
print(len(heads), "entries")
