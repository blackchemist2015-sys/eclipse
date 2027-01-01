"""Make the author's final Word file print-ready for the 14 x 21 cm edition.

python3 print_ready.py <in.docx> <out.docx> [figmap.json]

* fonts: every Arabic (complex-script) font -> Noto Naskh Arabic (text) / Noto Sans Arabic (Arial:
  headings, labels); both are embedded in the .docx, so Word and the PDF use the same letters;
* body size BODY_PT (default 11) with an exact line pitch PITCH pt (default 17) instead of the very
  loose "multiple 1.275" of Simplified Arabic; smaller text (captions, notes) gets the same pitch in
  proportion; lines holding bigger text (headings) get "at least" that pitch, so nothing is clipped;
* minimum sizes for print: table text MIN_TBL pt (8), other text MIN_TXT pt (9), the imprint page 8 pt;
  the contents table is left alone;
* figmap.json {"word/media/imageN.jpg": "/path/new.png", ...}: pictures replaced by redrawn ones
  (larger lettering); if a new picture has another height/width ratio the displayed height follows,
  the width stays; each is stored at PRINT_PPI (300) pixels per inch of its printed width, JPEG
  quality 93 without chroma subsampling (PNG where the original part was PNG);
* ENLARGE=widths.json {"imageN.jpeg": width_mm, ...}: pictures with small lettering set narrower than
  the text block are shown wider (same ratio);
* a table wider than the text block (landscape page) or longer than 60 rows (the reference tables of
  the appendices) may go down to MIN_WIDE_TBL pt (7.5).
"""
import copy
import io
import json
import os
import re
import sys
import uuid
import zipfile

from lxml import etree
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fonts_names_v5 as F5  # noqa: E402
from fonts_names_v5 import EMBED, FONTS, NASKH, SANS, map_cs, obfuscate  # noqa: E402

# Arial's Arabic letters are the Simplified Arabic design, so in the author's file body text set in
# Arial looks like the rest: all of it becomes Noto Naskh; only the heading styles use Noto Sans Arabic.
F5.CS_MAP["Arial"] = NASKH

BODY_PT = float(os.environ.get("BODY_PT", "11"))
PITCH = float(os.environ.get("PITCH", "17"))
MIN_TBL = float(os.environ.get("MIN_TBL", "8"))
MIN_WIDE_TBL = float(os.environ.get("MIN_WIDE_TBL", "7.5"))
MIN_TXT = float(os.environ.get("MIN_TXT", "9"))
PARA_AFTER = int(os.environ.get("PARA_AFTER", "-1"))   # twips after a body paragraph (the source has 112); -1 keeps it

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"w": W, "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
      "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
q = lambda t: "{%s}%s" % (W, t)


def style_sizes(styles_xml):
    st = etree.fromstring(styles_xml)
    out = {}
    for s in st.findall(".//w:style", NS):
        e = s.find(".//w:rPr/w:szCs", NS)
        if e is not None:
            out[s.get(q("styleId"))] = int(e.get(q("val"))) / 2
    return out


def set_size(r, pt):
    rpr = r.find("w:rPr", NS)
    if rpr is None:
        rpr = etree.SubElement(r, q("rPr"))
        r.insert(0, rpr)
    v = str(int(round(pt * 2)))
    for tag in ("sz", "szCs"):
        e = rpr.find("w:" + tag, NS)
        if e is None:
            e = etree.SubElement(rpr, q(tag))
        e.set(q("val"), v)
    # keep schema order loosely: sz/szCs belong near the end of rPr; Word and LibreOffice accept any order


