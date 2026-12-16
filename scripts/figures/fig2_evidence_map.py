"""Supporting Information Figure S1: evidence map of the 53 coded AI-AOP studies (Claude re-read, 2026-11-22).
Columns are studies grouped by data basis and ordered by year; (a) modelling records as printed (log scale),
(b) what each paper reports, one row per evidence item, (c) the held-out score and what it was computed on.
Every cell traces to data/coded_studies/coded_evidence.csv (locator and verbatim quote per field).
The cell table is written to figures/supporting/data/fig2_evidence_map.csv; the study key (column number to
DOI) to figures/supporting/data/fig2_study_key.csv.
2026-12-13: group names in two lines so the two right-hand names no longer run into each other; the
bottom-line markers of (c) set on two levels so that none hides another; R² written with the Arial superscript."""
import csv, math, sys
sys.path.insert(0, "scripts")
sys.path.insert(0, "scripts/figures")
from plot_config import SEM, SEQ_BLUE, FONT_SIZES, apply_plot_style, save_figure, label_panels, axes_in
apply_plot_style()
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Patch
from matplotlib.lines import Line2D
import recode_common as rc
import env_common as ev

rows = [r for r in ev.load() if r["key"] != "10_1016_j_jenvman_2026_130684"]
GROUP = lambda r: ("Own experiments" if r["B1_value"] in ("own_experiments", "mixed") else  # mixed: 
                   "Literature-compiled data" if r["B1_value"] == "literature_compiled" else "Computed descriptors")
ORDER = ["Own experiments", "Literature-compiled data", "Computed descriptors"]
yr = lambda r: int(r["year"]) if r["year"].isdigit() else int(r["label"][-5:-1])
rows.sort(key=lambda r: (ORDER.index(GROUP(r)), yr(r), r["label"]))
GAP = 0.8
x, xpos, prev = 0.0, [], None
for r in rows:
    if prev is not None and GROUP(r) != prev:
        x += GAP
    xpos.append(x)
    prev = GROUP(r)
    x += 1
XMAX = x

# toxicity row follows the round-2 rule used in the text (a test of the catalyst alone is not a bioassay of treated water)
TOX = lambda r: "yes" if ev.bio(r) else ("half" if r.get("H7_value") not in ("none_found", "", None) else "no")
COLS = [(b, "Bioassay of treated water", TOX) if h == "Toxicity tested" else (b, h, f) for b, h, f in rc.COLUMNS]
# one meaning per colour, as in the main figures (plot_config.SEM): not found = light grey, not applicable = white
FILL = {"yes": SEM["evidence"], "flag": SEM["flag"], "half": SEQ_BLUE[1], "na": "white", "no": SEM["none"]}
CLAIM_FILL = SEM["claim"]

fig = plt.figure(figsize=(7.0, 9.05))
axA = axes_in(fig, 2.3, 0.72, 4.6, 0.72)
axB = axes_in(fig, 2.3, 2.3, 4.6, 4.3)
axC = axes_in(fig, 2.3, 7.37, 4.6, 1.15)

# (a) modelling records
for xp, r in zip(xpos, rows):
    v = r["B2_value"]
    try:
        n = float(v)
    except (TypeError, ValueError):
        n = None
    if n and n > 0:
        axA.add_patch(Rectangle((xp + 0.12, 0), 0.76, math.log10(n), facecolor=SEM["neutral"], edgecolor="none"))
    else:
        axA.plot(xp + 0.5, 0.25, marker="x", color=SEM["muted"], ms=4, mew=1.0)
axA.set_xlim(0, XMAX); axA.set_ylim(0, 4.0)
axA.set_yticks([0, 1, 2, 3, 4]); axA.set_yticklabels(["1", "10", "100", "1k", "10k"])
axA.set_ylabel("Data points (n)")
axA.set_xticks([])
axA.spines["bottom"].set_visible(False)
SHORT = {"Own experiments": "Own experiments", "Literature-compiled data": "Literature", "Computed descriptors": "Computed"}
for g in ORDER:
    xs = [xp for xp, r in zip(xpos, rows) if GROUP(r) == g]
    if xs:
        ha, xt = ("right", max(xs) + 1) if g == "Computed descriptors" else ("left", min(xs))
        axA.text(xt, 4.15, f"{SHORT[g]}\n({len(xs)})", ha=ha, va="bottom", linespacing=1.0,
                 fontsize=FONT_SIZES["annotation"], color=SEM["ink"], fontweight="bold")

# (b) evidence map
cells = []
m = len(COLS)
block_prev, ypos, yv = None, [], 0.0
for blk, head, fn in COLS:
    if block_prev is not None and blk != block_prev:
        yv += 0.45
    ypos.append(yv)
    block_prev = blk
    yv += 1
YMAX = yv
for i, (blk, head, fn) in enumerate(COLS):
    y = YMAX - ypos[i] - 1
    for xp, r in zip(xpos, rows):
        v = fn(r)
        fc = CLAIM_FILL if (blk == "Claim" and v == "yes") else FILL[v]
        axB.add_patch(Rectangle((xp + 0.06, y + 0.08), 0.88, 0.84, facecolor=fc, edgecolor=SEM["neutral"] if fc == "white" else "none", lw=0.4))
        cells.append({"doi": r["doi"], "block": blk, "item": head, "value": v})
