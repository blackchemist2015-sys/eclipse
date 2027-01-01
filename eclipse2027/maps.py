"""Generate every map and table for the 2 August 2027 total solar eclipse.

Run:  python -m eclipse2027.maps
Outputs PNG maps to maps/ and CSV/TXT tables to results/.
"""
import csv
import os
import re
import unicodedata

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import BoundaryNorm, ListedColormap  # noqa: E402
from matplotlib.patches import Circle  # noqa: E402
from shapely.geometry import Polygon  # noqa: E402

from . import besselian, circumstances as circ, i18n as I  # noqa: E402
from .i18n import t as T  # noqa: E402
from .places import CITIES, COUNTRIES, EGYPT_CITIES  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA = os.path.join(ROOT, "data")
MAPS = os.path.join(ROOT, "maps_ar" if I.is_ar() else "maps")
RESULTS = os.path.join(ROOT, "results")

# --- palette: blue sequential for totality duration, orange sequential for obscuration
BLUE = ["#cde2fb", "#b7d3f6", "#9ec5f4", "#86b6ef", "#6da7ec", "#5598e7", "#3987e5",
        "#2a78d6", "#256abf", "#1c5cab", "#184f95", "#104281", "#0d366b"]
ORANGE = ["#fdf1e4", "#fbe1c4", "#f8cf9f", "#f4ba78", "#efa351", "#e88a2c", "#d4711a", "#b55a12"]
INK, INK2, MUTED = "#1f1f1d", "#4a4a46", "#8a8984"
SEA, LAND, LAND_OTHER = "#e8eef3", "#fbfaf7", "#f1efea"
# road-map style from open Natural Earth layers (roads, urban areas, rivers); set ROAD = False for the plain look
ROAD = False         # web road-map look (not used: the original colours were preferred)
DETAIL = False       # set to True once approved; original colours, plus roads, urban areas, lakes and rivers from Natural Earth
if ROAD:
    SEA, LAND, LAND_OTHER = "#aadaff", "#f4f1ea", "#ece8de"
RM_URBAN, RM_MAJOR, RM_MAJOR_EDGE, RM_ROAD, RM_ROAD_EDGE = "#e3ded2", "#fdd17a", "#e3a33a", "#ffffff", "#cfc3ad"
LIMIT = "#0d366b"
CENTRAL = "#b3261e"

B = besselian.elements()

DUR_LEVELS = np.arange(0, 6.5 * 60 + 1, 30)  # seconds
DUR_CMAP = ListedColormap(BLUE[: len(DUR_LEVELS) - 1])
DUR_NORM = BoundaryNorm(DUR_LEVELS, DUR_CMAP.N)
OBS_LEVELS = np.array([0.0, 0.2, 0.4, 0.6, 0.8, 0.9, 0.95, 0.99, 1.0])
OBS_CMAP = ListedColormap(ORANGE)
OBS_NORM = BoundaryNorm(OBS_LEVELS, OBS_CMAP.N)

if I.is_ar():
    I.load_fonts()
AR = I.is_ar()
TITLE_FONT = I.AR_TITLE_FONT if AR else ["DejaVu Sans"]
# MAP_FIG_SCALE < 1 draws a map on a smaller sheet with the same point sizes, i.e. with relatively larger
# lettering, for the printed book (the atlas was designed for screens, about 40 cm wide)
_FS = float(os.environ.get("MAP_FIG_SCALE", "1") or 1)
if _FS != 1:
    _figure, _subplots = plt.figure, plt.subplots

    def _fig(*a, figsize=None, **k):
        if figsize is not None:
            figsize = (figsize[0] * _FS, figsize[1] * _FS)
        return _figure(*a, figsize=figsize, **k)

    def _sub(*a, figsize=None, **k):
        if figsize is not None:
            figsize = (figsize[0] * _FS, figsize[1] * _FS)
        return _subplots(*a, figsize=figsize, **k)
    plt.figure, plt.subplots = _fig, _sub

def _fit_titles(fig, steps=30):
    """On the smaller print sheet, shrink titles that run off the page or into each other."""
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    W, H = fig.canvas.get_width_height()
    ts = [t for t in fig.texts if t.get_visible() and t.get_text().strip()]
    for ax in fig.axes:
        ts += [t for t in (ax.title, ax._left_title, ax._right_title) if t.get_visible() and t.get_text().strip()]
        ts += [t for t in ax.texts if t.get_transform() == ax.transAxes and t.get_visible()]   # subtitles
    touch = lambda b, c: min(b.x1, c.x1) - max(b.x0, c.x0) > 1 and min(b.y1, c.y1) - max(b.y0, c.y0) > 1
    bb = [t.get_window_extent(r) for t in ts]
    # pairs that share a line on purpose (a multi-line block split in two) are not pulled apart
    was = {(i, j) for i in range(len(bb)) for j in range(i + 1, len(bb))
           if touch(bb[i], bb[j]) and ts[i].axes is ts[j].axes}
    for _ in range(steps):
        bb = [t.get_window_extent(r) for t in ts]
        bad = set()
        for i, b in enumerate(bb):
            if b.x0 < 2 or b.x1 > W - 2 or b.y1 > H - 1:
                bad.add(i)
            for j in range(i + 1, len(bb)):
                if (i, j) not in was and touch(b, bb[j]):
                    bad.add(i if ts[i].get_fontsize() >= ts[j].get_fontsize() else j)
        if not bad:
            break
        for i in bad:
            ts[i].set_fontsize(ts[i].get_fontsize() * 0.95)


plt.rcParams.update({
    "font.family": I.AR_FONT if AR else ["DejaVu Sans"], "font.size": 9, "axes.edgecolor": MUTED,
    "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.titleweight": "bold", "axes.titlesize": 12, "figure.dpi": 100,
})


def hm(v, suffix=""):
    m = int(round(v * 60)) % 1440
    return I.num(f"{m // 60:02d}:{m % 60:02d}") + suffix


def title(ax, text, **kw):
    kw.setdefault("fontsize", 12)
    ax.set_title(text, loc="right" if AR else "left", fontfamily=TITLE_FONT, fontweight="bold", **kw)


def subtitle(ax, text, fontsize=8.5):
    ax.text(1.0 if AR else 0.0, 1.008, text, transform=ax.transAxes, fontsize=fontsize, color=INK2,
            va="bottom", ha="right" if AR else "left")


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


# ----------------------------------------------------------------- geodata
_geo = {}


def geo(name):
    if name not in _geo:
        _geo[name] = gpd.read_file(os.path.join(DATA, name + ".geojson"))
    return _geo[name]


# ----------------------------------------------------------------- path of totality
def _path():
    t = np.linspace(-1.75, 2.0, 2400)
    lat_c, lon_c, lat_n, lon_n, lat_s, lon_s = circ.path_limits(B, t)
    t_ok = t[np.isfinite(circ.central_line(B, t)[0])]
    return dict(t=t_ok + besselian.T0_UT_HOURS, lat_c=lat_c, lon_c=lon_c,
                lat_n=lat_n, lon_n=lon_n, lat_s=lat_s, lon_s=lon_s)


PATH = _path()
PATH_POLY = Polygon(list(zip(PATH["lon_n"], PATH["lat_n"])) +
                    list(zip(PATH["lon_s"][::-1], PATH["lat_s"][::-1])))


def grid(lon0, lon1, lat0, lat1, n=320):
    aspect = (lon1 - lon0) * np.cos(np.radians(0.5 * (lat0 + lat1))) / (lat1 - lat0)
    nx, ny = (n, int(n / aspect)) if aspect >= 1 else (int(n * aspect), n)
    nx, ny = max(nx, 60), max(ny, 60)
    lon = np.linspace(lon0, lon1, nx)
    lat = np.linspace(lat0, lat1, ny)
    LON, LAT = np.meshgrid(lon, lat)
    r = circ.local_circumstances(B, LAT.ravel(), LON.ravel())
    return LON, LAT, {k: (v.reshape(LON.shape) if np.ndim(v) else v) for k, v in r.items()}


def city_circumstances(lat, lon, utc):
    r = circ.local_circumstances(B, np.array([lat]), np.array([lon]))
    r = {k: float(np.ravel(v)[0]) for k, v in r.items()}
    alt, az = sun_altaz(lat, lon, r["tmax"])
    r.update(sun_alt=alt, sun_az=az, utc=utc)
    return r


