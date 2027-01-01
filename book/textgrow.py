"""Enlarge the lettering of a finished matplotlib figure for print, without re-laying it out.

The figures are drawn about twice as wide as they are printed (20 cm art on an 11 cm text block), so
their small labels come out at 3.5-5 pt on paper. grow_text() multiplies every text's size by up to
TEXT_SCALE and then shrinks back, step by step, only the texts that would
  * leave a box, card, table cell, axes or the page they sat inside, or
  * run into another text they did not touch before.
Anchors stay where they are, so the design and the proportions of the figure do not change; a text
that has no room keeps its original size.

Use: set TEXT_SCALE (e.g. 1.5) in the environment; common.save() and the atlas save() call grow_text().
"""
import os

import numpy as np


def _visible(t):
    try:
        return t is not None and t.get_visible() and str(t.get_text()).strip() != ""
    except Exception:
        return False


class _Item:
    """one resizable unit: a text, the tick labels of one axis, or a legend"""

    def __init__(self, texts, setter, kind, box=None):
        self.texts, self.setter, self.kind, self.box = texts, setter, kind, box
        self.k = 1.0
        self.containers = []


def _items(fig):
    items, seen = [], set()

    def text_item(t, kind):
        if not _visible(t) or id(t) in seen:
            return None
        seen.add(id(t))
        s0 = t.get_fontsize()
        it = _Item([t], lambda k, t=t, s0=s0: t.set_fontsize(s0 * k), kind)
        items.append(it)
        return it

    for t in fig.texts:
        text_item(t, "fig")
    for lg in getattr(fig, "legends", []):
        _legend_item(lg, items, seen)
    for ax in fig.axes:
        if not ax.get_visible():
            continue
        for t in ax.texts:
            text_item(t, "ax")
        for t in (ax.title, getattr(ax, "_left_title", None), getattr(ax, "_right_title", None)):
            text_item(t, "title")
        if ax.axison:
            text_item(ax.xaxis.label, "label")
            text_item(ax.yaxis.label, "label")
            for name, axis in (("x", ax.xaxis), ("y", ax.yaxis)):
                lo, hi = sorted(ax.get_xlim() if name == "x" else ax.get_ylim())
                labs = [t for t in axis.get_ticklabels() if _visible(t)
                        and lo - 1e-9 <= t.get_position()[0 if name == "x" else 1] <= hi + 1e-9]
                if not labs:
                    continue
                s0 = labs[0].get_fontsize()
                for t in labs:
                    seen.add(id(t))
                items.append(_Item(labs, lambda k, ax=ax, name=name, s0=s0: ax.tick_params(axis=name, labelsize=s0 * k),
                                   "tick"))
        for tb in getattr(ax, "tables", []):
            for cell in tb.get_celld().values():
                it = text_item(cell.get_text(), "cell")
                if it is not None:
                    it.box = cell
        lg = ax.get_legend()
        if lg is not None:
            _legend_item(lg, items, seen)
    return items


def _legend_item(lg, items, seen):
    texts = [t for t in lg.get_texts() if _visible(t)]
    if _visible(lg.get_title()):
        texts.append(lg.get_title())
    if not texts:
        return
    base = [t.get_fontsize() for t in texts]
    for t in texts:
        seen.add(id(t))

    def setter(k, texts=texts, base=base):
        for t, s in zip(texts, base):
            t.set_fontsize(s * k)
    items.append(_Item(texts, setter, "legend", box=lg))


def _bbox(it, r):
    if it.kind == "legend":
        b = it.box.get_window_extent(r)
        return np.array([b.x0, b.y0, b.x1, b.y1])
    bs = [t.get_window_extent(r) for t in it.texts]
    return np.array([min(b.x0 for b in bs), min(b.y0 for b in bs), max(b.x1 for b in bs), max(b.y1 for b in bs)])


SIDE = 0.1     # texts keep this fraction of their box height free at their left and right (about a space)


