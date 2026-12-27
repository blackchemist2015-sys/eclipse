"""Inner title page (page 1, recto) and imprint page (page 2, verso) at the front of the master.

python3 title_imprint.py <in.docx> <out.docx> [pages]

Replaces whatever precedes «ملاحظات حول هذا الكتاب» (the old cover-image section and blank page)
with one section holding the two pages, without running head or page number; numbering of the
rest of the book continues from page 3. Publisher, printer, deposit number and ISBN are left as
dotted blanks to be filled in when the publisher assigns them.
"""
import re
import shutil
import sys
import zipfile

src, dst = sys.argv[1], sys.argv[2]
PAGES = sys.argv[3] if len(sys.argv) > 3 else "٢٤٠"          # "-": leave pages and trim size blank (author's A4 master)
EAST = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
PAGES = PAGES.translate(EAST)

NAVY, ORANGE, GREY, GOLD = "0D366B", "E88A2C", "6B6A65", "B8862B"
SANS = '<w:rFonts w:ascii="Arial" w:eastAsia="Arial" w:hAnsi="Arial" w:cs="Arial"/>'
DOTS = "…………………………………"


def run(text, sz, color=None, bold=False, sans=False):
    rpr = (SANS if sans else "") + ("<w:b/><w:bCs/>" if bold else "") + \
          (f'<w:color w:val="{color}"/>' if color else "") + f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/><w:rtl/>'
    return f'<w:r><w:rPr>{rpr}</w:rPr><w:t xml:space="preserve">{text}</w:t></w:r>'


def p(runs, before=0, after=0, jc="center", line=None, extra=""):
    ln = f' w:line="{line}" w:lineRule="auto"' if line else ""
    return (f'<w:p><w:pPr>{extra}<w:spacing w:before="{before}" w:after="{after}"{ln}/>'
            f'<w:jc w:val="{jc}"/></w:pPr>{runs}</w:p>')


RULE = '<w:pBdr><w:bottom w:val="single" w:sz="8" w:space="1" w:color="E88A2C"/></w:pBdr>'

title = [
    p("", 0, 0),                                       # space before is dropped at a page top
    p(run("كسوف القرن", 80, NAVY, True, True), 900, 60, line=240),
    p(run("دليل علمي مصوَّر بالخرائط لكسوف ٢ أغسطس ٢٠٢٧", 30, GREY, False, True), 0, 360),
    p(run("❖", 28, ORANGE), 0, 400),
    p(run("تأليف", 22, GREY, False, True), 0, 60),
    p(run("أسامة فتحي إمام", 40, NAVY, True, True), 0, 400),
    p(run("تصدير", 22, GREY, False, True), 0, 60),
    p(run("أ. د. حميد مجول النعيمي", 30, NAVY, True, True), 0, 40),
    p(run("رئيس الاتحاد العربي لعلوم الفضاء والفلك", 22, GREY, False, True), 0, 800),
    p(run("الطبعة الأولى", 22, ORANGE, True, True), 0, 0),
    p(run("٢٠٢٧م", 22, GREY, False, True), 0, 0),
]

FS = 19                                                 # 9.5 pt
imprint = [p("", 0, 0, extra="<w:pageBreakBefore/>")]
imprint += [
    p(run("كسوف القرن", 26, NAVY, True, True), 1400, 0, "right"),
    p(run("دليل علمي مصوَّر بالخرائط لكسوف ٢ أغسطس ٢٠٢٧", FS, GREY), 0, 160, "right", extra=RULE),
]
rows = [
    ("تأليف", "أسامة فتحي إمام"),
    ("تصدير", "أ. د. حميد مجول النعيمي"),
    ("الطبعة", "الأولى ٢٠٢٧م"),
    ("عدد الصفحات", f"{PAGES} صفحة، بالألوان" if PAGES != "-" else DOTS),
    ("المقاس", "١٥ × ٢٢ سم" if PAGES != "-" else DOTS),
    ("رقم الإيداع بدار الكتب المصرية", DOTS),
    ("الترقيم الدولي (ISBN)", DOTS),
    ("الناشر", DOTS),
    ("الطباعة", DOTS),
]
for k, v in rows:
    imprint.append(p(run(k + ": ", FS, NAVY, True) + run(v, FS), 0, 40, "right", line=280))
imprint += [
    p(run("© جميع حقوق الطبع والنشر محفوظة للمؤلف", FS, NAVY, True), 240, 60, "right", extra=RULE.replace(
        "w:bottom", "w:top")),
    p(run("لا يجوز نشر أي جزء من هذا الكتاب أو اختزانه أو نقله أو نسخه بأي وسيلة إلكترونية أو آلية، "
          "بالتصوير أو التسجيل أو غير ذلك، إلا بإذن كتابي مسبق من المؤلف. ويُستثنى من ذلك الاقتباس "
          "القصير لأغراض المراجعة والبحث العلمي مع ذكر المصدر.", 17), 0, 80, "both", line=280),
    p(run("الخرائط والجداول والرسوم البيانية من حساب المؤلف وإعداده، وحقوق الصور المقتبسة محفوظة "
          "لأصحابها كما هو مبيَّن في قائمة المصادر.", 17), 0, 0, "both", line=280),
]

zin = zipfile.ZipFile(src)
x = zin.read("word/document.xml").decode("utf8")
b = x.index("<w:body>") + len("<w:body>")
n = x.index(">ملاحظات حول هذا الكتاب<")
n = x.rfind("<w:p ", 0, n)
# the section properties of the first real section, without running head/foot, for the new front section
sect = re.search(r"<w:sectPr [^>]*w:rsidSect[^>]*>.*?</w:sectPr>", x[n:], re.S).group(0)
sect = re.sub(r"<w:(header|footer)Reference [^>]*/>", "", sect)
sect = re.sub(r"<w:pgNumType [^>]*/>", "", sect)
front = "".join(title) + "".join(imprint)
front = front[:-len("</w:p>")]                          # close the last imprint paragraph with the section break
last_ppr_end = front.rfind("</w:pPr>")
front = front[:last_ppr_end] + sect + front[last_ppr_end:] + "</w:p>"
x = x[:b] + front + x[n:]

zout = zipfile.ZipFile(dst + ".tmp", "w", zipfile.ZIP_DEFLATED)
for it in zin.infolist():
    data = zin.read(it.filename)
    if it.filename == "word/document.xml":
        data = x.encode("utf8")
    zout.writestr(it, data)
zout.close()
shutil.move(dst + ".tmp", dst)
