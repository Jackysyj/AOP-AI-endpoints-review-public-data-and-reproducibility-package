"""Schematic panels for Figures 2-4 (authors 2026-12-11: review-style figures, schematics and icons beside
the data). A schematic panel is an axes whose units are inches from its own top-left corner (y pointing down), so
boxes, arrows and text are placed by measurement; icons come from mpl_icons, so Figures 1-4 share one vocabulary.
Chemical formulas use mathtext for sub- and superscripts and the Unicode bullet for radicals (Arial has no Unicode
subscript digits; tested on the build computer 2026-12-11): SO4 radical anion is "SO$_4$•$^-$"."""
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon
from plot_config import SEM, FONT_SIZES, axes_in
import mpl_icons

F = {"so4": "SO$_4$•$^-$", "oh": "•OH", "1o2": "$^1$O$_2$", "cl": "Cl$^-$", "br": "Br$^-$", "hco3": "HCO$_3^-$",
     "co3": "CO$_3^{2-}$", "bro3": "BrO$_3^-$", "clo3": "ClO$_3^-$", "clo4": "ClO$_4^-$", "h2o2": "H$_2$O$_2$",
     "o3": "O$_3$", "co2": "CO$_2$", "per_m_s": "M$^{-1}$ s$^{-1}$"}
# Chemical formulas for chem() below: "_" subscript, "^" superscript, one character or a {group}; a subscript followed by a
# superscript is stacked (HCO3-). 2026-12-13: mathtext set the superscripts too high, padded them, and let
# the scripts of one line run into the next; chem() places plain Arial pieces at measured offsets instead.
C = {"so4": "SO_4•^−", "oh": "•OH", "1o2": "^1O_2", "cl": "Cl^−", "br": "Br^−", "hco3": "HCO_3^−", "co3": "CO_3^{2−}",
     "bro3": "BrO_3^−", "clo3": "ClO_3^−", "h2o2": "H_2O_2", "o3": "O_3", "nh2": "NH_2", "per_m_s": "M^{−1} s^{−1}"}
TINT = {"grey": "#F4F2EE", "blue": "#E8F1FA", "purple": "#F1EDF6", "red": "#FCEEEA", "gold": "#F8F2D8"}
A = FONT_SIZES["annotation"]


def sch(fig, left, top, width, height):
    ax = axes_in(fig, left, top, width, height)
    ax.set_xlim(0, width); ax.set_ylim(height, 0); ax.axis("off")
    ax.sch_origin = (left, top)
    return ax


def box(ax, x, y, w, h, ec=SEM["muted"], fc="white", lw=1.0, r=0.06, ls="-", z=1):
    p = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", facecolor=fc, edgecolor=ec, lw=lw,
                       ls=ls, zorder=z, mutation_aspect=1)
    ax.add_patch(p)
    return p


def txt(ax, x, y, s, size=A, weight="normal", color=SEM["ink"], ha="left", va="center", z=5, **k):
    return ax.text(x, y, s, fontsize=size, fontweight=weight, color=color, ha=ha, va=va, zorder=z, clip_on=False, **k)


def arrow(ax, x0, y0, x1, y1, color=SEM["muted"], lw=1.1, ms=8, ls="-", rad=0.0, z=2, head=True):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>" if head else "-", mutation_scale=ms, color=color,
                                 lw=lw, linestyle=ls, connectionstyle=f"arc3,rad={rad}", zorder=z, shrinkA=0, shrinkB=0, clip_on=False))


def poly(ax, pts, fc, ec, lw=1.0, z=1):
    ax.add_patch(Polygon(pts, closed=True, facecolor=fc, edgecolor=ec, lw=lw, joinstyle="round", zorder=z))


def ico(fig, ax, name, x, y, color, size=0.2):
    """An icon of mpl_icons centred at (x, y) inches inside the schematic axes ax."""
    left, top = ax.sch_origin
    return mpl_icons.icon(fig, name, left + x, top + y, color, size)