def sun_altaz(lat, lon, ut_hours):
    from skyfield.api import wgs84
    ts, eph = besselian.ephemeris()
    t = ts.ut1(2027, 8, 2, 0, 0, ut_hours * 3600.0)
    obs = (eph["earth"] + wgs84.latlon(lat, lon)).at(t)
    alt, az, _ = obs.observe(eph["sun"]).apparent().altaz()
    return alt.degrees, az.degrees


# ----------------------------------------------------------------- drawing helpers
def setup_axes(ax, lon0, lon1, lat0, lat1, highlight=None, admin1_for=None, admin1_labels=False):
    ax.set_facecolor(SEA)
    ax.set_xlim(lon0, lon1)
    ax.set_ylim(lat0, lat1)
    ax.set_aspect(1 / np.cos(np.radians(0.5 * (lat0 + lat1))))
    countries = geo("countries_region")
    view = countries.cx[lon0 - 1:lon1 + 1, lat0 - 1:lat1 + 1]
    for _, row in view.iterrows():
        hl = highlight is None or row.ADM0_A3 in highlight
        gpd.GeoSeries([row.geometry]).plot(ax=ax, color=LAND if hl else LAND_OTHER,
                                            edgecolor="none", zorder=1)
    lakes = geo("lakes_region").cx[lon0:lon1, lat0:lat1]
    if len(lakes):
        lakes.plot(ax=ax, color=SEA, edgecolor="none", zorder=1.1)
    if (ROAD or DETAIL) and max(lon1 - lon0, lat1 - lat0) < 40:
        sl = (slice(lon0 - 2, lon1 + 2), slice(lat0 - 2, lat1 + 2))
        for name, kw in (("urban_region", dict(color="#e6e2da" if DETAIL else RM_URBAN, edgecolor="none", zorder=1.15)),
                         ("lakes10_region", dict(color=SEA, edgecolor="none", zorder=1.16)),
                         ("rivers_region", dict(color="#5b9bd5" if DETAIL else "#7fb8e8", linewidth=1.2, zorder=4.6))):
            try:
                geo(name).cx[sl[0], sl[1]].plot(ax=ax, **kw)
            except Exception:
                pass
        roads = geo("roads_region").cx[sl[0], sl[1]]
        span = max(lon1 - lon0, lat1 - lat0)
        kinds = (("Secondary Highway", "Road"), ("Major Highway",)) if span < 14 else ((), ("Major Highway",))
        for types, edge, fill, w in ((kinds[0], RM_ROAD_EDGE, RM_ROAD, 0.9), (kinds[1], RM_MAJOR_EDGE, RM_MAJOR, 1.5)):
            g = roads[roads["type"].isin(types)]
            if len(g):
                g.plot(ax=ax, color=edge, linewidth=w + 0.8, zorder=4.6, alpha=0.9)
                g.plot(ax=ax, color=fill, linewidth=w, zorder=4.65, alpha=0.95)
    if admin1_for:
        a1 = geo("admin1_region")
        a1 = a1[a1.adm0_a3.isin(admin1_for)].cx[lon0:lon1, lat0:lat1]
        a1.boundary.plot(ax=ax, color=MUTED, linewidth=0.45, zorder=5, linestyle=(0, (3, 2)))
        if admin1_labels:
            for _, row in a1.iterrows():
                p = row.geometry.representative_point()
                if lon0 < p.x < lon1 and lat0 < p.y < lat1:
                    ax.text(p.x, p.y, I.admin_label(row.name_en or row["name"], row.get("name_ar")),
                            fontsize=6.5 if not AR else 7, color=MUTED,
                            ha="center", va="center", style="normal" if AR else "italic", zorder=6)
    if ROAD:
        view.boundary.plot(ax=ax, color="#9c8fb0", linewidth=1.0, linestyle=(0, (4, 2)), zorder=5)
    else:
        view.boundary.plot(ax=ax, color=INK2, linewidth=0.8, zorder=5)
    ax.tick_params(labelsize=7.5)
    ax.set_xlabel("")
    ax.set_ylabel("")
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: I.fmt_lon(v)))
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: I.fmt_lat(v)))
    if AR:
        ax.yaxis.tick_right()
    for s in ax.spines.values():
        s.set_color(MUTED)


def draw_field(ax, LON, LAT, r, dur_lines=True, obs_lines=True, obs_fill=True, label_size=7):
    if obs_fill and not ROAD:          # road-map style: obscuration shown by labelled lines only
        ax.contourf(LON, LAT, np.where(r["duration_s"] > 0, np.nan, r["obscuration"]), levels=OBS_LEVELS, cmap=OBS_CMAP, norm=OBS_NORM,
                    alpha=0.55, zorder=2, extend="neither")
    if obs_lines:
        lv = [0.2, 0.4, 0.6, 0.8, 0.9, 0.95, 0.97, 0.99]
        cs = ax.contour(LON, LAT, r["obscuration"], levels=lv, colors=ORANGE[-1], linewidths=0.6, zorder=3)
        ax.clabel(cs, fmt=lambda v: I.pct(v * 100, 0), fontsize=label_size - 0.5, inline=True)
    d = np.where(r["duration_s"] > 0, r["duration_s"], np.nan)
    if np.isfinite(d).any():
        if ROAD:                       # a light grey band, like printed path maps
            ax.contourf(LON, LAT, d, levels=[0, 1e5], colors=["#4a5a78"], alpha=0.17, zorder=3.5)
        else:
            ax.contourf(LON, LAT, d, levels=DUR_LEVELS, cmap=DUR_CMAP, norm=DUR_NORM, alpha=0.6, zorder=3.5)
        if dur_lines:
            lv = [v for v in DUR_LEVELS[1:] if v < np.nanmax(d)]
            if lv:
                cs = ax.contour(LON, LAT, d, levels=lv, colors="#1f1f1d" if ROAD else LIMIT,
                                linewidths=0.5 if ROAD else 0.45, zorder=4.5, alpha=0.8)
                ax.clabel(cs, fmt=lambda v: I.fmt_dur(v), fontsize=label_size - 0.5)


def land_veil(ax):
    """Light veil over land drawn above the colour fields so coasts stay readable."""
    lon0, lon1 = ax.get_xlim()
    lat0, lat1 = ax.get_ylim()
    view = geo("countries_region").cx[lon0 - 1:lon1 + 1, lat0 - 1:lat1 + 1]
    if not ROAD:          # in the road-map style the fills are lighter and roads must stay visible
        view.plot(ax=ax, color="white", alpha=0.28, edgecolor="none", zorder=4.5)
    ax.set_xlabel("")
    ax.set_ylabel("")


def draw_path(ax, label=True):
    land_veil(ax)
    ax.plot(PATH["lon_n"], PATH["lat_n"], color=LIMIT, lw=1.4, zorder=6)
    ax.plot(PATH["lon_s"], PATH["lat_s"], color=LIMIT, lw=1.4, zorder=6)
    ax.plot(PATH["lon_c"], PATH["lat_c"], color=CENTRAL, lw=1.2, ls=(0, (6, 3)), zorder=6,
            label=T("central_line") if label else None)


