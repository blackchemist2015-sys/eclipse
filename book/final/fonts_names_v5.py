"""Make the Word file and the PDF render identically, and add Latin names of foreign people.

python3 fonts_names_v5.py <in.docx> <out.docx> [names]

"names": only step 2 — the fonts, layout and everything else stay exactly as in the source.

1. Arabic (complex-script) fonts: Simplified Arabic / Times New Roman -> Noto Naskh Arabic,
   Arial -> Noto Sans Arabic (body, headings, captions, headers, footers, theme). The four Noto files
   are embedded in the .docx (obfuscated, as Word does), so Word uses exactly the fonts of the PDF.
2. first mention of each foreign person in the text gets the name in Latin letters: «إدموند هالي (Edmond Halley)»
"""
import copy
import os
import re
import sys
import uuid
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "..", "fonts")
NASKH, SANS = "Noto Naskh Arabic", "Noto Sans Arabic"
EMBED = {NASKH: ("NotoNaskhArabic-Regular.ttf", "NotoNaskhArabic-Bold.ttf"),
         SANS: ("NotoSansArabic-Regular.ttf", "NotoSansArabic-Bold.ttf")}
CS_MAP = {"Simplified Arabic": NASKH, "Times New Roman": NASKH, "Arial": SANS, "Cambria": NASKH,
          "Kohinoor Devanagari": NASKH}
# Latin letters: fonts that exist in Word and have metric twins in LibreOffice (Liberation Sans / Serif)
LAT_MAP = {"Simplified Arabic": "Times New Roman", "Cambria": "Times New Roman", "Kohinoor Devanagari": "Arial",
           "Aptos": "Arial", "Aptos Display": "Arial"}

# (Arabic as written in the book, Latin) — the longest form first; the Latin goes after the first match
NAMES = [
    (["فريد إسبيناك", "إسبيناك"], "Fred Espenak"),
    (["جان مييس", "مييس", "ميوس"], "Jean Meeus"),
    (["مارك ليتمان", "ليتمان"], "Mark Littmann"),
    (["إدموند هالي"], "Edmond Halley"),
    (["أينشتاين"], "Albert Einstein"),
    (["إدنغتون"], "Arthur Eddington"),
    (["دايسون"], "Frank Dyson"),
    (["بيركوفسكي"], "Johann Berkowski"),
    (["طاليس"], "Thales of Miletus"),
    (["هيرودوت"], "Herodotus"),
    (["بطليموس"], "Claudius Ptolemy"),
    (["نيوتن"], "Isaac Newton"),
    (["جانسن"], "Jules Janssen"),
    (["لوكيير"], "Norman Lockyer"),
    (["جيمي وجيل كارتر"], "Jamie & Gill Carter"),
    (["آلان هول"], "Alan Hall"),
    (["سيفاريال"], "Sepharial"),
    (["بِسِل"], "Friedrich Bessel"),
    (["بيلي"], "Francis Baily"),
]

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


# ---------------------------------------------------------------- 1. fonts
def map_cs(xml):
    def rf(m):
        tag = m.group(0)
        cs = re.search(r'w:cs="([^"]*)"', tag)
        if cs and cs.group(1) in CS_MAP:
            tag = tag.replace(cs.group(0), f'w:cs="{CS_MAP[cs.group(1)]}"')
        for a in ("ascii", "hAnsi", "eastAsia"):
            m2 = re.search(rf'w:{a}="([^"]*)"', tag)
            if m2 and m2.group(1) in LAT_MAP:
                tag = tag.replace(m2.group(0), f'w:{a}="{LAT_MAP[m2.group(1)]}"')
        return tag
    return re.sub(r"<w:rFonts [^>]*/>", rf, xml)


def obfuscate(data, guid):
    key = bytes.fromhex(guid.strip("{}").replace("-", ""))[::-1]
    head = bytes(b ^ key[i % 16] for i, b in enumerate(data[:32]))
    return head + data[32:]


# ---------------------------------------------------------------- 2. names
AR = "\u0600-\u06FF"


def add_names(doc_xml):
    import docx  # noqa: F401  (lxml via python-docx not needed here; plain regex on paragraphs)
    return doc_xml


