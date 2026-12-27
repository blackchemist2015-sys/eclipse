"""Four extra maps for chapter 4 (the eclipse of 2 August 2027), added to the author's master.

python3 ch4_extra_maps.py   ->  book/figures/ch4x/fig_4x_0N_*.png
"""
import numpy as np

import mapkit as MK
from common import (BLUE, INK, INK2, NAVY, ORANGE, PAPER, RED, SUN, footer, halo, header, plt, save)
from eclipse2027 import besselian, circumstances as C, i18n as I
from eclipse2027.places import CITIES, EGYPT_CITIES

CH = "4x"
UTC = 3
B = besselian.elements()
T0 = besselian.T0_UT_HOURS
SRC = "المصدر: حسابات المؤلف من عناصر بِسِل المنشورة لدى ناسا (إسبيناك، ΔT = ٧٦ ث)؛ الحدود: Natural Earth."
NILE = ("Cairo", "Alexandria", "Luxor", "Aswan", "Sohag", "Asyut", "Qena", "Minya", "Hurghada", "Marsa Alam",
        "Kharga", "Siwa", "Bawiti (Bahariya)", "Edfu", "Kom Ombo", "Safaga", "El Quseir", "Nag Hammadi", "Esna",
        "Farafra", "Dakhla (Mut)", "Beni Suef", "Faiyum", "Abu Simbel", "Port Said", "Suez", "Sharm El Sheikh",
        "Marsa Matruh", "Berenice", "Tahta")


def egypt_pts(names=NILE):
    out = []
    for n, g, la, lo, own in EGYPT_CITIES:
        if n in names:
            out.append((I.place(n).split(" (")[0], la, lo))
    return out


def label_pts(ax, pts, text_of, size=8.2):
    for name, la, lo in pts:
        r = C.local_circumstances(B, np.array([la]), np.array([lo]))
        ax.plot(lo, la, "o", ms=4.2, mfc=INK, mec="white", mew=1, zorder=9)
        MK.place_label(ax, name + text_of(r), (lo, la), size=size, zorder=10)
    MK.declutter(ax)


# ------------------------------------------------------------------ 1 the shadow over the Arab world, every 15 minutes
def map_arab_track():
    lon0, lon1, lat0, lat1 = -12.0, 56.0, 6.0, 42.0
    fig = plt.figure(figsize=(9.0, 6.4), facecolor=PAPER)
    ax = fig.add_axes([0.03, 0.10, 0.94, 0.70])
    MK.base(ax, lon0, lon1, lat0, lat1, highlight=("EGY",), admin1=(), labels=False, towns=0)
    MK.field(ax, B, lon0, lon1, lat0, lat1, n=420, obs_lines=True, fill=True, dur=False)
    MK.path(ax, B, -1.75, 2.0)
    # the centre of the shadow every 15 minutes, labelled in Egypt time
    first = np.ceil((T0 - 1.75 + UTC) * 4) / 4
    for hh in np.arange(first, T0 + 2.0 + UTC, 0.25):
        la, lo = C.central_line(B, np.array([hh - UTC - T0]))
        if not np.isfinite(la[0]) or not (lon0 < lo[0] < lon1):
            continue
        r = C.local_circumstances(B, la, lo)
        ax.plot(lo[0], la[0], "o", ms=6.5, mfc=SUN, mec=INK, mew=0.8, zorder=11)
        whole = abs(hh * 4 - round(hh * 4)) < 1e-6 and abs(hh - round(hh)) < 1e-6
        txt = I.fmt_time(hh, seconds=False) + ("\n" + I.fmt_dur(r["duration_s"][0]) if whole or hh in (12.75, 13.0) else "")
        ax.annotate(txt, (lo[0], la[0]), xytext=(0, 9), textcoords="offset points", ha="center", va="bottom",
                    fontsize=7.8, fontweight="bold" if whole else "normal", color=INK, path_effects=halo(2.2), zorder=12)
    names = {"Tangier": "طنجة", "Tunis": "تونس", "Benghazi": "بنغازي", "Luxor": "الأقصر", "Jeddah": "جدة",
             "Mecca": "مكة المكرمة", "Abha": "أبها", "Cairo": "القاهرة", "Algiers": "الجزائر", "Tripoli": "طرابلس",
             "Riyadh": "الرياض", "Sanaa": "صنعاء", "Aden": "عدن", "Rabat": "الرباط", "Khartoum": "الخرطوم"}
    pts = []
    for key, lst in CITIES.items():
        for n, la, lo in lst:
            if n in names and all(p[0] != names[n] for p in pts):
                pts.append((names[n], la, lo))
    for name, la, lo in pts:
        ax.plot(lo, la, "s", ms=3.6, mfc=INK2, mec="white", mew=0.8, zorder=9)
        MK.place_label(ax, name, (lo, la), size=7.6, zorder=10)
    MK.declutter(ax)
    header(fig, "رحلة الظل فوق العالم العربي",
           "النقاط الصفراء: موقع مركز الظل كل ربع ساعة بتوقيت مصر، ومدة الكلية عند بعضها")
    footer(fig, SRC + " البرتقالي: نسبة احتجاب الشمس خارج المسار.")
    save(fig, CH, "arab_world_track", "رحلة ظل القمر فوق العالم العربي: موقع مركز الظل كل ربع ساعة بتوقيت مصر (محسوب).",
         "map")


