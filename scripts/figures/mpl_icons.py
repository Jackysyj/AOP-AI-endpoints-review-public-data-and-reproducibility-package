"""Flat line icons and dashed zones for the matplotlib figures, matching the SVG icons of Figure 1
(scripts/figures/fig1_framework.py), so that Figures 1-4 share one visual vocabulary. Icons are drawn with patches in a small axes whose units follow the SVG icons
(about 16 units across, y pointing down). Zones are rounded dashed rectangles behind groups of panels, tinted as in
Figure 1 (grey: evidence base; purple: what AI studies optimize; blue: environmental evidence; gold: claims; red: why a
score cannot stand in).

    icon(fig, name, x_in, y_in, color, size_in)   centre given in inches from the figure's left and top edges
    icons_on_yticks(fig, ax, names, color)       an icon left of each y tick label (top to bottom order)
    icons_on_xticks_top(fig, ax, names, color)   an icon above each top x tick label
    zone(fig, left, top, width, height, key)     dashed tinted zone, inches from the left and top edges
"""
import numpy as np
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle, RegularPolygon, Arc
from plot_config import SEM

LIGHT = {SEM["target"]: "#E4DCEE", SEM["evidence"]: "#D6E6F5", SEM["claim"]: "#F3E7B5", SEM["flag"]: "#F6D9D2",
         SEM["muted"]: "#E6E8EA", SEM["ink"]: "#E6E8EA"}
ZONE = {"grey": ("#F0F2F4", SEM["muted"]), "purple": ("#F1EDF6", SEM["target"]), "blue": ("#E8F1FA", SEM["evidence"]),
        "gold": ("#F8F2D8", SEM["claim"]), "red": ("#FEF7F5", SEM["flag"])}
# Pink zone fill halved toward white on 2026-12-13; only Figure 4 uses it.


def _poly(ax, pts, fc, ec, lw=1.1):
    ax.add_patch(Polygon(pts, closed=True, facecolor=fc, edgecolor=ec, lw=lw, joinstyle="round"))


def _line(ax, xs, ys, c, lw=1.1):
    ax.plot(xs, ys, color=c, lw=lw, solid_capstyle="round", solid_joinstyle="round")