def draw_cities(ax, cities, lon0, lon1, lat0, lat1, utc, fontsize=7.5, show_values=True, highlight=None,
                min_sep=0.0):
    """Mark cities; with min_sep (deg), cities too close to one already drawn are skipped."""
    from matplotlib import patheffects as pe
    halo = [pe.withStroke(linewidth=2.6, foreground="white")]
    if highlight is not None:
        min_sep = max(min_sep, 0.16)
        cities = sorted(cities, key=lambda c: c[0] != highlight)
    drawn = []
    for name, la, lo in cities:
        if not (lon0 < lo < lon1 and lat0 < la < lat1):
            continue
        if any(np.hypot(la - a, lo - b) < min_sep for a, b in drawn):
            continue
        drawn.append((la, lo))
        c = city_circumstances(la, lo, utc)
        big = highlight is not None and name == highlight
        ax.plot(lo, la, "o", ms=8 if big else 4.5, mfc=CENTRAL if big else INK, mec="white", mew=1.0, zorder=8)
        if show_values:
            if c["duration_s"] > 0:
                val = (T("total") + " " + I.fmt_dur(c["duration_s"])) if AR else f"total {circ.fmt_dur(c['duration_s'])}"
            else:
                val = I.pct(c["obscuration"] * 100) + " " + T("covered")
            txt = f"{I.place(name)}\n{val}"
        else:
            txt = I.place(name)
        ann = ax.annotate(txt, (lo, la), xytext=(-5 if AR else 5, 3), textcoords="offset points",
                          fontsize=fontsize + (1.5 if big else 0) + (0.6 if AR else 0),
                          ha="right" if AR else "left", multialignment="right" if AR else "left",
                          color=INK, zorder=9, path_effects=halo, fontweight="bold" if big else "normal",
                          linespacing=1.05)
        if not hasattr(ax.figure, "_city_labels"):
            ax.figure._city_labels = []
        ax.figure._city_labels.append((ann, ax, (lo, la), 8 if big else 4.5))


# where a city label may go around its dot, first choice first (offsets in points, for Arabic; mirrored for English)
_LABEL_SPOTS = [((-5, 3), "right", "baseline"), ((5, 3), "left", "baseline"), ((-5, -4), "right", "top"),
                ((5, -4), "left", "top"), ((0, 5), "center", "bottom"), ((0, -6), "center", "top"),
                ((-7, 0), "right", "center"), ((7, 0), "left", "center")]


def _place_city_labels(fig, dpi):
    """Move each city label to the first spot round its dot where it covers no other label, dot, key or
    frame edge (measured at the saved resolution and at the size the print lettering will grow to)."""
    labs = getattr(fig, "_city_labels", [])
    if not labs:
        return
    old = fig.dpi
    fig.set_dpi(dpi)
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    grow = float(os.environ.get("MAP_TEXT_SCALE", "1") or 1) ** 0.5

    def box(a):
        b = a.get_window_extent(r)
        return np.array([b.x0, b.y0, b.x1, b.y1])

    def cover(b, boxes):
        if not len(boxes):
            return 0.0
        B = np.asarray(boxes)
        w = np.clip(np.minimum(b[2], B[:, 2]) - np.maximum(b[0], B[:, 0]), 0, None)
        h = np.clip(np.minimum(b[3], B[:, 3]) - np.maximum(b[1], B[:, 1]), 0, None)
        return float((w * h).sum())

    mine = {id(a[0]) for a in labs}
    dots = []
    for ann, ax, xy, ms in labs:
        x, y = ax.transData.transform(xy)
        q = ms / 2 * dpi / 72 + 1
        dots.append([x - q, y - q, x + q, y + q])
    hard, soft = [], []
    for ax in {id(a[1]): a[1] for a in labs}.values():
        for t in ax.texts:
            if id(t) not in mine and t.get_visible() and t.get_text().strip():
                soft.append(box(t))
        for ch in ax.child_axes:                        # colour keys
            b = ch.get_tightbbox(r)
            hard.append([b.x0, b.y0, b.x1, b.y1])
        ab = ax.get_window_extent(r)
        for p in ax.patches:                            # the white panels behind the keys
            b = p.get_window_extent(r)
            if 0 < b.width * b.height < 0.3 * ab.width * ab.height:
                hard.append([b.x0, b.y0, b.x1, b.y1])
    placed = []
    for k, (ann, ax, xy, ms) in enumerate(labs):
        fs = ann.get_fontsize()
        ann.set_fontsize(fs * grow)
        ab = ax.get_window_extent(r)
        frame = np.array([ab.x0, ab.y0, ab.x1, ab.y1])
        others = [d for j, d in enumerate(dots) if j != k]
        best = None
        for (dx, dy), ha, va in _LABEL_SPOTS:
            if not AR:
                dx, ha = -dx, {"right": "left", "left": "right"}.get(ha, ha)
            ann.xyann = (dx, dy)
            ann.set_ha(ha)
            ann.set_va(va)
            b = box(ann)
            out = (b[2] - b[0]) * (b[3] - b[1]) - cover(b, [frame])
            score = 10 * (cover(b, placed) + cover(b, others) + cover(b, hard) + out) + cover(b, soft)
            if best is None or score < best[0] - 1e-6:
                best = (score, (dx, dy), ha, va)
            if score == 0:
                break
        _s, best_xy, ha, va = best
        ann.xyann = best_xy
        ann.set_ha(ha)
        ann.set_va(va)
        placed.append(box(ann))
        ann.set_fontsize(fs)
    fig.set_dpi(old)


def add_colorbars(fig, ax, show_obs=True, show_dur=True):
    if ROAD:                           # no colour fields to explain: the lines carry their own labels
        return
    from matplotlib.patches import Rectangle
    from mpl_toolkits.axes_grid1.inset_locator import inset_axes
    if show_dur:
        ax.add_patch(Rectangle((0.0, 0.0), 0.44, 0.095, transform=ax.transAxes, facecolor="white",
                               edgecolor="none", alpha=0.85, zorder=9.5))
    if show_obs:
        ax.add_patch(Rectangle((0.56, 0.0), 0.44, 0.095, transform=ax.transAxes, facecolor="white",
                               edgecolor="none", alpha=0.85, zorder=9.5))
    if show_dur:
        cax = inset_axes(ax, width="38%", height="2.2%", loc="lower left", borderpad=2.0 if AR else 1.6)
        sm = plt.cm.ScalarMappable(cmap=DUR_CMAP, norm=DUR_NORM)
        cb = fig.colorbar(sm, cax=cax, orientation="horizontal", ticks=DUR_LEVELS[::2])
        cb.ax.set_xticklabels([I.num(f"{int(v // 60)}:{int(v % 60):02d}") for v in DUR_LEVELS[::2]], fontsize=6.5)
        cb.ax.set_title(T("dur_bar"), fontsize=7.5 if AR else 7, color=INK2, pad=2)
        cax.patch.set_alpha(0.9)
    if show_obs:
        cax2 = inset_axes(ax, width="38%", height="2.2%", loc="lower right", borderpad=2.0 if AR else 1.6)
        sm = plt.cm.ScalarMappable(cmap=OBS_CMAP, norm=OBS_NORM)
        cb = fig.colorbar(sm, cax=cax2, orientation="horizontal", ticks=OBS_LEVELS)
        cb.ax.set_xticklabels([I.num(f"{v * 100:.0f}") for v in OBS_LEVELS], fontsize=6.5)
        cb.ax.set_title(T("obs_bar"), fontsize=7.5 if AR else 7, color=INK2, pad=2)


def footer(fig, extra=""):
    fig.text(0.99 if AR else 0.01, 0.006, T("source") + (" " + extra if extra else ""), fontsize=6.5 if not AR else 7,
             color=MUTED, ha="right" if AR else "left", va="bottom")


def save(fig, name):
    os.makedirs(MAPS, exist_ok=True)
    path = os.path.join(MAPS, name + ".png")
    dpi = 400 if getattr(fig, "_print", False) else 150 / _FS
    if not getattr(fig, "_nogrow", False):
        _place_city_labels(fig, dpi)
    if os.environ.get("MAP_TEXT_SCALE") and not getattr(fig, "_nogrow", False):   # larger lettering for the printed book (see book/textgrow.py)
        import sys
        sys.path.insert(0, os.path.join(ROOT, "book"))
        from textgrow import grow_text
        grow_text(fig, os.environ["MAP_TEXT_SCALE"], name=name, dpi=dpi)
    if _FS != 1 or getattr(fig, "_print", False):
        old = fig.dpi
        fig.set_dpi(dpi)                           # measure the titles at the resolution they are saved at
        _fit_titles(fig)
        fig.set_dpi(old)
    fig.savefig(path, dpi=dpi, facecolor="white")
    plt.close(fig)
    print("wrote", os.path.relpath(path, ROOT))
    return path


