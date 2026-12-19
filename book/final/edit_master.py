"""Apply the final structural/text edits to the user's master docx.

python3 edit.py <in.docx> <out.docx>
"""
import copy
import sys

import docx
from docx.oxml.ns import qn

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
src, out = sys.argv[1], sys.argv[2]
d = docx.Document(src)
body = d.element.body


def add_keep_next(p):
    ppr = p.find(W + "pPr")
    kn = ppr.makeelement(W + "keepNext", {})
    ps = ppr.find(W + "pStyle")
    if ps is not None:
        ps.addnext(kn)
    else:
        ppr.insert(0, kn)


def text(el):
    return "".join(t.text or "" for t in el.iter(W + "t"))


def style(el):
    ps = el.find(W + "pPr/" + W + "pStyle")
    return ps.get(W + "val") if ps is not None else ""


def find_p(pred, start=None):
    els = list(body)
    i0 = els.index(start) + 1 if start is not None else 0
    for el in els[i0:]:
        if el.tag == W + "p" and pred(el):
            return el
    raise KeyError("not found")


# ------------------------------------------------------------------ 1. structural fixes
# 1a. the two orphan Heading 2s at the end of chapter 11 go above their figures
h_eg = find_p(lambda e: style(e) == "Heading2" and text(e).strip() == "خرائط مصر")
h_city = find_p(lambda e: style(e) == "Heading2" and text(e).strip() == "خرائط المدن المصرية")
cap5 = find_p(lambda e: text(e).startswith("شكل ٥-١١"))
cap8 = find_p(lambda e: text(e).startswith("شكل ٨-١١"))
img5, img8 = cap5.getprevious(), cap8.getprevious()
img5.addprevious(h_eg)
img8.addprevious(h_city)

# 1b. duplicated "ملحق" label on the appendix opener
mul = [e for e in body if e.tag == W + "p" and text(e).strip() == "ملحق"]
assert len(mul) == 2, len(mul)
body.remove(mul[1])

# 1c. Heading 1 «الملاحق» must come before «ملحق أ»
h_app = find_p(lambda e: style(e) == "Heading1" and text(e).strip() == "الملاحق")
h_a = find_p(lambda e: style(e) == "Heading2" and text(e).startswith("ملحق أ"))
prev = h_app.getprevious()          # empty spacer paragraph before «الملاحق»
h_a.addprevious(h_app)

# ------------------------------------------------------------------ 2. new front matter
h_intro = find_p(lambda e: style(e) == "Heading1" and text(e).strip() == "مقدمة")
pb_template = h_intro.getprevious()                       # <w:p><w:r><w:br w:type="page"/></w:r></w:p>
assert pb_template.find(".//" + W + "br") is not None
body_template = h_intro.getnext()                         # ordinary body paragraph


def new_par(txt, tmpl=body_template, bold=False, color=None, size=None, center=False, after=None):
    p = copy.deepcopy(tmpl)
    for r in p.findall(W + "r") + p.findall(W + "proofErr"):
        p.remove(r)
    if center:
        ppr = p.find(W + "pPr")
        jc = ppr.find(W + "jc")
        jc.set(W + "val", "center")
    if after is not None:
        sp = p.find(W + "pPr/" + W + "spacing")
        sp.set(W + "after", str(after))
    r = p.makeelement(W + "r", {})
    rpr = r.makeelement(W + "rPr", {})
    if bold:
        rpr.append(rpr.makeelement(W + "b", {}))
        rpr.append(rpr.makeelement(W + "bCs", {}))
    if color:
        rpr.append(rpr.makeelement(W + "color", {W + "val": color}))
    if size:
        rpr.append(rpr.makeelement(W + "sz", {W + "val": str(size)}))
        rpr.append(rpr.makeelement(W + "szCs", {W + "val": str(size)}))
    rpr.append(rpr.makeelement(W + "rtl", {}))
    r.append(rpr)
    t = r.makeelement(W + "t", {})
    t.text = txt
    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    r.append(t)
    p.append(r)
    return p


def new_heading(txt):
    p = copy.deepcopy(h_intro)
    for r in p.findall(W + "r"):
        for t in r.findall(W + "t"):
            t.text = ""
        lr = r.find(W + "lastRenderedPageBreak")
        if lr is not None:
            r.remove(lr)
    p.findall(W + "r")[0].find(W + "t").text = txt
    return p


def pagebreak():
    return copy.deepcopy(pb_template)


