"""Chapter 1 — scientific background (Arabic infographics)."""
import numpy as np

from common import (A, Circ, BLUE, BODY, CARD, CAT, CORONA, GREEN, INK, INK2, LINE, MUTED, NAVY, NAVY2, ORANGE,
                    PAPER, RED, SUN, SUN_DEEP, TITLE, Circle, Ellipse, MPoly, Rectangle, arabic_ticks, arrow,
                    canvas, card, corona, wrap, eclipse_phase, footer, halo, header, mirror_y, moon_disk, number_badge,
                    page, para, plt, prominences, save, style_axes, sun_disk, write_catalogue)
from eclipse2027 import besselian, circumstances as C, engine as E, i18n as I

CH = 1
SRC = "المصدر: حسابات المؤلف من تقويم JPL DE421"


# ------------------------------------------------------------------ 1 cosmic coincidence
def fig_coincidence():
    fig = page(8, 5.2, NAVY)
    ax = canvas(fig)
    header(fig, "مصادفة كونية: لماذا يغطي القمرُ الشمسَ تمامًا؟",
           "قطر الشمس أكبر من قطر القمر بنحو ٤٠٠ مرة، وهي أبعد عنا بنحو ٤٠٠ مرة أيضًا", color="white",
           sub_color="#c9d3e3")
    # cone from eye to sun through moon
    ex, ey = 0.88, 0.50
    sx, sr = 0.10, 0.13
    mx, mr = 0.66, 0.0115 * 4.0
    sh = sr * ax._asp
    ax.fill([ex, sx, sx], [ey, ey + sh, ey - sh], color="#ffffff", alpha=0.06, zorder=1)
    ax.plot([ex, sx], [ey, ey + sh], color="#c9d3e3", lw=0.8, ls="--", zorder=2)
    ax.plot([ex, sx], [ey, ey - sh], color="#c9d3e3", lw=0.8, ls="--", zorder=2)
    sun_disk(ax, sx, ey, sr)
    mr = sr * (ex - mx) / (ex - sx)
    moon_disk(ax, mx, ey, mr, color="#9aa6b8")
    ax.add_patch(Circ(ax, (ex, ey), 0.018, fc="#6da7ec", ec="white", lw=1, zorder=5))
    ax.text(ex, ey - 0.06, "الراصد على الأرض", ha="center", color="white", fontsize=10)
    ax.text(mx, ey - mr * ax._asp - 0.05, "القمر", ha="center", color="white", fontsize=11, fontweight="bold")
    ax.text(sx, ey - sh - 0.06, "الشمس", ha="center", color="white", fontsize=12, fontweight="bold")
    rows = [("قطر الشمس", "١٫٣٩ مليون كم"), ("قطر القمر", "٣٤٧٥ كم"), ("النسبة", "≈ ٤٠٠ : ١"),
            ("بُعد الشمس", "١٤٩٫٦ مليون كم"), ("بُعد القمر", "٣٨٤٤٠٠ كم"), ("النسبة", "≈ ٣٩٠ : ١")]
    for i, (k, v) in enumerate(rows):
        yy = 0.16 - (i % 3) * 0.05
        xx = 0.95 if i < 3 else 0.62
        ax.text(xx, yy, k, ha="right", color="#c9d3e3", fontsize=9.5)
        ax.text(xx - 0.13, yy, v, ha="right", color="white", fontsize=9.5, fontweight="bold")
    ax.text(0.55, 0.78, "القطر الزاوي لكليهما ≈ نصف درجة (٠٫٥°)", ha="center", color=SUN, fontsize=12,
            fontweight="bold", fontfamily=TITLE)
    save(fig, CH, "cosmic_coincidence", "تتطابق الأقطار الزاوية للشمس والقمر تقريبًا لأن نسبة القطرين تقارب نسبة البعدين.")


# ------------------------------------------------------------------ 2 scale distances
def fig_scale():
    fig = page(8, 4.6)
    ax = canvas(fig)
    header(fig, "المقياس الحقيقي: الأرض والقمر والشمس",
           "لو صغّرنا المسافة بين الأرض والقمر إلى ٣ سم لصارت الشمس على بعد ١٢ مترًا تقريبًا")
    y = 0.42
    ax.plot([0.06, 0.94], [y, y], color=LINE, lw=1)
    # earth & moon at right (to scale with each other: diameters 12742 & 3475 km, distance 384400)
    scale = 0.30 / 384400
    ex = 0.90
    ax.add_patch(Circ(ax, (ex, y), 12742 * scale / 2 * 6, fc="#3987e5", ec="none", zorder=3))
    ax.add_patch(Circ(ax, (ex - 384400 * scale, y), 3475 * scale / 2 * 6, fc="#9aa6b8", ec="none", zorder=3))
    ax.annotate("", (ex - 384400 * scale, y + 0.10), (ex, y + 0.10),
                arrowprops=dict(arrowstyle="<->", color=INK2, lw=1))
    ax.text(ex - 384400 * scale / 2, y + 0.12, "٣٨٤٤٠٠ كم (متوسط بُعد القمر)", ha="center", fontsize=9.5, color=INK2)
    ax.text(ex, y - 0.08, "الأرض", ha="center", fontsize=10)
    ax.text(ex - 384400 * scale, y - 0.08, "القمر", ha="center", fontsize=10)
    ax.text(0.05, y, "◄", ha="left", va="center", fontsize=16, color=SUN_DEEP, fontfamily=["DejaVu Sans"])
    para(ax, 0.50, 0.30, "الشمس على المقياس نفسه تقع خارج الصفحة: على بعد ≈ ١٢٠ ضعف عرض هذا الشكل، "
         "وقطرها أكبر من مدار القمر كله بنحو مرتين تقريبًا (١٫٣٩ مليون كم مقابل قطر مدار يبلغ ٧٦٩ ألف كم).",
         width=70, size=10, ha="center")
    ax.text(0.40, y + 0.03, "(رُسمت الأرض والقمر أكبر ٦ مرات من حجمهما الحقيقي على هذا المقياس كي يظهرا)",
            ha="center", fontsize=8, color=MUTED)
    save(fig, CH, "true_scale", "المقياس الحقيقي للمسافات بين الأرض والقمر والشمس.")


# ------------------------------------------------------------------ 3 apparent sizes through 2027
def fig_apparent_sizes():
    ts, eph = besselian.ephemeris()
    days = np.arange(0, 366, 0.25)
    t = ts.utc(2027, 1, 1 + days)
    e = eph["earth"].at(t)
    ds = e.observe(eph["sun"]).distance().km
    dm = e.observe(eph["moon"]).distance().km
    sun_arcmin = np.degrees(2 * np.arcsin(696000 / ds)) * 60
    moon_arcmin = np.degrees(2 * np.arcsin(1737.4 / dm)) * 60
    fig = page(8.4, 5.2)
    header(fig, "القطر الظاهري للشمس والقمر خلال عام ٢٠٢٧",
           "حين يكون القمر أكبر ظاهريًا من الشمس يكون الكسوف كليًا؛ وحين يصغر عنها يكون حلقيًا")
    ax = fig.add_axes([0.06, 0.14, 0.86, 0.64])
    ax.plot(days, moon_arcmin, color=BLUE[8], lw=1.6, label="القمر")
    ax.plot(days, sun_arcmin, color=SUN_DEEP, lw=2.2, label="الشمس")
    ax.fill_between(days, sun_arcmin, moon_arcmin, where=moon_arcmin > sun_arcmin, color=BLUE[2], alpha=0.6)
    ax.fill_between(days, sun_arcmin, moon_arcmin, where=moon_arcmin < sun_arcmin, color=ORANGE[1], alpha=0.7)
    d_aug = (np.datetime64("2027-08-02") - np.datetime64("2027-01-01")).astype(int) + 10 / 24
    i = int(np.argmin(abs(days - d_aug)))
    ax.plot(days[i], moon_arcmin[i], "o", ms=8, color=RED, zorder=5)
    ax.annotate(f"٢ أغسطس: القمر {A(f'{moon_arcmin[i]:.1f}')}′ والشمس {A(f'{sun_arcmin[i]:.1f}')}′\nالقمر قرب الحضيض ⇐ كسوف كلي طويل",
                (days[i], moon_arcmin[i]), xytext=(days[i] + 22, 33.75), fontsize=8.8,
                arrowprops=dict(arrowstyle="-", color=RED), ha="left", color=INK,
                bbox=dict(fc="white", ec=LINE, boxstyle="round,pad=0.3"))
    d_feb = (np.datetime64("2027-02-06") - np.datetime64("2027-01-01")).astype(int) + 16 / 24
    j = int(np.argmin(abs(days - d_feb)))
    ax.plot(days[j], moon_arcmin[j], "o", ms=7, color=SUN_DEEP, zorder=5)
    ax.annotate("٦ فبراير: كسوف حلقي\n(القمر أصغر من الشمس)", (days[j], moon_arcmin[j]),
                xytext=(days[j] + 18, 29.05), fontsize=8.8, arrowprops=dict(arrowstyle="-", color=SUN_DEEP),
                bbox=dict(fc="white", ec=LINE, boxstyle="round,pad=0.3"))
    months = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر",
              "نوفمبر", "ديسمبر"]
    ax.set_xticks(np.cumsum([0, 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30]) + 15)
    ax.set_xticklabels(months, fontsize=8.5)
    ax.set_ylabel("القطر الظاهري (دقيقة قوسية)")
    style_axes(ax)
    arabic_ticks(ax, x=False)
    mirror_y(ax)
    ax.set_ylim(28.7, 34.3)
    ax.legend(loc="upper left", frameon=True, fontsize=9.5, ncol=2, framealpha=0.95)
    footer(fig, SRC + " (مركز الأرض)")
    save(fig, CH, "apparent_diameters_2027", "تغير القطر الظاهري للشمس والقمر على مدار ٢٠٢٧ (محسوب).", "chart")


def fig_moon_orbit():
    """The Moon's elliptical orbit (perigee/apogee) and how its apparent size changes against the Sun's (computed)."""
    ts, eph = besselian.ephemeris()
    days = np.arange(0, 366, 0.05)
    t = ts.utc(2027, 1, 1 + days)
    e = eph["earth"].at(t)
    dm = e.observe(eph["moon"]).distance().km
    i_per, i_apo = int(np.argmin(dm)), int(np.argmax(dm))
    t_ecl = ts.utc(2027, 8, 2, 10, 7)
    d_ecl = eph["earth"].at(t_ecl).observe(eph["moon"]).distance().km
    ds = eph["earth"].at(t_ecl).observe(eph["sun"]).distance().km
    size = lambda d: np.degrees(2 * np.arcsin(1737.4 / d)) * 60
    sun_size = np.degrees(2 * np.arcsin(696000 / ds)) * 60
    fig = page(8.8, 6.6)
    header(fig, "مدار القمر البيضاوي وتغير حجمه الظاهري", "يقترب القمر من الأرض ويبتعد عنها كل شهر، فيكبر ويصغر في سمائنا")
    # left: orbit (eccentricity exaggerated for clarity)
    ax = fig.add_axes([0.50, 0.12, 0.46, 0.70])
    ax.set_aspect("equal")
    ax.axis("off")
    a_, e_ = 1.0, 0.30                       # drawing ellipse; the real eccentricity is about 0.055
    th = np.linspace(0, 2 * np.pi, 400)
    r = a_ * (1 - e_ ** 2) / (1 + e_ * np.cos(th))
    ax.plot(r * np.cos(th), r * np.sin(th), color=BLUE[8], lw=1.6)
    ax.add_patch(plt.Circle((0, 0), 0.09, fc="#2a78d6", ec="white", zorder=4))
    ax.text(0, -0.17, "الأرض", ha="center", va="top", fontsize=10)
    rp, ra = a_ * (1 - e_), a_ * (1 + e_)
    for x, lab, d in [(rp, "الحضيض (Perigee)", dm[i_per]), (-ra, "الأوج (Apogee)", dm[i_apo])]:
        ax.add_patch(plt.Circle((x, 0), 0.055 if x > 0 else 0.045, fc="#c9ccd3", ec=INK2, zorder=4))
        ax.text(x, 0.2 if x > 0 else 0.12, lab, ha="center", fontsize=9.6, fontweight="bold", color=NAVY)
        ax.text(x, -0.12, A(f"{d:,.0f}") + " كم", ha="center", va="top", fontsize=9, color=INK2)
    ax.plot([-ra, rp], [0, 0], color=MUTED, lw=0.7, ls="--")
    # position on eclipse day: near perigee
    nu = np.arccos(np.clip((a_ * (1 - e_ ** 2) / ((d_ecl - dm[i_per]) / (dm[i_apo] - dm[i_per]) * (ra - rp) + rp) - 1) / e_, -1, 1))
    rr = a_ * (1 - e_ ** 2) / (1 + e_ * np.cos(nu))
    ax.add_patch(plt.Circle((rr * np.cos(nu), rr * np.sin(nu)), 0.05, fc=RED, ec="white", zorder=5))
    ax.annotate("القمر يوم ٢ أغسطس ٢٠٢٧\n" + A(f"{d_ecl:,.0f}") + " كم — قرب الحضيض", (rr * np.cos(nu), rr * np.sin(nu)),
                xytext=(0.25, 0.86), fontsize=9.2, color=RED, ha="right", arrowprops=dict(arrowstyle="-", color=RED))
    ax.set_xlim(-1.45, 0.95)
    ax.set_ylim(-1.05, 1.05)
    ax.text(-0.25, -1.02, "الشكل البيضاوي مبالغ فيه للتوضيح (الاختلاف المركزي الحقيقي ≈ ٠٫٠٥٥)", ha="center", fontsize=8,
            color=MUTED)
    # right: apparent sizes to scale against the Sun
    bx = fig.add_axes([0.03, 0.16, 0.44, 0.62])
    bx.set_aspect("equal")
    bx.axis("off")
    k = 1 / 90.0
    cases = [(size(dm[i_per]), "عند الحضيض", "كسوف كلي"), (size(d_ecl), "يوم ٢ أغسطس ٢٠٢٧", "كلي طويل"),
             (size(dm[i_apo]), "عند الأوج", "كسوف حلقي")]
    for j, (m, lab, res) in enumerate(cases):
        y = 0.85 - j * 0.85
        bx.add_patch(plt.Circle((-0.40, y), sun_size / 2 * k, fc=SUN, ec="none", alpha=0.95, zorder=2, clip_on=False))
        bx.add_patch(plt.Circle((-0.40, y), m / 2 * k, fc="#1f2a3a", ec="none", alpha=0.92, zorder=3, clip_on=False))
        bx.text(0.62, y + 0.12, lab, ha="right", fontsize=10, fontweight="bold", color=NAVY)
        bx.text(0.62, y - 0.05, f"القمر {A(f'{m:.1f}')}′ والشمس {A(f'{sun_size:.1f}')}′", ha="right", fontsize=8.6, color=INK2)
        bx.text(0.62, y - 0.20, res, ha="right", fontsize=9.6, color=RED if "كلي" in res else SUN_DEEP, fontweight="bold")
    bx.set_xlim(-0.6, 0.65)
    bx.set_ylim(-1.15, 1.15)
    footer(fig, SRC + ". الأحجام الظاهرية في اللوحة اليسرى بالمقياس الحقيقي؛ ′ = دقيقة قوسية.")
    save(fig, CH, "moon_orbit_apparent_size", "مدار القمر البيضاوي وتغير قطره الظاهري بين الحضيض والأوج مقارنةً بالشمس (محسوب).")