# ------------------------------------------------------------------ 2 duration of totality along the Nile valley
def map_duration_nile():
    lon0, lon1, lat0, lat1 = 28.6, 35.4, 23.0, 29.4
    fig = plt.figure(figsize=(8.4, 8.0), facecolor=PAPER)
    ax = fig.add_axes([0.04, 0.09, 0.92, 0.73])
    MK.base(ax, lon0, lon1, lat0, lat1, labels=False, towns=0)
    LON, LAT = np.meshgrid(np.linspace(lon0, lon1, 700), np.linspace(lat0, lat1, 660))
    d = C.local_circumstances(B, LAT.ravel(), LON.ravel())["duration_s"].reshape(LON.shape)
    d = np.where(d > 0, d, np.nan)
    lv = [0, 60, 120, 180, 240, 300, 330, 360, 375, 390]
    cols = [BLUE[1], BLUE[2], BLUE[3], BLUE[4], BLUE[6], BLUE[8], BLUE[9], BLUE[11], RED]
    ax.contourf(LON, LAT, d, levels=lv, colors=cols, alpha=0.75, zorder=3)
    cs = ax.contour(LON, LAT, d, levels=lv[1:-1], colors="white", linewidths=0.6, zorder=3.6)
    MK.tag_clabels(ax.clabel(cs, fmt=lambda v: I.fmt_dur(v), fontsize=7.2))
    MK.path(ax, B, -1.7, 1.95)
    label_pts(ax, egypt_pts(), lambda r: ("\n" + I.fmt_dur(r["duration_s"][0])) if r["duration_s"][0] > 0
              else "\nجزئي " + I.pct(r["obscuration"][0] * 100), size=8)
    header(fig, "مدة الكلية في وادي النيل والصحراء",
           "كل خط يفصل بين مدتين؛ تطول الكلية قرب خط المركز (المتقطع الأحمر) وتقصر بسرعة نحو حافتي المسار")
    footer(fig, SRC)
    save(fig, CH, "duration_nile", "خطوط تساوي مدة الكلية في وادي النيل والصحراء المصرية (محسوبة).", "map")