counts = [sum(fn(r) in ("yes", "flag") for r in rows) for _, _, fn in COLS]
axB.set_xlim(0, XMAX); axB.set_ylim(0, YMAX)
axB.set_yticks([YMAX - p - 0.5 for p in ypos])
axB.set_yticklabels([f"{h} ({c})" for (_, h, _), c in zip(COLS, counts)], fontsize=FONT_SIZES["tick"])
axB.set_xticks([])
axB.tick_params(length=0)
for s in axB.spines.values():
    s.set_visible(False)
blocks = []
for i, (blk, _, _) in enumerate(COLS):
    if not blocks or blocks[-1][0] != blk:
        blocks.append([blk, ypos[i], ypos[i] + 1])
    else:
        blocks[-1][2] = ypos[i] + 1
pass  # blocks are separated by gaps; the caption names them

# (c) held-out score
MK = {"held_out": ("o", SEM["evidence"]), "cv": ("s", SEM["evidence"]), "grouped_or_external": ("D", SEQ_BLUE[3])}
# the marker follows the split of the plotted value (in studies 17 and 25 the headline score pools
# training and test data, but the plotted R² is a test-set value, Table S11); every bottom-line marker is in the legend,
# and a study that may print R in place of R² is flagged on the bottom line whether or not a value is plotted.
for xp, r in zip(xpos, rows):
    basis, h2, rflag = r.get("score_basis", ""), r.get("heldout_r2", ""), r.get("r_reported_as_r2", "")
    if h2:
        mk, fc = MK.get(basis, MK["held_out"])
        axC.scatter(xp + 0.5, float(h2), marker=mk, s=34, facecolor=fc, edgecolor="white", lw=0.7, zorder=3)
    elif basis == "pooled_or_unstated":
        axC.scatter(xp + 0.5, 0.355, marker="x", s=18, color=SEM["muted"], lw=0.9)
    elif basis == "none":
        axC.scatter(xp + 0.5, 0.355, marker="_", s=24, color=SEM["muted"], lw=1.2)
    else:  # a held-out score that is not a printed R² (an accuracy, or R printed in its place)
        axC.scatter(xp + 0.5, 0.355, marker="+", s=24, color=SEM["muted"], lw=1.0)
    if rflag in ("yes", "r_only", "unclear"):
        axC.scatter(xp + 0.5, 0.285, marker="v", s=24, facecolor=SEM["flag"], edgecolor="white", lw=0.5)
axC.set_xlim(0, XMAX); axC.set_ylim(0.25, 1.04)
axC.set_yticks([0.4, 0.6, 0.8, 1.0])
axC.axhline(0.39, color=SEM["none"], lw=0.8); axC.set_ylabel("Held-out $\\mathit{R}$²")
ticks = [xp + 0.5 for xp in xpos]
axC.set_xticks(ticks)
axC.set_xticklabels([str(i + 1) if (i + 1) % 5 == 0 or i == 0 else "" for i in range(len(rows))])
axC.tick_params(axis="x", length=2)
axC.set_xlabel("Study (number in Table S11)")

h1 = [Patch(facecolor=SEM["evidence"], label="Reported"), Patch(facecolor=SEM["flag"], label="Reported, needs caution"),
      Patch(facecolor=SEM["claim"], label="Claimed use"), Patch(facecolor=SEQ_BLUE[1], label="Indirect only"),
      Patch(facecolor=SEM["none"], label="Not found"), Patch(facecolor="white", edgecolor=SEM["neutral"], label="Not applicable")]
D = lambda lab, mk, fc, ec="white", **k: Line2D([], [], marker=mk, ls="", mfc=fc, mec=ec, ms=7, label=lab, **k)
h2 = [D("Test set", "o", SEM["evidence"]), D("Cross-validation", "s", SEM["evidence"]), D("Grouped", "D", SEQ_BLUE[3]),
      D("$\\mathit{R}$ for $\\mathit{R}$² or unclear", "v", SEM["flag"]),
      Line2D([], [], marker="x", ls="", color=SEM["muted"], ms=7, label="Pooled or unstated"),
      Line2D([], [], marker="+", ls="", color=SEM["muted"], ms=7, label="Other score"),
      Line2D([], [], marker="_", ls="", color=SEM["muted"], ms=7, mew=1.2, label="No held-out score")]
label_panels(fig, [dict(ax=axA, label="(a)", x=0.0), dict(ax=axB, label="(b)", handles=h1, ncol=3, x=0.0),
                   dict(ax=axC, label="(c)", handles=h2, ncol=3, x=0.0)])

with open("figures/supporting/data/fig2_evidence_map.csv", "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["doi", "block", "item", "value"])
    w.writeheader(); w.writerows(cells)
with open("figures/supporting/data/fig2_study_key.csv", "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["study_no", "doi", "label", "group", "records", "score_basis", "heldout_r2", "r_reported_as_r2"])
    for i, r in enumerate(rows):
        w.writerow([i + 1, r["doi"], r["label"], GROUP(r), r["B2_value"], r.get("score_basis", ""), r.get("heldout_r2", ""),
                    r.get("r_reported_as_r2", "")])
wd = save_figure(fig, "figures/supporting/figS1_evidence_map.png")
print(f"fig2 width {wd:.2f} in; studies {len(rows)}")