def city_map_print(idx, name, gov, lat, lon):
    """The city map laid out for the printed book, where it is 11 cm wide and two fit on a page: the map
    and the table of contact times side by side, the phases in a strip along the foot.  The sheet is
    14.2 cm wide, so it is printed at 0.77 of its size and the point sizes below come out at 5-9 pt."""
    utc = 3
    c = city_circumstances(lat, lon, utc)
    W, H = 5.6, 3.92
    fig = plt.figure(figsize=(W, H))
    fig._print = True
    y = lambda inch: inch / H                  # heights below are given in inches from the foot
    x = lambda inch: inch / W
    rect = [x(0.06), y(1.02), x(2.62), y(2.42)]
    ratio = (W * rect[2]) / (H * rect[3])
    half = 0.72
    lat0, lat1 = lat - half, lat + half
    hl = half * ratio / np.cos(np.radians(lat))
    lon0, lon1 = lon - hl, lon + hl
    ax = fig.add_axes(rect)
    setup_axes(ax, lon0, lon1, lat0, lat1, highlight=["EGY"], admin1_for=["EGY"], admin1_labels=False)
    ax.tick_params(labelsize=6.6, pad=1.5)
    ax.xaxis.set_major_locator(plt.MaxNLocator(3))
    ax.yaxis.set_major_locator(plt.MaxNLocator(4))
    LON, LAT, r = grid(lon0, lon1, lat0, lat1, n=220)
    draw_field(ax, LON, LAT, r, obs_fill=c["duration_s"] <= 0, label_size=7)
    draw_path(ax)
    draw_cities(ax, list(CITIES["egypt"]), lon0, lon1, lat0, lat1, utc, fontsize=7.2, highlight=name, min_sep=0.2)
    span = lon1 - lon0                 # no longitude label hard against the left edge of the sheet
    ax.set_xticks([t for t in ax.get_xticks() if lon0 + 0.1 * span < t < lon1 - 0.03 * span])
    fig.text(x(W - 0.03), y(H - 0.03), T("city_title", name=I.place(name), gov=I.governorate(gov)), ha="right",
             va="top", fontsize=11, fontweight="bold", fontfamily=TITLE_FONT, color=INK)
    fig.text(x(W - 0.03), y(H - 0.29), T("city_sub", lat=I.fmt_lat(lat, 4), lon=I.fmt_lon(lon, 4)),
             ha="right", va="top", fontsize=6.8, color=INK2)
    # one colour key on the map (the duration of totality, or the obscuration outside the path)
    from mpl_toolkits.axes_grid1.inset_locator import inset_axes
    from matplotlib.patches import Rectangle
    cax = inset_axes(ax, width="80%", height="4.5%", loc="lower center", borderpad=0.9)
    ax.add_patch(Rectangle((0, 0), 1, 0.2, transform=ax.transAxes, facecolor="white", alpha=0.85, lw=0, zorder=9.5))
    cax.set_zorder(10)
    if c["duration_s"] > 0:
        cb = fig.colorbar(plt.cm.ScalarMappable(norm=DUR_NORM, cmap=DUR_CMAP), cax=cax, orientation="horizontal",
                          ticks=DUR_LEVELS[::4])
        cb.ax.set_xticklabels([I.num(f"{int(v // 60)}:{int(v % 60):02d}") for v in DUR_LEVELS[::4]], fontsize=6)
        cb.ax.set_title(T("dur_bar"), fontsize=6.6, color=INK2, pad=1.5)
    else:
        cb = fig.colorbar(plt.cm.ScalarMappable(norm=OBS_NORM, cmap=OBS_CMAP), cax=cax, orientation="horizontal",
                          ticks=OBS_LEVELS[::2])
        cb.ax.set_xticklabels([I.num(f"{v * 100:.0f}") for v in OBS_LEVELS[::2]], fontsize=6)
        cb.ax.set_title(T("obs_bar"), fontsize=6.6, color=INK2, pad=1.5)
    cb.ax.tick_params(length=2, pad=1)
    # table (right)
    axt = fig.add_axes([x(3.12), y(1.0), x(2.45), y(2.44)])
    axt.axis("off")
    total = c["duration_s"] > 0
    tm = lambda key: I.fmt_time(c[key], utc)
    whole = (c["c4"] - c["c1"]) * 3600
    rows = [
        (T("r_type"), T("TOTAL") if total else T("Partial")),
        (T("r_c1"), tm("c1")),
        (T("r_c2"), tm("c2") if total else "—"),
        (T("r_max"), tm("tmax")),
        (T("r_c3"), tm("c3") if total else "—"),
        (T("r_c4"), tm("c4")),
        (T("r_dur"), I.fmt_dur(c["duration_s"], long=True) if total else T("outside")),
        (T("r_whole"), I.fmt_dur(whole, long=True)),
        (T("r_mag"), I.num(f"{c['magnitude']:.4f}")),
        (T("r_obs"), I.num(f"{c['obscuration'] * 100:.2f}") + " ٪"),
        (T("r_alt"), I.num(f"{c['sun_alt']:.1f}") + "° / " + I.num(f"{c['sun_az']:.1f}") + "°"),
    ]
    tb = axt.table(cellText=[[b, a] for a, b in rows], colWidths=[0.42, 0.58], bbox=[0, 0, 1, 1], cellLoc="right")
    tb.auto_set_font_size(False)
    tb.set_fontsize(7.3)
    for (ri, ci), cell in tb.get_celld().items():
        cell.set_edgecolor("#e4e2dc")
        cell.PAD = 0.03
        cell.set_text_props(color=INK2 if ci == 1 else INK, fontweight="bold" if (ci == 0 and ri in (0, 6)) else "normal")
        if ri == 0:
            cell.set_facecolor(BLUE[2] if total else ORANGE[1])
    # phases (strip along the foot): the title at its left end, then the seven discs
    seq = disk_sequence(lat, lon, c)
    sw, sh = W - 0.06, 0.48
    axd = fig.add_axes([x(0.03), y(0.16), x(sw), y(sh)])
    axd.set_facecolor("#0f1b2d")
    rs0 = seq[0][3]
    Y = 1.65 * rs0
    X = 2 * Y * sw / sh                       # data width that keeps the discs round
    x0 = -X / 2
    spacing = (X - 9.6 * rs0) / 7
    for k, (th, dx, dy, rs, rm) in enumerate(seq):
        cx, cy = X / 2 - 1.15 * rs0 - k * spacing, 0.0
        if c["duration_s"] > 0 and k == 3:
            for gr, al in [(1.5, 0.08), (1.32, 0.14), (1.15, 0.25)]:
                axd.add_patch(Circle((cx, cy), rs * gr, color="#e9f1ff", alpha=al, lw=0))
        sun = Circle((cx, cy), rs, color="#f7b733", lw=0)
        axd.add_patch(sun)
        moon = Circle((cx + dx, cy + dy), rm, color="#0f1b2d", lw=0)
        axd.add_patch(moon)
        moon.set_clip_path(sun)
        lab = [T("C1"), "", "", T("Max"), "", "", T("C4")][k]
        tm_ = I.fmt_time(th, utc, seconds=False)
        axd.text(cx - 1.3 * rs, cy, f"{tm_}\n{lab}" if lab else tm_, color="white", ha="right", va="center",
                 fontsize=6.8, linespacing=1.0)
    axd.text(x0 + 0.35 * rs0, 0, T("phases_title", name=I.place(name)).replace(" (", "\n("), color="#cfd8e6",
             ha="left", va="center", fontsize=6.3, linespacing=1.1, fontweight="bold")
    axd.set_xlim(x0, X / 2)
    axd.set_ylim(-Y, Y)
    axd.set_xticks([])
    axd.set_yticks([])
    fig.text(x(W - 0.03), y(0.02), T("source"), fontsize=5.4, color=MUTED, ha="right", va="bottom")
    # a city label that would stick out of the map is moved to another side of its dot, or left out
    fig.canvas.draw()
    rr = fig.canvas.get_renderer()
    box = ax.get_window_extent(rr)
    edge = lambda b: b.x0 < box.x0 - 1 or b.x1 > box.x1 + 1 or b.y0 < box.y0 - 1 or b.y1 > box.y1 + 1
    for t in list(ax.texts):
        if not edge(t.get_window_extent(rr)):
            continue
        others = [u.get_window_extent(rr) for u in ax.texts if u is not t and hasattr(u, "xyann")]
        out = lambda b: edge(b) or any(min(b.x1, o.x1) > max(b.x0, o.x0) and min(b.y1, o.y1) > max(b.y0, o.y0)
                                       for o in others)
        if not hasattr(t, "xyann"):
            t.remove()
            continue
        for (dx, dy), ha, va in (((-5, -3), "right", "top"), ((5, 3), "left", "bottom"), ((5, -3), "left", "top")):
            t.xyann = (dx, dy)
            t.set_ha(ha)
            t.set_va(va)
            if not out(t.get_window_extent(rr)):
                break
        else:
            t.remove()
    fig._nogrow = True
    save(fig, f"{idx:02d}_egypt_city_{slug(name)}")