# ------------------------------------------------------------------ 4 shadow geometry
def fig_shadows():
    """Total vs annular eclipse: Sun above, Moon, cones of umbra/penumbra/antumbra reaching Earth (not to scale)."""
    fig = page(8.6, 7.4, NAVY)
    header(fig, "ظلّ القمر: لماذا يكون الكسوف كليًا مرة وحلقيًا مرة؟",
           "يتوقف الأمر على وصول رأس مخروط الظل الكامل إلى سطح الأرض — رسم تخطيطي غير مرسوم بمقياس", color="white",
           sub_color="#c9d3e3")
    for k, (ttl, rm, kind) in enumerate([("كسوف كلي (Total)", 0.40, "total"), ("كسوف حلقي (Annular)", 0.315, "annular")]):
        ax = fig.add_axes([0.53 - k * 0.48, 0.13, 0.44, 0.70])
        ax.set_xlim(-2.4, 2.4)
        ax.set_ylim(0.2, 10.7)
        ax.set_aspect("equal")
        ax.axis("off")
        rs, ys, ym = 0.8, 9.0, 5.0
        ax.add_patch(plt.Circle((0, ys), rs, fc=SUN, ec="none", zorder=3))
        ax.add_patch(plt.Circle((0, ys), rs * 1.18, fc=SUN, ec="none", alpha=0.10, zorder=2))
        tip = ym - rm * (ys - ym) / (rs - rm)
        yb = -0.3
        # penumbra: sun edge through the opposite moon edge
        xp = lambda y: rm + (rm + rs) * (ym - y) / (ys - ym)
        ax.fill([-rm, rm, xp(yb), -xp(yb)], [ym, ym, yb, yb], color="#7d8a9e", alpha=0.30, lw=0, zorder=1)
        for sgn in (1, -1):
            ax.plot([-sgn * rs, sgn * xp(yb)], [ys, yb], color="#9aa6b8", lw=0.7, ls="--", zorder=2)
            ax.plot([sgn * rs, sgn * rm, 0 if kind == "total" else 0], [ys, ym, tip], color="#c9d3e3", lw=0.7, zorder=2)
        ax.fill([-rm, rm, 0], [ym, ym, tip], color="#05080f", zorder=4)
        if kind == "annular":
            xa = lambda y: rm * (tip - y) / (ym - tip) * -1
            ax.fill([0, -xa(yb), xa(yb)], [tip, yb, yb], color="#3b4a63", alpha=0.85, zorder=4)
        ax.add_patch(plt.Circle((0, ym), rm, fc="#9aa6b8", ec="none", zorder=5))
        earth = plt.Circle((0, -2.2), 3.8, fc="#2a78d6", ec="#9ec5f4", lw=1.2, zorder=4.5)
        ax.add_patch(earth)
        top = 1.6
        if kind == "total":
            ax.add_patch(Ellipse((0, top - 0.03), 0.22, 0.09, fc="#05080f", ec="none", zorder=6))
        else:
            wa = rm * (tip - top) / (ym - tip)
            ax.add_patch(Ellipse((0, top - 0.03), 2 * abs(wa) + 0.05, 0.12, fc="#3b4a63", ec="#9ec5f4", lw=0.6, zorder=6))
        lab = dict(color="white", fontsize=9.6, ha="center", zorder=8)
        ax.text(0, ys + rs + 0.35, "الشمس (Sun)", **lab)
        ax.text(rm + 0.25, ym + 0.12, "القمر (Moon)", color="white", fontsize=9.6, ha="left", zorder=8)
        ax.text(0.95, 3.6, "الظل الكامل\n(Umbra)", color="white", fontsize=8.8, ha="left", zorder=8)
        ax.annotate("", (0.05, 3.9), (0.9, 3.75), arrowprops=dict(arrowstyle="-", color="#c9d3e3", lw=0.6), zorder=8)
        ax.text(-1.95, 2.5, "شبه الظل\n(Penumbra)", color="#c9d3e3", fontsize=8.6, ha="center", zorder=8)
        if kind == "annular":
            ax.text(0.95, 2.0, "الظل المضاد\n(Antumbra)", color="#9ec5f4", fontsize=8.6, ha="left", zorder=8)
        ax.text(0, 0.85, "الأرض (Earth)", **lab)
        ax.set_title(ttl, color=SUN, fontsize=12, fontweight="bold", pad=2)
        note = ("رأس الظل الكامل يبلغ سطح الأرض:\nمن يقف في البقعة المظلمة يرى كسوفًا كليًا" if kind == "total" else
                "القمر أبعد فلا يبلغ ظله الكامل الأرض:\nفي الظل المضاد تبقى حلقة من الشمس")
        fig.text(0.75 - k * 0.48, 0.105, note, color="#e6ebf2", fontsize=9, ha="center", va="top", linespacing=1.4)
    save(fig, CH, "shadow_geometry", "الظل الكامل وشبه الظل والظل المضاد: هندسة الكسوف الكلي والحلقي.")


# ------------------------------------------------------------------ 5 eclipse types
def fig_types():
    fig = page(8.6, 4.4, NAVY)
    ax = canvas(fig)
    header(fig, "أنواع الكسوف الشمسي الأربعة", color="white")
    items = [("كلي", 0.0, 1.03, "يحجب القمر قرص الشمس كله\nفتظهر الهالة"),
             ("حلقي", 0.0, 0.93, "القمر أبعد وأصغر ظاهريًا\nفتبقى حلقة من النار"),
             ("هجين", 0.0, 1.0, "حلقي في بعض أجزاء المسار\nوكلي في أجزاء أخرى"),
             ("جزئي", 0.55, 1.0, "لا يمر الظل المركزي بالأرض\nفيُحجب جزء من الشمس فقط")]
    for k, (name, off, ratio, desc) in enumerate(items):
        cx = 0.86 - k * 0.24
        cy = 0.52
        r = 0.055
        if name == "كلي":
            corona(ax, cx, cy, r, seed=5, strength=0.7)
        sun = sun_disk(ax, cx, cy, r, glow=name != "كلي")
        if name == "هجين":
            corona(ax, cx, cy, r, seed=8, strength=0.35)
        m = moon_disk(ax, cx + off * 2 * r, cy, r * ratio, color=NAVY, clip=sun)
        ax.text(cx, cy - r * ax._asp - 0.12, name, ha="center", color="white", fontsize=14, fontweight="bold",
                fontfamily=TITLE, zorder=8)
        ax.text(cx, cy - r * ax._asp - 0.15, desc, ha="center", va="top", color="#c9d3e3", fontsize=8.8, linespacing=1.5)
    save(fig, CH, "eclipse_types", "أنواع الكسوف الشمسي: الكلي والحلقي والهجين والجزئي.")


# ------------------------------------------------------------------ 6 solar vs lunar
def fig_solar_vs_lunar():
    fig = page(8.6, 5.0)
    ax = canvas(fig)
    header(fig, "الكسوف والخسوف: ما الفرق؟")
    for row, (title, order, desc) in enumerate([
        ("كسوف الشمس", ["sun", "moon", "earth"], "يقع القمر بين الشمس والأرض، ويحدث عند المحاق (ولادة الهلال).\n"
                                                  "يُرى من شريط ضيق على الأرض، ويدوم الكلي دقائق معدودة."),
        ("خسوف القمر", ["sun", "earth", "moon"], "تقع الأرض بين الشمس والقمر، ويحدث عند البدر.\n"
                                                  "يُرى من نصف الكرة الأرضية الليلي كله، ويدوم الكلي ساعة أو أكثر.")]):
        y = 0.62 - row * 0.36
        card(ax, 0.03, y - 0.16, 0.94, 0.32, fc=CARD)
        ax.text(0.95, y + 0.11, title, ha="right", fontsize=14, fontweight="bold", fontfamily=TITLE, color=INK)
        para(ax, 0.95, y + 0.05, desc, width=44, size=9.4, linespacing=1.45)
        xs = {"sun": 0.08, "moon": 0.26, "earth": 0.40}
        if order[1] == "earth":
            xs = {"sun": 0.08, "earth": 0.26, "moon": 0.40}
        sun_disk(ax, xs["sun"], y, 0.05)
        ax.add_patch(Circ(ax, (xs["earth"], y), 0.035, fc="#3987e5", zorder=4))
        ax.add_patch(Circ(ax, (xs["moon"], y), 0.015 if order[1] == "moon" else 0.015,
                            fc="#9aa6b8" if order[1] == "moon" else "#a0452b", zorder=4))
        ax.text(xs["sun"], y - 0.10, "الشمس", ha="center", fontsize=9)
        ax.text(xs["earth"], y - 0.10, "الأرض", ha="center", fontsize=9)
        ax.text(xs["moon"], y + 0.05, "القمر", ha="center", fontsize=9)
    save(fig, CH, "solar_vs_lunar", "الفرق بين كسوف الشمس وخسوف القمر من حيث ترتيب الأجرام ومدة الظاهرة.")