def fix_document(xml, ssz):
    root = etree.fromstring(xml)
    body = root.find("w:body", NS)
    tables = body.findall(".//w:tbl", NS)
    toc = tables[0] if tables else None
    toc_ps = list(toc.iter(q("p"))) if toc is not None else []      # keep the proxies alive: ids stay valid
    in_toc = set(id(p) for p in toc_ps)
    imprint = False
    changed = dict(tbl=0, txt=0, imprint=0, pitch=0, atleast=0)
    # a table wider than the text block (set on a landscape page) may stay a little smaller
    # and so may the long reference tables of the appendices (more than 60 rows)
    wide = [t for t in tables if sum(int(g.get(q("w"), 0)) for g in t.findall("w:tblGrid/w:gridCol", NS)) > 8000
            or len(t.findall("w:tr", NS)) > 60]
    wide_ps = [p for t in wide for p in t.iter(q("p"))]
    in_wide = set(id(p) for p in wide_ps)
    title_ps = []                                  # the paragraphs of the title page (before the first page break)
    for el in body:
        if el.find("w:pPr/w:pageBreakBefore", NS) is not None or any(
                b.get(q("type")) == "page" for b in el.iter(q("br"))):
            break
        title_ps.append(el)
    on_title = set(id(x) for x in title_ps)
    for p in body.iter(q("p")):
        if id(p) in in_toc:
            continue
        ps = p.find("w:pPr/w:pStyle", NS)
        ps = ps.get(q("val")) if ps is not None else "Normal"
        in_tbl = any(a.tag == q("tbl") for a in p.iterancestors())
        text = "".join(t.text or "" for t in p.iter(q("t")))
        if "لا يجوز نشر" in text or "رقم الإيداع" in text or "الترقيم الدولي" in text:
            imprint = True
        sizes = []
        for r in p.iter(q("r")):
            if not "".join(t.text or "" for t in r.iter(q("t"))).strip():
                continue
            e = r.find("w:rPr/w:szCs", NS)
            sz = int(e.get(q("val"))) / 2 if e is not None else ssz.get(ps, 11.0)
            if sz == 11.0 and e is None:
                sz = BODY_PT
            new = sz
            lim = MIN_WIDE_TBL if id(p) in in_wide else MIN_TBL
            if in_tbl and sz < lim:
                new, key = lim, "tbl"
            elif not in_tbl and sz < 8:
                new, key = 8.0, "imprint"
            elif not in_tbl and sz < MIN_TXT:
                new, key = MIN_TXT, "txt"
            if new != sz:
                set_size(r, new)
                changed[key] += 1
            sizes.append(new)
        sp = p.find("w:pPr/w:spacing", NS)
        if sp is None and id(p) in on_title and not text.strip():
            ppr = p.find("w:pPr", NS)
            if ppr is None:
                ppr = etree.Element(q("pPr"))
                p.insert(0, ppr)
            sp = etree.Element(q("spacing"))
            later = {q(t) for t in ("ind", "contextualSpacing", "mirrorIndents", "suppressOverlap", "jc",
                                    "textDirection", "textAlignment", "textboxTightWrap", "outlineLvl", "divId",
                                    "cnfStyle", "rPr", "sectPr", "pPrChange")}
            pos = next((i for i, c in enumerate(ppr) if c.tag in later), len(ppr))
            ppr.insert(pos, sp)
        if not text.strip() and not in_tbl and sp is not None and sp.get(q("line")) is None and not any(
                e.tag in (q("drawing"), q("pict"), q("object"), q("br"), q("sectPr")) for e in p.iter()):
            # an empty spacer line: Naskh's single line (1.7 em) is taller than Simplified Arabic's, which
            # pushed the title page onto a second page; keep each spacer 0.6 of its size high
            e = p.find("w:pPr/w:rPr/w:szCs", NS)
            sz = int(e.get(q("val"))) / 2 if e is not None else ssz.get(ps, BODY_PT)
            sp.set(q("line"), str(int(round(sz * 0.6 * 20))))
            sp.set(q("lineRule"), "exact")
            changed["spacer"] = changed.get("spacer", 0) + 1
        if sp is not None and sp.get(q("lineRule")) == "auto" and sp.get(q("line")) == "306" and sizes:
            m = max(sizes)
            if m <= BODY_PT + 0.01:
                sp.set(q("line"), str(int(round(PITCH * m / BODY_PT * 20))))
                sp.set(q("lineRule"), "exact")
                if sp.get(q("after")) == "112" and PARA_AFTER >= 0:
                    sp.set(q("after"), str(PARA_AFTER))
                changed["pitch"] += 1
            else:
                sp.set(q("line"), str(int(round(PITCH * m / BODY_PT * 20))))
                sp.set(q("lineRule"), "atLeast")
                changed["atleast"] += 1
    # every top-level heading opens a page (in the source "تعريف بالحدث" had no break and so followed the
    # preface on the same page); a heading right under another one stays with it
    kids = list(body)

    def breaks(el):
        return el.find("w:pPr/w:pageBreakBefore", NS) is not None or any(
            b.get(q("type")) == "page" for b in el.iter(q("br")))

    def style(el):
        st = el.find("w:pPr/w:pStyle", NS) if el.tag == q("p") else None
        return st.get(q("val")) if st is not None else ""

    for i, el in enumerate(kids):
        if style(el) != "Heading1" or breaks(el):
            continue
        # a chapter opener (break, picture, number, "الفصل ...", title) already starts its page
        if style(kids[i - 1]) == "Heading1" or any(breaks(e) for e in kids[max(0, i - 8):i]):
            continue
        ppr = el.find("w:pPr", NS)
        pos = max([k + 1 for k, c in enumerate(ppr) if c.tag in (q("pStyle"), q("keepNext"), q("keepLines"))] + [0])
        ppr.insert(pos, etree.Element(q("pageBreakBefore")))
        changed["h1_break"] = changed.get("h1_break", 0) + 1
    # an empty line just before a page break can spill onto a page of its own (after the table of
    # "تعريف بالحدث" it made a blank page); drop such lines
    kids = list(body)
    dropped = 0
    for el, nxt in zip(kids, kids[1:]):
        if (el.tag == q("p") and nxt.tag == q("p") and nxt.find("w:pPr/w:pageBreakBefore", NS) is not None
                and not breaks(el) and not "".join(t.text or "" for t in el.iter(q("t"))).strip()
                and not any(e.tag in (q("drawing"), q("pict"), q("object"), q("sectPr"), q("fldChar"))
                            for e in el.iter())):
            ppr = nxt.find("w:pPr", NS)
            at = list(nxt).index(ppr) + 1 if ppr is not None else 0
            for bm in el.findall("w:bookmarkStart", NS) + el.findall("w:bookmarkEnd", NS):
                nxt.insert(at, bm)
                at += 1
            body.remove(el)
            dropped += 1
    changed["empty_before_break"] = dropped
    # a page break alone on its own line makes a blank page whenever that line falls just past the end of
    # a full page (it did after the table of "تعريف بالحدث"); the next paragraph gets "page break before"
    # instead
    kids = list(body)
    moved = 0
    for el, nxt in zip(kids, kids[1:]):
        if (el.tag == q("p") and nxt.tag == q("p") and el.find("w:pPr/w:pageBreakBefore", NS) is None
                and not "".join(t.text or "" for t in el.iter(q("t"))).strip()
                and [b.get(q("type")) for b in el.iter(q("br"))] == ["page"]
                and not any(e.tag in (q("drawing"), q("pict"), q("object"), q("sectPr"), q("fldChar"))
                            for e in el.iter())):
            ppr = nxt.find("w:pPr", NS)
            if ppr is None:
                ppr = etree.Element(q("pPr"))
                nxt.insert(0, ppr)
            if ppr.find("w:pageBreakBefore", NS) is None:
                pos = max([k + 1 for k, c in enumerate(ppr) if c.tag in (q("pStyle"), q("keepNext"), q("keepLines"))]
                          + [0])
                ppr.insert(pos, etree.Element(q("pageBreakBefore")))
            at = list(nxt).index(ppr) + 1
            for bm in el.findall("w:bookmarkStart", NS) + el.findall("w:bookmarkEnd", NS):
                nxt.insert(at, bm)
                at += 1
            body.remove(el)
            moved += 1
    changed["break_lines"] = moved
    # the author's introduction ran two lines onto a page of its own (the signature); half the space
    # between its paragraphs and a line pitch of 16.3 pt instead of 17 keep it on its two pages, as in
    # the Word layout
    kids = list(body)
    start = next((i for i, el in enumerate(kids) if "".join(t.text or "" for t in el.iter(q("t"))).strip() == "مقدمة"), None)
    if start is not None:
        for el in kids[start + 1:]:
            txt = "".join(t.text or "" for t in el.iter(q("t"))).strip()
            sp = el.find("w:pPr/w:spacing", NS)
            if sp is not None and sp.get(q("after")) == "112":
                sp.set(q("after"), "56")
                changed["intro"] = changed.get("intro", 0) + 1
            if sp is not None and sp.get(q("line")) == "340" and sp.get(q("lineRule")) == "exact":
                sp.set(q("line"), "326")
            if sp is not None and txt == "أسامة فتحي إمام":
                sp.set(q("before"), "84")
            if txt.startswith("ديسمبر"):
                break
    # runs of empty heading lines (a dozen or so before appendices C and D) were there to push the next
    # heading to a new page; make that a page break and carry their bookmark over to the heading itself
    kids = list(body)
    run, fixed = [], 0
    for el in kids:
        st = el.find("w:pPr/w:pStyle", NS) if el.tag == q("p") else None
        empty = (st is not None and st.get(q("val"), "").startswith("Heading")
                 and not "".join(t.text or "" for t in el.iter(q("t"))).strip()
                 and not any(e.tag in (q("drawing"), q("br"), q("sectPr")) for e in el.iter()))
        if empty:
            run.append(el)
            continue
        if len(run) >= 3 and el.tag == q("p") and "".join(t.text or "" for t in el.iter(q("t"))).strip():
            ppr = el.find("w:pPr", NS)
            if ppr is not None and ppr.find("w:pageBreakBefore", NS) is None:
                pb = etree.Element(q("pageBreakBefore"))      # schema order: after pStyle/keepNext/keepLines
                pos = max([i + 1 for i, c in enumerate(ppr) if c.tag in (q("pStyle"), q("keepNext"), q("keepLines"))]
                          + [0])
                ppr.insert(pos, pb)
            at = 1 if ppr is not None else 0
            for e in run:
                for bm in e.findall("w:bookmarkStart", NS) + e.findall("w:bookmarkEnd", NS):
                    el.insert(at, bm)
                    at += 1
                body.remove(e)
            fixed += 1
        run = []
    changed["empty_heading_runs"] = fixed
    print("sizes/pitch:", changed)
    from latin_runs import fix, isolate
    print("latin terms: merged", fix(root)[1], "isolated", isolate(root))
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