# ----------------------------------------------------------------- world overview maps
def world_overview(idx):
    import cartopy.crs as ccrs
    proj = ccrs.Orthographic(central_longitude=20, central_latitude=20)
    fig = plt.figure(figsize=(11, 11))
    ax = fig.add_axes([0.03, 0.04, 0.94, 0.84], projection=proj)
    ax.set_global()
    ax.set_facecolor(SEA)
    world = geo("countries_world")
    ax.add_geometries(world.geometry, crs=ccrs.PlateCarree(), facecolor=LAND, edgecolor=INK2, linewidth=0.35, zorder=1)
    lon = np.linspace(-180, 180, 721)
    lat = np.linspace(-89.5, 89.5, 359)
    LON, LAT = np.meshgrid(lon, lat)
    r = circ.local_circumstances(B, LAT.ravel(), LON.ravel())
    obs = r["obscuration"].reshape(LON.shape)
    tmax = np.where(obs > 0, r["tmax"].reshape(LON.shape), np.nan)
    ax.contourf(LON, LAT, obs, levels=np.r_[1e-4, OBS_LEVELS[1:]], cmap=OBS_CMAP, norm=OBS_NORM, alpha=0.6,
                transform=ccrs.PlateCarree(), zorder=2)
    cs = ax.contour(LON, LAT, obs, levels=[0.0001, 0.2, 0.4, 0.6, 0.8, 0.9], colors=ORANGE[-1], linewidths=0.7,
                    transform=ccrs.PlateCarree(), zorder=3)
    ax.clabel(cs, fmt=lambda v: I.pct(v * 100, 0), fontsize=7)
    ct = ax.contour(LON, LAT, tmax, levels=np.arange(7.0, 13.01, 0.5), colors=INK2, linewidths=0.5,
                    linestyles="dashed", transform=ccrs.PlateCarree(), zorder=3)
    ax.clabel(ct, fmt=lambda v: hm(v, T("ut")), fontsize=6.5)
    ax.fill(np.r_[PATH["lon_n"], PATH["lon_s"][::-1]], np.r_[PATH["lat_n"], PATH["lat_s"][::-1]],
            color=BLUE[-2], alpha=0.85, transform=ccrs.PlateCarree(), zorder=4)
    ax.plot(PATH["lon_c"], PATH["lat_c"], color=CENTRAL, lw=1.0, transform=ccrs.PlateCarree(), zorder=5)
    # greatest duration point
    gd = greatest_duration()
    ax.plot(gd["lon"], gd["lat"], marker="*", ms=14, mfc=CENTRAL, mec="white", transform=ccrs.PlateCarree(), zorder=6)
    ax.gridlines(color=MUTED, linewidth=0.3, alpha=0.6)
    fig.suptitle(T("world_title"), fontsize=19 if AR else 17, fontweight="bold", color=INK, y=0.975,
                 fontfamily=TITLE_FONT)
    fig.text(0.5, 0.925, T("world_sub"), ha="center", fontsize=10, color=INK2)
    fig.text(0.5, 0.900, T("greatest_dur", d=I.fmt_dur(gd["dur"], long=AR), lat=I.fmt_lat(gd["lat"], 2),
                          lon=I.fmt_lon(gd["lon"], 2)), ha="center", fontsize=10, color=INK2)
    footer(fig)
    return save(fig, f"{idx:02d}_world_overview_orthographic")


_GD = None


def greatest_duration():
    global _GD
    if _GD is None:
        t = np.linspace(-1.0, 1.0, 20001)
        la, lo = circ.central_line(B, t)
        r = circ.local_circumstances(B, la, lo)
        i = int(np.nanargmax(r["duration_s"]))
        _GD = dict(lat=la[i], lon=lo[i], dur=r["duration_s"][i], t=r["tmax"][i], alt=r["sun_alt_deg"][i])
    return _GD


_GE = None


def greatest_eclipse():
    """Instant when the shadow axis passes closest to Earth's centre (NASA's 'greatest eclipse')."""
    global _GE
    if _GE is None:
        t = np.linspace(-1.0, 1.0, 40001)
        e = B.at(t)
        k = int(np.argmin(e["x"] ** 2 + e["y"] ** 2))
        la, lo = circ.central_line(B, t[k:k + 1])
        r = circ.local_circumstances(B, la, lo)
        _GE = dict(lat=float(la[0]), lon=float(lo[0]), dur=float(r["duration_s"][0]), t=float(r["tmax"][0]),
                   alt=float(r["sun_alt_deg"][0]))
    return _GE


def mark_extremes(ax, fontsize=8):
    """Star: greatest duration (NASA 6m 23.2s); diamond: greatest eclipse (NASA 6m 22.7s)."""
    gd, ge = greatest_duration(), greatest_eclipse()
    from matplotlib import patheffects as pe
    halo = [pe.withStroke(linewidth=2.6, foreground="white")]
    ax.plot(gd["lon"], gd["lat"], marker="*", ms=17, mfc="#ffd23f", mec=INK, mew=0.8, zorder=12)
    ax.plot(ge["lon"], ge["lat"], marker="D", ms=8, mfc="#ffd23f", mec=INK, mew=0.8, zorder=12)
    ax.annotate(T("gd_mark", d=I.fmt_dur(gd["dur"])), (gd["lon"], gd["lat"]), xytext=(-12, -3), textcoords="offset points",
                ha="right", va="center", fontsize=fontsize, fontweight="bold", color=INK, path_effects=halo, zorder=13)
    ax.annotate(T("ge_mark", d=I.fmt_dur(ge["dur"])), (ge["lon"], ge["lat"]), xytext=(-8, -14), textcoords="offset points",
                ha="right", va="top", fontsize=fontsize, fontweight="bold", color=INK, path_effects=halo, zorder=13)


def regional_overview(idx):
    lon0, lon1, lat0, lat1 = -20, 62, -2, 50
    fig, ax = plt.subplots(figsize=(15, 9.6))
    setup_axes(ax, lon0, lon1, lat0, lat1)
    LON, LAT, r = grid(lon0, lon1, lat0, lat1, n=420)
    draw_field(ax, LON, LAT, r, dur_lines=False)
    tmax = np.where(r["obscuration"] > 0, r["tmax"], np.nan)
    ct = ax.contour(LON, LAT, tmax, levels=np.arange(8.0, 12.01, 0.25), colors=INK2, linewidths=0.45,
                    linestyles="dashed", zorder=4)
    ax.clabel(ct, fmt=lambda v: hm(v, T("ut")), fontsize=6.5)
    draw_path(ax)
    # time ticks on the central line every 10 minutes
    for tt in np.arange(8.5, 11.85, 1 / 6):
        la, lo = circ.central_line(B, tt - besselian.T0_UT_HOURS)
        if np.isfinite(la) and lon0 < lo < lon1 and lat0 < la < lat1:
            ax.plot(lo, la, "o", ms=3.5, color=CENTRAL, zorder=7)
            ax.annotate(hm(tt), (lo, la), xytext=(3, -9),
                        textcoords="offset points", fontsize=6.5, color=CENTRAL, zorder=7)
    big = [("Seville", 37.3891, -5.9845), ("Tangier", 35.7595, -5.8340), ("Algiers", 36.7538, 3.0588),
           ("Tunis", 36.8065, 10.1815), ("Tripoli", 32.8872, 13.1913), ("Benghazi", 32.1167, 20.0667),
           ("Cairo", 30.0444, 31.2357), ("Luxor", 25.6872, 32.6396), ("Jeddah", 21.4858, 39.1925),
           ("Mecca", 21.3891, 39.8579), ("Sana'a", 15.3694, 44.1910), ("Aden", 12.7855, 45.0187),
           ("Bosaso", 11.2842, 49.1816), ("Madrid", 40.4168, -3.7038), ("Rome", 41.9028, 12.4964),
           ("Athens", 37.9838, 23.7275), ("Istanbul", 41.0082, 28.9784), ("Riyadh", 24.7136, 46.6753),
           ("Khartoum", 15.5007, 32.5599), ("Addis Ababa", 9.0300, 38.7400), ("Lisbon", 38.7223, -9.1393),
           ("Paris", 48.8566, 2.3522), ("Tehran", 35.6892, 51.3890), ("Dubai", 25.2048, 55.2708)]
    draw_cities(ax, big, lon0, lon1, lat0, lat1, 0, fontsize=7)
    gd = greatest_duration()
    ax.plot(gd["lon"], gd["lat"], marker="*", ms=15, mfc=CENTRAL, mec="white", zorder=8)
    title(ax, T("regional_title"))
    add_colorbars(fig, ax)
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    footer(fig, T("regional_foot"))
    return save(fig, f"{idx:02d}_regional_overview_totality_and_obscuration")


