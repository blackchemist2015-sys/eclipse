"""Shared design system for the Arabic book graphics.

Every figure is drawn with matplotlib (>= 3.11, which shapes Arabic and
applies the bidi algorithm natively) at print resolution, and registered in
a catalogue (figure number, Arabic caption, file) used to build the index.
"""
import json
import os
import sys
import textwrap

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("ECLIPSE_LANG", "ar")

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import patheffects as pe  # noqa: E402
from matplotlib.patches import Circle, FancyBboxPatch, Rectangle, Wedge, Ellipse, Polygon as MPoly  # noqa: E402,F401

# The Arabic Noto fonts declare very tall "typo" line metrics (about 2.1 em for Noto Sans Arabic), and matplotlib >= 3.11
# spaces lines by them, so multi-line Arabic text came out nearly double-spaced. Rescale the line spacing to the
# height a Latin font would use.
import matplotlib.text as _mtext  # noqa: E402
from matplotlib.font_manager import fontManager as _fm, get_font as _get_font  # noqa: E402

_TYPO = {}


def _typo_height(fp):
    key = hash(fp)
    if key not in _TYPO:
        try:
            f = _get_font(_fm._find_fonts_by_props(fp))
            o = f.get_sfnt_table("OS/2")
            _TYPO[key] = (o["sTypoAscender"] - o["sTypoDescender"] + o["sTypoLineGap"]) / f.get_sfnt_table("head")["unitsPerEm"]
        except Exception:
            _TYPO[key] = 1.2
    return _TYPO[key]


_orig_get_layout = _mtext.Text._get_layout


def _get_layout(self, renderer):
    ls = self._linespacing
    if ls == "normal" or isinstance(ls, (int, float)):
        h = _typo_height(self._fontproperties)
        if h > 1.3:
            self._linespacing = (1.2 if ls == "normal" else ls) * 1.2 / h
            try:
                return _orig_get_layout(self, renderer)
            finally:
                self._linespacing = ls
    return _orig_get_layout(self, renderer)


_mtext.Text._get_layout = _get_layout

from eclipse2027 import i18n as I  # noqa: E402

I.set_lang("ar")
I.load_fonts()

OUT = os.path.join(ROOT, "book", "figures")
DPI = 220

# ----------------------------------------------------------------- palette
NAVY = "#0f1b2d"       # night sky / totality
NAVY2 = "#1b2c47"
SUN = "#f7b733"        # photosphere
SUN_DEEP = "#e88a2c"
CORONA = "#e9f1ff"
RED = "#b3261e"        # warnings / central line
GREEN = "#1f7a4d"      # safe
INK, INK2, MUTED = "#1f1f1d", "#4a4a46", "#8a8984"
PAPER = "#fbfaf7"
CARD = "#ffffff"
LINE = "#e4e2dc"
BLUE = ["#cde2fb", "#b7d3f6", "#9ec5f4", "#86b6ef", "#6da7ec", "#5598e7", "#3987e5",
        "#2a78d6", "#256abf", "#1c5cab", "#184f95", "#104281", "#0d366b"]
ORANGE = ["#fdf1e4", "#fbe1c4", "#f8cf9f", "#f4ba78", "#efa351", "#e88a2c", "#d4711a", "#b55a12"]
CAT = ["#2a78d6", "#e88a2c", "#1f7a4d", "#b3261e", "#7a4fc2", "#6d6d68"]

TITLE = I.AR_TITLE_FONT
BODY = I.AR_BODY_FONT
SANS = I.AR_FONT

plt.rcParams.update({
    "font.family": SANS, "font.size": 10, "axes.edgecolor": MUTED, "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "axes.titleweight": "bold",
    "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 100,
})

A = I.ar_digits          # Eastern Arabic digits


CATALOGUE = []
_counters = {}

CHAPTERS = {
    1: "الأساس العلمي للكسوف",
    2: "الكسوف في تاريخ مصر",
    3: "كسوف ٢ أغسطس ٢٠٢٧",
    4: "الرصد الآمن",
    5: "تصوير الكسوف",
    6: "خرائط إضافية",
}


# ----------------------------------------------------------------- page scaffolding
def page(w=8.0, h=5.6, bg=PAPER):
    fig = plt.figure(figsize=(w, h), facecolor=bg)
    return fig