# ------------------------------------------------------------------ 3 when totality begins (Egypt time)
def map_c2_isochrones():
    lon0, lon1, lat0, lat1 = 24.6, 36.8, 21.9, 31.7
    fig = plt.figure(figsize=(8.4, 7.4), facecolor=PAPER)
    ax = fig.add_axes([0.04, 0.09, 0.92, 0.73])
    MK.base(ax, lon0, lon1, lat0, lat1, labels=False, towns=0)
    LON, LAT = np.meshgrid(np.linspace(lon0, lon1, 720), np.linspace(lat0, lat1, 600))
    r = C.local_circumstances(B, LAT.ravel(), LON.ravel())
    c2 = np.where(r["duration_s"] > 0, r["c2"] + UTC, np.nan).reshape(LON.shape)
    lv = np.arange(np.floor(np.nanmin(c2) * 60) / 60, np.nanmax(c2) + 1 / 60, 1 / 60)
    ax.contourf(LON, LAT, c2, levels=lv, cmap="Blues", alpha=0.55, zorder=3)
    major = [v for v in lv if round(v * 60) % 2 == 0]
    cs = ax.contour(LON, LAT, c2, levels=major, colors=NAVY, linewidths=0.5, zorder=3.6)
    MK.tag_clabels(ax.clabel(cs, fmt=lambda v: I.fmt_time(v, seconds=False), fontsize=7.2))
    MK.path(ax, B, -1.7, 1.95)
    label_pts(ax, egypt_pts(), lambda q: ("\n" + I.fmt_time(q["c2"][0] + UTC)) if q["duration_s"][0] > 0 else "",
              size=8)
    header(fig, "متى يصل الظل إلى مدينتك؟",
           "خطوط بداية الكلية بتوقيت مصر كل دقيقتين: يدخل الظل من الغرب ويغادر نحو البحر الأحمر")
    footer(fig, SRC + " بجوار كل مدينة داخل المسار: لحظة بداية الكلية (التماس الثاني).")
    save(fig, CH, "c2_isochrones", "خطوط بداية الكلية بتوقيت مصر داخل مسار الكلية (محسوبة).", "map")


# ------------------------------------------------------------------ 4 how high the Sun stands at maximum
def map_sun_altitude():
    lon0, lon1, lat0, lat1 = 24.6, 36.8, 21.9, 31.7
    fig = plt.figure(figsize=(8.4, 7.4), facecolor=PAPER)
    ax = fig.add_axes([0.04, 0.09, 0.92, 0.73])
    MK.base(ax, lon0, lon1, lat0, lat1, labels=False, towns=0)
    LON, LAT = np.meshgrid(np.linspace(lon0, lon1, 420), np.linspace(lat0, lat1, 360))
    alt = C.local_circumstances(B, LAT.ravel(), LON.ravel())["sun_alt_deg"].reshape(LON.shape)
    lv = np.arange(60, 92, 2)
    ax.contourf(LON, LAT, alt, levels=lv, cmap="YlOrBr", alpha=0.5, zorder=3)
    cs = ax.contour(LON, LAT, alt, levels=lv[::2], colors=ORANGE[-1], linewidths=0.6, zorder=3.6)
    MK.tag_clabels(ax.clabel(cs, fmt=lambda v: I.ar_digits(f"{v:.0f}") + "°", fontsize=7.4))
    MK.path(ax, B, -1.7, 1.95)
    label_pts(ax, egypt_pts(), lambda q: "\n" + I.ar_digits(f"{q['sun_alt_deg'][0]:.0f}") + "°", size=8)
    header(fig, "ارتفاع الشمس لحظة الذروة",
           "الشمس قرب سمت الرأس فوق الصعيد (أكثر من ٨٠°): انظر إلى أعلى، لا إلى الأفق")
    footer(fig, SRC + " الارتفاع بالدرجات فوق الأفق في لحظة أعظم كسوف لكل موقع.")
    save(fig, CH, "sun_altitude", "ارتفاع الشمس فوق الأفق لحظة ذروة الكسوف في مصر (محسوب).", "map")


if __name__ == "__main__":
    map_arab_track()
    map_duration_nile()
    map_c2_isochrones()
    map_sun_altitude()