def replace_figures(files, figmap):
    doc = files["word/document.xml"].decode()
    rels = files["word/_rels/document.xml.rels"].decode()
    rid_of = {}
    for m in re.finditer(r"<Relationship [^>]*>", rels):
        tag = m.group(0)
        i, t = re.search(r'Id="([^"]+)"', tag), re.search(r'Target="([^"]+)"', tag)
        if i and t:
            rid_of.setdefault("word/" + t.group(1), []).append(i.group(1))
    n = 0
    ppi = float(os.environ.get("PRINT_PPI", "300"))
    for media, new in figmap.items():
        im = Image.open(new)
        im.load()
        # widest size the picture is shown at, in inches: no more pixels than PRINT_PPI needs there
        # (the redrawn figures come out at about 440 ppi; 300 is the offset-print standard and keeps the
        # book, with the upscaled Flow pictures left as they are, under 100 MB)
        shown = [int(c) / 914400 for rid in rid_of.get(media, []) for c in re.findall(
            r'<w:drawing>(?:(?!</w:drawing>).)*?<wp:extent cx="(\d+)"(?:(?!</w:drawing>).)*?r:embed="%s"' % rid, doc, re.S)]
        if shown and ppi > 0 and im.width > max(shown) * ppi * 1.03:
            w = int(round(max(shown) * ppi))
            im = im.convert("RGB").resize((w, int(round(im.height * w / im.width))), Image.LANCZOS)
        buf = io.BytesIO()
        if media.lower().endswith((".jpg", ".jpeg")):
            im.convert("RGB").save(buf, "JPEG", quality=93, subsampling=0, dpi=(300, 300))
        else:
            im.save(buf, "PNG", optimize=True)
        files[media] = buf.getvalue()
        ratio = im.height / im.width
        for rid in rid_of.get(media, []):
            def fix(m):
                blk = m.group(0)
                cx = int(re.search(r'<wp:extent cx="(\d+)"', blk).group(1))
                cy = int(round(cx * ratio))
                blk = re.sub(r'(<wp:extent cx="\d+" cy=")\d+(")', rf"\g<1>{cy}\2", blk)
                blk = re.sub(r'(<a:ext cx="\d+" cy=")\d+(")', rf"\g<1>{cy}\2", blk)
                return blk
            doc, k = re.subn(r"<w:drawing>(?:(?!</w:drawing>).)*?r:embed=\"%s\"(?:(?!</w:drawing>).)*?</w:drawing>" % rid,
                             fix, doc, flags=re.S)
            n += k
    files["word/document.xml"] = doc.encode()
    print("figures replaced:", len(figmap), "drawings updated:", n)