def paper(ax, x, y, w, h, fc, ec, lw=0.8, fold=0.3):
    """A sheet of paper with a folded top-right corner, top-left at (x, y)."""
    f = fold * w
    poly(ax, [(x, y), (x + w - f, y), (x + w, y + f), (x + w, y + h), (x, y + h)], fc, ec, lw, z=3)
    ax.plot([x + w - f, x + w - f, x + w], [y, y + f, y + f], color=ec, lw=lw * 0.8, zorder=4)


def _chem_parse(s):
    out, buf, i = [], "", 0
    while i < len(s):
        c = s[i]
        if c in "_^":
            if buf:
                out.append(["n", buf]); buf = ""
            i += 1
            if s[i] == "{":
                j = s.index("}", i); g = s[i + 1:j]; i = j + 1
            else:
                g = s[i]; i += 1
            k = "sub" if c == "_" else "sup"
            if out and out[-1][0] in ("sub", "sup") and out[-1][0] != k:
                a = out.pop()
                out.append(["subsup", a[1] if a[0] == "sub" else g, a[1] if a[0] == "sup" else g])
            else:
                out.append([k, g])
        else:
            buf += c; i += 1
    if buf:
        out.append(["n", buf])
    return out


def _adv(fig, s, size, weight):
    """Advance width of s in points (spaces included), measured with the figure's renderer."""
    from matplotlib.font_manager import FontProperties
    r = fig.canvas.get_renderer()
    fp = FontProperties(family="sans-serif", size=size, weight=weight)
    w = lambda t: r.get_text_width_height_descent(t, fp, ismath=False)[0]
    return (w("|" + s + "|") - w("||")) * 72.0 / fig.dpi


def chem_width(fig, s, size=A, weight="normal"):
    """Width in points of a formula string written for chem()."""
    tot = 0.0
    for p in _chem_parse(s):
        if p[0] == "n":
            tot += _adv(fig, p[1], size, weight)
        else:
            tot += max(_adv(fig, g, size * 0.7, weight) for g in p[1:]) + 0.04 * size
    return tot


def chem(ax, x, y, s, size=A, weight="normal", color=SEM["ink"], ha="left", va="center", z=5, transform=None):
    """Text with chemical sub- and superscripts at (x, y) in ax (data coordinates unless transform is given): plain Arial
    pieces, scripts at 70% size, subscripts 0.18 em below and superscripts 0.36 em above the baseline. Returns the
    pieces (Text artists, so the zone and tight-box code sees them)."""
    from matplotlib.transforms import offset_copy
    fig = ax.figure
    tr = transform or ax.transData
    dx = {"left": 0.0, "center": -0.5, "right": -1.0}[ha] * chem_width(fig, s, size, weight)
    dy0 = {"center": -0.36, "baseline": 0.0, "top": -0.76, "bottom": 0.22}[va] * size
    arts = []

    def put(t, sz, ddy):
        lead = len(t) - len(t.lstrip(" "))
        core = t.strip(" ")
        off = dx + (_adv(fig, " " * lead, sz, weight) if lead else 0.0)
        if core:
            arts.append(ax.text(x, y, core, transform=offset_copy(tr, fig=fig, x=off, y=dy0 + ddy, units="points"),
                                fontsize=sz, fontweight=weight, color=color, ha="left", va="baseline", zorder=z,
                                clip_on=False))
        return _adv(fig, t, sz, weight)

    for p in _chem_parse(s):
        if p[0] == "n":
            dx += put(p[1], size, 0.0)
        else:
            wmax = 0.0
            for g, kind in ((p[1], "sub"), (p[2], "sup")) if p[0] == "subsup" else ((p[1], p[0]),):
                wmax = max(wmax, put(g, size * 0.7, -0.18 * size if kind == "sub" else 0.36 * size))
            dx += wmax + 0.04 * size
    return arts