# ------------------------------------------------------------------ 7 orbit inclination
def fig_inclination():
    fig = page(8.6, 5.0, NAVY)
    ax = canvas(fig)
    header(fig, "لماذا لا يحدث كسوف كل شهر؟",
           "مدار القمر مائل بنحو ٥٫١° على مستوى مدار الأرض (دائرة البروج)", color="white", sub_color="#c9d3e3")
    cx, cy = 0.5, 0.42
    th = np.linspace(0, 2 * np.pi, 300)
    ax.plot(cx + 0.38 * np.cos(th), cy + 0.10 * np.sin(th), color=SUN, lw=1.4, label="البروج")
    ax.plot(cx + 0.38 * np.cos(th), cy + 0.10 * np.sin(th) + 0.10 * np.cos(th) * 0.9, color="#9ec5f4", lw=1.4)
    ax.add_patch(Circ(ax, (cx, cy), 0.025, fc="#3987e5", zorder=5))
    ax.text(cx, cy + 0.075, "الأرض", ha="center", color="white", fontsize=10, zorder=6)
    for s, name in [(1, "العقدة الصاعدة"), (-1, "العقدة الهابطة")]:
        nx = cx + s * 0.38 * np.cos(np.arctan2(0, 1) + (0 if s > 0 else np.pi))
        ny = cy
        th0 = np.pi / 2 * (1 - s) + np.pi / 2
    # nodes where the two curves cross: cos(th)=0 -> th=pi/2, 3pi/2
    for thn, name in [(np.pi / 2, "عقدة"), (3 * np.pi / 2, "عقدة")]:
        x = cx + 0.38 * np.cos(thn)
        y = cy + 0.10 * np.sin(thn)
        ax.plot(x, y, "o", ms=9, mfc=RED, mec="white", zorder=6)
        ax.text(x + 0.03, y + (0.035 if thn < np.pi else -0.06), name, color="white", fontsize=10)
    ax.text(0.93, 0.66, "مدار القمر", color="#9ec5f4", ha="right", fontsize=10.5)
    ax.text(0.93, 0.61, "مستوى مدار الأرض حول الشمس", color=SUN, ha="right", fontsize=10.5)
    para(ax, 0.5, 0.17, "لا يقع الكسوف إلا إذا كان المحاق قريبًا من إحدى العقدتين، أي حين يكون القمر على "
         "مستوى البروج تقريبًا؛ وفي بقية الشهور يمر ظل القمر فوق الأرض أو تحتها.", width=78, size=9.6,
         color="#e6ebf2", ha="center")
    save(fig, CH, "orbit_inclination", "ميل مدار القمر وعقدتاه: شرط حدوث الكسوف.")


# ------------------------------------------------------------------ 8 eclipse seasons 2027 (computed)
def fig_seasons_2027():
    from skyfield import almanac
    from skyfield.framelib import ecliptic_frame
    ts, eph = besselian.ephemeris()
    t, ph = almanac.find_discrete(ts.utc(2027, 1, 1), ts.utc(2028, 1, 1), almanac.moon_phases(eph))
    rows = []
    for ti, p in zip(t, ph):
        if p not in (0, 2):
            continue
        lat, lon, _ = eph["earth"].at(ti).observe(eph["moon"]).apparent().frame_latlon(ecliptic_frame)
        rows.append((ti.utc_datetime(), p, lat.degrees))
    fig = page(8.6, 5.2)
    header(fig, "مواسم الكسوف في عام ٢٠٢٧",
           "عرض القمر عن دائرة البروج عند كل محاق (●) وكل بدر (○)؛ الكسوف والخسوف لا يقعان إلا داخل الشريط")
    ax = fig.add_axes([0.07, 0.14, 0.85, 0.64])
    ax.axhspan(-1.58, 1.58, color=BLUE[1], alpha=0.6, lw=0)
    ax.axhline(0, color=MUTED, lw=0.8)
    import datetime as dt
    d0 = dt.datetime(2027, 1, 1, tzinfo=dt.timezone.utc)
    for d, p, la in rows:
        x = (d - d0).total_seconds() / 86400
        ok = abs(la) < (1.58 if p == 0 else 1.6)
        ax.plot(x, la, "o", ms=8, mfc=(SUN_DEEP if p == 0 else "white") if ok else (INK2 if p == 0 else "white"),
                mec=SUN_DEEP if ok else INK2, mew=1.5, zorder=4)
    events = [(36.7, "كسوف حلقي — ٦ فبراير"), (50.8, "خسوف شبه ظلي — ٢٠ فبراير"), (198.7, "خسوف شبه ظلي — ١٨ يوليو"),
              (213.4, "كسوف كلي — ٢ أغسطس"), (228.0, "خسوف شبه ظلي — ١٧ أغسطس")]
    lat_at = {}
    for d, p, la in rows:
        lat_at[round((d - d0).total_seconds() / 86400)] = la
    for k, (x, lab) in enumerate(events):
        la = min(lat_at.items(), key=lambda kv: abs(kv[0] - x))[1]
        ax.text(x, la + 0.42, A(k + 1), ha="center", fontsize=8.5, color="white", fontweight="bold",
                bbox=dict(boxstyle="circle,pad=0.2", fc=RED if "كلي" in lab else BLUE[9], ec="none"))
        ax.text(0.985, 0.97 - k * 0.075, A(k + 1) + ". " + lab, transform=ax.transAxes, ha="right", va="top",
                fontsize=8.6, color=RED if "كلي" in lab else INK)
    ax.set_ylim(-5.6, 3.6)
    ax.set_ylabel("عرض القمر البروجي (°)")
    months = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر",
              "نوفمبر", "ديسمبر"]
    ax.set_xticks(np.cumsum([0, 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30]) + 15)
    ax.set_xticklabels(months, fontsize=8.5)
    style_axes(ax)
    arabic_ticks(ax, x=False)
    mirror_y(ax)
    ax.text(330, -1.2, "حدّ الكسوف\n±١٫٥٨°", fontsize=8.5, color=BLUE[9], ha="center")
    footer(fig, SRC + "؛ قائمة الكسوفات والخسوفات محسوبة بالبرنامج نفسه.")
    save(fig, CH, "eclipse_seasons_2027", "مواسم الكسوف في ٢٠٢٧: موسم فبراير وموسم يوليو–أغسطس (محسوب).", "chart")


# ------------------------------------------------------------------ 9 contacts diagram
def fig_eclipse_calendar(cat, y0=2022, y1=2045):
    """Calendar of solar eclipses: every eclipse as a dot by month (x) and year (y); seasons drift ~19 days/yr earlier."""
    import datetime as dt
    rows = [c for c in cat if y0 <= c["date"][0] <= y1]
    fig = page(8.4, 9.6)
    header(fig, f"تقويم الكسوفات الشمسية {A(y0)}–{A(y1)}",
           "كل نقطة كسوف؛ لاحظ أن مواسم الكسوف تنزلق نحو ١٩ يومًا أبكر كل عام فتتشكل خطوط مائلة")
    ax = fig.add_axes([0.10, 0.11, 0.80, 0.75])
    style = {"total": dict(marker="o", ms=9, mfc=RED, mec=RED), "annular": dict(marker="o", ms=9, mfc="white", mec=SUN_DEEP, mew=2.2),
             "hybrid": dict(marker="o", ms=9, mfc="#7a4fc2", mec="#7a4fc2"), "partial": dict(marker="o", ms=6, mfc="#9aa6b8", mec="#9aa6b8")}
    for c in rows:
        y, m, d = c["date"]
        doy = (dt.date(y, m, d) - dt.date(y, 1, 1)).days + c["hour"] / 24
        ax.plot(doy, y, zorder=4, **style[c["kind"]])
        if (y, m, d) == (2027, 8, 2):
            ax.plot(doy, y, marker="o", ms=17, mfc="none", mec=INK, mew=1.4, zorder=5)
            ax.annotate("٢ أغسطس ٢٠٢٧\nصعيد مصر", (doy, y), xytext=(doy + 22, y + 0.2), fontsize=9, fontweight="bold",
                        va="center", arrowprops=dict(arrowstyle="-", color=INK, lw=0.8))
    ax.set_ylim(y1 + 0.7, y0 - 0.7)
    ax.set_xlim(0, 366)
    ax.set_yticks(range(y0, y1 + 1))
    ax.set_yticklabels([A(y) for y in range(y0, y1 + 1)], fontsize=8.6)
    months = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]
    starts = np.cumsum([0, 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30])
    ax.set_xticks(starts + 15)
    ax.set_xticklabels(months, fontsize=8.6)
    ax.xaxis.tick_top()
    for x in starts:
        ax.axvline(x, color=LINE, lw=0.6, zorder=1)
    for y in range(y0, y1 + 1):
        ax.axhline(y, color=LINE, lw=0.4, zorder=1)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.tick_params(length=0)
    legend = [("كلي (Total)", "total"), ("حلقي (Annular)", "annular"), ("هجين (Hybrid)", "hybrid"), ("جزئي (Partial)", "partial")]
    for k, (lab, kind) in enumerate(legend):
        x = 0.96 - k * 0.24
        fig.text(x, 0.062, lab, ha="right", va="center", fontsize=9)
        fig.lines.append(plt.Line2D([x + 0.018], [0.062], transform=fig.transFigure, **style[kind]))
    footer(fig, SRC + "؛ كل الكسوفات محسوبة بالبرنامج نفسه (التاريخ بالتوقيت العالمي).")
    save(fig, CH, "eclipse_calendar", f"تقويم الكسوفات الشمسية {A(y0)}–{A(y1)} حسب الشهر والسنة وأنواعها (محسوب).", "chart")


def fig_contacts():
    fig = page(8.6, 4.6, NAVY)
    ax = canvas(fig)
    header(fig, "التماسات الأربعة: مراحل الكسوف الكلي", color="white")
    labels = [("التماس الأول", "بداية الكسوف الجزئي", -1.0), ("", "", -0.55), ("التماس الثاني", "بداية الكلية", -0.005),
              ("الذروة", "منتصف الكلية", 0.0), ("التماس الثالث", "نهاية الكلية", 0.005), ("", "", 0.55),
              ("التماس الرابع", "نهاية الكسوف", 1.0)]
    for k, (a, b, f) in enumerate(labels):
        cx = 0.92 - k * 0.14
        cy = 0.50
        r = 0.05
        sun = sun_disk(ax, cx, cy, r, glow=False)
        if abs(f) < 0.01:
            corona(ax, cx, cy, r, seed=k, extent=0.35, strength=0.8)
        # moon moves from west (right in the sky as seen facing south) to east: right→left
        moon_disk(ax, cx - f * 2.05 * r, cy, r * 1.035, color=NAVY, clip=sun)
        if f == 0.005:
            ax.add_patch(Circ(ax, (cx - r * 0.75, cy - r * 0.66 * ax._asp), r * 0.12, fc="white", zorder=7))
        if f == -0.005:
            ax.add_patch(Circ(ax, (cx + r * 0.75, cy + r * 0.66 * ax._asp), r * 0.12, fc="white", zorder=7))
        ax.text(cx, cy - r * ax._asp - 0.07, a, ha="center", color="white", fontsize=9.5, fontweight="bold")
        ax.text(cx, cy - r * ax._asp - 0.13, b, ha="center", color="#c9d3e3", fontsize=8.5)
    arrow(ax, 0.95, 0.73, 0.05, 0.73, color="#9ec5f4")
    ax.text(0.5, 0.755, "اتجاه الزمن", ha="center", color="#9ec5f4", fontsize=9.5)
    save(fig, CH, "four_contacts", "التماسات الأربعة للكسوف الكلي من البداية إلى النهاية.")


# ------------------------------------------------------------------ 10 phenomena timeline
def fig_phenomena_timeline():
    fig = page(7.4, 8.4)
    ax = canvas(fig)
    header(fig, "ماذا ترى قبيل الكلية وخلالها وبعدها؟", "تسلسل الظواهر حول التماسين الثاني والثالث (الأوقات تقريبية)")
    ev = [("قبل ١٥ دقيقة", "تخفت الإضاءة وتبهت الألوان وتبرد النسمة", False),
          ("قبل دقيقة", "الأحزمة الظلية تتراقص على الأرض والجدران الفاتحة", False),
          ("قبل ٢٠ ثانية", "ظل القمر يندفع من الأفق الغربي كعاصفة مظلمة", False),
          ("قبل ٥ ثوانٍ", "حبات بيلي: نقاط ضوء على حافة القمر", False),
          ("التماس الثاني", "الخاتم الماسي، ثم تبدأ الكلية — انزع النظارة الآن فقط", True),
          ("أول ثوانٍ الكلية", "الكروموسفير الوردي والألسنة الشمسية عند الحافة", True),
          ("طوال الكلية", "الهالة كاملة؛ الزهرة والمشتري والنجوم اللامعة؛ غروب على كل الأفق", True),
          ("التماس الثالث", "وميض الخاتم الماسي الثاني — أعد النظارة فورًا", False),
          ("بعده بدقيقة", "عودة الأحزمة الظلية وانحسار الظل نحو الشرق", False)]
    top, bot = 0.84, 0.08
    step = (top - bot) / (len(ev) - 1)
    ax.plot([0.70, 0.70], [bot, top], color=LINE, lw=3, zorder=1)
    for i, (when, what, tot) in enumerate(ev):
        y = top - i * step
        col = NAVY if tot else BLUE[6]
        if tot:
            card(ax, 0.04, y - step / 2 + 0.005, 0.92, step - 0.01, fc="#e9eef7", ec="none", z=0)
        ax.add_patch(Circ(ax, (0.70, y), 0.016, fc=col, ec="white", lw=1.5, zorder=3))
        ax.text(0.95, y, when, ha="right", va="center", fontsize=10.5, fontweight="bold", color=col)
        ax.text(0.66, y, wrap(what, 40), ha="right", va="center", fontsize=10, color=INK, linespacing=1.4)
    footer(fig, "يختلف التوقيت من موقع لآخر؛ راجع بطاقة مدينتك في الفصل الرابع.")
    save(fig, CH, "phenomena_timeline", "تسلسل الظواهر المرئية قبل الكلية وخلالها وبعدها.")


