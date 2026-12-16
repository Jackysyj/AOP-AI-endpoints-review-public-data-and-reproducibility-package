"""matplotlib renderer for elements.py: the same layers as svg_kit.py, placed in inches from the figure's left and top
edges, with the same text placement as scripts/figures/mpl_schematic.chem. check() stops on text under 10 pt, outside the
fixed canvas, or overlapping."""
from matplotlib.font_manager import FontProperties
from matplotlib.patches import PathPatch
from matplotlib.path import Path as MPath
from matplotlib.transforms import Affine2D

import elements as el
from elements import COL, LW

LINE_MIN = 0.5   # points; ES&T: "Lines should be no thinner than 0.5 point"


def mpath(d):
    v, c = [], []
    for cmd, *n in d:
        if cmd == "Z":
            v.append((0, 0)); c.append(MPath.CLOSEPOLY); continue
        pts = [(n[i], n[i + 1]) for i in range(0, len(n), 2)]
        v += pts; c += [{"M": MPath.MOVETO, "L": MPath.LINETO, "C": MPath.CURVE4}[cmd]] * len(pts)
    return MPath(v, c)


def adv(fig, s, size, bold=False, italic=False):
    r = fig.canvas.get_renderer()
    fp = FontProperties(family="sans-serif", size=size, weight="bold" if bold else "normal",
                        style="italic" if italic else "normal")
    w = lambda t: r.get_text_width_height_descent(t, fp, ismath=False)[0]
    return (w("|" + s + "|") - w("||")) * 72.0 / fig.dpi


def words(fig, x, y, markup, size=10, bold=False, color="K", ha="left", kind="word", z=6):
    """Markup text with its middle height at (x, y) inches from the left and top edges; returns the right edge (inches)."""
    W, H = fig.get_figwidth(), fig.get_figheight()
    ps, w = el.pieces(markup, size, lambda t, s, it: adv(fig, t, s, bold, it))
    x0 = x * 72 - {"left": 0, "center": w / 2, "right": w}[ha]
    base = y * 72 + 0.36 * size
    for t, sz, dx, dy, it in ps:
        lead = adv(fig, " " * (len(t) - len(t.lstrip(" "))), sz, bold, it) if t[:1] == " " else 0.0
        a = fig.text((x0 + dx + lead) / 72 / W, 1 - (base + dy) / 72 / H, t.strip(" "), fontsize=sz, fontweight="bold" if bold else "normal", fontstyle="italic" if it else "normal",
                     color=COL.get(color, color), ha="left", va="baseline", zorder=z)
        a.set_gid("script" if sz < size else kind)
    if not hasattr(fig, "_words"):
        fig._words = []
    fig._words.append((kind, el.plain(markup)))
    return (x0 + w) / 72


def _put(fig, layers, cx, cy, k, size_pt, z, kind):
    H = fig.get_figheight()
    tr = Affine2D().scale(k, -k).translate(cx, H - cy) + fig.dpi_scale_trans
    for n, L in enumerate(layers):
        if "t" in L:
            if size_pt >= L["min"]:
                words(fig, cx + L["x"] * k, cy + L["y"] * k, L["t"], max(L["pt"], L["u"] * k * 72), L["weight"] == "bold", L["color"], "center", kind, z + 0.5)
            continue
        lw = L["sw"][0] * k * 72 + L["sw"][1]
        lw = max(lw, LINE_MIN) if lw else 0
        fig.add_artist(PathPatch(mpath(L["d"]), transform=tr, facecolor=COL[L["fill"]] if L["fill"] else "none",
                                 edgecolor=COL[L["stroke"]] if L["stroke"] else "none", lw=lw,
                                 ls=(0, tuple(v / lw for v in L["dash"])) if L["dash"] else "-",
                                 capstyle="round", joinstyle="round", zorder=z + 0.001 * n))


def draw(fig, name, cx, cy, size, z=4, **k):
    """Element centred at (cx, cy) inches from the left and top, size inches across."""
    layers = [({**L, "x": L["x"] - 50, "y": L["y"] - 50} if "t" in L else
               {**L, "d": [(c, *[v - 50 for v in vs]) for c, *vs in L["d"]]}) for L in el.element(name, **k)]
    _put(fig, layers, cx, cy, size / 100, size * 72, z, "element")


def coin(fig, key, cx, cy, h=0.36, z=4):
    layers, w = el.coin(key, h * 72, lambda t, s, b: el.pieces(t, s, lambda q, u, it: adv(fig, q, u, b, it))[1])
    _put(fig, layers, cx, cy, 1 / 72, h * 72, z, "formula")
    return w / 72