def _draw(ax, name, c):
    lt = LIGHT.get(c, "#E6E8EA")
    if name == "carbon":
        ax.add_patch(Circle((0, 0), 6.8, facecolor=lt, edgecolor=c, lw=1.1))
        ax.text(0, 0.4, "C", ha="center", va="center", fontsize=6.5, fontweight="bold", color=c)
    elif name == "products":
        ax.add_patch(RegularPolygon((-3.2, 1.5), 6, radius=4.2, facecolor=lt, edgecolor=c, lw=1.1))
        _line(ax, [0.4, 4.2], [-0.6, -3.6], c)
        ax.add_patch(Circle((5.6, -4.6), 1.8, facecolor=lt, edgecolor=c, lw=1.0))
    elif name == "plate":
        ax.add_patch(FancyBboxPatch((-7.5, -5.5), 15, 11, boxstyle="round,pad=0,rounding_size=2", facecolor=lt, edgecolor=c, lw=1.1))
        for i in range(3):
            for j in range(2):
                ax.add_patch(Circle((-4.2 + 4.2 * i, -2.2 + 4.4 * j), 1.25, facecolor="none", edgecolor=c, lw=0.8))
    elif name == "wave":
        x = np.linspace(-7, 7, 60)
        for dy in (-3.0, 2.5):
            _line(ax, x, dy - 1.3 * np.sin((x + 7) / 3.5 * np.pi), c, 1.1)
    elif name == "halogen":
        ax.add_patch(RegularPolygon((-2.8, 0.5), 6, radius=4.6, facecolor=lt, edgecolor=c, lw=1.1))
        _line(ax, [1.2, 4.0], [-1.8, -3.4], c, 1.0)
        ax.text(6.4, -3.6, "X", ha="center", va="center", fontsize=5.2, fontweight="bold", color=c)
    elif name == "metal":
        ax.add_patch(Circle((0, 0), 6.8, facecolor=lt, edgecolor=c, lw=1.1))
        ax.text(-0.8, 0.5, "M", ha="center", va="center", fontsize=5.8, fontweight="bold", color=c)
        ax.text(4.6, -3.0, "+", ha="center", va="center", fontsize=4.5, fontweight="bold", color=c)
    elif name == "bolt":
        _poly(ax, [(1.5, -7), (-4, 1), (0, 1), (-1.5, 7), (4, -1.2), (0, -1.2)], lt, c)
    elif name == "flask":
        _poly(ax, [(-2, -6.5), (-2, -1.5), (-6, 6), (6, 6), (2, -1.5), (2, -6.5)], lt, c)
        _line(ax, [-3, 3], [-6.5, -6.5], c)
    elif name == "check":
        ax.add_patch(Circle((0, 0), 6.5, facecolor=lt, edgecolor=c, lw=1.1))
        _line(ax, [-3, -0.8, 3.4], [0.2, 2.6, -2.6], c, 1.4)
    elif name == "target":
        ax.add_patch(RegularPolygon((0, 0), 6, radius=6.2, facecolor=lt, edgecolor=c, lw=1.1))
        ax.add_patch(Circle((0, 0), 2.8, facecolor="none", edgecolor=c, lw=0.9))
    elif name == "gauge":
        ax.add_patch(Arc((0, 3), 14, 14, theta1=180, theta2=360, edgecolor=c, lw=1.2))  # y down: upper half
        _line(ax, [0, 4], [3, -2.5], c, 1.3)
        ax.add_patch(Circle((0, 3), 1.2, facecolor=c, edgecolor=c, lw=0.8))
    elif name == "table":
        ax.add_patch(Rectangle((-8, -6.5), 16, 13, facecolor="white", edgecolor=c, lw=1.1))
        for k in (-2.2, 2.2):
            _line(ax, [-8, 8], [k, k], c, 0.8)
        _line(ax, [-2.5, -2.5], [-6.5, 6.5], c, 0.8)
    elif name == "warn":
        _poly(ax, [(0, -7), (7.5, 6), (-7.5, 6)], lt, c)
        ax.text(0, 1.6, "!", ha="center", va="center", fontsize=6, fontweight="bold", color=c)
    elif name == "bars":
        for k, w in enumerate((12, 9, 6, 3.5)):
            ax.add_patch(Rectangle((-6, -6 + 3.2 * k), w, 2.2, facecolor=c if k == 0 else lt, edgecolor="none"))
        _line(ax, [-6.5, -6.5], [-7, 7], c, 0.9)
    elif name.startswith("split_"):
        # 4 x 3 grid of data rows; filled cells are the test set
        kind = name[6:]
        test = {"random": {(0, 1), (2, 0), (3, 2), (1, 2)}, "cv": {(0, 0), (0, 1), (0, 2), (2, 0), (2, 1), (2, 2)},
                "grouped": {(3, 0), (3, 1), (3, 2)}, "pooled": set(), "none": set()}[kind]
        ax.add_patch(Rectangle((-7.5, -6), 15, 12, facecolor="white", edgecolor=c, lw=1.0))
        for i in range(4):
            for j in range(3):
                on = (i, j) in test
                fc = c if on else (lt if kind != "pooled" else LIGHT.get(c, lt))
                ax.add_patch(Rectangle((-6 + 3.4 * i, -4.6 + 3.4 * j), 2.4, 2.4, facecolor=fc, edgecolor="none"))
        if kind == "grouped":
            _line(ax, [3.9, 3.9], [-6, 6], c, 1.0)
        if kind == "none":
            _line(ax, [-7.5, 7.5], [6, -6], c, 1.0)
    else:
        raise ValueError(name)


def icon(fig, name, x_in, y_in, color, size_in=0.2):
    W, H = fig.get_figwidth(), fig.get_figheight()
    a = fig.add_axes([(x_in - size_in / 2) / W, (H - y_in - size_in / 2) / H, size_in / W, size_in / H], zorder=10)
    a.set_xlim(-8, 8); a.set_ylim(8, -8); a.set_aspect("equal"); a.axis("off")
    _draw(a, name, color)
    return a


def _tick_boxes(fig, labels):
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    W, H = fig.get_figwidth(), fig.get_figheight()
    out = []
    for t in labels:
        bb = t.get_window_extent(r)
        out.append((bb.x0 / fig.dpi, H - bb.y1 / fig.dpi, bb.x1 / fig.dpi, H - bb.y0 / fig.dpi))  # inches, top-based
    return out


def icons_on_yticks(fig, ax, names, color, size_in=0.2, gap_in=0.05):
    """names: one per y tick label in the order ax.get_yticklabels() returns them (bottom to top for numeric ticks)."""
    labs = ax.get_yticklabels()
    assert len(labs) == len(names), (len(labs), len(names))
    colors = color if isinstance(color, (list, tuple)) else [color] * len(names)
    return [icon(fig, n, x0 - gap_in - size_in / 2, (top + bot) / 2, c, size_in)
            for (x0, top, x1, bot), n, c in zip(_tick_boxes(fig, labs), names, colors) if n]