# ------------------------------------------------------------------ 11-14 illustrations
def annotated_nasa_photo(key, slug, title, subtitle, notes, text, caption, crop=None, W=8.4):
    """A NASA eclipse photograph with arrows naming what is seen (positions given on a 900-px-wide copy)."""
    import json
    import os
    from common import ROOT
    d = os.path.join(ROOT, "data", "nasa_images")
    cr = json.load(open(os.path.join(d, "credits.json"), encoding="utf-8"))[key]
    img = plt.imread(os.path.join(d, f"{key}.jpg"))
    h, w = img.shape[:2]
    k = w / 900.0
    x0, x1, y0, y1 = (crop or (0, 900, 0, 900 * h / w))
    x0, x1, y0, y1 = x0 * k, x1 * k, y0 * k, y1 * k
    ph = W * 0.94 * (y1 - y0) / (x1 - x0)
    H = ph + 2.9
    fig = page(W, H, "#05080f")
    header(fig, title, subtitle, color="white", sub_color="#c9d3e3")
    ax = fig.add_axes([0.03, 1.75 / H, 0.94, ph / H])
    ax.imshow(img, extent=(0, w, h, 0))
    ax.set_xlim(x0, x1)
    ax.set_ylim(y1, y0)
    ax.axis("off")
    for lab, (px, py), (tx, ty) in notes:
        ax.annotate(lab, (px * k, py * k), xytext=(tx * k, ty * k), color="white", fontsize=10.5, fontweight="bold",
                    ha="center", va="center", path_effects=halo(3, "#05080f"),
                    arrowprops=dict(arrowstyle="-|>", color="#ffcf70", lw=1.3, mutation_scale=12, shrinkA=4, shrinkB=2))
    fig.text(0.965, 1.6 / H, wrap(text, 100), ha="right", va="top", fontsize=10, color="white", linespacing=1.3)
    when = cr.get("date", "")[:4]
    footer(fig, f"الصورة: ناسا ({cr['photographer'].strip('()')}، {A(when)}) — {cr['nasa_id']}؛ الشرح من المؤلف.",
           color="#c9d3e3")
    save(fig, CH, slug, caption, "photo")


def fig_diamond_ring():
    annotated_nasa_photo(
        "diamond_ring", "diamond_ring", "الخاتم الماسي", "آخر وميض من قرص الشمس قبيل الكلية — صورة حقيقية من كسوف ٢٠١٧",
        [("«الماسة»: آخر جزء ساطع\nمن قرص الشمس", (360, 425), (190, 530)),
         ("«الخاتم»: الهالة الداخلية\nحول حافة القمر", (585, 215), (760, 110)),
         ("الكروموسفير الوردي", (517, 158), (690, 40)),
         ("قرص القمر المظلم", (430, 290), (430, 290))],
        "قبل الكلية بثوانٍ يبقى من قرص الشمس نقطة ساطعة واحدة، فتبدو مع حلقة الهالة الداخلية حول القمر كخاتم يعلوه فصّ ماس. "
        "ويظهر الخاتم مرتين: قبيل التماس الثاني وبُعيد التماس الثالث. والماسة جزء من سطح الشمس الساطع نفسه، فلا تنزع النظارة "
        "إلا بعد اختفائها تمامًا، وأعدها فور ظهورها من جديد.",
        "الخاتم الماسي في صورة ناسا لكسوف ٢٠١٧ مع شرح أجزائه.", crop=(60, 840, 0, 610))


def fig_bailys_beads():
    annotated_nasa_photo(
        "baily_beads", "bailys_beads", "حبات بيلي", "ضوء الشمس ينفذ من وديان حافة القمر — صورة حقيقية من كسوف ٢٠١٧",
        [("حبات بيلي", (388, 387), (215, 470)),
         ("الكروموسفير الوردي\nعلى حافة القمر", (455, 401), (620, 500)),
         ("شواظ صغير", (520, 165), (690, 70)),
         ("الهالة الداخلية", (330, 200), (170, 120))],
        "حافة القمر ليست ملساء، بل جبال ووديان. وفي الثواني الأخيرة قبل الكلية ينفذ ضوء الشمس من خلال الوديان فقط، فيبدو "
        "حباتٍ لامعة متفرقة كعقد من اللؤلؤ، ثم تنطفئ واحدة بعد الأخرى. وتعود الحبات بعد الكلية بترتيب معكوس. وقد سُمّيت باسم "
        "الفلكي البريطاني فرانسيس بيلي الذي وصفها عام ١٨٣٦.",
        "حبات بيلي في صورة ناسا لكسوف ٢٠١٧ مع شرح ما يظهر فيها.", crop=(90, 810, 20, 560))


def fig_corona_anatomy():
    annotated_nasa_photo(
        "corona", "corona_anatomy", "الهالة الشمسية (الإكليل)", "لا تُرى بالعين المجردة إلا أثناء الكلية — صورة حقيقية من كسوف ٢٠١٧",
        [("الهالة الداخلية\n(≈ ١–٢ مليون درجة)", (610, 300), (790, 220)),
         ("شريط إكليلي يمتد\nملايين الكيلومترات", (570, 130), (720, 40)),
         ("شريط إكليلي", (290, 610), (140, 670)),
         ("شواظ وردي صغير", (604, 358), (800, 420)),
         ("قرص القمر يحجب\nالشمس تمامًا", (446, 362), (446, 362))],
        "حين يغطي القمر قرص الشمس كله تظهر الهالة: الغلاف الخارجي للشمس، وحرارته تتجاوز مليون درجة مع أنه أبعد عن مصدر "
        "الطاقة من السطح الذي لا تزيد حرارته على ٥٨٠٠ درجة — وهذا من أكبر ألغاز الشمس. وتتخذ الهالة شكل شرائط تتبع خطوط المجال "
        "المغناطيسي للشمس، ويتغير شكلها مع دورة النشاط الشمسي. وعلى حافة القمر تظهر أحيانًا ألسنة وردية صغيرة من الكروموسفير.",
        "الهالة الشمسية في صورة ناسا لكسوف ٢٠١٧ مع شرح أجزائها.", crop=(60, 840, 0, 714))


def fig_sun_structure():
    """Cut-away Sun: core, radiative and convective zones, photosphere, chromosphere and corona."""
    fig = page(8.6, 6.0, NAVY)
    ax = canvas(fig)
    header(fig, "بنية الشمس من اللب إلى الهالة", "مقطع في الشمس: الطاقة تولد في اللب وتصعد إشعاعًا ثم حملًا حتى السطح",
           color="white", sub_color="#c9d3e3")
    axs = fig.add_axes([0.03, 0.06, 0.52, 0.52 * 8.6 / 6.0])
    axs.set_xlim(-1.45, 1.45)
    axs.set_ylim(-1.45, 1.45)
    axs.set_aspect("equal")
    axs.axis("off")
    for rr, al in [(1.42, 0.05), (1.32, 0.07), (1.22, 0.10), (1.14, 0.14), (1.08, 0.20)]:       # corona glow
        axs.add_patch(plt.Circle((0, 0), rr, fc="#f3efe2", ec="none", alpha=al))
    cut0, cut1 = -32, 32                                    # the opened wedge, on the right
    axs.add_patch(Wedge((0, 0), 1.045, cut1, 360 + cut0, fc="#ff5a7a", ec="none"))          # chromosphere
    axs.add_patch(Wedge((0, 0), 1.0, cut1, 360 + cut0, fc="#ffb21e", ec="none"))            # photosphere
    rng = np.random.default_rng(5)
    for _ in range(520):                                     # granulation
        a = np.radians(rng.uniform(cut1 + 2, 360 + cut0 - 2))
        rr = np.sqrt(rng.uniform(0, 0.97 ** 2))
        axs.add_patch(plt.Circle((rr * np.cos(a), rr * np.sin(a)), rng.uniform(0.018, 0.035), fc="#ffcf5a",
                                 ec="none", alpha=0.5))
    layers = [(1.0, "#f07f1f"), (0.70, "#ffb347"), (0.25, "#fff1b0")]
    for rr, c in layers:
        axs.add_patch(Wedge((0, 0), rr, cut0, cut1, fc=c, ec="#c9601a", lw=0.8))
    for rr in np.linspace(0.76, 0.94, 3):                    # convection cells
        for a in np.radians(np.linspace(cut0 + 6, cut1 - 6, 4)):
            axs.add_patch(Arc((rr * np.cos(a), rr * np.sin(a)), 0.09, 0.09, angle=np.degrees(a), theta1=0, theta2=300,
                              color="#a8470f", lw=0.9))
    for k in range(3):                                       # photons zig-zagging out of the radiative zone
        ang = np.radians(-18 + 18 * k)
        rs = np.linspace(0.28, 0.66, 9)
        jit = np.radians(np.where(np.arange(9) % 2, 4, -4))
        axs.plot(rs * np.cos(ang + jit), rs * np.sin(ang + jit), color="#c9601a", lw=0.8)
    pts = [("اللب: الاندماج النووي", "≈ ١٥ مليون كلفن — حتى ربع نصف القطر", 0.17, -28),
           ("منطقة الإشعاع", "≈ ٧ ملايين إلى ٢ مليون كلفن", 0.50, -5),
           ("منطقة الحمل", "خلايا غازية تصعد وتهبط — ≈ ٢ مليون كلفن", 0.86, 12),
           ("الفوتوسفير: السطح المرئي", "≈ ٥٨٠٠ كلفن، وعليه البقع والحبيبات", 0.98, 52),
           ("الكروموسفير (وردي اللون)", "≈ ٤٠٠٠–٢٠٠٠٠ كلفن — يُرى لحظة الكلية", 1.03, 75),
           ("الهالة (الإكليل)", "١–٣ ملايين كلفن — تُرى أثناء الكلية", 1.25, 60)]
    axs.set_zorder(1)                                        # leader lines and dots are drawn above the Sun
    ax.set_zorder(2)
    ax.patch.set_alpha(0)
    inv = fig.transFigure.inverted()
    xy = []
    for name, temp, rr, ang in pts:
        x, y = rr * np.cos(np.radians(ang)), rr * np.sin(np.radians(ang))
        fx, fy = inv.transform(axs.transData.transform((x, y)))
        xy.append((fy, fx, name, temp))
    xy.sort(reverse=True)                                    # labels top-to-bottom in the order of their points
    ys = np.linspace(0.78, 0.16, len(xy))
    for (fy, fx, name, temp), ly in zip(xy, ys):
        ax.plot([fx, 0.585, 0.61], [fy, ly, ly], color="#9aa6b8", lw=0.7)
        ax.plot(fx, fy, "o", ms=4, color="white", mec=NAVY, zorder=5)
        ax.text(0.965, ly + 0.012, name, ha="right", va="center", color="white", fontsize=11, fontweight="bold")
        ax.text(0.965, ly - 0.032, temp, ha="right", va="center", color="#c9d3e3", fontsize=9)
    footer(fig, "الأحجام النسبية للطبقات تقريبية؛ نصف قطر الشمس ≈ ٦٩٦ ألف كيلومتر. درجات الحرارة من نماذج الشمس القياسية.",
           color="#c9d3e3")
    save(fig, CH, "sun_structure", "مقطع في الشمس: طبقاتها من اللب إلى الهالة ودرجات حرارتها التقريبية.")


from matplotlib.patches import Arc, Wedge  # noqa: E402


# ------------------------------------------------------------------ shadow speed & umbra geometry (computed)
def fig_shadow_speed():
    B = besselian.compute()
    t = np.linspace(-1.68, 1.93, 900)
    la, lo = C.central_line(B, t)
    ok = np.isfinite(la)
    t, la, lo = t[ok], la[ok], lo[ok]
    R = 6371.0
    dla = np.gradient(np.radians(la), t)
    dlo = np.gradient(np.unwrap(np.radians(lo)), t)
    v = R * np.hypot(dla, dlo * np.cos(np.radians(la)))  # km/h
    fig = page(8.6, 5.0)
    header(fig, "سرعة ظل القمر على سطح الأرض", "يندفع الظل بأسرع ما يكون عند طرفي المسار، ويتباطأ حيث الشمس عالية فوق الرأس")
    ax = fig.add_axes([0.08, 0.14, 0.84, 0.64])
    ax.plot(lo, v / 3600, color=BLUE[9], lw=2.2)
    i = int(np.argmin(abs(lo - 32.64)))
    ax.plot(lo[i], v[i] / 3600, "o", color=RED, ms=8)
    ax.annotate(f"الأقصر ≈ {A(f'{v[i]/3600:.2f}')} كم/ث\n(≈ {A(f'{v[i]:,.0f}')} كم/ساعة)", (lo[i], v[i] / 3600),
                xytext=(lo[i] - 10, 1.9), fontsize=9.5, ha="center", arrowprops=dict(arrowstyle="-", color=RED))
    ax.set_ylabel("سرعة الظل (كم/ثانية)")
    ax.set_xlabel("خط الطول (°)")
    ax.set_ylim(0, 3.2)
    ax.text(0.5, 0.92, "قرب طرفي المسار (شروق الشمس وغروبها) تتجاوز السرعة ٢٠ كم/ث فتخرج عن حدود الرسم",
            transform=ax.transAxes, ha="center", fontsize=8.8, color=MUTED)
    style_axes(ax)
    arabic_ticks(ax)
    mirror_y(ax)
    footer(fig, SRC)
    save(fig, CH, "shadow_speed", "سرعة ظل القمر على امتداد مسار الكلية (محسوبة).", "chart")


