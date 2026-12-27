"""Body type 12 pt (was 13) and one tidy style for every chapter opening.

python3 chapter_style.py <in.docx> <out.docx>

Chapter opener, top to bottom: picture → chapter number (orange, 40 pt) → «الفصل …» (grey, 12 pt)
→ title (Heading 1, navy, centred, orange rule) → summary box. Gaps are tightened so the opener
and its summary stay on one page. Front-matter Heading 1 titles (تصدير، مقدمة …) get the same
centred title with the orange rule, so all first-level titles look alike.
"""
import re
import shutil
import sys
import zipfile

src, dst = sys.argv[1], sys.argv[2]
RULE = '<w:pBdr><w:bottom w:val="single" w:sz="18" w:space="10" w:color="E88A2C"/></w:pBdr>'


def set_spacing(ppr, spacing):
    ppr = re.sub(r'<w:spacing [^>]*/>', '', ppr)
    # w:spacing comes after pBdr/shd/tabs and before ind/jc in the schema order
    m = re.search(r'<w:(ind|contextualSpacing|jc|textDirection|outlineLvl|rPr)[ />]', ppr)
    i = m.start() if m else ppr.index('</w:pPr>')
    return ppr[:i] + spacing + ppr[i:]


ORDER = ("pStyle keepNext keepLines pageBreakBefore framePr widowControl numPr suppressLineNumbers pBdr shd "
         "tabs suppressAutoHyphens kinsoku wordWrap overflowPunct topLinePunct autoSpaceDE autoSpaceDN bidi "
         "adjustRightInd snapToGrid spacing ind contextualSpacing mirrorIndents suppressOverlap jc textDirection "
         "textAlignment textboxTightWrap outlineLvl divId cnfStyle rPr sectPr pPrChange").split()


def reorder(ppr):
    """Put the children of w:pPr back in schema order (Word rejects out-of-order properties)."""
    inner = ppr[len('<w:pPr>'):-len('</w:pPr>')]
    kids, i = [], 0
    while i < len(inner):
        m = re.match(r'<w:(\w+)', inner[i:])
        name = m.group(1)
        j = inner.index('>', i)
        if inner[j - 1] == '/':
            end = j + 1
        else:
            end = inner.index(f'</w:{name}>', i) + len(f'</w:{name}>')
        kids.append((name, inner[i:end]))
        i = end
    kids.sort(key=lambda k: ORDER.index(k[0]) if k[0] in ORDER else len(ORDER))
    return '<w:pPr>' + ''.join(k for _, k in kids) + '</w:pPr>'


def para(p):
    text = ''.join(re.findall(r'<w:t[^>]*>([^<]*)', p)).strip()
    m = re.search(r'<w:pPr>.*?</w:pPr>', p, re.S)
    if not m:
        return p
    ppr = m.group(0)
    new = ppr
    if 'w:val="96"' in p and len(text) <= 2:                                  # chapter number
        p = p.replace('w:val="96"', 'w:val="80"')
        new = set_spacing(ppr, '<w:spacing w:before="200" w:after="0" w:line="240" w:lineRule="auto"/>')
        new = new.replace('</w:pPr>', '<w:keepNext/></w:pPr>') if '<w:keepNext/>' not in new else new
    elif re.fullmatch(r'الفصل [^ ]+( [^ ]+)?', text) and len(text) < 25 and '<w:pStyle' not in ppr:
        new = set_spacing(ppr, '<w:spacing w:before="0" w:after="60" w:line="240" w:lineRule="auto"/>')
        new = new.replace('</w:pPr>', '<w:keepNext/></w:pPr>') if '<w:keepNext/>' not in new else new
    elif '<w:pStyle w:val="Heading1"/>' in ppr:
        if '<w:pBdr>' not in new:
            new = new.replace('<w:pStyle w:val="Heading1"/>', '<w:pStyle w:val="Heading1"/>' + RULE)
        new = set_spacing(new, '<w:spacing w:before="0" w:after="200" w:line="300" w:lineRule="auto"/>')
        new = re.sub(r'<w:jc w:val="[^"]+"/>', '', new)
        new = new.replace('</w:pPr>', '<w:jc w:val="center"/></w:pPr>')
        if '<w:keepNext/>' not in new:
            new = new.replace('</w:pPr>', '<w:keepNext/></w:pPr>')
    elif '<w:drawing>' in p and '<w:pageBreakBefore/>' in ppr:                  # chapter picture
        new = set_spacing(ppr, '<w:spacing w:after="80"/>')
        if '<w:keepNext/>' not in new:
            new = new.replace('</w:pPr>', '<w:keepNext/></w:pPr>')
    if new != ppr:
        p = p.replace(ppr, reorder(new), 1)
    return p


def body(xml):
    return re.sub(r'<w:p[ >].*?</w:p>', lambda m: para(m.group(0)), xml, flags=re.S)


def styles(xml):
    d = re.search(r'<w:docDefaults>.*?</w:docDefaults>', xml, re.S).group(0)
    d2 = d.replace('<w:sz w:val="26"/>', '<w:sz w:val="24"/>').replace('<w:szCs w:val="26"/>', '<w:szCs w:val="24"/>')
    return xml.replace(d, d2)


zin = zipfile.ZipFile(src)
zout = zipfile.ZipFile(dst + ".tmp", "w", zipfile.ZIP_DEFLATED)
for it in zin.infolist():
    data = zin.read(it.filename)
    if it.filename == "word/document.xml":
        x = data.decode("utf8")
        x = re.sub(r'(<w:(?:sz|szCs) w:val=)"26"', r'\1"24"', x)          # body runs that set 13 pt explicitly
        data = body(x).encode("utf8")
    elif it.filename == "word/styles.xml":
        data = styles(data.decode("utf8")).encode("utf8")
    zout.writestr(it, data)
zout.close()
shutil.move(dst + ".tmp", dst)
