"""Project plot configuration for the AOP-AI critical review (ES&T, 2026-11 revision).

Palette: light (pastel) Studio Ghibli tones chosen for a lighter
anime style (2026-11-22). Hex values are taken unchanged from the "Light" palettes of the
R package ghibli by Ewen Henderson (inst/extdata/palettes.yml; colours derived from
Movies in Color). Checked with scripts/figures/check_palette.py: all pairs pass the
protanopia (dE 8.9) and deuteranopia (dE 12.2) separation targets; normal-vision dE is
12.7, below the dataviz skill's floor of 15, so every pastel fill carries a dark outline
and identity is also given by direct labels or marker shape, never by colour alone.
"""
import matplotlib
import matplotlib.pyplot as plt

# 2026-11-22: the authors chose one shade deeper for all main figures; same hues as the light Ghibli set.
PALETTE_LIGHT = {"sky": "#B4DCF5", "salmon": "#E7A79B", "iris": "#9F99B5", "lemon": "#ECE28B", "sand": "#DCD3C4"}
PALETTE = {
    "sky": "#5B9BD5",
    "salmon": "#D9705F",
    "iris": "#7C6BA8",
    "lemon": "#D8B640",
    "sand": "#D6CDBF",    # neutral: not applicable, background
    "ink": "#2F2F2F",     # outlines and text
    "muted": "#6E6E6E",   # secondary text and connector lines
}
ORDER = ["sky", "salmon", "iris", "lemon"]  # fixed slot order, never cycled

# Deeper set for the environmental-framing figures. Checked with
# scripts/figures/check_palette.py: normal-vision worst dE 19.5, protan 14.4, deutan 18.5 (all PASS).
PALETTE_DEEP = {"blue": "#5B9BD5", "red": "#D9705F", "purple": "#7C6BA8", "gold": "#D8B640",
                "grey": "#B9B4AC", "light": "#ECE8E1", "ink": "#2F2F2F", "muted": "#6E6E6E"}

FONT_SIZES = {"panel_label": 16, "axis_label": 13, "tick": 11, "legend": 11, "annotation": 10}
LINE_WIDTHS = {"connector": 1.2, "outline": 0.9, "axis": 0.8}
DPI = 300
FIGURE_WIDTH_DOUBLE = 7.0   # ES&T double column, inches
FIGURE_WIDTH_SINGLE = 3.33  # ES&T single column, inches


def apply_plot_style():
    matplotlib.use("Agg")
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = ["Arial", "DejaVu Sans", "Liberation Sans"]
    plt.rcParams["axes.linewidth"] = LINE_WIDTHS["axis"]
    plt.rcParams["axes.edgecolor"] = PALETTE["ink"]
    plt.rcParams["xtick.color"] = PALETTE["ink"]
    plt.rcParams["ytick.color"] = PALETTE["ink"]
    plt.rcParams["axes.labelcolor"] = PALETTE["ink"]
    plt.rcParams["axes.spines.top"] = False
    plt.rcParams["axes.spines.right"] = False
    plt.rcParams["xtick.labelsize"] = FONT_SIZES["tick"]
    plt.rcParams["ytick.labelsize"] = FONT_SIZES["tick"]
    plt.rcParams["axes.labelsize"] = FONT_SIZES["axis_label"]
    plt.rcParams["legend.fontsize"] = FONT_SIZES["legend"]
    plt.rcParams["legend.frameon"] = False
    plt.rcParams["mathtext.default"] = "regular"
    plt.rcParams["mathtext.fontset"] = "custom"
    plt.rcParams["mathtext.rm"] = "Arial"
    plt.rcParams["mathtext.it"] = "Arial:italic"


def add_panel_label(ax, label):
    ax.text(-0.02, 1.02, label, transform=ax.transAxes, fontsize=FONT_SIZES["panel_label"],
            fontweight="bold", va="bottom", ha="right", color=PALETTE["ink"])