def fig_umbra_cone():
    r = besselian.raw_elements(np.array([0.1]))
    zm = r["z"][0] * besselian.EARTH_RADIUS_KM if "z" in r else None
    B = besselian.compute()
    e = B.at(0.1)
    tanf2 = B.tan_f2
    umbra_len = 1737.4 / np.sin(np.arctan(tanf2))
    ts, eph = besselian.ephemeris()
    tt = ts.ut1(2027, 8, 2, 10, 5, 0)
    from skyfield.api import wgs84
    d_luxor = (eph["earth"] + wgs84.latlon(25.6872, 32.6396)).at(tt).observe(eph["moon"]).distance().km
    fig = page(8.6, 4.6, NAVY)
    ax = canvas(fig)
    header(fig, "طول مخروط الظل يوم ٢ أغسطس ٢٠٢٧", "طول الظل أكبر من بعد القمر عن الأقصر، فيصل الظل إلى الأرض ويكون الكسوف كليًا",
           color="white", sub_color="#c9d3e3")
    y = 0.40
    x_moon, x_tip = 0.90, 0.06
    x_earth = x_moon - (x_moon - x_tip) * d_luxor / umbra_len
    ax.fill([x_moon, x_moon, x_tip], [y + 0.05, y - 0.05, y], color="black", alpha=0.85)
    moon_disk(ax, x_moon, y, 0.05, color="#9aa6b8")
    ax.plot([x_earth, x_earth], [y - 0.18, y + 0.18], color="#3987e5", lw=3)
    ax.text(x_earth, y + 0.21, "سطح الأرض (الأقصر)", ha="center", color="#9ec5f4", fontsize=10)
    ax.annotate("", (x_tip, y - 0.12), (x_moon, y - 0.12), arrowprops=dict(arrowstyle="<->", color="white"))
    ax.text((x_tip + x_moon) / 2, y - 0.17, f"طول الظل ≈ {A(f'{umbra_len:,.0f}')} كم", ha="center", color="white", fontsize=10.5)
    ax.annotate("", (x_earth, y + 0.12), (x_moon, y + 0.12), arrowprops=dict(arrowstyle="<->", color=SUN))
    ax.text((x_earth + x_moon) / 2, y + 0.135, f"بعد القمر عن الأقصر ≈ {A(f'{d_luxor:,.0f}')} كم", ha="center", color=SUN, fontsize=10)
    ax.text((x_tip + x_earth) / 2, y - 0.06, f"الفائض ≈ {A(f'{umbra_len - d_luxor:,.0f}')} كم", ha="center", color="white", fontsize=9.5)
    footer(fig, SRC, color="#8a96a8")
    save(fig, CH, "umbra_length", "مقارنة طول مخروط ظل القمر ببعده عن الأقصر لحظة الكسوف (محسوب).")


def fig_gamma():
    B = besselian.compute()
    ec = E.eclipse_near(E.jd_from_date(2027, 8, 2, 10), "de421")
    fig = page(7.0, 5.6, NAVY)
    ax = canvas(fig)
    header(fig, "مقدار «غاما»: أين يمر محور الظل؟", f"في كسوف ٢٠٢٧ يمر محور الظل على بُعد {A(f'{abs(ec.gamma):.3f}')} من نصف قطر الأرض عن مركزها",
           color="white", sub_color="#c9d3e3")
    cx, cy, R = 0.5, 0.50, 0.17
    ax.add_patch(Circ(ax, (cx, cy), R, fc="#1f4e8c", ec="#9ec5f4", lw=1.5))
    R = R * ax._asp
    ax.plot([0.05, 0.95], [cy + ec.gamma * R] * 2, color=RED, lw=2)
    ax.plot(cx, cy, "o", color="white")
    ax.annotate("", (cx + 0.06, cy + ec.gamma * R), (cx + 0.06, cy), arrowprops=dict(arrowstyle="<->", color=SUN))
    ax.text(cx + 0.08, cy + ec.gamma * R / 2, "غاما = " + A(f"{ec.gamma:.3f}"), color=SUN, fontsize=11, va="center")
    ax.text(0.94, cy + ec.gamma * R + 0.02, "مسار محور الظل", color="#ff9b94", ha="right", fontsize=10)
    para(ax, 0.5, 0.15, "كلما اقتربت غاما من الصفر مرّ الظل قرب مركز قرص الأرض وطالت الكلية؛ "
         "وإذا تجاوزت قيمتها المطلقة ≈ ١ فاتَ المحورُ الأرضَ ولا يقع كسوف مركزي.", width=70, size=9.6,
         color="#e6ebf2", ha="center")
    save(fig, CH, "gamma", "معامل غاما لكسوف ٢٠٢٧ وموقع محور الظل بالنسبة لمركز الأرض (محسوب).")


def fig_magnitude_vs_obscuration():
    ratio = 1.079   # apparent Moon/Sun diameter ratio at greatest eclipse, 2027
    mag = np.linspace(0, 1, 200)
    ob = C.obscuration(mag, ratio)
    fig = page(8.6, 5.0)
    header(fig, "القدر ونسبة الاحتجاب: مقياسان مختلفان", "القدر = الجزء المغطى من قطر الشمس؛ الاحتجاب = الجزء المغطى من مساحة قرصها")
    ax = fig.add_axes([0.40, 0.17, 0.52, 0.59])
    ax.plot(mag, ob * 100, color=BLUE[9], lw=2.2)
    ax.plot(mag, mag * 100, color=MUTED, lw=1, ls="--")
    ax.set_xlabel("قدر الكسوف")
    ax.set_ylabel("نسبة الاحتجاب (٪)")
    style_axes(ax)
    arabic_ticks(ax)
    mirror_y(ax)
    ax.plot(0.9464, C.obscuration(np.array([0.9464]), ratio)[0] * 100, "o", color=RED)
    ax.annotate("القاهرة: قدر ٠٫٩٤٦ ⇐ احتجاب ٩٤٫٨٪", (0.9464, 94.8), xytext=(0.30, 85), fontsize=9,
                arrowprops=dict(arrowstyle="-", color=RED))
    axd = fig.add_axes([0.03, 0.18, 0.30, 0.55])
    axd.set_xlim(-1.6, 1.6)
    axd.set_ylim(-1.6, 1.6)
    axd.set_aspect("equal")
    axd.axis("off")
    s = Circle((0, 0), 1, fc=SUN)
    axd.add_patch(s)
    m = Circle((1 + ratio - 2 * 0.5, 0), ratio, fc=NAVY)
    axd.add_patch(m)
    m.set_clip_path(s)
    axd.annotate("", (-1, -1.25), (0, -1.25), arrowprops=dict(arrowstyle="<->", color=INK))
    axd.text(-0.5, -1.5, "القدر ٠٫٥", ha="center", fontsize=9)
    axd.text(0, 1.25, "الاحتجاب ≈ ٤٠٪ فقط", ha="center", fontsize=9)
    footer(fig, "حُسبت النسبة لقطر قمر يعادل ١٫٠٧٩ من قطر الشمس كما في كسوف ٢٠٢٧.")
    save(fig, CH, "magnitude_vs_obscuration", "العلاقة بين قدر الكسوف ونسبة احتجاب قرص الشمس (محسوبة).", "chart")


# ------------------------------------------------------------------ Saros
def fig_saros_explained():
    fig = page(8.6, 5.0)
    ax = canvas(fig)
    header(fig, "دورة ساروس: لماذا تتكرر الكسوفات؟", "بعد ١٨ سنة و١١ يومًا و٨ ساعات تقريبًا تعود الشمس والقمر والعقدة إلى الهيئة نفسها")
    rows = [("٢٢٣ شهرًا اقترانيًا", "× ٢٩٫٥٣٠٥٩ يوم", "= ٦٥٨٥٫٣٢ يوم", "تكرار المحاق"),
            ("٢٤٢ شهرًا عقديًا", "× ٢٧٫٢١٢٢٢ يوم", "= ٦٥٨٥٫٣٦ يوم", "عودة القمر إلى العقدة"),
            ("٢٣٩ شهرًا حضيضيًا", "× ٢٧٫٥٥٤٥٥ يوم", "= ٦٥٨٥٫٥٤ يوم", "تكرار بُعد القمر (وحجمه الظاهري)")]
    for i, r in enumerate(rows):
        y = 0.70 - i * 0.15
        card(ax, 0.04, y - 0.055, 0.92, 0.11)
        for k, txt in enumerate(r):
            ax.text(0.93 - k * 0.235, y, txt, ha="right", va="center", fontsize=11 if k < 3 else 9.5,
                    color=INK if k < 3 else BLUE[9], fontweight="bold" if k == 2 else "normal")
    para(ax, 0.5, 0.27, "الثلث اليومي الزائد (٨ ساعات) يجعل الأرض تدور ثلث دورة إضافية، فينزاح مسار الكسوف التالي "
         "في السلسلة نحو ١٢٠° غربًا. وكسوف ٢ أغسطس ٢٠٢٧ هو العضو رقم ٣٨ في سلسلة ساروس ١٣٦.",
         width=80, size=10, ha="center")
    save(fig, CH, "saros_cycle", "الأشهر الثلاثة التي تتوافق في دورة ساروس.")


def saros136():
    dates = [(1901, 5, 18), (1919, 5, 29), (1937, 6, 8), (1955, 6, 20), (1973, 6, 30), (1991, 7, 11),
             (2009, 7, 22), (2027, 8, 2), (2045, 8, 12)]
    out = []
    for y, m, d in dates:
        ec = E.eclipse_near(E.jd_from_date(y, m, d, 12), "de421")
        t = np.linspace(-3.2, 3.2, 1500)
        la, lo = C.central_line(ec.B, t)
        okk = np.isfinite(la)
        r = C.local_circumstances(ec.B, la[okk], lo[okk])
        k = int(np.nanargmax(r["duration_s"]))
        out.append(dict(date=(y, m, d), ec=ec, lat=la, lon=lo, dur=r["duration_s"][k], glat=la[okk][k], glon=lo[okk][k]))
    return out


def fig_saros136_map(S):
    import geopandas as gpd
    from common import ROOT
    world = gpd.read_file(f"{ROOT}/data/countries_world.geojson")
    fig = page(9.5, 5.6)
    header(fig, "عائلة واحدة من الكسوفات: سلسلة ساروس ١٣٦ (١٩٠١–٢٠٤٥)",
           "كل كسوف ينزاح نحو ١٢٠° غربًا عن سابقه ويقع بعده بـ ١٨ سنة و١١ يومًا")
    ax = fig.add_axes([0.03, 0.08, 0.94, 0.74])
    world.plot(ax=ax, color="#f1efea", edgecolor="#cfccc4", lw=0.3)
    ax.set_facecolor("#e8eef3")
    cols = plt.cm.viridis(np.linspace(0.05, 0.85, len(S)))
    for s, c in zip(S, cols):
        lo = s["lon"].copy()
        jump = np.where(np.abs(np.diff(lo)) > 180)[0]
        lo[jump] = np.nan
        lw = 3.2 if s["date"][0] == 2027 else 1.8
        ax.plot(lo, s["lat"], color=RED if s["date"][0] == 2027 else c, lw=lw)
        y, m, d = s["date"]
        ax.text(s["glon"], s["glat"] + 3, A(y), color=RED if y == 2027 else INK, fontsize=9, ha="center",
                fontweight="bold", path_effects=halo())
    ax.set_xlim(-180, 180)
    ax.set_ylim(-40, 60)
    ax.set_xlabel("")
    ax.set_ylabel("")
    ax.set_xticks([])
    ax.set_yticks([])
    footer(fig, SRC + "؛ خطوط المركز لأعضاء السلسلة ضمن نطاق التقويم.")
    save(fig, CH, "saros136_paths", "خطوط مركز كسوفات سلسلة ساروس ١٣٦ من ١٩٠١ إلى ٢٠٤٥ (محسوبة).", "map")


