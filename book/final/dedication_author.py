"""Add the dedication page (before the contents) and an «عن المؤلف» page (last page of the book).

python3 dedication_author.py <in.docx> <out.docx>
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
SANS = '<w:rFonts w:ascii="Arial" w:eastAsia="Arial" w:hAnsi="Arial" w:cs="Noto Sans Arabic"/>'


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
    h1 = h1.replace('<w:keepNext/>', '<w:keepNext/><w:pageBreakBefore/>', 1)
about.append(p(h1, run("عن المؤلف", 48)))
about.append(p('<w:spacing w:before="120" w:after="300"/><w:jc w:val="center"/>',
               run(AUTHOR, 32, ORANGE, True, True)))
for ln in ABOUT:
    about.append(p('<w:spacing w:after="120" w:line="320" w:lineRule="auto"/>'
                   '<w:jc w:val="both"/>', run("◆\u00a0\u00a0", 18, ORANGE) + run(ln, 24)))

i = x.find('>المحتويات<')
j = x.rfind('<w:p ', 0, i)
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