new = []
# ---- 2a. foreword placeholder: two full pages
new.append(new_heading("تصدير"))
new.append(new_par("بقلم الأستاذ الدكتور حميد مجول النعيمي", bold=True, color="0D366B", size=26, center=True, after=40))
new.append(new_par("رئيس الاتحاد العربي لعلوم الفلك والفضاء", color="555555", size=22, center=True, after=400))
new.append(new_par("[ يُدرج هنا نص التصدير — الصفحة الأولى ]", color="9A9A9A", center=True))
new.append(pagebreak())
new.append(new_par("[ تتمة نص التصدير — الصفحة الثانية ]", color="9A9A9A", center=True))
new.append(new_par(" ", after=2400))
new.append(new_par("الأستاذ الدكتور حميد مجول النعيمي", bold=True, color="0D366B", size=22, after=40))
new.append(new_par("رئيس الاتحاد العربي لعلوم الفلك والفضاء", color="555555", size=20))
new.append(pagebreak())

# ---- 2b. introduction to the event
INTRO = [
    "في يوم الإثنين ٢ أغسطس ٢٠٢٧ يقع كسوف كلي للشمس من أبرز كسوفات القرن الحادي والعشرين. "
    "يلامس ظل القمر الكامل سطح الأرض أول مرة فوق المحيط الأطلسي في الساعة ١١:٢٥ بتوقيت مصر، ثم يندفع شرقًا "
    "فيعبر مضيق جبل طارق وجنوب إسبانيا وشمال المغرب والجزائر وتونس وليبيا، ويبلغ صعيد مصر قرب الظهيرة. "
    "ثم يعبر البحر الأحمر إلى السعودية واليمن، ويمر فوق الصومال، ويغادر سطح الأرض فوق المحيط الهندي في الساعة ١٤:٤٨، "
    "بعد رحلة تقارب ثلاث ساعات ونصف الساعة، يمر خلالها مسار الكلية بتسع دول.",

    "وتبلغ الكلية أطول مدة لها، ست دقائق وثلاثًا وعشرين ثانية، في الصحراء غرب النيل على بعد نحو ٣٦ كيلومترًا غرب طهطا، "
    "ويصل عرض مسار الكلية إلى نحو ٢٥٩ كيلومترًا. وتجتمع في هذا الكسوف ثلاثة أسباب لطول الكلية: "
    "فالقمر قريب من الحضيض، أي أقرب نقطة في مداره من الأرض، فيبدو قطره أكبر من قطر الشمس بنحو ٨٪؛ "
    "والأرض قريبة من أبعد نقطة في مدارها عن الشمس، فيصغر قرص الشمس قليلًا؛ "
    "والظل يمر قريبًا من النقطة التي تتعامد عليها الشمس، فيكون الراصد أقرب ما يكون إلى القمر، "
    "ويتحرك سطح الأرض بدورانها في اتجاه حركة الظل نفسه، فتقل سرعة الظل بالنسبة إليه ويطول بقاؤه فوقه.",

    "ومصر أوفر الدول حظًا من هذا الكسوف. فمسار الكلية يشمل واحة سيوة، ومدن الصعيد من المنيا وأسيوط "
    "إلى الأقصر وكوم أمبو، وساحل البحر الأحمر من القصير إلى مرسى علم وبرنيس وشلاتين. "
    "وفي الأقصر تبدأ الكلية في الساعة ١٣:٠١:٥٨ وتنتهي في الساعة ١٣:٠٨:١٨، فتدوم ست دقائق وعشرين ثانية، "
    "والشمس على ارتفاع ٨٢ درجة تقريبًا. أما خارج المسار فيبقى الكسوف جزئيًا: "
    "يحجب القمر نحو ٩٤٫٨٪ من قرص الشمس في القاهرة في الساعة ١٢:٥٦، ونحو ٩٩٫٨٪ في أسوان في الساعة ١٣:٠٨. "
    "وهذه النسبة على كبرها لا تُظهر الهالة، ولا يجوز معها النظر إلى الشمس دون نظارة الكسوف.",

    "وهذا أول كسوف كلي تشهده مصر منذ كسوف ٢٩ مارس ٢٠٠٦ الذي مر ظله بالسلوم في أقصى الشمال الغربي، "
    "وهو من سلسلة ساروس ١٣٦، السلسلة نفسها التي أعطت أطول كسوف في القرن العشرين يوم ٢٠ يونيو ١٩٥٥. "
    "ولن يقع بعده كسوف كلي تزيد مدته عليه حتى عام ٢١١٤.",

    "وقد أُعدّ هذا الكتاب ليكون دليلًا علميًا عربيًا لهذا الحدث: يشرح علم الكسوف وتاريخه، "
    "ويقدم مواعيد محسوبة لكل مدينة، وخرائط دقيقة للمسار، وإرشادات للرصد الآمن والتصوير والتجارب العلمية. "
    "والجدول التالي يلخص أهم أرقام الحدث.",
]
new.append(new_heading("تعريف بالحدث: الكسوف الكلي للشمس ٢ أغسطس ٢٠٢٧"))
for s in INTRO:
    new.append(new_par(s))