def fig_saros136_durations(S):
    fig = page(8.6, 5.0)
    header(fig, "مدة الكلية العظمى لأعضاء ساروس ١٣٦", "بلغت السلسلة ذروتها عام ١٩٥٥ (أطول كسوف في القرن العشرين) وتتناقص مدتها ببطء")
    ax = fig.add_axes([0.08, 0.14, 0.84, 0.62])
    yrs = [s["date"][0] for s in S]
    durs = [s["dur"] / 60 for s in S]
    bars = ax.bar(range(len(S)), durs, color=[RED if y == 2027 else BLUE[7] for y in yrs], width=0.65)
    for i, (y, d) in enumerate(zip(yrs, durs)):
        ax.text(i, d + 0.1, I.fmt_dur(d * 60), ha="center", fontsize=8.5)
    ax.set_xticks(range(len(S)))
    ax.set_xticklabels([A(y) for y in yrs])
    ax.set_ylabel("المدة (دقيقة)")
    ax.set_ylim(0, 8)
    style_axes(ax)
    arabic_ticks(ax, x=False)
    mirror_y(ax)
    footer(fig, SRC)
    save(fig, CH, "saros136_durations", "مدة الكلية العظمى لكسوفات ساروس ١٣٦ (محسوبة).", "chart")


# ------------------------------------------------------------------ statistics 1901–2050 (computed)
def eclipse_catalogue():
    import json
    import os
    from common import ROOT
    cache = os.path.join(ROOT, "results", "solar_eclipses_1901_2050.json")
    if os.path.exists(cache):
        return json.load(open(cache))
    eclipses = E.solar_eclipses(1901, 2050)
    rows = []
    for ec in eclipses:
        t = np.linspace(-3.4, 3.4, 1400)
        la, lo = C.central_line(ec.B, t)
        okk = np.isfinite(la)
        dur, glat, glon = 0.0, None, None
        if okk.any() and ec.kind in ("total", "hybrid", "annular"):
            r = C.local_circumstances(ec.B, la[okk], lo[okk])
            if ec.kind != "annular":
                k = int(np.nanargmax(r["duration_s"]))
                dur, glat, glon = float(r["duration_s"][k]), float(la[okk][k]), float(lo[okk][k])
            else:
                k = len(la[okk]) // 2
                glat, glon = float(la[okk][k]), float(lo[okk][k])
        rows.append(dict(date=list(ec.date), hour=ec.hour_ut, kind=ec.kind, gamma=ec.gamma,
                         lat=[None if not np.isfinite(v) else float(v) for v in la[::7]],
                         lon=[None if not np.isfinite(v) else float(v) for v in lo[::7]],
                         dur=dur, glat=glat, glon=glon))
    json.dump(rows, open(cache, "w"))
    return rows


KIND_AR = {"total": "كلي", "annular": "حلقي", "hybrid": "هجين", "partial": "جزئي"}
KIND_COL = {"total": BLUE[10], "annular": SUN_DEEP, "hybrid": "#7a4fc2", "partial": "#9a9890"}


def fig_counts(cat):
    from collections import Counter
    c = Counter(r["kind"] for r in cat)
    fig = page(8.6, 5.0)
    header(fig, f"{A(len(cat))} كسوفًا للشمس بين ١٩٠١ و٢٠٥٠", "توزيع الكسوفات حسب النوع، وعددها في كل عقد")
    ax = fig.add_axes([0.58, 0.14, 0.36, 0.62])
    kinds = ["total", "annular", "hybrid", "partial"]
    vals = [c[k] for k in kinds]
    ax.barh(range(4), vals, color=[KIND_COL[k] for k in kinds], height=0.6)
    ax.set_yticks(range(4))
    ax.set_yticklabels([KIND_AR[k] for k in kinds], fontsize=11)
    for i, v in enumerate(vals):
        ax.text(v + 2, i, A(v), va="center", ha="right", fontsize=10)
    ax.invert_xaxis()
    ax.yaxis.tick_right()
    style_axes(ax, grid=False)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax2 = fig.add_axes([0.06, 0.14, 0.46, 0.62])
    dec = np.arange(1900, 2050, 10)
    for j, k in enumerate(kinds):
        h = [sum(1 for r in cat if r["kind"] == k and d <= r["date"][0] < d + 10) for d in dec]
        bottom = [sum(sum(1 for r in cat if r["kind"] == kk and d <= r["date"][0] < d + 10) for kk in kinds[:j]) for d in dec]
        ax2.bar(range(len(dec)), h, bottom=bottom, color=KIND_COL[k], width=0.75, edgecolor=PAPER, lw=0.8)
    ax2.set_xticks(range(0, len(dec), 3))
    ax2.set_xticklabels([A(d) for d in dec[::3]], fontsize=8.5)
    ax2.set_ylabel("العدد في العقد")
    style_axes(ax2)
    arabic_ticks(ax2, x=False)
    footer(fig, SRC + "؛ عدد الكسوفات في السنة بين ٢ و٥.")
    save(fig, CH, "eclipse_statistics", "إحصاء كسوفات الشمس ١٩٠١–٢٠٥٠ حسب النوع والعقد (محسوب).", "chart")


def fig_central_paths(cat, y0=2001, y1=2050):
    import geopandas as gpd
    from common import ROOT
    world = gpd.read_file(f"{ROOT}/data/countries_world.geojson")
    fig = page(9.5, 5.8)
    header(fig, f"مسارات الكسوفات المركزية {A(y0)}–{A(y1)}", "الكلية بالأزرق والحلقية بالبرتقالي والهجينة بالبنفسجي؛ لاحظ ندرة المرور بأي موقع بعينه")
    ax = fig.add_axes([0.03, 0.06, 0.94, 0.76])
    world.plot(ax=ax, color="#f1efea", edgecolor="#cfccc4", lw=0.3)
    ax.set_facecolor("#e8eef3")
    for r in cat:
        if not (y0 <= r["date"][0] <= y1) or r["kind"] == "partial":
            continue
        lo = np.array([np.nan if v is None else v for v in r["lon"]])
        la = np.array([np.nan if v is None else v for v in r["lat"]])
        lo[np.where(np.abs(np.diff(lo)) > 180)[0]] = np.nan
        is27 = r["date"][:3] == [2027, 8, 2]
        ax.plot(lo, la, color=RED if is27 else KIND_COL[r["kind"]], lw=2.6 if is27 else 1.1, alpha=1 if is27 else 0.85)
        if is27:
            ax.text(25, 32, "٢٠٢٧", color=RED, fontweight="bold", fontsize=11, path_effects=halo())
    ax.set_xlim(-180, 180)
    ax.set_ylim(-90, 90)
    ax.set_xlabel("")
    ax.set_ylabel("")
    ax.set_xticks([])
    ax.set_yticks([])
    footer(fig, SRC)
    save(fig, CH, f"central_paths_{y0}_{y1}", f"خطوط مركز جميع الكسوفات الكلية والحلقية والهجينة {A(y0)}–{A(y1)} (محسوبة).", "map")


# ------------------------------------------------------------------ sky during totality (computed)
BRIGHT_STARS = [  # name, RA hours, Dec deg (J2000), magnitude
    ("الشِّعرى اليمانية", 6.7525, -16.716, -1.46), ("سهيل", 6.3992, -52.696, -0.74), ("السماك الرامح", 14.2610, 19.182, -0.05),
    ("العيوق", 5.2782, 45.998, 0.08), ("رجل الجبار", 5.2423, -8.202, 0.13), ("الشعرى الشامية", 7.6550, 5.225, 0.34),
    ("منكب الجوزاء", 5.9195, 7.407, 0.5), ("الدبران", 4.5987, 16.509, 0.85), ("السماك الأعزل", 13.4199, -11.161, 0.97),
    ("رأس التوأم المؤخر", 7.7553, 28.026, 1.14), ("قلب الأسد", 10.1395, 11.967, 1.35), ("رأس التوأم المقدم", 7.5767, 31.888, 1.58),
    ("الفرد", 9.4598, -8.659, 1.98), ("ذنب الأسد", 11.8177, 14.572, 2.14), ("النسر الواقع", 18.6156, 38.784, 0.03),
]


def fig_sky_at_totality():
    """Sky over Luxor at mid-totality: looking up, north at top, east on the LEFT (computed with DE421)."""
    from skyfield.api import Star, wgs84
    from skyfield.magnitudelib import planetary_magnitude
    ts, eph = besselian.ephemeris()
    t = ts.ut1(2027, 8, 2, 10, 5, 19)
    obs = (eph["earth"] + wgs84.latlon(25.6872, 32.6396)).at(t)
    sun = obs.observe(eph["sun"]).apparent()
    sa, sz, _ = sun.altaz()
    BG = "#0b1a33"
    fig = page(8.2, 10.2, "#06101f")
    header(fig, "سماء الأقصر لحظة ذروة الكلية", "١٣:٠٥ بتوقيت مصر الصيفي — منظر إلى أعلى: الشمال فوق والشرق يسارًا",
           color="white", sub_color="#c9d3e3")
    ax = fig.add_axes([0.09, 0.265, 0.82, 0.59], projection="polar")
    ax.set_facecolor(BG)
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(1)            # azimuth increases counter-clockwise: east on the left (looking up)
    ax.set_rlim(0, 80)
    ax.set_yticks([30, 60])
    ax.set_yticklabels([])
    ax.grid(color="#2a3d5c", lw=0.6)
    ax.set_xticks(np.radians([0, 90, 180, 270]))
    ax.set_xticklabels(["شمال", "شرق", "جنوب", "غرب"], color="#c9d3e3", fontsize=11)
    for r, lab in [(30, "٦٠°"), (60, "٣٠°")]:
        ax.text(np.radians(340), r, lab, color="#6c7d99", fontsize=8, ha="center", va="center")

    def pos(alt, az):
        return np.radians(az), 90 - alt

    th, rr = pos(sa.degrees, sz.degrees)
    ax.plot(th, rr, marker="o", ms=15, color="black", mec=CORONA, mew=3, zorder=8)
    ax.annotate("الشمس المكسوفة", (th, rr), xytext=(-25, -60), textcoords="offset points", color=CORONA, fontsize=10.5,
                ha="center", zorder=9, path_effects=halo(2.5, BG), arrowprops=dict(arrowstyle="-", color=CORONA, lw=0.8))
    # bright stars first (labels small, below the marker)
    for name, ra, dec, mag in BRIGHT_STARS:
        a, z, _ = obs.observe(Star(ra_hours=ra, dec_degrees=dec)).apparent().altaz()
        if a.degrees > 12:
            th, rr = pos(a.degrees, z.degrees)
            ax.plot(th, rr, marker="*", ms=max(5, 12 - 2.5 * mag), color="white", zorder=6)
            if name == "رأس التوأم المقدم":
                continue
            if name == "رأس التوأم المؤخر":   # beside the star, clear of Mercury's and Venus's leader lines
                ax.annotate(name, (th, rr), xytext=(8, 0), textcoords="offset points", color="#9aa6b8", fontsize=8.4,
                            ha="left", va="center", zorder=6, path_effects=halo(2.5, BG))
                continue
            ax.annotate(name, (th, rr), xytext=(0, -9), textcoords="offset points", color="#9aa6b8", fontsize=8.4,
                        ha="center", va="top", zorder=6, path_effects=halo(2.5, BG))
    planets = [("venus", "الزهرة", "#fff4c2", 12, (-40, 55)), ("mercury", "عطارد", "#f0c987", 8, (58, -30)),
               ("mars", "المريخ", "#ff8a65", 8, (-30, 26)), ("jupiter barycenter", "المشتري", "#ffe8c2", 10, (-46, 42)),
               ("saturn barycenter", "زحل", "#e8d8a8", 8, (0, 20))]
    rows = []
    for key, name, col, ms, off in planets:
        app = obs.observe(eph[key]).apparent()
        a, z, _ = app.altaz()
        sep = app.separation_from(sun).degrees
        try:
            mag = float(planetary_magnitude(app))
        except Exception:
            mag = float("nan")
        side = "غرب" if ((z.degrees - sz.degrees + 540) % 360 - 180) > 0 else "شرق"   # azimuth grows towards the west in the south
        rows.append((name, a.degrees, z.degrees, sep, mag, side, col))
        if a.degrees > 10:
            th, rr = pos(a.degrees, z.degrees)
            ax.plot(th, rr, marker="o", ms=ms, color=col, mec="white", mew=0.6, zorder=7)
            ax.annotate(name, (th, rr), xytext=off, textcoords="offset points", color=col, fontsize=12, ha="center",
                        va="center", fontweight="bold", zorder=9, path_effects=halo(2.5, BG),
                        arrowprops=dict(arrowstyle="-", color=col, lw=0.9, shrinkA=0, shrinkB=4))
    # table of planets
    tab = fig.add_axes([0.06, 0.05, 0.88, 0.17])
    tab.axis("off")
    cols = [(0.97, "الكوكب"), (0.78, "الارتفاع"), (0.60, "السمت"), (0.40, "البعد عن الشمس"), (0.16, "القدر")]
    for x, c in cols:
        tab.text(x, 0.92, c, ha="right", va="center", color=SUN, fontsize=10, fontweight="bold")
    for i, (name, alt, az, sep, mag, side, col) in enumerate(rows):
        y = 0.74 - i * 0.17
        vis = alt > 0
        tab.text(0.97, y, name, ha="right", va="center", color=col, fontsize=10, fontweight="bold")
        tab.text(0.78, y, (A(f"{alt:.0f}") + "°") if vis else "تحت الأفق", ha="right", va="center", color="white", fontsize=9.6)
        tab.text(0.60, y, A(f"{az:.0f}") + "°" if vis else "—", ha="right", va="center", color="white", fontsize=9.6)
        tab.text(0.40, y, f"{A(f'{sep:.0f}')}° {side} الشمس", ha="right", va="center", color="white", fontsize=9.6)
        tab.text(0.16, y, A(f"{mag:+.1f}").replace("+", "+") if np.isfinite(mag) else "—", ha="right", va="center",
                 color="white", fontsize=9.6)
    fig.text(0.5, 0.022, "مركز الدائرة سمت الرأس، والحافة على ارتفاع ١٠° فوق الأفق. السمت يُقاس من الشمال نحو الشرق. "
             "حُسبت المواقع من تقويم JPL DE421.", ha="center", color="#8a96a8", fontsize=8.2)
    save(fig, CH, "sky_during_totality_luxor", "خريطة سماء الأقصر لحظة ذروة الكلية: مواقع الكواكب والنجوم الساطعة (محسوبة).", "chart")