def header(fig, title, subtitle=None, y=0.965, size=17, color=INK, sub_color=INK2):
    fig.text(0.965, y, title, ha="right", va="top", fontfamily=TITLE, fontweight="bold", fontsize=size, color=color)
    if subtitle:
        fig.text(0.965, y - 0.065 * 5.6 / fig.get_figheight() * (size / 17) - 0.005, subtitle, ha="right", va="top",
                 fontfamily=BODY, fontsize=size * 0.62, color=sub_color)


def footer(fig, note="", color=MUTED):
    if note:
        fig.text(0.965, 0.018, note, ha="right", va="bottom", fontsize=7.2, color=color, fontfamily=SANS, gid="footer")


def make_room_for_footer(fig, gap_px=6):
    """If the footer line collides with anything above it, grow the figure at the bottom so it sits alone."""
    foot = [t for t in fig.texts if t.get_gid() == "footer" and t.get_text().strip()]
    if not foot:
        return
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    ftop = max(t.get_window_extent(r).y1 for t in foot)
    lows = []
    for ax in fig.axes:
        if not ax.get_visible():
            continue
        if ax.axison:
            lows.append(ax.get_tightbbox(r).y0)
        for t in ax.texts:
            if t.get_visible() and t.get_text().strip():
                lows.append(t.get_window_extent(r).y0)
    for t in fig.texts:
        if t.get_gid() != "footer" and t.get_visible() and t.get_text().strip():
            lows.append(t.get_window_extent(r).y0)
    if not lows:
        return
    need = ftop + gap_px - min(lows)
    if need <= 0:
        return
    W, H = fig.get_size_inches()
    dh = need / fig.dpi
    H2 = H + dh
    k = H / H2
    off = dh / H2
    for ax in fig.axes:
        x0, y0, w, h = ax.get_position().bounds
        ax.set_position([x0, y0 * k + off, w, h * k])
    for t in fig.texts:
        if t.get_gid() == "footer":
            continue
        x, y = t.get_position()
        t.set_position((x, y * k + off))
    for ln in fig.lines:
        xs, ys = ln.get_data()
        ln.set_data(xs, [y * k + off for y in ys])
    for pa in fig.patches:
        try:
            x, y = pa.get_xy()
            pa.set_xy((x, y * k + off))
        except Exception:
            pass
    fig.set_size_inches(W, H2, forward=True)


_NBSP = "\u00a0"


def wrap(text, width):
    """Wrap Arabic text by characters (logical order); each line is shaped separately.

    A Latin term in parentheses, e.g. «(Tracking mount)», is never split across lines: a broken Latin group shows its
    words in the wrong order inside right-to-left text."""
    import re
    out = []
    for para in text.split("\n"):
        para = re.sub(r"\([A-Za-z0-9][^()]*\)", lambda m: m.group(0).replace(" ", _NBSP), para)
        out.extend(line.replace(_NBSP, " ") for line in (textwrap.wrap(para, width, break_long_words=False) or [""]))
    return "\n".join(out)


def para(fig_or_ax, x, y, text, width=60, size=10.5, color=INK, family=None, transform=None, ha="right",
         va="top", linespacing=1.6, **kw):
    target = fig_or_ax
    tr = transform or (target.transFigure if hasattr(target, "transFigure") else target.transAxes)
    return target.text(x, y, wrap(text, width), ha=ha, va=va, fontsize=size, color=color,
                       fontfamily=family or BODY, transform=tr, linespacing=linespacing,
                       multialignment="right" if ha != "center" else "center", **kw)


def card(ax, x, y, w, h, fc=CARD, ec=LINE, lw=1.0, r=0.02, z=1, alpha=1.0):
    p = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw,
                       transform=ax.transAxes, zorder=z, alpha=alpha)
    ax.add_patch(p)
    return p


def canvas(fig, rect=(0, 0, 1, 1)):
    ax = fig.add_axes(rect)
    w, h = fig.get_size_inches()
    ax._asp = (w * rect[2]) / (h * rect[3])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    return ax


def asp(ax):
    return getattr(ax, "_asp", 1.0)


def Circ(ax, xy, r, **kw):
    """A true circle on a canvas whose x and y units differ (axes fraction on a non-square figure)."""
    return Ellipse(xy, 2 * r, 2 * r * asp(ax), **kw)


def halo(w=2.5, c="white"):
    return [pe.withStroke(linewidth=w, foreground=c)]