def icons_on_xticks_top(fig, ax, names, color, size_in=0.2, gap_in=0.03):
    labs = ax.get_xticklabels()
    assert len(labs) == len(names)
    return [icon(fig, n, (x0 + x1) / 2, top - gap_in - size_in / 2, color, size_in)
            for (x0, top, x1, bot), n in zip(_tick_boxes(fig, labs), names) if n]


def zone(fig, left, top, width, height, key, r=0.09):
    fill, edge = ZONE[key]
    W, H = fig.get_figwidth(), fig.get_figheight()
    # figure-fraction coordinates, so that savefig(bbox_inches="tight") moves the zones with everything else
    # (dpi_scale_trans is not shifted by the tight crop); mutation_aspect keeps the corners circular
    p = FancyBboxPatch((left / W, (H - top - height) / H), width / W, height / H,
                       boxstyle=f"round,pad=0,rounding_size={r / W}", mutation_aspect=W / H,
                       transform=fig.transFigure, facecolor=fill, edgecolor=edge, lw=0.9, ls=(0, (4, 3)), zorder=-5)
    fig.patches.append(p)
    return p


def axes_box(fig, axes, extra=()):
    """Union of the extents of the given axes (axis labels, tick labels and texts included) and of extra artists
    (panel labels, legends, icon axes), in inches from the left and top."""
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    H = fig.get_figheight()
    bbs = []
    for a in axes:
        # get_tightbbox already holds the drawn tick labels and axis labels; listing get_xticklabels() as well counted
        # labels that are never drawn (axes with the axis off, ticks outside the limits) and pulled zone edges off the
        # content (the cause of the misaligned zone gaps)
        bbs.append(a.get_tightbbox(r))
        for t in a.texts:
            if t.get_visible() and t.get_text():
                bbs.append(t.get_window_extent(r))
    for e in extra:
        if e is not None:
            bbs.append(e.get_tightbbox(r) if hasattr(e, "get_tightbbox") else e.get_window_extent(r))
    x0 = min(b.x0 for b in bbs) / fig.dpi; x1 = max(b.x1 for b in bbs) / fig.dpi
    top = H - max(b.y1 for b in bbs) / fig.dpi; bot = H - min(b.y0 for b in bbs) / fig.dpi
    return x0, top, x1, bot


def zone_around(fig, axes, key, extra=(), pad=0.07, top_extra=0.07, left=None, right=None, top=None, bottom=None):
    """A zone around the given axes and extra artists (pass the panel label and legend from label_panels);
    any edge can be fixed explicitly (inches from the left or top edge)."""
    x0, t, x1, b = axes_box(fig, axes, extra)
    x0 = left if left is not None else x0 - pad
    x1 = right if right is not None else x1 + pad
    t = top if top is not None else t - top_extra
    b = bottom if bottom is not None else b + pad
    x0, x1 = max(x0, 0.02), min(x1, fig.get_figwidth() - 0.06)   # never wider than the figure (column width)
    return zone(fig, x0, t, x1 - x0, b - t, key)


def zone_row(fig, groups, gap=0.08, pad=0.07, full_left=0.02, full_right_margin=0.06):
    """Zones for panels side by side in one row: groups = [(axes, extra, key), ...] left to right. Neighbouring zones
    meet halfway across the space between their contents, leaving a gap; the row spans the figure width."""
    boxes = [axes_box(fig, a, e) for a, e, _ in groups]
    top = min(b[1] for b in boxes) - pad
    bot = max(b[3] for b in boxes) + pad
    edges = [full_left] + [(boxes[k][2] + boxes[k + 1][0]) / 2 for k in range(len(boxes) - 1)] + \
            [fig.get_figwidth() - full_right_margin]
    out = []
    for k, (_, _, key) in enumerate(groups):
        x0 = edges[k] + (gap / 2 if k else 0)
        x1 = edges[k + 1] - (gap / 2 if k < len(groups) - 1 else 0)
        out.append(zone(fig, x0, top, x1 - x0, bot - top, key))
    return out



