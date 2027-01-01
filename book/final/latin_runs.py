"""Latin terms in parentheses inside Arabic text: put the brackets and the Latin words in one
left-to-right run, e.g. «الظل الكامل (Umbra)».

Two shapes occur in the Word file:
  1. the whole «(Umbra)» sits inside an Arabic (w:rtl) run;
  2. «(» ends an Arabic run, the Latin words are their own run and «)» starts the next Arabic run.
Word shows both correctly, but LibreOffice mirrors the brackets and may break a line between «(»
and the Latin word. fix() first gathers shape 2 into one run «(…)»; isolate() then wraps each term
in a left-to-right isolate, which Word and LibreOffice draw the same way.
"""
import copy
import re

from lxml import etree

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
q = lambda t: "{%s}%s" % (W, t)
XS = "{http://www.w3.org/XML/1998/namespace}space"
LAT = re.compile(r"\(([A-Za-z][^()\u0600-\u06ff]*)\)")


def _text(r):
    ts = r.findall(q("t"))
    return "".join(t.text or "" for t in ts) if ts else None


def _simple(r):
    """a run holding exactly one <w:t> (and maybe rPr)"""
    kids = [c for c in r if c.tag != q("rPr")]
    return len(kids) == 1 and kids[0].tag == q("t")


def _set(r, s):
    t = r.find(q("t"))
    t.text = s
    t.set(XS, "preserve")


def _ltr_copy(r, s):
    n = copy.deepcopy(r)
    rpr = n.find(q("rPr"))
    if rpr is not None:
        for c in list(rpr):
            if c.tag in (q("rtl"), q("cs")):
                rpr.remove(c)
    _set(n, s)
    return n


def isolate(root):
    """wrap every «(Latin …)» in a left-to-right isolate (U+2066 … U+2069): both brackets then take
    the direction of the Latin words and a line can break only before the bracket, never after it"""
    n = 0
    for t in root.iter(q("t")):
        s = t.text or ""
        if "(" in s:
            s2 = LAT.sub(lambda m: "\u2066" + m.group(0) + "\u2069", s)
            if s2 != s:
                t.text = s2
                t.set(XS, "preserve")
                n += 1
    return n


def fix(root, split=False):
    n1 = n2 = 0
    for p in root.iter(q("p")):
        # shape 2
        runs = [r for r in p.findall(q("r")) if _simple(r)]
        for a, b, c in zip(runs, runs[1:], runs[2:]):
            ta, tb, tc = _text(a), _text(b), _text(c)
            if (ta and tb and tc and ta.rstrip().endswith("(") and tc.startswith(")")
                    and re.fullmatch(r"[A-Za-z][^()\u0600-\u06ff]*", tb.strip())
                    and b.find(q("rPr") + "/" + q("rtl")) is None and b.getnext() is c and a.getnext() is b):
                i = ta.rstrip().rfind("(")
                _set(a, ta[:i])
                _set(b, "(" + tb.strip() + ")")
                _set(c, tc[1:])
                n2 += 1
        # shape 1
        for r in (list(p.findall(q("r"))) if split else []):
            if not _simple(r) or r.find(q("rPr") + "/" + q("rtl")) is None:
                continue
            s = _text(r)
            if not s or not LAT.search(s) or not re.search(r"[\u0600-\u06ff]", s):
                continue
            parts, last = [], 0
            for m in LAT.finditer(s):
                parts += [("ar", s[last:m.start()]), ("lat", m.group(0))]
                last = m.end()
            parts.append(("ar", s[last:]))
            anchor = r
            first = True
            for kind, txt in parts:
                if not txt:
                    continue
                if first and kind == "ar":
                    _set(r, txt)
                    first = False
                    continue
                nr = _ltr_copy(r, txt) if kind == "lat" else copy.deepcopy(r)
                if kind == "ar":
                    _set(nr, txt)
                if first:
                    r.addprevious(nr)      # never happens for text starting with Arabic; keep order anyway
                else:
                    anchor.addnext(nr)
                    anchor = nr
                n1 += 1 if kind == "lat" else 0
            if first:                      # run started with the Latin term: drop the original
                p.remove(r)
    return n1, n2