def check_overlaps(fig, name):
    """Report pairs of visible texts whose boxes overlap noticeably, and texts that leave the page (set CHECK_OVERLAP=1)."""
    if not os.environ.get("CHECK_OVERLAP"):
        return
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    W, H = fig.canvas.get_width_height()
    items = []
    for t in fig.texts + [t for ax in fig.axes for t in ax.texts]:
        if not t.get_visible() or not t.get_text().strip():
            continue
        try:
            bb = t.get_window_extent(r)
        except Exception:
            continue
        items.append((t.get_text().strip().replace("\n", " ")[:40], bb))
    for ax in fig.axes:
        if not ax.axison or not ax.get_visible():
            continue
        x0, x1 = sorted(ax.get_xlim())
        y0, y1 = sorted(ax.get_ylim())
        for t in ax.get_xticklabels():
            if t.get_visible() and t.get_text().strip() and x0 - 1e-9 <= t.get_position()[0] <= x1 + 1e-9:
                items.append(("tick:" + t.get_text()[:12], t.get_window_extent(r)))
        for t in ax.get_yticklabels():
            if t.get_visible() and t.get_text().strip() and y0 - 1e-9 <= t.get_position()[1] <= y1 + 1e-9:
                items.append(("tick:" + t.get_text()[:12], t.get_window_extent(r)))
    out = []
    for i in range(len(items)):
        a, ba = items[i]
        if ba.x0 < -2 or ba.x1 > W + 2 or ba.y0 < -2 or ba.y1 > H + 2:
            out.append(f"  OFF-PAGE: {a}")
        for j in range(i + 1, len(items)):
            b, bb = items[j]
            w = min(ba.x1, bb.x1) - max(ba.x0, bb.x0)
            h = min(ba.y1, bb.y1) - max(ba.y0, bb.y0)
            if w > 0 and h > 0:
                small = min(ba.width * ba.height, bb.width * bb.height) or 1
                if w * h / small > 0.25 and not (a.startswith("tick:") and b.startswith("tick:")):
                    out.append(f"  {a}  <>  {b}  ({w * h / small:.0%})")
    if out:
        with open(os.path.join(ROOT, "results", "overlaps.log"), "a", encoding="utf-8") as f:
            f.write(name + "\n" + "\n".join(out[:12]) + "\n")


def save(fig, chapter, slug, caption, kind="infographic"):
    n = _counters.get(chapter, 0) + 1
    _counters[chapter] = n
    d = os.path.join(OUT, f"ch{chapter}")
    os.makedirs(d, exist_ok=True)
    fname = f"fig_{chapter}_{n:02d}_{slug}.png"
    path = os.path.join(d, fname)
    from textgrow import grow_text
    only = os.environ.get("ONLY_FIGS")
    if only and not any(o in fname for o in only.split(",")):
        plt.close(fig)
        CATALOGUE.append(dict(chapter=chapter, number=f"{chapter}-{n}", number_ar=A(f"{n}") + "-" + A(f"{chapter}"),
                              file=os.path.relpath(path, os.path.join(ROOT, "book")), caption=caption, kind=kind))
        return path
    grow_text(fig, name=fname, dpi=DPI)
    make_room_for_footer(fig)
    check_overlaps(fig, fname)
    fig.savefig(path, dpi=DPI, facecolor=fig.get_facecolor())
    plt.close(fig)
    CATALOGUE.append(dict(chapter=chapter, number=f"{chapter}-{n}", number_ar=A(f"{n}") + "-" + A(f"{chapter}"),
                          file=os.path.relpath(path, os.path.join(ROOT, "book")), caption=caption, kind=kind))
    print(f"[{chapter}-{n}] {fname}")
    return path


def write_catalogue(name):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, f"catalogue_{name}.json"), "w", encoding="utf-8") as f:
        json.dump(CATALOGUE, f, ensure_ascii=False, indent=1)


# ----------------------------------------------------------------- drawing kit
def sun_disk(ax, x, y, r, z=3, glow=True, color=SUN):
    if glow:
        for k, a in [(1.5, 0.10), (1.25, 0.18)]:
            ax.add_patch(Circ(ax, (x, y), r * k, fc=color, ec="none", alpha=a, zorder=z - 0.5))
    c = Circ(ax, (x, y), r, fc=color, ec="none", zorder=z)
    ax.add_patch(c)
    return c


def moon_disk(ax, x, y, r, z=4, color=NAVY, clip=None, ec="none"):
    c = Circ(ax, (x, y), r, fc=color, ec=ec, zorder=z)
    ax.add_patch(c)
    if clip is not None:
        c.set_clip_path(clip)
    return c