add_keep_next(new[-1])

FACTS = [
    ("التاريخ", "الإثنين ٢ أغسطس ٢٠٢٧، أواخر شهر صفر ١٤٤٩ هـ"),
    ("نوع الكسوف", "كلي، من سلسلة ساروس ١٣٦"),
    ("بداية الظل الكامل على الأرض", "١١:٢٥ بتوقيت مصر، فوق المحيط الأطلسي"),
    ("نهاية الظل الكامل على الأرض", "١٤:٤٨ بتوقيت مصر، فوق المحيط الهندي"),
    ("أطول مدة للكلية", "٦ دقائق و٢٣ ثانية، غرب طهطا (٢٦٫٨١° ش، ٣١٫١٥° ق) الساعة ١٣:٠٠"),
    ("لحظة أعظم كسوف", "١٣:٠٦:٣٤ بتوقيت مصر، نحو ٦٠ كم شرق الأقصر"),
    ("أقصى عرض لمسار الكلية", "نحو ٢٥٩ كيلومترًا"),
    ("نسبة قطر القمر إلى قطر الشمس", "١٫٠٧٩"),
    ("معامل غاما (γ)", "٠٫١٤٢٢"),
    ("دول مسار الكلية", "إسبانيا، المغرب، الجزائر، تونس، ليبيا، مصر، السعودية، اليمن، الصومال (ومعها جبل طارق)"),
    ("الأقصر", "الكلية ١٣:٠١:٥٨ – ١٣:٠٨:١٨ (٦ د ٢٠ ث)، وارتفاع الشمس ٨٢°"),
    ("القاهرة", "كسوف جزئي، الذروة ١٢:٥٦ واحتجاب ٩٤٫٨٪"),
]

toc_tbl = [e for e in body if e.tag == W + "tbl"][0]


def facts_table():
    t = copy.deepcopy(toc_tbl)
    rows = t.findall(W + "tr")
    tmpl = rows[0]
    for r in rows:
        t.remove(r)
    grid = t.find(W + "tblGrid").findall(W + "gridCol")
    grid[0].set(W + "w", "3400")
    grid[1].set(W + "w", "6012")
    for k, (a, b) in enumerate(FACTS):
        r = copy.deepcopy(tmpl)
        tcs = r.findall(W + "tc")
        for tc, txt, wdt, bold in ((tcs[0], a, 3400, True), (tcs[1], b, 6012, False)):
            tc.find(W + "tcPr/" + W + "tcW").set(W + "w", str(wdt))
            tcpr = tc.find(W + "tcPr")
            shd = tcpr.makeelement(W + "shd", {W + "val": "clear", W + "color": "auto",
                                              W + "fill": "EEF2F8" if k % 2 == 0 else "FFFFFF"})
            mar = tcpr.find(W + "tcMar")
            mar.addprevious(shd)
            for side in ("top", "bottom"):
                mar.find(W + side).set(W + "w", "50")
            for side in ("left", "right"):
                mar.find(W + side).set(W + "w", "100")
            p = tc.find(W + "p")
            jc = p.find(W + "pPr/" + W + "jc")
            if jc is not None:
                p.find(W + "pPr").remove(jc)
            run = p.find(W + "r")
            for el in list(run.find(W + "rPr")):
                if el.tag in (W + "b", W + "bCs") and not bold:
                    run.find(W + "rPr").remove(el)
                if el.tag in (W + "sz", W + "szCs"):
                    el.set(W + "val", "21")
                if el.tag == W + "color" and not bold:
                    el.set(W + "val", "222222")
            run.find(W + "t").text = txt
            if k < len(FACTS) - 1:
                add_keep_next(p)
        trpr = r.find(W + "trPr")
        if trpr is None:
            trpr = r.makeelement(W + "trPr", {}); r.insert(0, trpr)
        trpr.append(trpr.makeelement(W + "cantSplit", {}))
        t.append(r)
    return t


new.append(facts_table())
new.append(new_par("الأوقات بتوقيت مصر الصيفي (التوقيت العالمي +٣)، محسوبة لراصد عند مستوى سطح البحر.",
                   color="777777", size=18, after=120))
new.append(pagebreak())

# insert before the page-break paragraph that precedes «مقدمة»
for el in new:
    h_intro.addprevious(el)
# the page break that preceded «مقدمة» now precedes «تصدير»; the one we appended precedes «مقدمة».
d.save(out)
print("ok")