def enlarge(files, widths):
    """Show the pictures named in `widths` (media file name -> width in mm) at that width, same ratio:
    pictures with small lettering that were set narrower than the text block."""
    doc = files["word/document.xml"].decode()
    rels = files["word/_rels/document.xml.rels"].decode()
    n = 0
    for m in re.finditer(r"<Relationship [^>]*>", rels):
        tag = m.group(0)
        i, t = re.search(r'Id="([^"]+)"', tag), re.search(r'Target="([^"]+)"', tag)
        if not (i and t) or os.path.basename(t.group(1)) not in widths:
            continue
        cxn = int(round(widths[os.path.basename(t.group(1))] * 36000))
        def fix(mm):
            blk = mm.group(0)
            cx, cy = map(int, re.search(r'<wp:extent cx="(\d+)" cy="(\d+)"', blk).groups())
            cyn = int(round(cy * cxn / cx))
            blk = re.sub(r'(<wp:extent cx=")\d+(" cy=")\d+(")', rf"\g<1>{cxn}\g<2>{cyn}\3", blk)
            blk = re.sub(r'(<a:ext cx=")\d+(" cy=")\d+(")', rf"\g<1>{cxn}\g<2>{cyn}\3", blk)
            return blk
        doc, k = re.subn(r"<w:drawing>(?:(?!</w:drawing>).)*?r:embed=\"%s\"(?:(?!</w:drawing>).)*?</w:drawing>"
                         % i.group(1), fix, doc, flags=re.S)
        n += k
    files["word/document.xml"] = doc.encode()
    print("pictures enlarged:", n)


