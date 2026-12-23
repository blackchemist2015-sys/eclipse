"""Final-edition edits on the author's latest master (Dec 2026).

python3 edit_v3.py <in.docx> <out.docx>

1. figure numbering: caption the new ΔT figure as 11-2 (old 11-2 -> 12-2); close the gap left in
   chapter 9 by the removed figure 19-9 (20..23 -> 19..22)
2. unlink the web INCLUDEPICTURE field around the chapter-6 opener (keep the embedded picture)
3. replace the foreword placeholder with Prof. Al-Naimi's preface
4. replace the body of «مقدمة» with the author's introduction (keeps «كيف تقرأ هذا الكتاب؟» and the warning)
5. two small wording fixes in the ΔT section
"""
import copy
import re
import sys

import docx

sys.path.insert(0, __file__.rsplit("/", 1)[0])
import texts_v3 as TX

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
XS = "{http://www.w3.org/XML/1998/namespace}space"
AR = "٠١٢٣٤٥٦٧٨٩"
d = docx.Document(sys.argv[1])
body = d.element.body


def text(el):
    return "".join(t.text or "" for t in el.iter(W + "t"))


def style(el):
    ps = el.find(W + "pPr/" + W + "pStyle")
    return ps.get(W + "val") if ps is not None else ""


def paras():
    return [e for e in body if e.tag == W + "p"]


def find(pred):
    hits = [p for p in paras() if pred(p)]
    assert len(hits) == 1, (len(hits), [text(h)[:40] for h in hits])
    return hits[0]


def ar(n):
    return "".join(AR[int(c)] for c in str(n))


def has_img(p):
    return p.find(".//" + W + "drawing") is not None


# ------------------------------------------------------------------ 1. figure numbering
def caption(num, ch):
    pre = f"شكل {ar(num)}-{ar(ch)}: "
    hits = [t for t in body.iter(W + "t") if t.text == pre]
    assert len(hits) == 1, (pre, len(hits))
    return hits[0]


for n in (20, 21, 22, 23):                     # chapter 9: 19-9 was removed
    caption(n, 9).text = f"شكل {ar(n - 1)}-{ar(9)}: "

cap11 = caption(11, 2)
cap11.text = f"شكل {ar(12)}-{ar(2)}: "
cap_p = cap11.getparent().getparent()
img_dt = cap_p.getprevious()
while not has_img(img_dt):
    img_dt = img_dt.getprevious()
img_dt = img_dt.getprevious()                  # the uncaptioned ΔT figure sits two paragraphs above
while not has_img(img_dt):
    img_dt = img_dt.getprevious()
new_cap = copy.deepcopy(cap_p)
runs = new_cap.findall(W + "r")
for r in runs[2:]:
    new_cap.remove(r)
for pe in new_cap.findall(W + "proofErr"):
    new_cap.remove(pe)
runs[0].find(W + "t").text = f"شكل {ar(11)}-{ar(2)}: "
runs[1].find(W + "t").text = ("فرق التوقيت ΔT: مسار كسوف ١٥ يونيو ٧٦٣ ق.م بتصحيح ΔT ودونه، "
                              "وتراكم ΔT عبر ثلاثة آلاف عام، ومقدار انزياح مسار الظل (محسوب).")
img_dt.addnext(new_cap)

# ------------------------------------------------------------------ 2. web field around a picture
for p in paras():
    if any("INCLUDEPICTURE" in (it.text or "") for it in p.iter(W + "instrText")):
        for r in list(p.findall(W + "r")):
            if r.find(W + "fldChar") is not None or r.find(W + "instrText") is not None:
                p.remove(r)

# ------------------------------------------------------------------ helpers for new paragraphs
h_pre = find(lambda p: style(p) == "Heading1" and text(p).strip() == "تصدير")
h_evt = find(lambda p: style(p) == "Heading1" and text(p).startswith("تعريف بالحدث"))
h_int = find(lambda p: style(p) == "Heading1" and text(p).strip() == "مقدمة")
BODY = h_evt.getnext()                         # ordinary justified body paragraph
LATIN = re.compile(r"([A-Za-z][A-Za-z'&\- ]*[A-Za-z])")


def run(txt, bold=False, color=None, size=None, latin=False):
    r = BODY.makeelement(W + "r", {})
    rpr = r.makeelement(W + "rPr", {})
    if bold:
        rpr.append(rpr.makeelement(W + "b", {}))
        rpr.append(rpr.makeelement(W + "bCs", {}))
    if color:
        rpr.append(rpr.makeelement(W + "color", {W + "val": color}))
    if size:
        rpr.append(rpr.makeelement(W + "sz", {W + "val": str(size)}))
        rpr.append(rpr.makeelement(W + "szCs", {W + "val": str(size)}))
    if not latin:
        rpr.append(rpr.makeelement(W + "rtl", {}))
    r.append(rpr)
    t = r.makeelement(W + "t", {})
    t.text = txt
    t.set(XS, "preserve")
    r.append(t)
    return r