def fig_light_levels():
    fig = page(8.6, 5.0)
    header(fig, "كم تُظلم السماء؟", "شدة الإضاءة التقريبية (لوكس) على مقياس لوغاريتمي")
    ax = fig.add_axes([0.05, 0.12, 0.55, 0.66])
    items = [("ضوء الشمس المباشر ظهرًا", 1e5), ("نهار غائم", 1e4), ("مكتب مضاء", 500), ("كسوف جزئي ٩٩٪ (تقريبًا)", 1e3),
             ("بعد الغروب بنصف ساعة (الشفق المدني)", 3), ("أثناء الكسوف الكلي", 1), ("ضوء البدر", 0.2)]
    items.sort(key=lambda r: r[1])
    ax.barh(range(len(items)), [v for _, v in items], color=[NAVY if "الكلي" in n else BLUE[6] for n, _ in items], height=0.6)
    ax.set_xscale("log")
    ax.set_yticks(range(len(items)))
    ax.set_yticklabels([n for n, _ in items], fontsize=9.5)
    ax.yaxis.tick_right()
    ax.invert_xaxis()
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: A(f"{v:g}")))
    style_axes(ax)
    footer(fig, "قيم تقريبية متوسطة لأغراض المقارنة؛ تختلف إضاءة الكلية بحسب حجم الظل والسحب والمسافة عن حافة المسار.")
    save(fig, CH, "light_levels", "مقارنة تقريبية لشدة الإضاءة أثناء الكسوف الكلي بمواقف يومية.", "chart")


def fig_what_changes():
    fig = page(8.6, 5.6)
    ax = canvas(fig)
    header(fig, "ما الذي يتغير من حولك أثناء الكلية؟")
    items = [("🌡", "تنخفض الحرارة بضع درجات مئوية"), ("💨", "قد تتغير الرياح وتهدأ فجأة"), ("🌅", "غروب على مدى ٣٦٠° حول الأفق"),
             ("✦", "تظهر الزهرة والكواكب اللامعة"), ("🐦", "تصمت الطيور وتعود الحيوانات إلى مأواها"), ("🌸", "تنغلق بعض الأزهار"),
             ("〰", "تتراقص الأحزمة الظلية على الجدران"), ("👁", "تتسع حدقات العين مع الظلام المفاجئ")]
    for i, (ico, txt) in enumerate(items):
        col, row = i % 2, i // 2
        x = 0.95 - col * 0.46
        y = 0.74 - row * 0.17
        card(ax, x - 0.44, y - 0.06, 0.44, 0.12)
        number_badge(ax, x - 0.04, y, i + 1, color=BLUE[8 if i % 2 else 6])
        ax.text(x - 0.08, y, txt, ha="right", va="center", fontsize=10.5)
    footer(fig, "ملاحظات شائعة سجلها الراصدون في كسوفات سابقة؛ تصلح موضوعًا لتجارب الطلاب الميدانية.")
    save(fig, CH, "what_changes", "تغيرات بيئية يلاحظها الراصدون أثناء الكسوف الكلي.")


def fig_facts_cards():
    for title, rows, slug, cap in [
        ("بطاقة تعريف: القمر", [("القطر", "٣٤٧٥ كم"), ("متوسط البعد", "٣٨٤٤٠٠ كم"), ("أقرب بعد (الحضيض)", "≈ ٣٥٦٥٠٠ كم"),
                                ("أبعد بعد (الأوج)", "≈ ٤٠٦٧٠٠ كم"), ("الشهر الاقتراني", "٢٩٫٥٣ يومًا"), ("ميل المدار", "≈ ٥٫١°"),
                                ("يبتعد عن الأرض", "≈ ٣٫٨ سم سنويًا")], "moon_facts", "بطاقة حقائق عن القمر."),
        ("بطاقة تعريف: الشمس", [("القطر", "≈ ١٫٣٩ مليون كم"), ("متوسط البعد", "١٤٩٫٦ مليون كم"), ("حرارة السطح", "≈ ٥٨٠٠ كلفن"),
                                ("حرارة اللب", "≈ ١٥ مليون كلفن"), ("حرارة الهالة", "١–٣ ملايين كلفن"), ("زمن وصول ضوئها", "≈ ٨ دقائق و٢٠ ثانية"),
                                ("العمر", "≈ ٤٫٦ مليار سنة")], "sun_facts", "بطاقة حقائق عن الشمس.")]:
        fig = page(6.0, 6.0, NAVY)
        ax = canvas(fig)
        header(fig, title, color="white")
        if "القمر" in title:
            moon_disk(ax, 0.20, 0.82, 0.07, color="#9aa6b8")
        else:
            sun_disk(ax, 0.20, 0.82, 0.07)
        for i, (k, v) in enumerate(rows):
            y = 0.66 - i * 0.09
            ax.plot([0.06, 0.94], [y - 0.04, y - 0.04], color="#2a3d5c", lw=0.8)
            ax.text(0.94, y, k, ha="right", va="center", color="#c9d3e3", fontsize=11)
            ax.text(0.06, y, v, ha="left", va="center", color="white", fontsize=11.5, fontweight="bold")
        save(fig, CH, slug, cap)


def fig_future():
    fig = page(8.6, 6.6, NAVY)
    ax = canvas(fig)
    header(fig, "هل ستبقى الكسوفات الكلية إلى الأبد؟", "القمر يبتعد عنا ببطء، فيصغر في سمائنا شيئًا فشيئًا",
           color="white", sub_color="#c9d3e3")
    para(ax, 0.95, 0.835, "يبتعد القمر عن الأرض نحو ٣٫٨ سنتيمتر كل عام. ونعرف ذلك بدقة لأن العلماء يطلقون أشعة ليزر نحو مرايا "
         "صغيرة تركها رواد أبولو على سطح القمر، ثم يقيسون زمن عودتها. ومع ابتعاد القمر يصغر قرصه في السماء، فتقل الكسوفات "
         "الكلية وتكثر الحلقية، حتى يأتي يوم — بعد مئات الملايين من السنين — لا يستطيع فيه القمر أن يغطي الشمس كلها.",
         width=96, size=11, color="#e6ebf2", linespacing=1.5)
    # laser ranging sketch
    ey, mx = 0.52, 0.78
    ax.add_patch(Circ(ax, (0.16, ey), 0.055, fc="#2a78d6", ec="white", lw=1, zorder=3))
    ax.text(0.16, ey - 0.12, "الأرض", ha="center", color="white", fontsize=10)
    ax.add_patch(Circ(ax, (mx, ey), 0.03, fc="#c9ccd3", ec="white", lw=1, zorder=3))
    ax.text(mx, ey - 0.09, "القمر اليوم", ha="center", color="white", fontsize=10)
    ax.add_patch(Circ(ax, (mx + 0.10, ey), 0.03, fc="none", ec="#9aa6b8", lw=1, ls="--", zorder=3))
    ax.text(mx + 0.10, ey - 0.09, "لاحقًا", ha="center", color="#9aa6b8", fontsize=10)
    ax.plot([0.22, mx - 0.03], [ey + 0.012, ey + 0.012], color="#ff5a5a", lw=1.4)
    ax.plot([0.22, mx - 0.03], [ey - 0.012, ey - 0.012], color="#ff5a5a", lw=1.4, ls=":")
    ax.text((0.22 + mx) / 2, ey + 0.04, "ليزر يذهب إلى المرايا ويعود", ha="center", color="#ffb0b0", fontsize=9.5)
    arrow(ax, mx + 0.035, ey + 0.065, mx + 0.095, ey + 0.065, color="#ffcf70", lw=1.6)
    ax.text(mx + 0.065, ey + 0.09, "٣٫٨ سم كل عام", ha="center", color="#ffcf70", fontsize=9.5, fontweight="bold")
    # the Moon against the Sun, now and later (Moon/Sun size ratio at a typical distance)
    rows = [("اليوم", "الكلية ممكنة", 1.03), ("بعد نحو ٣٠٠ مليون سنة", "الكلية نادرة", 0.995), ("بعد نحو ٦٠٠ مليون سنة", "حلقي فقط", 0.96)]
    for k, (when, what, ratio) in enumerate(rows):
        cx, r = 0.80 - k * 0.30, 0.075
        sun = sun_disk(ax, cx, 0.20, r, glow=False)
        if ratio >= 1:
            corona(ax, cx, 0.20, r, extent=0.5, strength=0.8)
        moon_disk(ax, cx, 0.20, r * ratio, color=NAVY, clip=sun)
        ax.text(cx, 0.065, when, ha="center", color="white", fontsize=10, fontweight="bold")
        ax.text(cx, 0.025, what, ha="center", color="#ffcf70", fontsize=9.5)
    footer(fig, "الأزمنة تقديرات تقريبية؛ تتوقف على تطور مدار القمر وعلى قطر الشمس الذي يكبر هو الآخر ببطء.", color="#8a96a8")
    save(fig, CH, "future_of_eclipses", "ابتعاد القمر التدريجي ومستقبل الكسوفات الكلية.")


def fig_top_view_seasons():
    fig = page(8.0, 6.0, NAVY)
    ax = canvas(fig)
    header(fig, "خط العقد ومواسم الكسوف", "مرتين كل عام تقريبًا يتجه خط العقد نحو الشمس فيبدأ موسم كسوف يدوم نحو ٣٤ يومًا",
           color="white", sub_color="#c9d3e3")
    cx, cy = 0.5, 0.42
    sun_disk(ax, cx, cy, 0.05)
    th = np.linspace(0, 2 * np.pi, 400)
    ax.plot(cx + 0.36 * np.cos(th), cy + 0.30 * np.sin(th), color="#2a3d5c", lw=1)
    for k, ang in enumerate(np.radians([0, 90, 180, 270])):
        ex, ey = cx + 0.36 * np.cos(ang), cy + 0.30 * np.sin(ang)
        ax.add_patch(Circ(ax, (ex, ey), 0.022, fc="#3987e5", zorder=4))
        dx, dy = 0.07 * np.cos(np.radians(35)), 0.07 * np.sin(np.radians(35))
        ax.plot([ex - dx, ex + dx], [ey - dy, ey + dy], color=RED, lw=1.6, zorder=5)
        aligned = k in (0, 2)
        ax.text(ex, ey - 0.07, "موسم كسوف" if aligned else "لا كسوف", ha="center",
                color=SUN if aligned else "#8a96a8", fontsize=10, fontweight="bold" if aligned else "normal")
    ax.text(0.05, 0.84, "الخط الأحمر: خط العقد\n(يدور ببطء دورة كاملة كل ١٨٫٦ سنة)", ha="left", va="top",
            multialignment="right", color="#ff9b94", fontsize=9.5, linespacing=1.5)
    footer(fig, "رسم تخطيطي غير مقيس؛ يبين ثبات اتجاه خط العقد تقريبًا أثناء دوران الأرض حول الشمس.", color="#8a96a8")
    save(fig, CH, "node_line_seasons", "اتجاه خط العقد وتفسير حدوث موسمين للكسوف كل عام.")