def _rects(it, r, side=0.0):
    """The boxes a text item really covers: one per text (a row of tick labels is not one block), each
    widened by `side` x its height at both ends."""
    if it.kind == "legend":
        return [_bbox(it, r)]
    out = []
    for b in (t.get_window_extent(r) for t in it.texts):
        d = side * b.height
        out.append(np.array([b.x0 - d, b.y0, b.x1 + d, b.y1]))
    return out


def _ubox(it, r, side=0.0):
    R = np.array(_rects(it, r, side))
    return np.array([R[:, 0].min(), R[:, 1].min(), R[:, 2].max(), R[:, 3].max()])


def _reach(items, r, side=SIDE):
    """For every pair of items, how far their texts reach into each other (negative: the gap left);
    side by side, texts count as a little wider (see SIDE), so a word space stays between them."""
    rs, own = [], []
    for i, it in enumerate(items):
        for b in _rects(it, r, side):
            rs.append(b)
            own.append(i)
    R = np.array(rs)
    own = np.array(own)
    ox = np.minimum(R[:, None, 2], R[None, :, 2]) - np.maximum(R[:, None, 0], R[None, :, 0])
    oy = np.minimum(R[:, None, 3], R[None, :, 3]) - np.maximum(R[:, None, 1], R[None, :, 1])
    P = np.minimum(ox, oy)
    n = len(items)
    out = np.full((n, n), -np.inf)
    np.maximum.at(out, (own[:, None].repeat(len(own), 1), own[None, :].repeat(len(own), 0)), P)
    return out


def _marks(fig, r):
    """Small drawn things a text must not grow over: discs, markers, small shapes (not lines or large areas)."""
    W, H = fig.canvas.get_width_height()
    out = []
    for p in list(fig.patches) + [p for ax in fig.axes for p in ax.patches]:
        try:
            if not p.get_visible():
                continue
            fc, ec = p.get_facecolor(), p.get_edgecolor()
            if (not p.get_fill() or fc[3] == 0) and (ec[3] == 0 or p.get_linewidth() == 0):
                continue
            b = p.get_window_extent(r)
            if 0 < b.width * b.height <= 0.04 * W * H:
                out.append([b.x0, b.y0, b.x1, b.y1])
        except Exception:
            pass
    for ax in fig.axes:
        if not ax.get_visible():
            continue
        ab = ax.get_window_extent(r)

        def add(pts, rad):
            for (x, y), q in zip(pts, rad):
                if np.isfinite(x) and np.isfinite(y) and ab.x0 - q <= x <= ab.x1 + q and ab.y0 - q <= y <= ab.y1 + q:
                    out.append([x - q, y - q, x + q, y + q])
        for c in ax.collections:
            if type(c).__name__ != "PathCollection" or not c.get_visible():
                continue
            offs = np.asarray(c.get_offsets())
            if len(offs) == 0 or len(offs) > 400:
                continue
            sz = np.asarray(c.get_sizes())
            sz = np.resize(sz if len(sz) else np.array([36.0]), len(offs))
            add(c.get_offset_transform().transform(offs), np.sqrt(sz) / 2 * fig.dpi / 72)
        for ln in ax.lines:
            if not ln.get_visible() or ln.get_marker() in (None, "", "None", " ", ",", "none"):
                continue
            xy = np.asarray(ln.get_xydata())
            if len(xy) == 0 or len(xy) > 400:
                continue
            add(ln.get_transform().transform(xy), [ln.get_markersize() / 2 * fig.dpi / 72] * len(xy))
    return np.array(out, float).reshape(-1, 4)


def _reach_marks(items, r, M):
    """How far each item's texts reach into each mark (items x marks; negative: the gap)."""
    out = np.full((len(items), len(M)), -np.inf)
    if not len(M):
        return out
    for i, it in enumerate(items):
        R = np.array(_rects(it, r))
        ox = np.minimum(R[:, None, 2], M[None, :, 2]) - np.maximum(R[:, None, 0], M[None, :, 0])
        oy = np.minimum(R[:, None, 3], M[None, :, 3]) - np.maximum(R[:, None, 1], M[None, :, 1])
        out[i] = np.minimum(ox, oy).max(axis=0)
    return out