def par(src, jc="both", after=None, before=None, bold=False, color=None, size=None, keep=False):
    p = copy.deepcopy(BODY)
    for r in p.findall(W + "r") + p.findall(W + "proofErr"):
        p.remove(r)
    ppr = p.find(W + "pPr")
    if keep:
        ppr.insert(0, ppr.makeelement(W + "keepNext", {}))
    ppr.find(W + "jc").set(W + "val", jc)
    sp = ppr.find(W + "spacing")
    if after is not None:
        sp.set(W + "after", str(after))
    if before is not None:
        sp.set(W + "before", str(before))
    for k, seg in enumerate(src.split("**")):
        b = bold or k % 2 == 1
        for j, piece in enumerate(LATIN.split(seg)):
            if piece:
                p.append(run(piece, b, color, size, latin=j % 2 == 1))
    return p


def heading_like(h, txt):
    p = copy.deepcopy(h)
    for r in p.findall(W + "r"):
        lr = r.find(W + "lastRenderedPageBreak")
        if lr is not None:
            r.remove(lr)
    p.findall(W + "r")[0].find(W + "t").text = txt
    return p


def replace_between(start, stop, new):
    """delete the elements strictly between start and stop, insert new after start"""
    el = start.getnext()
    while el is not stop:
        nxt = el.getnext()
        body.remove(el)
        el = nxt
    anchor = start
    for p in new:
        anchor.addnext(p)
        anchor = p


# ------------------------------------------------------------------ 3. preface
NAVY, GREY = "0D366B", "555555"
pb = h_evt.getprevious()                       # page-break paragraph before «تعريف بالحدث»
assert pb.find(".//" + W + "br") is not None
h_pre.findall(W + "r")[0].find(W + "t").text = TX.PREFACE_HEAD
new = []
for kind, s in TX.PREFACE_TOP:
    new.append(par(s, jc="center", bold=kind.endswith("_b"), color=NAVY, after=120 if kind == "center" else 280,
                   size=24 if kind.endswith("_b") else None))
for s in TX.PREFACE:
    new.append(par(s))
for s in TX.PREFACE_CLOSE:
    new.append(par(s, after=60, keep=True))
for k, (kind, s) in enumerate(TX.PREFACE_SIGN):
    new.append(par(s, jc="center", bold=kind == "b", color=NAVY if kind == "b" else GREY,
                   size=None if kind == "b" else 20, after=30, before=360 if k == 0 else None,
                   keep=k < len(TX.PREFACE_SIGN) - 1))
replace_between(h_pre, pb, new)

# ------------------------------------------------------------------ 4. introduction
h_how = find(lambda p: style(p) == "Heading2" and text(p).strip() == "كيف تقرأ هذا الكتاب؟")
replace_between(h_int, h_how, [par(s) for s in TX.INTRO])
warn = h_how.getnext().getnext()
assert text(warn).startswith("تحذير"), text(warn)[:30]
new = [par(s, before=120) for s in TX.INTRO_THANKS]
for k, (kind, s) in enumerate(TX.INTRO_SIGN):
    new.append(par(s, jc="center", bold=kind == "b", color=NAVY if kind == "b" else GREY,
                   size=None if kind == "b" else 20, after=30, before=240 if k == 0 else None,
                   keep=k < len(TX.INTRO_SIGN) - 1))
anchor = warn
for p in new:
    anchor.addnext(p)
    anchor = p

# ------------------------------------------------------------------ 5. small wording fixes
FIX = [("أي حوالي نحو ١٥٠٠", "أي نحو ١٥٠٠"),
       ("حافة المسار - مثال الصحراء البيضاء  في مصر في كسوف أغسطس ٢٠٢٧-  أن",
        "حافة المسار، مثل الصحراء البيضاء في مصر في كسوف أغسطس ٢٠٢٧، أن")]
def replace_in_par(p, old, newt):
    """replace text that may span several runs: the new text goes into the first run touched"""
    ts = list(p.iter(W + "t"))
    full = "".join(t.text or "" for t in ts)
    i = full.find(old)
    if i < 0:
        return False
    j, pos = i + len(old), 0
    first = True
    for t in ts:
        s = t.text or ""
        a, b = pos, pos + len(s)
        pos = b
        if b <= i or a >= j:
            continue
        lo, hi = max(i, a) - a, min(j, b) - a
        t.text = s[:lo] + (newt if first else "") + s[hi:]
        t.set(XS, "preserve")
        first = False
    return True


for old, newt in FIX:
    if not any(replace_in_par(p, old, newt) for p in paras()):
        print("fix not applied:", old[:30])

# Arabic decimal separators typed in a separate (Times New Roman) run break the number at line ends:
# fold the separator and the digits after it into the preceding run
for t in [t for t in body.iter(W + "t") if t.text == "٫"]:
    r = t.getparent()
    prev, nxt = r.getprevious(), r.getnext()
    if prev is None or prev.tag != W + "r" or prev.find(W + "t") is None:
        continue
    pts = prev.findall(W + "t")
    tail = ""
    if nxt is not None and nxt.tag == W + "r" and nxt.find(W + "t") is not None:
        m = re.match(r"[٠-٩]+", nxt.find(W + "t").text or "")
        if m:
            tail = m.group(0)
            nxt.find(W + "t").text = nxt.find(W + "t").text[len(tail):]
    pts[-1].text = (pts[-1].text or "") + "٫" + tail
    pts[-1].set(XS, "preserve")
    r.getparent().remove(r)

d.save(sys.argv[2])
print("saved", sys.argv[2])