def zone_layout(fig, rows, splits=None, gap=0.08, pad=0.07, inset=(0.08, 0.07), band_min=0.3, below_band=0.06,
                full_left=0.03, full_right_margin=0.07):
    """Zones for a whole figure, row by row (zone edges line up between rows, the same gap
    everywhere, every panel label at the top-left corner of its zone and on one line across a row).
    rows: top to bottom; each row a list of groups, left to right; a group is a dict with
        axes (content axes), extra (other content artists: icon axes, headers, inset legends), key (zone colour),
        label (the panel-label Text from plot_config.label_panels), legend (its Legend or None), heading (Text or None,
        set right after the label on the same line).
    splits: one x position (inches) per row boundary between neighbouring zones, or one list per row; a single number is
        used for every row with two groups. The label band above the content is as tall as the label or the legend in
        it, whichever is taller. Content that would cross a zone edge, or rows whose zones would overlap, stop the build
        with the amount to move (inches), so that the layout is fixed in the figure script, not hidden by clipping."""
    from plot_config import FONT_SIZES
    W, H = fig.get_figwidth(), fig.get_figheight()
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    ext = lambda a: a.get_window_extent(r)
    hin = lambda a: ext(a).height / fig.dpi if a is not None else 0.0
    boxes = [[axes_box(fig, g["axes"], g.get("extra", ())) for g in row] for row in rows]
    # each group needs a band above its content for its label line (taller when its legend has two rows); the row's
    # zones start where the most demanding group needs them, so a group with a short band may start its content higher
    # (a legend is set about 0.07 in lower than the label's top so that its first row shares the label's baseline)
    band = lambda g: max(band_min, inset[1] + max(hin(g["label"]), hin(g.get("legend")) + (0.07 if g.get("legend") else 0)) + below_band)
    tops = [min(bx[1] - band(g) for g, bx in zip(row, rb)) for row, rb in zip(rows, boxes)]
    bots = [max(bx[3] for bx in rb) + pad for rb in boxes]
    tops[0] = max(tops[0], 0.0)
    problems = []
    for k in range(len(rows) - 1):
        over = bots[k] + gap - tops[k + 1]
        if over > 0.001:
            problems.append(f"rows {k + 1} and {k + 2} overlap by {over:.2f} in (move row {k + 2} down)")
        else:
            bots[k] = tops[k + 1] - gap   # the slack goes to the bottom of the upper zone
    made = []
    for k, (row, rb) in enumerate(zip(rows, boxes)):
        sp = splits[k] if isinstance(splits, (list, tuple)) else ([splits] if splits is not None else None)
        if sp is None or len(row) == 1:
            sp = [(rb[j][2] + rb[j + 1][0]) / 2 for j in range(len(row) - 1)]
        edges = [full_left] + list(sp) + [W - full_right_margin]
        for j, (g, bx) in enumerate(zip(row, rb)):
            x0 = edges[j] + (gap / 2 if j else 0.0)
            x1 = edges[j + 1] - (gap / 2 if j < len(row) - 1 else 0.0)
            if bx[0] < x0 + 0.02 or bx[2] > x1 - 0.02:
                problems.append(f"row {k + 1} zone {j + 1}: content {bx[0]:.2f}-{bx[2]:.2f} in, zone {x0:.2f}-{x1:.2f} in")
            made.append(zone(fig, x0, tops[k], x1 - x0, bots[k] - tops[k], g["key"]))
            # the label at the zone's top-left corner, then the heading, then the legend, on one line
            lab = g["label"]
            cap = 0.72 * FONT_SIZES["panel_label"] / 72.0
            yb = tops[k] + inset[1] + cap
            lab.set_position(((x0 + inset[0]) / W, 1 - yb / H))
            fig.canvas.draw()
            xr = ext(lab).x1 / fig.dpi + 0.08
            if g.get("heading") is not None:
                g["heading"].set_position((xr / W, 1 - yb / H))
                fig.canvas.draw()
                xr = ext(g["heading"]).x1 / fig.dpi + 0.1
            leg = g.get("legend")
            if leg is not None:
                leg.set_loc("upper left")
                ya = 1 - (tops[k] + inset[1] - 0.02) / H
                leg.set_bbox_to_anchor((xr / W, ya), transform=fig.transFigure)
                fig.canvas.draw()
                # the first legend row sits on the label's baseline (and the heading's), not on the label's top
                t0 = leg.get_texts()[0]
                # a text box reaches down by the larger of its own descent and that of "lp" (matplotlib's line metrics)
                d = max(fig.canvas.get_renderer().get_text_width_height_descent(s, t0.get_fontproperties(), ismath=False)[2]
                        for s in (t0.get_text(), "lp"))
                base_leg = (ext(t0).y0 + d) / fig.dpi           # inches from the bottom
                base_lab = H - yb
                ya += (base_lab - base_leg) / H
                leg.set_bbox_to_anchor((xr / W, ya), transform=fig.transFigure)
                fig.canvas.draw()
                if H - ext(leg).y0 / fig.dpi > bx[1] - 0.04:
                    problems.append(f"row {k + 1} zone {j + 1}: legend reaches {H - ext(leg).y0 / fig.dpi:.2f} in, content starts {bx[1]:.2f} in")
                if ext(leg).x1 / fig.dpi > x1 - 0.03:
                    problems.append(f"row {k + 1} zone {j + 1}: legend ends at {ext(leg).x1 / fig.dpi:.2f} in, zone at {x1:.2f} in")
    if problems:
        raise SystemExit("zone_layout: " + "; ".join(problems))
    return made