def central_line_profile(idx):
    t = np.linspace(-1.70, 1.95, 1200)
    la, lo = circ.central_line(B, t)
    ok = np.isfinite(la)
    t, la, lo = t[ok], la[ok], lo[ok]
    r = circ.local_circumstances(B, la, lo)
    w = path_width(t)
    fig, axs = plt.subplots(3, 1, figsize=(12, 9.5), sharex=True)
    x = lo
    axs[0].plot(x, r["duration_s"] / 60, color=BLUE[-3], lw=2)
    axs[0].set_ylabel(T("prof_dur"))
    axs[1].plot(x, w, color=BLUE[-3], lw=2)
    axs[1].set_ylabel(T("prof_w"))
    axs[2].plot(x, r["sun_alt_deg"], color=ORANGE[-2], lw=2)
    axs[2].set_ylabel(T("prof_alt"))
    axs[2].set_xlabel(T("prof_x"))
    marks = [(nm[1] if AR else nm[0], mx) for nm, mx in I.PROFILE_MARKS]
    for ax in axs:
        ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: I.num(f"{v:g}")))
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: I.num(f"{v:g}")))
        ax.grid(color="#e4e2dc", lw=0.6)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        for _, mx in marks:
            ax.axvline(mx, color="#e4e2dc", lw=0.8, zorder=0)
    for name, mx in marks:
        axs[0].text(mx, 6.55, name, ha="center", va="bottom", fontsize=7.5, color=INK2)
    axs[0].set_ylim(0, 7.2)
    gd = greatest_duration()
    axs[0].plot(gd["lon"], gd["dur"] / 60, "*", ms=13, color=CENTRAL)
    axs[0].annotate(T("prof_gd", d=I.fmt_dur(gd["dur"], long=AR), lat=I.fmt_lat(gd["lat"], 2), lon=I.fmt_lon(gd["lon"], 2)),
                    (gd["lon"], gd["dur"] / 60), xytext=(12, -32), textcoords="offset points", fontsize=8.5, color=INK)
    fig.suptitle(T("prof_title"), fontsize=13, fontweight="bold", x=0.98 if AR else 0.02, ha="right" if AR else "left",
                 fontfamily=TITLE_FONT)
    fig.tight_layout(rect=(0, 0.02, 1, 0.97))
    footer(fig)
    if AR:
        return save(fig, f"{idx:02d}_central_line_duration_width_profile")
    with open(os.path.join(RESULTS, "central_line.csv"), "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["time_UT", "latitude_deg", "longitude_deg", "totality_duration_s", "path_width_km", "sun_altitude_deg"])
        for i in range(0, len(t), 5):
            wr.writerow([circ.fmt_hms(t[i] + besselian.T0_UT_HOURS), f"{la[i]:.4f}", f"{lo[i]:.4f}",
                         f"{r['duration_s'][i]:.1f}", f"{w[i]:.1f}", f"{r['sun_alt_deg'][i]:.1f}"])
    return save(fig, f"{idx:02d}_central_line_duration_width_profile")


def path_width(t):
    _, _, ln, on, ls, os_ = circ.path_limits(B, t)
    la = np.radians(0.5 * (ln + ls))
    return 6371 * np.radians(1) * np.hypot(ln - ls, (on - os_) * np.cos(la))


# ----------------------------------------------------------------- country maps
def country_map(idx, key):
    name, codes, utc, tzl, lon0, lon1, lat0, lat1 = COUNTRIES[key]
    span = max(lon1 - lon0, lat1 - lat0)
    w = 13 if (lon1 - lon0) * np.cos(np.radians((lat0 + lat1) / 2)) >= (lat1 - lat0) else 10
    fig, ax = plt.subplots(figsize=(w, 10))
    setup_axes(ax, lon0, lon1, lat0, lat1, highlight=codes, admin1_for=codes, admin1_labels=span < 8)
    LON, LAT, r = grid(lon0, lon1, lat0, lat1, n=360)
    draw_field(ax, LON, LAT, r)
    draw_path(ax)
    cities = CITIES[key]
    if key == "egypt":
        skip = {"Giza", "Esna", "Kom Ombo", "Edfu", "Qena"}
        cities = [(n, la, lo) for n, _g, la, lo, own in EGYPT_CITIES if own and n not in skip] + \
                 [(n, la, lo) for n, _g, la, lo, own in EGYPT_CITIES if n in ("Siwa", "Port Said", "Berenice", "Farafra")]
    draw_cities(ax, cities, lon0, lon1, lat0, lat1, utc, fontsize=7 if span > 6 else 8)
    if key == "egypt":
        mark_extremes(ax)
    title(ax, T("country_title", name=I.AR_COUNTRIES[key] if AR else name) + "\n")
    subtitle(ax, T("country_sub", tz=I.AR_TZ.get(tzl, tzl) if AR else tzl, utc=I.utc_label(utc)))
    add_colorbars(fig, ax)
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    footer(fig, T("country_foot"))
    return save(fig, f"{idx:02d}_country_{key}")


# ----------------------------------------------------------------- Egypt maps
def egypt_governorates(idx):
    name, codes, utc, tzl, lon0, lon1, lat0, lat1 = COUNTRIES["egypt"]
    fig, ax = plt.subplots(figsize=(12.5, 11.5))
    setup_axes(ax, lon0, lon1, lat0, lat1, highlight=codes, admin1_for=codes, admin1_labels=True)
    LON, LAT, r = grid(lon0, lon1, lat0, lat1, n=520)
    draw_field(ax, LON, LAT, r, obs_fill=False)
    draw_path(ax)
    draw_cities(ax, CITIES["egypt"], lon0, lon1, lat0, lat1, utc, fontsize=6.4, show_values=False, min_sep=0.2)
    mark_extremes(ax, fontsize=7.5)
    title(ax, T("gov_title"))
    add_colorbars(fig, ax, show_obs=False)
    # governorate summary table: max totality inside each governorate
    a1 = geo("admin1_region")
    a1 = a1[a1.adm0_a3 == "EGY"]
    rows = []
    pts = gpd.GeoDataFrame(geometry=gpd.points_from_xy(LON.ravel(), LAT.ravel()), crs=a1.crs)
    joined = gpd.sjoin(pts, a1[["name_en", "geometry"]], predicate="within")
    dur = r["duration_s"].ravel()
    obs = r["obscuration"].ravel()
    for gname, grp in joined.groupby("name_en"):
        d = dur[grp.index.values]
        o = obs[grp.index.values]
        rows.append((gname, d.max(), (d > 0).mean() * 100, o.min() * 100, o.max() * 100))
    rows.sort(key=lambda x: -x[1] - x[4] / 1e3)
    if not AR:
        with open(os.path.join(RESULTS, "egypt_governorates.csv"), "w", newline="") as f:
            wr = csv.writer(f)
            wr.writerow(["governorate", "max_totality_s", "max_totality", "area_in_totality_pct",
                         "min_obscuration_pct", "max_obscuration_pct"])
            for g, d, a, omin, omax in rows:
                wr.writerow([g, f"{d:.1f}", circ.fmt_dur(d), f"{a:.0f}", f"{omin:.1f}", f"{omax:.1f}"])
    cells = [[I.governorate(g), I.fmt_dur(d), I.num(f"{a:.0f}%")] for g, d, a, _o, _p in rows if d > 0]
    head = [T("gov_head"), T("gov_max"), T("gov_area")]
    if AR:
        cells = [c[::-1] for c in cells]
        head = head[::-1]
    axt = ax.inset_axes([0.70, 0.70, 0.29, 0.29])
    axt.axis("off")
    tb = axt.table(cellText=cells, colLabels=head, loc="upper right", cellLoc="right" if AR else "left")
    tb.auto_set_font_size(False)
    tb.set_fontsize(7.5)
    tb.scale(1, 1.15)
    for (ri, ci), cell in tb.get_celld().items():
        cell.set_edgecolor("#e4e2dc")
        cell.set_facecolor("white" if ri else BLUE[1])
        if ri == 0:
            cell.set_text_props(fontweight="bold")
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    footer(fig)
    return save(fig, f"{idx:02d}_egypt_governorates_totality")


def egypt_contact_times(idx):
    name, codes, utc, tzl, lon0, lon1, lat0, lat1 = COUNTRIES["egypt"]
    fig, axs = plt.subplots(1, 2, figsize=(17, 8.8))
    LON, LAT, r = grid(lon0, lon1, lat0, lat1, n=360)
    panels = [(axs[0], "c1", T("c1_title")), (axs[1], "tmax", T("max_title"))]
    if AR:
        panels = [(axs[1], "c1", T("c1_title")), (axs[0], "tmax", T("max_title"))]
    for ax, key, ttl in panels:
        setup_axes(ax, lon0, lon1, lat0, lat1, highlight=codes, admin1_for=codes)
        draw_field(ax, LON, LAT, r, dur_lines=False, obs_lines=False, obs_fill=True)
        tt = r[key] + utc
        lv = np.arange(np.floor(np.nanmin(tt) * 12) / 12, np.nanmax(tt) + 0.01, 1 / 12)
        cs = ax.contour(LON, LAT, tt, levels=lv, colors=INK, linewidths=0.7, zorder=6)
        ax.clabel(cs, fmt=hm, fontsize=7)
        draw_path(ax)
        draw_cities(ax, [c for c in CITIES["egypt"] if c[0] in {"Cairo", "Alexandria", "Luxor", "Aswan", "Hurghada",
                     "Asyut", "Sohag", "Kharga", "Marsa Alam", "Sharm El Sheikh", "Siwa", "Abu Simbel", "Port Said"}],
                    lon0, lon1, lat0, lat1, utc, fontsize=6.6, show_values=False)
        title(ax, f"{ttl} — {T('egypt_tz')}", fontsize=11)
    fig.suptitle(T("times_title"), fontsize=13, fontweight="bold", x=0.99 if AR else 0.01, ha="right" if AR else "left",
                 fontfamily=TITLE_FONT)
    fig.tight_layout(rect=(0, 0.02, 1, 0.96))
    if _FS != 1:                       # on the print sheet lift the maps clear of the source line
        for ax in axs:
            p = ax.get_position()
            ax.set_position([p.x0, p.y0 + 0.035, p.width, p.height - 0.035])
    footer(fig)
    return save(fig, f"{idx:02d}_egypt_contact_times")


# ----------------------------------------------------------------- per-city detail
def disk_sequence(lat, lon, c):
    """Topocentric Sun/Moon offsets (arcmin, horizon frame) at several instants."""
    from skyfield.api import wgs84
    ts, eph = besselian.ephemeris()
    t1, tm, t4 = c["c1"], c["tmax"], c["c4"]
    times = [t1, t1 + (tm - t1) / 3, t1 + 2 * (tm - t1) / 3, tm, tm + (t4 - tm) / 3, tm + 2 * (t4 - tm) / 3, t4]
    out = []
    for th in times:
        t = ts.ut1(2027, 8, 2, 0, 0, th * 3600.0)
        obs = (eph["earth"] + wgs84.latlon(lat, lon)).at(t)
        s = obs.observe(eph["sun"]).apparent()
        m = obs.observe(eph["moon"]).apparent()
        sa, sz, sd = s.altaz()
        ma, mz, md = m.altaz()
        dx = ((mz.degrees - sz.degrees + 180) % 360 - 180) * np.cos(np.radians(sa.degrees)) * 60
        dy = (ma.degrees - sa.degrees) * 60
        rs = np.degrees(np.arcsin(696000 / sd.km)) * 60
        rm = np.degrees(np.arcsin(1737.4 / md.km)) * 60
        out.append((th, dx, dy, rs, rm))
    return out


def city_map(idx, name, gov, lat, lon):
    if AR and os.environ.get("MAP_PRINT"):
        return city_map_print(idx, name, gov, lat, lon)
    utc, tzl = 3, "EEST"
    c = city_circumstances(lat, lon, utc)
    half = 1.35
    lat0, lat1 = lat - half, lat + half
    hl = half / np.cos(np.radians(lat)) * 1.15
    lon0, lon1 = lon - hl, lon + hl
    fig = plt.figure(figsize=(16, 9))
    ax = fig.add_axes([0.40, 0.07, 0.56, 0.84] if AR else [0.04, 0.07, 0.56, 0.84])
    setup_axes(ax, lon0, lon1, lat0, lat1, highlight=["EGY"], admin1_for=["EGY"], admin1_labels=True)
    LON, LAT, r = grid(lon0, lon1, lat0, lat1, n=260)
    draw_field(ax, LON, LAT, r, obs_fill=c["duration_s"] <= 0)
    draw_path(ax)
    near = [x for x in CITIES["egypt"]]
    draw_cities(ax, near, lon0, lon1, lat0, lat1, utc, fontsize=7.2, highlight=name)
    title(ax, T("city_title", name=I.place(name), gov=I.governorate(gov)) + "\n", fontsize=12.5)
    subtitle(ax, T("city_sub", lat=I.fmt_lat(lat, 4), lon=I.fmt_lon(lon, 4)))
    add_colorbars(fig, ax, show_obs=c["duration_s"] <= 0)

    # --- right: phases of the eclipse as seen from the city
    seq = disk_sequence(lat, lon, c)
    axd = fig.add_axes([0.02, 0.52, 0.35, 0.34] if AR else [0.63, 0.52, 0.35, 0.34])
    axd.set_facecolor("#0f1b2d")
    axd.set_aspect("equal")
    spacing = 2.6 * seq[0][3]
    for k, (th, dx, dy, rs, rm) in enumerate(seq):
        cx = (3 - k if AR else k - 3) * spacing
        cy = 0.0
        is_total = c["duration_s"] > 0 and k == 3
        if is_total:
            for gr, al in [(2.2, 0.08), (1.7, 0.14), (1.35, 0.25)]:
                axd.add_patch(Circle((cx, cy), rs * gr, color="#e9f1ff", alpha=al, lw=0))
        sun = Circle((cx, cy), rs, color="#f7b733", lw=0)
        axd.add_patch(sun)
        moon = Circle((cx + dx, cy + dy), rm, color="#0f1b2d", lw=0)
        axd.add_patch(moon)
        moon.set_clip_path(sun)
        lab = [T("C1"), "", "", T("Max"), "", "", T("C4")][k]
        tm = I.fmt_time(th, utc, seconds=False)
        axd.text(cx, -1.25 * rs, f"{lab}\n{tm}" if lab else tm, color="white", ha="center", va="top", fontsize=8)
    axd.set_xlim(-3.5 * spacing, 3.5 * spacing)
    axd.set_ylim(-2.6 * seq[0][3], 1.6 * seq[0][3])
    axd.set_xticks([])
    axd.set_yticks([])
    axd.set_title(T("phases_title", name=I.place(name)), fontsize=10.5, loc="right" if AR else "left",
                  fontfamily=TITLE_FONT, fontweight="bold")

    # --- table
    axt = fig.add_axes([0.02, 0.07, 0.35, 0.38] if AR else [0.63, 0.07, 0.35, 0.38])
    axt.axis("off")
    total = c["duration_s"] > 0
    def tm(key, ut=True):
        if AR:
            return I.fmt_time(c[key], utc) + ("   (" + I.fmt_time(c[key]) + " ت.ع)" if ut else "")
        return f"{circ.fmt_hms(c[key], utc)} {tzl}" + (f"   ({circ.fmt_hms(c[key])} UT)" if ut else "")
    whole = (c["c4"] - c["c1"]) * 3600
    rows = [
        (T("r_type"), T("TOTAL") if total else T("Partial")),
        (T("r_c1"), tm("c1")),
        (T("r_c2"), tm("c2", False) if total else "—"),
        (T("r_max"), tm("tmax")),
        (T("r_c3"), tm("c3", False) if total else "—"),
        (T("r_c4"), tm("c4")),
        (T("r_dur"), I.fmt_dur(c["duration_s"], long=AR) if total else T("outside")),
        (T("r_whole"), I.fmt_dur(whole, long=True) if AR else
         circ.fmt_dur(whole).replace("m ", " min ").replace("s", " s")),
        (T("r_mag"), I.num(f"{c['magnitude']:.4f}")),
        (T("r_obs"), I.num(f"{c['obscuration'] * 100:.2f}") + (" ٪" if AR else " %")),
        (T("r_alt"), I.num(f"{c['sun_alt']:.1f}") + "° / " + I.num(f"{c['sun_az']:.1f}") + "°"),
    ]
    cells = [[b, a] for a, b in rows] if AR else [[a, b] for a, b in rows]
    tb = axt.table(cellText=cells, colWidths=[0.58, 0.42] if AR else [0.42, 0.58], loc="upper left",
                   cellLoc="right" if AR else "left")
    tb.auto_set_font_size(False)
    tb.set_fontsize(9.5 if AR else 9)
    tb.scale(1, 1.55)
    for (ri, ci), cell in tb.get_celld().items():
        cell.set_edgecolor("#e4e2dc")
        is_label = (ci == 1) if AR else (ci == 0)
        if is_label:
            cell.set_text_props(color=INK2)
        else:
            cell.set_text_props(color=INK, fontweight="bold" if ri in (0, 6) else "normal")
        if ri == 0:
            cell.set_facecolor(BLUE[2] if total else ORANGE[1])
    footer(fig)
    return save(fig, f"{idx:02d}_egypt_city_{slug(name)}")


# ----------------------------------------------------------------- tables
def write_tables():
    os.makedirs(RESULTS, exist_ok=True)
    with open(os.path.join(RESULTS, "besselian_elements.txt"), "w") as f:
        f.write("Besselian elements, total solar eclipse 2027-08-02: NASA/Espenak published set (Delta-T = 76 s),\n"
                "re-expressed in UT; an independent fit from JPL DE421 (Skyfield) agrees to within 0.3 s in duration\n")
        f.write(f"t = hours from T0 = {besselian.T0_UT_HOURS:.1f} h UT;  value = a0 + a1 t + a2 t^2 + a3 t^3\n\n")
        for k in ("x", "y", "l1", "l2"):
            f.write(f"{k:>3}: " + "  ".join(f"{v:+.8f}" for v in getattr(B, k)) + "\n")
        f.write("  d: " + "  ".join(f"{v:+.8f}" for v in np.degrees(B.d)) + "   (deg)\n")
        f.write(" mu: " + "  ".join(f"{v:+.8f}" for v in np.degrees(B.mu)) + "   (deg, continuous)\n")
        f.write(f"tan f1 = {B.tan_f1:.7f}   tan f2 = {B.tan_f2:.7f}\n")
        gd = greatest_duration()
        f.write(f"\nGreatest duration on the central line: {circ.fmt_dur(gd['dur'])} at "
                f"{gd['lat']:.3f}N {gd['lon']:.3f}E, {circ.fmt_hms(gd['t'])} UT, Sun altitude {gd['alt']:.1f} deg "
                f"({gd['dur']:.1f} s; NASA: 383.2 s at 26.813N 31.133E)\n")
        ge = greatest_eclipse()
        f.write(f"Greatest eclipse: {ge['lat']:.3f}N {ge['lon']:.3f}E, {circ.fmt_hms(ge['t'])} UT, duration {ge['dur']:.1f} s "
                f"(NASA: 382.7 s at 25.507N 33.180E)\n")
        f.write(f"Central line on Earth from {circ.fmt_hms(PATH['t'][0])} to {circ.fmt_hms(PATH['t'][-1])} UT\n")
        w = path_width(np.linspace(-1.5, 1.8, 300))
        f.write(f"Maximum path width: {np.nanmax(w):.0f} km\n")

    fields = ["country", "city", "governorate", "latitude", "longitude", "utc_offset", "eclipse_type",
              "C1_local", "C2_local", "max_local", "C3_local", "C4_local", "C1_UT", "max_UT", "C4_UT",
              "totality_s", "totality", "magnitude", "obscuration_pct", "sun_altitude_deg", "sun_azimuth_deg"]
    gov = {n: g for n, g, *_ in EGYPT_CITIES}
    rows = []
    for key, (cname, _codes, utc, *_rest) in COUNTRIES.items():
        for name, la, lo in CITIES[key]:
            if key == "gibraltar" and name != "Gibraltar":
                continue
            c = city_circumstances(la, lo, utc)
            total = c["duration_s"] > 0
            rows.append(dict(
                country=cname if key != "gibraltar" else "Gibraltar", city=name, governorate=gov.get(name, "") if key == "egypt" else "",
                latitude=f"{la:.4f}", longitude=f"{lo:.4f}", utc_offset=f"{utc:+d}",
                eclipse_type="total" if total else ("partial" if c["magnitude"] > 0 else "none"),
                C1_local=circ.fmt_hms(c["c1"], utc), C2_local=circ.fmt_hms(c["c2"], utc) if total else "",
                max_local=circ.fmt_hms(c["tmax"], utc), C3_local=circ.fmt_hms(c["c3"], utc) if total else "",
                C4_local=circ.fmt_hms(c["c4"], utc), C1_UT=circ.fmt_hms(c["c1"]), max_UT=circ.fmt_hms(c["tmax"]),
                C4_UT=circ.fmt_hms(c["c4"]), totality_s=f"{c['duration_s']:.1f}",
                totality=circ.fmt_dur(c["duration_s"]) if total else "", magnitude=f"{c['magnitude']:.4f}",
                obscuration_pct=f"{c['obscuration'] * 100:.2f}", sun_altitude_deg=f"{c['sun_alt']:.1f}",
                sun_azimuth_deg=f"{c['sun_az']:.1f}"))
    for fname, sel in [("local_circumstances_all_cities.csv", rows),
                       ("local_circumstances_egypt.csv", [r for r in rows if r["country"] == "Egypt"])]:
        if "egypt" in fname:
            sel = sorted(sel, key=lambda r: (-float(r["totality_s"]), -float(r["obscuration_pct"])))
        with open(os.path.join(RESULTS, fname), "w", newline="", encoding="utf-8") as f:
            wr = csv.DictWriter(f, fieldnames=fields)
            wr.writeheader()
            wr.writerows(sel)
    print("wrote results/*.csv")
    return rows


def main():
    os.makedirs(RESULTS, exist_ok=True)
    if not AR:
        write_tables()
    only = {int(x) for x in os.environ.get("MAPS_ONLY", "").split(",") if x.strip()}
    want = lambda k: not only or k in only       # MAPS_ONLY=1,2,10 redraws just those maps
    i = 1
    for f in (world_overview, regional_overview, central_line_profile):
        if want(i):
            f(i)
        i += 1
    for key in COUNTRIES:
        if want(i):
            country_map(i, key)
        i += 1
    for f in (egypt_governorates, egypt_contact_times):
        if want(i):
            f(i)
        i += 1
    for name, gov, la, lo, own in EGYPT_CITIES:
        if own:
            if want(i):
                city_map(i, name, gov, la, lo)
            i += 1
    print(f"{i - 1} maps written")


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:  # e.g. python -m eclipse2027.maps city:Luxor  /  country:egypt
        for arg in sys.argv[1:]:
            kind, _, what = arg.partition(":")
            if kind == "city":
                for n, g, la, lo, _o in EGYPT_CITIES:
                    if n == what:
                        city_map(99, n, g, la, lo)
            elif kind == "country":
                country_map(99, what)
            else:
                globals()[kind](99)
    else:
        main()