def main(src, out, names_only=False):
    import docx
    d = docx.Document(src)
    body = d.element.body
    started = False
    done = set()
    for p in body.iter(W + "p"):
        txt = "".join(t.text or "" for t in p.iter(W + "t"))
        ps = p.find(W + "pPr/" + W + "pStyle")
        style = ps.get(W + "val") if ps is not None else ""
        if style == "Heading1":
            started = True                                   # skip the cover notes and the contents
        if not started or style.startswith("Heading") or not txt or txt.lstrip().startswith("◆"):
            continue
        for k, (forms, latin) in enumerate(NAMES):
            if k in done:
                continue
            for f in forms:
                m = re.search(rf"(?<![{AR}])و?{re.escape(f)}(?![{AR}])", txt)
                if not m:
                    continue
                after = txt[m.end():m.end() + 4]
                if re.match(r"\s*\(\s*[A-Za-z]", after):
                    done.add(k)
                    break
                if insert_latin(p, m.end(), latin):
                    done.add(k)
                    txt = "".join(t.text or "" for t in p.iter(W + "t"))
                break
    if names_only:
        missing = [NAMES[k][1] for k in range(len(NAMES)) if k not in done]
        if missing:
            print("not found in text:", missing)
        d.save(out)
        print("names added:", len(done), "->", out)
        return
    # a paragraph holding only a page break can fall at the top of a new page and leave a blank page;
    # turn it into «page break before» on the following paragraph
    ORDER = ["pStyle", "keepNext", "keepLines"]
    for p in list(body.iter(W + "p")):
        runs = p.findall(W + "r")
        if (len(runs) != 1 or p.find(W + "pPr/" + W + "sectPr") is not None
                or "".join(t.text or "" for t in p.iter(W + "t"))):
            continue
        kids = [c for c in runs[0] if c.tag != W + "rPr"]
        if len(kids) != 1 or kids[0].tag != W + "br" or kids[0].get(W + "type") != "page":
            continue
        nxt = p.getnext()
        if nxt is None or nxt.tag != W + "p":
            continue
        ppr = nxt.find(W + "pPr")
        if ppr is None:
            ppr = nxt.makeelement(W + "pPr", {})
            nxt.insert(0, ppr)
        if ppr.find(W + "pageBreakBefore") is None:
            pos = 0
            for i, c in enumerate(ppr):
                if c.tag.split("}")[1] in ORDER:
                    pos = i + 1
            ppr.insert(pos, ppr.makeelement(W + "pageBreakBefore", {}))
        p.getparent().remove(p)

    missing = [NAMES[k][1] for k in range(len(NAMES)) if k not in done]
    if missing:
        print("not found in text:", missing)
    d.save(out + ".tmp")

    # fonts: rewrite every part that carries run fonts, embed the Noto files
    zin = zipfile.ZipFile(out + ".tmp")
    files = {i.filename: zin.read(i.filename) for i in zin.infolist()}
    infos = {i.filename: i for i in zin.infolist()}
    for name in list(files):
        if re.match(r"word/(document|styles|header\d*|footer\d*|numbering)\.xml$", name):
            files[name] = map_cs(files[name].decode()).encode()
    st = files["word/styles.xml"].decode()
    st = re.sub(r'(<w:rPrDefault><w:rPr><w:rFonts [^>]*?w:cs=")[^"]*(")', rf"\g<1>{NASKH}\2", st)
    files["word/styles.xml"] = st.encode()
    th = files["word/theme/theme1.xml"].decode()
    th = th.replace('<a:cs typeface=""/>', f'<a:cs typeface="{NASKH}"/>')
    th = re.sub(r'<a:latin typeface="Aptos[^"]*"', '<a:latin typeface="Arial"', th)
    th = re.sub(r'script="Arab" typeface="[^"]*"', f'script="Arab" typeface="{NASKH}"', th)
    files["word/theme/theme1.xml"] = th.encode()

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
            files[f"word/fonts/font{n}.odttf"] = obfuscate(open(os.path.join(FONTS, fn), "rb").read(), guid)
            rels.append(f'<Relationship Id="rIdF{n}" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
                        f'relationships/font" Target="fonts/font{n}.odttf"/>')
            emb += f'<w:{kind} r:id="rIdF{n}" w:fontKey="{guid}"/>'
        ft = ft.replace("</w:fonts>", f'<w:font w:name="{fam}"><w:charset w:val="B2"/><w:family w:val="auto"/>'
                                      f'<w:pitch w:val="variable"/>{emb}</w:font></w:fonts>')
    rels.append("</Relationships>")
    files["word/fontTable.xml"] = ft.encode()
    files["word/_rels/fontTable.xml.rels"] = "".join(rels).encode()
    ctn = "[Content_Types].xml"
    ct = files[ctn].decode()
    if 'Extension="odttf"' not in ct:
        ct = ct.replace("<Default ", '<Default Extension="odttf" ContentType="application/'
                                     'vnd.openxmlformats-officedocument.obfuscatedFont"/><Default ', 1)
    files[ctn] = ct.encode()
    se = files["word/settings.xml"].decode()
    if "<w:embedTrueTypeFonts" not in se:
        se = re.sub(r"(<w:settings[^>]*>)", r"\1<w:embedTrueTypeFonts/>", se, count=1)
    files["word/settings.xml"] = se.encode()

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            if name in infos:
                z.writestr(infos[name], data)
            else:
                z.writestr(name, data)
    os.remove(out + ".tmp")
    print("saved", out)


def insert_latin(p, pos, latin):
    """split the run holding character `pos` of the paragraph text and insert « (Latin)»"""
    ts = list(p.iter(W + "t"))
    acc = 0
    for t in ts:
        s = t.text or ""
        if acc <= pos <= acc + len(s) and (pos < acc + len(s) or t is ts[-1] or pos == acc + len(s)):
            cut = pos - acc
            r = t.getparent()
            if r.tag != W + "r":
                return False
            before, after = s[:cut], s[cut:]
            t.text = before + " ("
            t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
            lat = copy.deepcopy(r)
            for c in list(lat):
                if c.tag not in (W + "rPr",):
                    lat.remove(c)
            rpr = lat.find(W + "rPr")
            if rpr is not None:
                for c in list(rpr):
                    if c.tag in (W + "rtl", W + "cs"):
                        rpr.remove(c)
            lt = lat.makeelement(W + "t", {})
            lt.text = latin
            lt.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
            lat.append(lt)
            tail = copy.deepcopy(r)
            for c in list(tail):
                if c.tag != W + "rPr":
                    tail.remove(c)
            tt = tail.makeelement(W + "t", {})
            tt.text = ")" + after
            tt.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
            tail.append(tt)
            # drop anything in the original run after this <w:t> (it moves to the tail run)
            seen = False
            for c in list(r):
                if c is t:
                    seen = True
                    continue
                if seen:
                    r.remove(c)
                    tail.append(c)
            r.addnext(lat)
            lat.addnext(tail)
            return True
        acc += len(s)
    return False


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], len(sys.argv) > 3 and sys.argv[3] == "names")
