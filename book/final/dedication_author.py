"""Add the dedication page (before the contents) and an «عن المؤلف» page (last page of the book).

python3 dedication_author.py <in.docx> <out.docx> [master]

"master": the author's own Word master (static contents table in Eastern digits, Arial titles):
every contents page number is raised by one (the dedication page) and a row for «عن المؤلف»
is added with the page given as the 4th argument.
"""
import re
import shutil
import sys
import zipfile

src, dst = sys.argv[1], sys.argv[2]

DEDICATION = [
    "إلى هالة الشمس،",
    "التي تظهر مرات قليلة، فنرى ما لا يُرى،",
    "وإلى هالة القمر،",
    "التي تلمع في ليالي الشتاء،",
    "",
    "إلى إيلين",
    "أُهدي هذا الكتاب",
]

AUTHOR = "أسامة فتحي إمام"
ABOUT = [
    "رئيس مجلس إدارة الجمعية المصرية لعلوم الفلك.",
    "عضو الاتحاد العربي لعلوم الفضاء والفلك.",
    "عضو الاتحاد الفلكي الدولي.",
    "ممثل الجمعية الدولية للسماء المظلمة.",
    "محاضر ومدرب، وباحث في تاريخ الفلك، وخبير في التصوير الفلكي.",
    "متخصص في الفلك العربي، وحاصل على درجة الماجستير في تاريخ الفلك عام ٢٠١٥.",
    "هاوي فلك منذ أكثر من عشرين عامًا.",
    "له أبحاث عديدة عن الآلات الفلكية والأسطرلابات في الحضارة العربية الإسلامية.",
    "شارك في كثير من رسائل الدكتوراه والماجستير المتعلقة بالعمارة وتاريخ الفلك، وفي بعض الأبحاث المتصلة بها.",
    "شارك في كثير من المؤتمرات المعنية بالفلك وتاريخه.",
]

NAVY, ORANGE, GREY = "0D366B", "E88A2C", "6B6A65"
MASTER = len(sys.argv) > 3 and sys.argv[3] == "master"
SANS = '<w:rFonts w:ascii="Arial" w:eastAsia="Arial" w:hAnsi="Arial" w:cs="%s"/>' % ("Arial" if MASTER else "Noto Sans Arabic")


def run(text, sz, color=None, bold=False, sans=False):
    rpr = (SANS if sans else "") + ("<w:b/><w:bCs/>" if bold else "") + \
          (f'<w:color w:val="{color}"/>' if color else "") + f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/><w:rtl/>'
    return f'<w:r><w:rPr>{rpr}</w:rPr><w:t xml:space="preserve">{text}</w:t></w:r>'


def p(ppr, runs):
    return f'<w:p><w:pPr>{ppr}</w:pPr>{runs}</w:p>'


ded = [p('<w:pageBreakBefore/><w:spacing w:before="0" w:after="0"/><w:jc w:val="center"/>',
         "")]          # empty first line: space before is dropped at a page top
ded.append(p('<w:spacing w:before="2200" w:after="300"/><w:jc w:val="center"/>', run("إهداء", 30, ORANGE, True, True)))
ded.append(p('<w:spacing w:after="0" w:line="240" w:lineRule="auto"/><w:jc w:val="center"/>',
             run("❖", 24, ORANGE)))
for i, ln in enumerate(DEDICATION):
    last = i >= len(DEDICATION) - 2
    ded.append(p(f'<w:spacing w:before="{240 if i == 0 else 0}" w:after="0" w:line="400" w:lineRule="auto"/>'
                 '<w:jc w:val="center"/>', run(ln, 30 if last else 28, NAVY, last) if ln else ""))

about = []
x = zipfile.ZipFile(src).read("word/document.xml").decode("utf8")
h1 = re.search(r'<w:pPr>(<w:pStyle w:val="Heading1"/>(?:(?!</w:pPr>).)*)</w:pPr>'
               r'(?:(?!</w:p>).)*?<w:t>مقدمة</w:t>', x, re.S).group(1)
if '<w:pageBreakBefore/>' not in h1:
    if '<w:keepNext/>' in h1:
        h1 = h1.replace('<w:keepNext/>', '<w:keepNext/><w:pageBreakBefore/>', 1)
    else:
        h1 = h1.replace('<w:pStyle w:val="Heading1"/>', '<w:pStyle w:val="Heading1"/><w:pageBreakBefore/>', 1)
about.append(p(h1, run("عن المؤلف", 48)))
about.append(p('<w:spacing w:before="120" w:after="300"/><w:jc w:val="center"/>',
               run(AUTHOR, 32, ORANGE, True, True)))
for ln in ABOUT:
    about.append(p('<w:spacing w:after="120" w:line="320" w:lineRule="auto"/>'
                   '<w:jc w:val="both"/>', run("◆\u00a0\u00a0", 18, ORANGE) + run(ln, 24)))

if MASTER:                                   # static contents table: shift pages, add the new row
    EAST = "٠١٢٣٤٥٦٧٨٩"
    ci = x.find('>المحتويات<')
    t0, t1 = x.find('<w:tbl>', ci), x.find('</w:tbl>', ci)
    tbl = x[t0:t1]

    def bump(row):
        cells = re.findall(r'<w:tc>.*?</w:tc>', row, re.S)
        last = cells[-1]
        num = ''.join(re.findall(r'<w:t[^>]*>([^<]*)', last)).strip()
        val = int(num.translate(str.maketrans(EAST, "0123456789"))) + 1
        new = re.sub(r'(<w:t[^>]*>)[^<]*(</w:t>)', lambda m: m.group(1) + str(val).translate(
            str.maketrans("0123456789", EAST)) + m.group(2), last, count=1)
        return row.replace(last, new)
    rows = re.findall(r'<w:tr[ >].*?</w:tr>', tbl, re.S)
    new_rows = [bump(r) for r in rows]
    extra = re.sub(r'(<w:tc>.*?<w:t[^>]*>)[^<]*(</w:t>)', r'\1عن المؤلف\2', rows[-1], count=1, flags=re.S)
    extra = re.sub(r'w14:paraId="[^"]*" ', '', extra)
    cells = re.findall(r'<w:tc>.*?</w:tc>', extra, re.S)
    extra = extra.replace(cells[-1], re.sub(r'(<w:t[^>]*>)[^<]*(</w:t>)', lambda m: m.group(1) + sys.argv[4].translate(
        str.maketrans("0123456789", EAST)) + m.group(2), cells[-1], count=1))
    for a, b in zip(rows, new_rows):
        tbl = tbl.replace(a, b, 1)
    tbl += extra
    x = x[:t0] + tbl + x[t1:]

i = x.find('>المحتويات<')
j = x.rfind('<w:p ', 0, i)
cp = x[j:i]                                   # the contents title must open its own page after the dedication
if '<w:pageBreakBefore/>' not in cp:
    x = x[:j] + cp.replace('<w:pPr>', '<w:pPr><w:pageBreakBefore/>', 1) + x[i:]
    i = x.find('>المحتويات<')
x = x[:j] + "".join(ded) + x[j:]
k = x.rfind('<w:sectPr')
x = x[:k] + "".join(about) + x[k:]

zin = zipfile.ZipFile(src)
zout = zipfile.ZipFile(dst + ".tmp", "w", zipfile.ZIP_DEFLATED)
for it in zin.infolist():
    data = zin.read(it.filename)
    if it.filename == "word/document.xml":
        data = x.encode("utf8")
    zout.writestr(it, data)
zout.close()
shutil.move(dst + ".tmp", dst)