def save_figure(fig, path, max_width_in=FIGURE_WIDTH_DOUBLE):
    fig.savefig(path, dpi=DPI, bbox_inches="tight", facecolor="white", pad_inches=0.04)  # 0.02 before 
    from PIL import Image
    w = Image.open(path).size[0] / DPI
    if w > max_width_in + 0.01:
        raise SystemExit(f"{path}: {w:.2f} in wide, exceeds {max_width_in} in")
    return w


# 2026-11-22: one meaning per colour across all main figures, explained once per figure.
# Checked with scripts/figures/check_palette.py --pairs all: target/evidence/claim/flag normal-vision worst dE 18.4,
# protan 16.0, deutan 13.5 (PASS). The purple is one step deeper than PALETTE["iris"] because #7C6BA8 against the
# evidence blue failed the normal-vision floor (dE 13.3). Neutral grey is never placed next to the claim gold (dE 12.6).
SEM = {
    "target": "#6A4C93",    # what AI studies optimize: parent, color or rate endpoint; a random-split score
    "evidence": "#4F8FCC",  # environmental evidence reported; independent tests
    "claim": "#D8B640",     # a claim stated by the paper
    "flag": "#D9705F",      # a mismatch: none where a claim needs it, attribution read as mechanism without wet evidence
    "none": "#ECE8E1",      # not found
    "neutral": "#B9B4AC",   # totals and context, never evidence
    "ink": "#2F2F2F",
    "muted": "#6E6E6E",
}
# Ordered evidence depth, light to dark (checked: normal-vision worst dE 15.9, protan 14.2, deutan 16.4).
SEQ_BLUE = ["#ECE8E1", "#94BFE8", "#4F8FCC", "#24507F"]


def label_panels(fig, panels, pad_pt=5.0):
    """Put each bold panel label at the top-left of its panel (tight box, tick labels included) and, when given,
    that panel's legend on the same line to the right of the label (plotting rules: labels top-left; each legend
    above its own panel on the panel-label line; one colour set explained once).
    panels: list of dicts with keys ax, label, and optional handles, ncol, x (figure-fraction override for alignment)."""
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    inv = fig.transFigure.inverted()
    pad = pad_pt / 72.0 / fig.get_figheight()
    made = []  # (label text, legend or None) per panel, for callers that draw zones around panels
    for p in panels:
        bb = p["ax"].get_tightbbox(r)
        x0 = p.get("x", inv.transform((bb.x0, 0))[0])
        ytop = inv.transform((0, bb.y1))[1] + pad + p.get("dy", 0.0)
        t = fig.text(x0, ytop, p["label"], fontsize=FONT_SIZES["panel_label"], fontweight="bold", ha="left",
                     va="baseline", color=SEM["ink"])
        leg = None
        if p.get("handles"):
            fig.canvas.draw()
            xr = inv.transform((t.get_window_extent(r).x1, 0))[0]
            ncol = p.get("ncol", len(p["handles"]))
            leg = fig.legend(handles=p["handles"], loc="lower left", bbox_to_anchor=(xr + 0.012, ytop - 0.004),
                             ncol=ncol, frameon=False, borderaxespad=0.0, borderpad=0.0,
                             handletextpad=0.35, columnspacing=0.9, handlelength=1.1, fontsize=FONT_SIZES["legend"])
            nrows = -(-len(p["handles"]) // ncol)
            if nrows > 1:  # the label sits on the legend's first line, not its last
                fig.canvas.draw()
                hh = leg.get_window_extent(r).height / fig.dpi / fig.get_figheight()
                t.set_y(ytop + hh * (nrows - 1) / nrows)
        made.append((t, leg))
    return made


def axes_in(fig, left, top, width, height):
    """Add axes by position in inches, measured from the figure's left edge and top edge, so that every tick label
    and annotation has reserved space and no panel overlaps another (figure height fixed when the figure is made)."""
    W, H = fig.get_figwidth(), fig.get_figheight()
    return fig.add_axes([left / W, (H - top - height) / H, width / W, height / H])