# ---------- shared parts of Figures 4, 5 and S (second batch) ----------
def sheet(fig):
    """Axes over the whole canvas in inches from the left and top, for lines, markers and boxes between panels."""
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, fig.get_figwidth()); ax.set_ylim(fig.get_figheight(), 0); ax.axis("off"); ax.set_zorder(1)
    return ax


def clean(ax, *hide):
    ax.set_facecolor("none")
    for s in hide:
        ax.spines[s].set_visible(False)


def panel(fig, x, y, w, h, key, lab, head=""):
    """Zone with its bold label and, after it, the set of studies shown; returns the right edge of the text."""
    from mpl_icons import zone
    zone(fig, x, y, w, h, key).set_facecolor(el.TINT[key])   # one neutral tint with Figures 1 and 3
    e = words(fig, x + 0.08, y + 0.18, lab, 16, True, kind="panel")
    return words(fig, e + 0.09, y + 0.19, head, 11, True) if head else e


def arrow(fig, x0, y0, x1, y1, color="M", w=6.5, head=15.0, hl=10.0, z=4):
    """Solid block arrow, as Canvas.arrow in svg_kit (widths in points, positions in inches)."""
    import math
    L = math.hypot(x1 - x0, y1 - y0) * 72
    pts = [(0, -w / 2), (L - hl, -w / 2), (L - hl, -head / 2), (L, 0), (L - hl, head / 2), (L - hl, w / 2), (0, w / 2)]
    a = math.atan2(y1 - y0, x1 - x0)
    P = [(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)) for x, y in pts]
    _put(fig, [el.shape(el.rpoly(P, 1.6), color)], x0, y0, 1 / 72, 72, z, "element")


def coin_width(fig, key, h):
    return el.coin(key, h * 72, lambda t, s, b: el.pieces(t, s, lambda q, u, it: adv(fig, q, u, b, it))[1])[1] / 72


def finish(fig, name, rows, fields=("panel", "item", "value", "of")):
    """Checks, the count of words by kind, the CSV of every number on the figure, and the PNG on its fixed canvas."""
    import csv
    from plot_config import DPI
    bad = check(fig)
    print("CHECK:", *(bad or ["no text under 10 pt, outside the canvas or overlapping"]), sep="\n  ")
    cnt = {}
    for k, s in fig._words:
        cnt.setdefault(k, []).append(s)
    cnt["axis"] = [a.get_text().replace("\n", " ") for e in fig.axes for a in (e.xaxis.label, e.yaxis.label) if a.get_text()]
    for k, v in cnt.items():
        print(k, sum(len(s.split()) for s in v), v)
    num = lambda s: not any(c.isalpha() for c in s)
    print("words, all text but numbers, ticks and formulas:",
          sum(1 for k, v in cnt.items() for s in v if k in ("word", "axis", "legend") for q in s.split() if not num(q)))
    with open(f"figures/data/{name}.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields); w.writeheader(); w.writerows(rows)
    fig.savefig(f"figures/{name}.png", dpi=DPI, facecolor="white")   # fixed canvas, no tight crop
    print(f"{name}.png {fig.get_figwidth():.2f} x {fig.get_figheight():.2f} in")
    return 1 if bad else 0


def check(fig):
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    items = []
    for t in fig.findobj(lambda a: hasattr(a, "get_fontsize") and hasattr(a, "get_text")):
        if not t.get_visible() or not t.get_text().strip():
            continue
        items.append((t, t.get_window_extent(r)))
    W, H = fig.bbox.width, fig.bbox.height
    bad = []
    for i, (t, b) in enumerate(items):
        if t.get_fontsize() < 10 and t.get_gid() != "script":
            bad.append(f"{t.get_fontsize():.1f} pt: {t.get_text()!r}")
        if b.x0 < 1 or b.y0 < 1 or b.x1 > W - 1 or b.y1 > H - 1:
            bad.append(f"outside: {t.get_text()!r}")
        for u, c in items[i + 1:]:
            if "script" in (t.get_gid(), u.get_gid()):
                continue
            if min(b.x1, c.x1) - max(b.x0, c.x0) > 1 and min(b.y1, c.y1) - max(b.y0, c.y0) > 3:
                bad.append(f"overlap: {t.get_text()!r} / {u.get_text()!r}")
    return bad