def corona(ax, x, y, r, z=2, seed=3, n=26, color=CORONA, strength=1.0, extent=1.0):
    """Procedural corona: soft glow plus tapered streamers (extent scales the outer glow and streamers)."""
    rng = np.random.default_rng(seed)
    for k, a in [(3.2, 0.05), (2.4, 0.08), (1.8, 0.14), (1.35, 0.30), (1.12, 0.55)]:
        k = 1 + (k - 1) * extent
        ax.add_patch(Circ(ax, (x, y), r * k, fc=color, ec="none", alpha=a * strength, zorder=z))
    for i in range(n):
        ang = rng.uniform(0, 2 * np.pi)
        # streamers concentrate near the solar equator (horizontal) at solar maximum-ish
        if rng.random() < 0.6:
            ang = rng.choice([0, np.pi]) + rng.normal(0, 0.45)
        L = r * (1 + rng.uniform(0.6, 2.6) * extent)
        wdt = rng.uniform(0.10, 0.28)
        a0 = ang - wdt / 2
        a1 = ang + wdt / 2
        k = asp(ax)
        pts = [(x + r * np.cos(a0), y + k * r * np.sin(a0)), (x + L * np.cos(ang), y + k * L * np.sin(ang)),
               (x + r * np.cos(a1), y + k * r * np.sin(a1))]
        ax.add_patch(MPoly(pts, closed=True, fc=color, ec="none", alpha=0.10 * strength, zorder=z))


def prominences(ax, x, y, r, z=5, seed=1, n=5):
    rng = np.random.default_rng(seed)
    for _ in range(n):
        ang = rng.uniform(0, 2 * np.pi)
        h = r * rng.uniform(0.04, 0.10)
        w = rng.uniform(0.05, 0.12)
        th = np.linspace(ang - w, ang + w, 20)
        rr = r + h * np.sin(np.linspace(0, np.pi, 20))
        k = asp(ax)
        ax.fill(np.r_[x + r * np.cos(th), (x + rr * np.cos(th))[::-1]],
                np.r_[y + k * r * np.sin(th), (y + k * rr * np.sin(th))[::-1]], color="#ff4d6d", alpha=0.9, zorder=z, lw=0)


def check_icon(ax, x, y, s=0.03, ok=True, z=6, transform=None):
    tr = transform or ax.transAxes
    ax.add_patch(Circ(ax, (x, y), s, fc=GREEN if ok else RED, ec="white", lw=1.5, zorder=z, transform=tr))
    ax.text(x, y, "✓" if ok else "✗", ha="center", va="center", color="white", fontsize=s * 420,
            fontfamily=["DejaVu Sans"], fontweight="bold", zorder=z + 1, transform=tr)


def arrow(ax, x0, y0, x1, y1, color=INK2, lw=1.4, z=5, style="-|>", ms=12, transform=None, **kw):
    from matplotlib.patches import FancyArrowPatch
    a = FancyArrowPatch((x0, y0), (x1, y1), arrowstyle=style, mutation_scale=ms, color=color, lw=lw, zorder=z,
                        transform=transform or ax.transAxes, **kw)
    ax.add_patch(a)
    return a


def number_badge(ax, x, y, n, color=BLUE[8], r=0.022, z=6):
    ax.add_patch(Circ(ax, (x, y), r, fc=color, ec="white", lw=1.2, zorder=z, transform=ax.transAxes))
    ax.text(x, y, A(n), ha="center", va="center", color="white", fontsize=r * 480, fontweight="bold",
            zorder=z + 1, transform=ax.transAxes, fontfamily=SANS)


def eclipse_phase(ax, x, y, r, f, z=3, sky=NAVY, total_corona=True, seed=3):
    """Draw the Sun at phase f in [-1, 1]: -1/1 = no overlap, 0 = centred (total)."""
    sun = sun_disk(ax, x, y, r, z=z, glow=abs(f) > 0.02)
    if abs(f) < 0.02 and total_corona:
        corona(ax, x, y, r, z=z - 1, seed=seed)
    moon_disk(ax, x + f * 2.05 * r, y + f * 0.35 * r * asp(ax), r * 1.03, z=z + 0.5, color=sky, clip=sun)
    return sun


def style_axes(ax, grid=True):
    ax.grid(grid, color=LINE, lw=0.7)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(labelsize=9)