def _inside(b, c, tol=1.5):
    return b[0] >= c[0] - tol and b[1] >= c[1] - tol and b[2] <= c[2] + tol and b[3] <= c[3] + tol


def _overlap(a, b, tol=0.5):
    return min(a[2], b[2]) - max(a[0], b[0]) > tol and min(a[3], b[3]) - max(a[1], b[1]) > tol


def grow_text(fig, scale=None, steps=24, name="", dpi=None):
    """Enlarge the texts of `fig` (see the module notes). Pass the dpi the figure will be saved at: text widths
    do not scale exactly with the resolution, so they are measured at that resolution."""
    old = fig.dpi
    if dpi:
        fig.set_dpi(dpi)
    try:
        return _grow(fig, scale, steps, name, fig.dpi / 100.0)
    finally:
        if dpi:
            fig.set_dpi(old)
            fig.canvas.draw()


def _grow(fig, scale, steps, name, u):
    scale = float(scale if scale is not None else os.environ.get("TEXT_SCALE", "1") or 1)
    if scale <= 1.0:
        return
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    W, H = fig.canvas.get_width_height()
    items = _items(fig)
    if not items:
        return
    # boxes a text may not leave: patches (cards, frames, discs), table cells, the axes it sits in, the page
    boxes = []
    for p in list(fig.patches) + [p for ax in fig.axes for p in ax.patches]:
        try:
            if p.get_visible():
                b = p.get_window_extent(r)
                boxes.append(np.array([b.x0, b.y0, b.x1, b.y1]))
        except Exception:
            pass
    for ax in fig.axes:
        if ax.get_visible():
            b = ax.get_window_extent(r)
            boxes.append(np.array([b.x0, b.y0, b.x1, b.y1]))
    page = np.array([0, 0, W, H], float)
    b0 = [_bbox(it, r) for it in items]
    for it, b in zip(items, b0):
        inner = np.array([0.012 * W, 0, 0.988 * W, H], float)
        if it.kind == "tick":
            it.containers = [inner] if _inside(b, inner, 1.5 * u) else [page] if _inside(b, page, 1.5 * u) else []
            continue
        own = []
        if it.box is not None and it.kind == "cell":
            c = it.box.get_window_extent(r)
            own.append(np.array([c.x0, c.y0, c.x1, c.y1]))
        for c in boxes:
            if _inside(b, c, tol=0.5 * u) and (c[2] - c[0]) * (c[3] - c[1]) > 0:
                own.append(c)
        if _inside(b, page, 1.5 * u):
            # keep 1.2 % clear of the side edges: widths measured on screen grow a little at print dpi
            own.append(inner if _inside(b, inner, 1.5 * u) else page)
        it.containers = own
    # where a text had a little room at its ends inside a box (a header bar, a card), it keeps it
    for it in items:
        bp = _ubox(it, r, SIDE)
        it.padded = [_inside(bp, c, 0.5 * u) for c in it.containers]
    n = len(items)
    B0 = np.array(b0)
    # discs, markers and small shapes: a text may not grow over one it was clear of (nor deeper into one it
    # touched); a shape the text sits inside (a card, a label box) is its container instead
    marks = _marks(fig, r)
    m0 = _reach_marks(items, r, marks)
    mlim = np.where(m0 > -1.0 * u, m0 + 0.5 * u, np.maximum(m0 + 0.5 * u, -1.0 * u))
    for i, it in enumerate(items):
        if it.kind in ("tick", "legend"):
            mlim[i] = np.inf
        for j, mk in enumerate(marks):
            if _inside(B0[i], mk, 0.5 * u):
                mlim[i, j] = np.inf
    # how far each pair of texts reaches into each other (negative: the gap between them, counting the
    # SIDE room); texts that already touched may not reach in deeper than they did, the others keep apart
    pen0 = _reach(items, r)
    limit = np.where(pen0 > -1.0 * u, pen0 + 0.5 * u, np.maximum(pen0 + 0.5 * u, -1.5 * u))
    cap = float(os.environ.get("TEXT_CAP", "15"))          # texts already this big (titles) stay as they are
    for it in items:
        s0 = min(t.get_fontsize() for t in it.texts)
        it.kmax = max(1.0, min(scale, cap / s0))
        it.k = it.kmax
        it.setter(it.k)
    step = (scale - 1.0) / 6.0
    for _ in range(steps):
        B = np.array([_bbox(it, r) for it in items])
        bad = set()
        for i, it in enumerate(items):
            bp = _ubox(it, r, SIDE)
            if any(not _inside(bp if pad else B[i], c, (0.5 if pad else 1.5) * u)
                   for c, pad in zip(it.containers, it.padded)):
                bad.add(i)
                it.reason = "box"
            elif it.kind == "tick" and len(it.texts) > 1 and it.k > 1.0:
                # neighbouring tick labels must keep a gap of at least a quarter of their height
                tb = [t.get_window_extent(r) for t in it.texts]
                cx = np.ptp([b.x0 + b.x1 for b in tb]) >= np.ptp([b.y0 + b.y1 for b in tb])
                tb.sort(key=(lambda b: b.x0 + b.x1) if cx else (lambda b: b.y0 + b.y1))
                g = 0.25 * max(b.height for b in tb)
                for a, c in zip(tb, tb[1:]):
                    if min(a.x1, c.x1) - max(a.x0, c.x0) > -g and min(a.y1, c.y1) - max(a.y0, c.y0) > -g:
                        bad.add(i)
                        it.reason = "ticks"
                        break
        if len(marks):
            for i in np.nonzero((_reach_marks(items, r, marks) > mlim).any(axis=1))[0]:
                bad.add(i)
                items[i].reason = "mark"
        hit = _reach(items, r) > limit
        np.fill_diagonal(hit, False)
        for i, j in zip(*np.nonzero(np.triu(hit))):
            # shrink the one that grew more (both when equal)
            if items[i].k >= items[j].k:
                bad.add(i)
                items[i].reason = "hit:" + str(items[j].texts[0].get_text())[:20]
            if items[j].k >= items[i].k:
                bad.add(j)
                items[j].reason = "hit:" + str(items[i].texts[0].get_text())[:20]
        bad = {i for i in bad if items[i].k > 1.0}
        if not bad:
            break
        for i in bad:
            items[i].k = max(1.0, items[i].k - step)
            items[i].setter(items[i].k)
        if any(items[i].kind == "legend" for i in bad):
            fig.canvas.draw()
    if os.environ.get("TEXTGROW_DEBUG"):
        for it in items:
            b = _bbox(it, r)
            print("DBG", it.kind, round(it.k, 2), [round(v) for v in b], "page", W, H, str(it.texts[0].get_text())[:25],
                  [[round(v) for v in c] for c in it.containers][:3])
    log = os.environ.get("TEXTGROW_LOG")
    if log:
        P = _reach(items, r)
        import json
        with open(log, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(dict(fig=name, items=[dict(t=str(it.texts[0].get_text())[:30], kind=it.kind,
                     s=round(it.texts[0].get_fontsize() / it.k, 1), k=round(it.k, 2), kmax=round(it.kmax, 2),
                     why=getattr(it, "reason", "")) for it in items],
                     # texts that still cover each other (by more than 1 px) once the figure is done
                     overlaps=[[str(items[i].texts[0].get_text())[:30], str(items[j].texts[0].get_text())[:30],
                                round(float(P[i, j]), 1), round(float(pen0[i, j]), 1)]
                               for i, j in zip(*np.nonzero(np.triu(P > 1.0 * u, 1)))]), ensure_ascii=False) + "\n")
    return dict(n=n, full=sum(it.k >= it.kmax - 1e-6 for it in items), none=sum(it.k <= 1.0 + 1e-6 for it in items))