def embed_fonts(files):
    ft = files["word/fontTable.xml"].decode()
    rels = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">']
    n = 0
    for fam, (reg, bold) in EMBED.items():
        ft = re.sub(rf'<w:font w:name="{re.escape(fam)}">.*?</w:font>', "", ft, flags=re.S)
        emb = ""
        for kind, fn in (("embedRegular", reg), ("embedBold", bold)):
            n += 1
            guid = "{" + str(uuid.uuid4()).upper() + "}"
            src = os.path.join(FONTS, "print", fn) if os.path.exists(os.path.join(FONTS, "print", fn)) else os.path.join(FONTS, fn)
            files[f"word/fonts/font{n}.odttf"] = obfuscate(open(src, "rb").read(), guid)
            rels.append(f'<Relationship Id="rIdF{n}" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
                        f'relationships/font" Target="fonts/font{n}.odttf"/>')
            emb += f'<w:{kind} r:id="rIdF{n}" w:fontKey="{guid}"/>'
        ft = ft.replace("</w:fonts>", f'<w:font w:name="{fam}"><w:charset w:val="B2"/><w:family w:val="auto"/>'
                                      f'<w:pitch w:val="variable"/>{emb}</w:font></w:fonts>')
    rels.append("</Relationships>")
    if 'xmlns:r=' not in ft[:600]:
        ft = ft.replace("<w:fonts ", '<w:fonts xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" ', 1)
    files["word/fontTable.xml"] = ft.encode()
    files["word/_rels/fontTable.xml.rels"] = "".join(rels).encode()
    ct = files["[Content_Types].xml"].decode()
    if 'Extension="odttf"' not in ct:
        ct = ct.replace("<Default ", '<Default Extension="odttf" ContentType="application/'
                                     'vnd.openxmlformats-officedocument.obfuscatedFont"/><Default ', 1)
    files["[Content_Types].xml"] = ct.encode()
    se = files["word/settings.xml"].decode()
    if "<w:embedTrueTypeFonts" not in se:
        se = re.sub(r"(<w:settings[^>]*>)", r"\1<w:embedTrueTypeFonts/>", se, count=1)
    if "<w:doNotAutoCompressPictures" not in se:
        se = re.sub(r"(<w:settings[^>]*>)", r"\1<w:doNotAutoCompressPictures/>", se, count=1)
    files["word/settings.xml"] = se.encode()