def arabic_ticks(ax, x=True, y=True, fmt="{:g}"):
    if x:
        ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: A(fmt.format(v)).replace("-", "−")))
    if y:
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: A(fmt.format(v)).replace("-", "−")))


def mirror_y(ax):
    """Put the y axis on the right, as Arabic readers expect."""
    ax.yaxis.tick_right()
    ax.yaxis.set_label_position("right")
    ax.spines["right"].set_visible(True)
    ax.spines["left"].set_visible(False)


def photo_page(chapter, slug, title, subtitle, images, text, credit, caption, W=8.4, photo_h=5.2):
    """A page of one to three photographs side by side on a dark background, with a short text and a credit line.

    images: paths of the photos (shown at equal height, keeping their proportions)."""
    import os
    imgs = [plt.imread(p) for p in images]
    ratios = [im.shape[1] / im.shape[0] for im in imgs]
    gap = 0.15
    usable = W * 0.93 - gap * (len(imgs) - 1)
    ph = min(photo_h, usable / sum(ratios))
    H = ph + 3.0
    fig = page(W, H, NAVY)
    header(fig, title, subtitle, color="white", sub_color="#c9d3e3")
    total = sum(ph * r for r in ratios) + gap * (len(imgs) - 1)
    x = (W - total) / 2
    for im, r in zip(imgs, ratios):
        ax = fig.add_axes([x / W, 1.95 / H, ph * r / W, ph / H])
        ax.imshow(im)
        ax.axis("off")
        x += ph * r + gap
    fig.text(0.965, 1.78 / H, wrap(text, 100), ha="right", va="top", fontsize=10, color="white", linespacing=1.3)
    footer(fig, credit, color="#c9d3e3")
    return save(fig, chapter, slug, caption, "photo")


def timeline_page(title, subtitle, events, note="", W=8.6, size=10.4, highlight=("٢٠٢٧",)):
    """A two-sided vertical timeline sized to its text: events alternate left/right of a central line, in order.

    events: [(date, text)]. Returns the figure (the caller saves it)."""
    col_in = W * 0.5 - 0.55
    chars = max(24, int(col_in * 72 / (size * 0.50)))
    tmp = plt.figure(figsize=(W, 10))
    r = tmp.canvas.get_renderer()
    blocks = []
    for when, what in events:
        w = wrap(what, chars)
        t = tmp.text(0, 0.5, w, fontsize=size, fontfamily=BODY, linespacing=1.4)
        blocks.append((when, w, t.get_window_extent(r).height / tmp.dpi + 0.30))   # + the date line
    plt.close(tmp)
    # lay out in inches from the top: each event on the side whose column is free, never above the previous event
    cursor = {+1: 0.0, -1: 0.0}
    ys, sides, prev = [], [], -0.35
    for k, (_, _, hb) in enumerate(blocks):
        side = +1 if cursor[+1] <= cursor[-1] else -1
        y = max(cursor[side], prev + 0.42)
        ys.append(y)
        sides.append(side)
        cursor[side] = y + hb + 0.16
        prev = y
    body = max(cursor.values())
    H = 1.55 + body + 0.65
    fig = page(W, H)
    ax = canvas(fig)
    header(fig, title, subtitle)
    top = H - 1.5
    ax.plot([0.5, 0.5], [(top + 0.05) / H, (top - body + 0.1) / H], color=LINE, lw=3, zorder=1)
    for (when, w, hb), y, side in zip(blocks, ys, sides):
        yy = (top - y) / H
        hl = any(h in when for h in highlight)
        col = RED if hl else BLUE[8]
        ax.add_patch(Circ(ax, (0.5, yy - 0.06 / H), 0.011, fc=col, ec="white", lw=1.5, zorder=3))
        x = 0.5 + side * 0.03
        ha = "right" if side < 0 else "left"
        # Arabic reads right to left: the right column is right-aligned at its outer edge, the left column at the line
        tx = 0.965 if side > 0 else 0.47
        ax.plot([0.5, x], [yy - 0.06 / H] * 2, color=col, lw=1.2, zorder=2)
        ax.text(tx, yy, when, ha="right", va="top", fontsize=size + 0.8, fontweight="bold", color=RED if hl else BLUE[10],
                fontfamily=TITLE)
        ax.text(tx, yy - 0.30 / H, w, ha="right", va="top", fontsize=size, color=INK, fontfamily=BODY, linespacing=1.4,
                multialignment="right")
    if note:
        footer(fig, note)
    return fig