# ------------------------------------------------------------------ NASA photographs (open, public domain)
NASA_PLATES = [
    ("diamond_ring", "الخاتم الماسي (Diamond Ring)",
     "قبل الكلية بلحظات وبعدها مباشرة يبقى من قرص الشمس نقطة واحدة متوهجة تطل من وادٍ على حافة القمر، وحولها حلقة الهالة "
     "الخافتة، فيبدو المشهد كخاتم تعلوه ماسة. وهو إشارة البدء والانتهاء: عند ظهوره الثاني يجب إعادة النظارة فورًا."),
    ("baily_beads", "حبات بيلي (Baily's Beads)",
     "حافة القمر ليست ملساء بل تتخللها جبال ووديان؛ فقبل الكلية بثوانٍ يتسلل ضوء الشمس عبر الوديان فقط فيظهر كعقد من الخرز المضيء. "
     "سُمّيت باسم الفلكي الإنجليزي فرانسيس بيلي الذي وصفها عام ١٨٣٦."),
    ("corona", "الهالة الشمسية (Corona)",
     "حين يحجب القمر قرص الشمس كله تظهر الهالة: الغلاف الخارجي للشمس، أخفت من القرص بنحو مليون مرة، وتبلغ حرارته ملايين الدرجات. "
     "شكل أشرطتها يتبع المجال المغناطيسي للشمس، ويختلف من كسوف لآخر حسب دورة النشاط الشمسي."),
    ("prominences", "الشواظ والكروموسفير (Prominences & Chromosphere)",
     "على حافة القمر خلال الكلية تظهر ألسنة وردية حمراء هي الشواظ الشمسية: سحب من غاز الهيدروجين يحملها المجال المغناطيسي فوق "
     "سطح الشمس، وتحتها شريط رقيق وردي هو الكروموسفير الذي لا يُرى بالعين إلا لثوانٍ عند بداية الكلية ونهايتها."),
    ("partial_sequence", "مراحل الكسوف (Eclipse Sequence)",
     "صورة مركّبة من لقطات متتابعة بفواصل زمنية ثابتة، تُظهر القمر وهو يأكل قرص الشمس تدريجيًا حتى الكلية ثم ينحسر عنه. "
     "ويمكن صنع مثلها بالكاميرا الثابتة مع مرشح شمسي كما يشرح فصل التصوير."),
    ("iss_shadow", "ظل القمر من الفضاء (Umbra from the ISS)",
     "من محطة الفضاء الدولية يبدو ظل القمر بقعة داكنة ضبابية الحواف تزحف فوق سطح الأرض بسرعة تتجاوز ألفي كيلومتر في الساعة. "
     "ويوم ٢ أغسطس ٢٠٢٧ ستعبر بقعة كهذه صعيد مصر في نحو ربع ساعة."),
    ("dscovr_shadow", "الظل من مليون ونصف كيلومتر (DSCOVR/EPIC)",
     "تلتقط كاميرا EPIC على القمر الصناعي DSCOVR، من نقطة لاغرانج الأولى بين الأرض والشمس، صورًا لنصف الكرة الأرضية المضيء كله، "
     "فيظهر ظل القمر بقعة صغيرة داكنة تعبر القارات."),
    ("iss_transit", "محطة الفضاء تعبر الشمس (ISS Transit)",
     "تصوير بمرشح شمسي لمحطة الفضاء الدولية وهي تعبر قرص الشمس أثناء الكسوف الجزئي في أقل من ثانية؛ "
     "ويتطلب تخطيطًا دقيقًا لموقع المصوّر ومعدات مزودة بمرشح آمن."),
    ("citizen_science", "علم المواطن: قياس الطقس أثناء الكسوف (Citizen Science)",
     "طلاب يسجلون درجة الحرارة والرطوبة والرياح كل بضع دقائق طوال الكسوف ضمن مشروع علمي بالتعاون مع ناسا. "
     "ويمكن لأي مدرسة في مصر أن تكرر هذه التجربة يوم ٢ أغسطس ٢٠٢٧ بميزان حرارة وساعة ودفتر، كما يشرح فصل التجارب."),
    ("orion", "الكسوف من مركبة أوريون (Artemis II)",
     "في ٦ أبريل ٢٠٢٦، وأثناء تحليق طاقم أرتميس ٢ حول القمر، اصطفّت الشمس خلف القمر كما تُرى من المركبة، فشاهد الرواد كسوفًا "
     "لا يُرى من الأرض: حافة القمر المظلمة تحجب الشمس ويتسرب من خلفها توهج الهالة."),
    ("viewing", "المشاهدة الآمنة (Safe Viewing)",
     "نظارات الكسوف المطابقة للمواصفة ISO 12312-2 هي الوسيلة الآمنة للنظر إلى الشمس في المراحل الجزئية، "
     "ولا تُخلع إلا في أثناء الكلية التامة."),
]


# (x0, x1, y0, y1) fractions: enlarge small subjects
PLATE_CREDIT = {"dscovr_shadow": "NASA/NOAA DSCOVR EPIC", "iss_shadow": "NASA/JSC (ISS Expedition 71)",
                "orion": "NASA/JSC (Artemis II)"}
PLATE_DATE = {"dscovr_shadow": "2017-08-21", "orion": "2026-04-06"}
PLATE_CROPS = {"baily_beads": (0.18, 0.82, 0.05, 0.95), "diamond_ring": (0.15, 0.85, 0.0, 1.0),
               "partial_sequence": (0.25, 1.0, 0.0, 0.75)}


def fig_nasa_plates():
    """One page per open NASA photograph, when the images were fetched (scripts/fetch_nasa_images.py)."""
    import json
    import os
    from common import ROOT
    d = os.path.join(ROOT, "data", "nasa_images")
    cp = os.path.join(d, "credits.json")
    if not os.path.exists(cp):
        print("NASA photographs not downloaded; run scripts/fetch_nasa_images.py")
        return
    credits = json.load(open(cp, encoding="utf-8"))
    for key, title, text in NASA_PLATES:
        f = os.path.join(d, f"{key}.jpg")
        if key not in credits or not os.path.exists(f):
            continue
        cr = credits[key]
        img = plt.imread(f)
        if key in PLATE_CROPS:
            x0, x1, y0, y1 = PLATE_CROPS[key]
            H0, W0 = img.shape[:2]
            img = img[int(y0 * H0):int(y1 * H0), int(x0 * W0):int(x1 * W0)]
        h, w = img.shape[:2]
        W = 8.4
        ph = min(W * 0.92 * h / w, 7.0)
        H = ph + 3.0
        fig = page(W, H, NAVY)
        header(fig, title, "صورة مفتوحة المصدر من مكتبة ناسا للصور", color="white", sub_color="#c9d3e3")
        pw = ph * w / h / W
        ax = fig.add_axes([(1 - pw) / 2, 1.95 / H, pw, ph / H])
        ax.imshow(img)
        ax.axis("off")
        fig.text(0.965, 1.75 / H, wrap(text, 100), ha="right", va="top", fontsize=10, color="white", linespacing=1.25)
        who = PLATE_CREDIT.get(key) or cr.get("photographer", "").strip("() ") or cr.get("center") or "NASA"
        who = who if who.upper().startswith("NASA") else "NASA/" + who
        footer(fig, f"الصورة: {who} — {cr['nasa_id']} ({PLATE_DATE.get(key, cr.get('date', ''))}) | images.nasa.gov — مادة ناسا متاحة للاستخدام مع ذكر المصدر.",
               color="#c9d3e3")
        save(fig, CH, f"nasa_{key}", f"{title}: صورة ناسا ({who}).", "photo")


OPEN_PLATES = [
    ("eso_lasilla_sequence", "كسوف من البداية إلى النهاية في صورة واحدة",
     "صورة متتابعة لكسوف ٢ يوليو ٢٠١٩ الكلي فوق مرصد لاسيا في صحراء أتاكاما بتشيلي: أهلّة الكسوف الجزئي تتعاقب على امتداد مسار "
     "الشمس، وفي وسطها الهالة البيضاء لحظة الكلية. ويمكن صنع مثلها في مصر يوم ٢ أغسطس ٢٠٢٧ بكاميرا ثابتة ومرشح شمسي."),
    ("eso_lasilla_totality", "غروب في كل الاتجاهات (Horizon glow)",
     "أثناء الكلية تُظلم السماء فوق الرأس، بينما يتوهج الأفق كله بلون الغروب البرتقالي، لأن الضوء يأتي من خارج ظل القمر على بعد "
     "عشرات الكيلومترات. وفي الأعلى الهالة الشمسية تحيط بقرص القمر الأسود."),
    ("sdo_flare_earth_scale", "الشمس عن قرب: الأرض بالمقياس نفسه",
     "صورة بالأشعة فوق البنفسجية من مرصد ديناميكا الشمس (SDO) تُظهر انفجارًا بلازميًا على سطح الشمس، والنقطة الصغيرة في الأسفل "
     "هي الأرض بالمقياس الحقيقي. هذه الطاقة المغناطيسية هي ما يشكّل أشرطة الهالة التي نراها أثناء الكسوف."),
    ("sdo_flare_2012", "توهج شمسي (Solar flare)",
     "التوهج الشمسي انفجار مفاجئ في الغلاف الجوي للشمس يطلق طاقة هائلة وجسيمات مشحونة. هذه الصورة لتوهج ٦ يوليو ٢٠١٢ من SDO؛ "
     "والمجالات المغناطيسية نفسها ترفع الشواظ التي تظهر وردية على حافة القمر أثناء الكلية."),
    ("trace_coronal_loops", "حلقات الهالة (Coronal loops)",
     "نوافير من غاز تبلغ حرارته ملايين الدرجات تتبع خطوط المجال المغناطيسي فوق سطح الشمس، كما صوّرها القمر الصناعي TRACE. "
     "وهذا يفسر جزئيًا لغز الهالة: لماذا تكون أسخن بمئات المرات من السطح المرئي."),
    ("soho_lasco_cme", "انبعاث كتلي إكليلي (Coronal mass ejection)",
     "يحجب جهاز LASCO على مرصد SOHO قرص الشمس بقرص معدني فيصنع «كسوفًا صناعيًا» دائمًا. وفي هذه الصورة (٨ يناير ٢٠٠٢) فقاعة "
     "هائلة من البلازما تنطلق في الفضاء. ومع ذلك تبقى الهالة الداخلية القريبة من الشمس أوضح أثناء الكسوف الطبيعي."),
]


def fig_open_plates():
    """Open-licence images (ESO CC BY 4.0, NASA/ESA) as reproduced in Littmann & Espenak, Totality (2024)."""
    import json
    import os
    from common import ROOT
    d = os.path.join(ROOT, "data", "open_images")
    credits = json.load(open(os.path.join(d, "credits.json"), encoding="utf-8"))
    for key, title, text in OPEN_PLATES:
        cr = credits[key]
        img = plt.imread(os.path.join(d, f"{key}.jpg"))
        h, w = img.shape[:2]
        W = 8.4
        ph = min(W * 0.92 * h / w, 7.0)
        H = ph + 3.0
        fig = page(W, H, NAVY)
        header(fig, title, "صورة مفتوحة الترخيص", color="white", sub_color="#c9d3e3")
        pw = ph * w / h / W
        ax = fig.add_axes([(1 - pw) / 2, 1.95 / H, pw, ph / H])
        ax.imshow(img, cmap="gray" if img.ndim == 2 else None)
        ax.axis("off")
        fig.text(0.965, 1.75 / H, wrap(text, 100), ha="right", va="top", fontsize=10, color="white", linespacing=1.25)
        when = f" ({cr['date']})" if cr.get("date") else ""
        footer(fig, f"الصورة: {cr['credit']}{when} — الترخيص: {cr['license']}.", color="#c9d3e3")
        save(fig, CH, f"open_{key}", f"{title} — {cr['credit']}.", "photo")


def main():
    fig_coincidence()
    fig_scale()
    fig_apparent_sizes()
    fig_moon_orbit()
    fig_shadows()
    fig_types()
    fig_solar_vs_lunar()
    fig_inclination()
    fig_top_view_seasons()
    fig_seasons_2027()
    fig_eclipse_calendar(eclipse_catalogue(), 2027, 2049)
    fig_contacts()
    fig_phenomena_timeline()
    fig_diamond_ring()
    fig_bailys_beads()
    fig_corona_anatomy()
    fig_sun_structure()
    fig_facts_cards()
    fig_shadow_speed()
    fig_umbra_cone()
    fig_gamma()
    fig_magnitude_vs_obscuration()
    fig_saros_explained()
    S = saros136()
    fig_saros136_map(S)
    fig_saros136_durations(S)
    cat = eclipse_catalogue()
    fig_counts(cat)
    fig_central_paths(cat, 1951, 2000)
    fig_central_paths(cat, 2001, 2050)
    fig_sky_at_totality()
    fig_light_levels()
    fig_what_changes()
    fig_future()
    fig_nasa_plates()
    fig_open_plates()
    write_catalogue("ch1")


if __name__ == "__main__":
    main()
