"""Supporting Information Figure S2: extraction scores depend on how the reference is applied and how the extraction is run.
(a) Heavy-metal phytoextraction pipeline: the same outputs scored by an LLM judge (F1) and by a check that each
statement can be confirmed from the source (score). (b) ChatExtract: precision with and without follow-up questions.
(c) Elicit reruns: share of extracted values, supporting quotes and reasoning text that matched the first run.
Data: figures/supporting/data/fig4_extraction_checks.csv, values as printed.
2026-12-13: the three close first-condition points of (a) are set slightly apart along x so that none
hides another; in (c) the other-account marker is grey (red marks a problem elsewhere in the figures). Data unchanged."""
import csv, sys
sys.path.insert(0, "scripts")
from plot_config import SEM, SEQ_BLUE, FONT_SIZES, LINE_WIDTHS, apply_plot_style, save_figure, label_panels, axes_in
apply_plot_style()
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

rows = list(csv.DictReader(open("figures/supporting/data/fig4_extraction_checks.csv")))
fig = plt.figure(figsize=(7.0, 5.7))
ax = axes_in(fig, 0.8, 0.55, 1.75, 2.55)
bx = axes_in(fig, 4.55, 0.55, 1.55, 2.55)
cx = axes_in(fig, 1.2, 4.15, 5.5, 1.05)


def slope(axis, panel, left, right, ylim, ylabel, xt, scale=1.0, lab_dy=None, jit=None):
    rs = [r for r in rows if r["panel"] == panel]
    items = list(dict.fromkeys(r["item"] for r in rs))
    for it in items:
        l = float(next(r["value"] for r in rs if r["item"] == it and r["condition"] == left)) * scale
        rr = float(next(r["value"] for r in rs if r["item"] == it and r["condition"] == right)) * scale
        x0 = (jit or {}).get(it, 0.0)  # only to keep close points from hiding one another
        axis.plot([x0, 1], [l, rr], color=SEM["muted"], lw=LINE_WIDTHS["connector"], zorder=1)
        axis.scatter([x0], [l], s=60, marker="o", facecolors=SEM["evidence"], edgecolors="white", lw=0.8, zorder=3)
        axis.scatter([1], [rr], s=60, marker="s", facecolors=SEM["flag"], edgecolors="white", lw=0.8, zorder=3)
        axis.text(1.12, rr + (lab_dy or {}).get(it, 0), it, va="center", fontsize=FONT_SIZES["annotation"], color=SEM["ink"])
    axis.set_xlim(-0.25, 1.1)
    axis.set_ylim(*ylim)
    axis.set_xticks([0, 1]); axis.set_xticklabels(xt)
    axis.set_ylabel(ylabel)
    axis.spines["bottom"].set_visible(False); axis.tick_params(axis="x", length=0)


slope(ax, "a", "LLM judge F1", "source-confirmed score", (40, 95), "Score (%)", ["LLM\njudge", "Source\ncheck"], scale=100,
      lab_dy={"GPT-OSS-120b": -1.5, "Gemini 2.5 Pro": 1.5}, jit={"Gemini 2.5 Pro": -0.09, "GPT-OSS-120b": 0.09})
slope(bx, "b", "with follow-up questions", "without follow-up questions", (20, 95), "Precision (%)", ["With\nfollow-up", "Without"])

rs = [r for r in rows if r["panel"] == "c"]
cats = ["Extracted values", "Supporting quotes", "Reasoning text"]
mk = {"different user account": ("s", SEM["muted"]), "high-accuracy mode": ("D", SEQ_BLUE[3])}
for i, c in enumerate(cats):
    y = len(cats) - 1 - i
    for cond, (m, col) in mk.items():
        v = float(next(r["value"] for r in rs if r["item"] == c and r["condition"] == cond))
        cx.scatter([v], [y], marker=m, s=60, facecolors=col, edgecolors="white", lw=0.8, zorder=3)
    cx.axhline(y, color=SEM["none"], lw=1.0, zorder=0)
cx.set_yticks(range(len(cats))); cx.set_yticklabels(list(reversed(["Values", "Quotes", "Reasoning"])))
cx.set_xlim(-3, 103); cx.set_ylim(-0.6, len(cats) - 0.4)
cx.set_xticks([0, 25, 50, 75, 100])
cx.set_xlabel("Matching first run (%)")
cx.tick_params(axis="y", length=0); cx.spines["left"].set_visible(False)

M = lambda lab, mk, c: Line2D([], [], marker=mk, ls="", mfc=c, mec="white", ms=7, label=lab)
label_panels(fig, [dict(ax=ax, label="(a)", ncol=2, handles=[M("First condition", "o", SEM["evidence"]),
                                                                M("Changed condition", "s", SEM["flag"])]),
                   dict(ax=bx, label="(b)"),
                   dict(ax=cx, label="(c)", handles=[M("Other user account", "s", SEM["muted"]),
                                                     M("High-accuracy mode", "D", SEQ_BLUE[3])])])
w = save_figure(fig, "figures/supporting/figS2_extraction_checks.png")
print(f"fig5 width {w:.2f} in")