def main(src, out, figmap=None):
    zin = zipfile.ZipFile(src)
    infos = {i.filename: i for i in zin.infolist()}
    files = {n: zin.read(n) for n in infos}
    ssz = style_sizes(files["word/styles.xml"])
    for name in list(files):
        if re.match(r"word/(document|styles|header\d*|footer\d*|numbering|footnotes|endnotes)\.xml$", name):
            files[name] = map_cs(files[name].decode()).encode()
    st = files["word/styles.xml"].decode()
    st = re.sub(r'(<w:rPrDefault><w:rPr><w:rFonts [^>]*?w:cs=")[^"]*(")', rf"\g<1>{NASKH}\2", st)
    st = re.sub(r'(<w:rPrDefault><w:rPr><w:rFonts [^>]*?w:ascii=")[^"]*(")', r"\g<1>Times New Roman\2", st)
    st = re.sub(r'(<w:rPrDefault><w:rPr><w:rFonts [^>]*?w:hAnsi=")[^"]*(")', r"\g<1>Times New Roman\2", st)
    v = str(int(round(BODY_PT * 2)))
    st = re.sub(r'(<w:rPrDefault>.*?<w:sz w:val=")\d+(")', rf"\g<1>{v}\2", st, count=1, flags=re.S)
    st = re.sub(r'(<w:rPrDefault>.*?<w:szCs w:val=")\d+(")', rf"\g<1>{v}\2", st, count=1, flags=re.S)
    def head_font(m):
        blk = m.group(0)
        return re.sub(r'(<w:rFonts [^>]*?w:cs=")[^"]*(")', rf"\g<1>{SANS}\2", blk)
    st = re.sub(r'<w:style [^>]*w:styleId="(?:Heading1|Heading2|Heading3|Title)".*?</w:style>', head_font, st, flags=re.S)
    files["word/styles.xml"] = st.encode()
    th = files["word/theme/theme1.xml"].decode()
    th = th.replace('<a:cs typeface=""/>', f'<a:cs typeface="{NASKH}"/>')
    th = re.sub(r'<a:latin typeface="Aptos[^"]*"', '<a:latin typeface="Arial"', th)
    th = re.sub(r'script="Arab" typeface="[^"]*"', f'script="Arab" typeface="{NASKH}"', th)
    files["word/theme/theme1.xml"] = th.encode()
    files["word/document.xml"] = fix_document(files["word/document.xml"], ssz)
    if os.environ.get("ENLARGE"):                  # json: media name -> width in mm (before the figures are
        enlarge(files, json.load(open(os.environ["ENLARGE"])))   # sized for print at their shown width)
    if figmap:
        replace_figures(files, json.load(open(figmap)))
    embed_fonts(files)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            if name.startswith("word/media/"):
                z.writestr(infos.get(name, name), data, compress_type=zipfile.ZIP_STORED)
            elif name in infos:
                z.writestr(infos[name], data)
            else:
                z.writestr(name, data)
    print("saved", out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
