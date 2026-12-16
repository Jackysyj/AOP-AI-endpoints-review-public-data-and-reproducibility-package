"""Figure 5 (four panels since 2026-12-15): why AI does not close the gap. matplotlib; run from the
project root with PYTHONPATH=scripts:scripts/figures:scripts/figures_20261215.
Former Figure 4 (scripts/figures/fig4_score_vs_outcome.py), with the same tables, rules and item names. Its panel (e), the
loop, is now Figure S2d (figS_pairs_pilot_metal.py); panels follow the order in which the text cites them.
(a) Random and grouped splits drawn as records of four source studies, test records filled, beside the scores three 2026
studies print (figures/supporting/data/fig3_validation_scores.csv; DOIs there, cited in the caption). (b) What the
printed score was computed on, by data origin; the two studies of computed descriptors are not shown. (c) Laboratory checks
of a model's output (former 4d). (d) Model attribution against quenching, probe or EPR evidence (former 4c).
Numbers printed or drawn: figures/data/fig5_why_gap_stays.csv."""
import csv

from plot_config import SEM, FONT_SIZES, apply_plot_style, axes_in
apply_plot_style()
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import recode_common as rc
from ci import wilson_counts
from mpl_kit import clean, draw, finish, panel, sheet, words

A, N = FONT_SIZES["annotation"], FONT_SIZES["tick"]
K, M, G, F, S0 = SEM["ink"], SEM["muted"], SEM["neutral"], SEM["flag"], SEM["none"]
rd = lambda f: list(csv.DictReader(open(f, encoding="utf-8")))
out = []
add = lambda p, item, value, of="": out.append({"panel": p, "item": item, "value": value, "of": of})
R = rc.load()
CNT = {r["name"]: float(r["value"]) for r in rd("data/tables/recode_counts_20261122.csv")}

# ---------- canvas ----------
H = 6.4; YB, YD = 2.67, 5.01; HBC = YD - YB - 0.08
fig = plt.figure(figsize=(7.0, H)); S = sheet(fig)
panel(fig, 0.03, 0.03, 6.94, YB - 0.11, "grey", "(a)", "Three AI studies")
panel(fig, 0.03, YB, 3.22, HBC, "grey", "(b)", "Coded studies")
panel(fig, 3.33, YB, 3.64, HBC, "grey", "(c)", "Coded studies")
panel(fig, 0.03, YD, 6.94, H - YD - 0.03, "grey", "(d)", "Coded studies")
EB = dict(fmt="none", ecolor=K, elinewidth=1.1, capsize=2.6, capthick=1.1, zorder=5)

# ---------- (a) how the data are split, and the printed scores ----------
STY = {"random": ("o", F, 60), "grouped": ("s", M, 52), "new_experiment": ("D", M, 42), "training": ("^", G, 62)}
mark = lambda ax, x, y, v: ax.scatter([x], [y], marker=STY[v][0], s=STY[v][2], color=STY[v][1], edgecolor=K, lw=0.8, zorder=4)
for x, kind, main, v, lab, word, c in ((0.78, "random", "R", "random", "Random", "Interpolation", "R"),
                                       (2.16, "grouped", "M", "grouped", "Grouped", "Transfer", "K")):
    draw(fig, "studies", x, 1.07, 1.3, kind=kind, main=main)
    e = words(fig, x + 0.08, 1.93, lab, N, ha="center"); mark(S, 2 * (x + 0.08) - e - 0.13, 1.93, v)
    words(fig, x + 0.08, 2.17, word, N, True, c, "center")
rows = [r for r in rd("figures/supporting/data/fig3_validation_scores.csv") if r["panel"] == "a"]
NAME = {"Fenton-like catalysts": ("Fenton-like",), "PMS and PDS removal": ("PMS, PDS",), "Biochar and PMS kinetics": ("Biochar",)}
SHORT = {"Random 80/20 split": "Random", "Publications held out": "Publications", "Catalysts held out": "Catalysts", "Pollutants held out": "Pollutants",
         "New catalysts, seen pollutants": "New, seen pollutant", "New catalysts, unseen pollutants": "New, unseen pollutant",
         "Pollutant classes held out (mean)": "Classes", "Training fit": "Training fit", "Random 4:1 test split": "Random"}
XL, XW, XMIN, XMAX = 5.42, 1.42, -0.25, 1.05
PIT = 0.181
yt, hh = 0.16, 1.95
ax = axes_in(fig, XL, yt, XW, hh); clean(ax, "left", "right", "top"); ax.set_zorder(2); ax.set_xlim(XMIN, XMAX); ax.set_ylim(hh, 0)
ax.axvline(0, color=G, lw=1.0, ls=(0, (3, 2)), zorder=0)
X = lambda v: XL + XW * (v - XMIN) / (XMAX - XMIN)
y = 0.1
for s in dict.fromkeys(r["study"] for r in rows):
    sub = [r for r in rows if r["study"] == s]
    for k, ln in enumerate(NAME[s]):
        words(fig, 3.0, yt + y + k * 0.17, ln, A, True)
    for r in sub:
        v = float(r["r2"])
        words(fig, 3.93, yt + y, SHORT[r["row"]], A)
        if r["r2_low"]:
            lo, hi = float(r["r2_low"]), float(r["r2_high"])
            ax.annotate("", xy=(XMIN, y), xytext=(hi, y), arrowprops=dict(arrowstyle="-|>", color=M, lw=1.4, shrinkA=0, shrinkB=0), zorder=2)
            words(fig, X(XMIN) - 0.05, yt + y, r["r2_low"].replace("-", "−"), A, color="M", ha="right", kind="number")
            words(fig, X(hi) + 0.05, yt + y, r["r2_high"], A, color="M", kind="number")
            add("a", f"{s}: range across held-out classes", f"{r['r2_low']} to {r['r2_high']}")
        mark(ax, v, y, r["validation"])
        add("a", f"{s}: {r['row']}", r["r2"])
        y += PIT
    y += 0.07
ax.set_yticks([]); ax.set_xticks([0, 0.5, 1.0]); ax.set_xticklabels(["0", "0.5", "1.0"]); ax.set_xlabel("Reported $\\mathit{R}$²", labelpad=1)

# ---------- (b) what the printed score was computed on ----------
GRP = [("Own data", lambda r: r["B1_value"] in ("own_experiments", "mixed"), "Own data"), ("Literature data", lambda r: r["B1_value"] == "literature_compiled", "Literature")]
CAT = [("held_out", "Test set", "random", "M"), ("cv", "Cross-validation", "cv", "M"), ("grouped_or_external", "Grouped or external", "grouped", "M"),
       ("pooled_or_unstated", "Pooled or not stated", "pooled", "Rl"), ("none", "No score", "none", "M"), ("R", "~R~ in place of ~R~²", None, None)]
CX, CW, CP, CY = (1.86, 2.54), 0.62, 0.266, YB + 0.62
for j, (gname, gfn, lab) in enumerate(GRP):
    sub = [r for r in R if gfn(r)]
    words(fig, CX[j] + CW / 2, YB + 0.2, lab, A, ha="center"); words(fig, CX[j] + CW / 2, YB + 0.38, str(len(sub)), A, True, ha="center", kind="number")
    for i, (key, name, kind, col) in enumerate(CAT):
        yv = CY + CP * i + (0.09 if key == "R" else 0)
        k = sum(r["r_reported_as_r2"] in ("yes", "r_only", "unclear") for r in sub) if key == "R" else sum(r["score_basis"] == key for r in sub)
        hot = key in ("R", "pooled_or_unstated") and k
        fc = F if hot else ("white" if not k else (S0 if key == "none" else G))
        S.add_patch(Rectangle((CX[j], yv - 0.115), CW, 0.23, fc=fc, ec=K if k else G, lw=0.7, zorder=2))
        words(fig, CX[j] + CW / 2, yv, str(k), A, bool(hot), "W" if hot else "K", "center", "number")
        add("b", f"{gname} ({len(sub)}): " + ("$\\mathit{R}$ in place of $\\mathit{R}^2$" if key == "R" else name), k)
        if not j:
            words(fig, 0.5, yv, name.replace("not stated", "unstated"), A)
            draw(fig, *(("split",) if kind else ("gauge",)), 0.29, yv, 0.29, **({"kind": kind, "main": col} if kind else {"hue": "red"}))

# ---------- (c) laboratory checks of a model's output ----------
WC = [("Optimum re-run", "at_optimum"), ("New conditions", "new_conditions"), ("Material made", "material_made"), ("Real water", "realwater_test"),
      ("Other lab data or scale", "other_lab"), ("None", "no_wet_check")]
dl, dw, dt, dh = 5.0, 1.62, YB + 0.42, 1.38
dx = axes_in(fig, dl, dt, dw, dh); clean(dx, "left", "right", "top"); dx.set_zorder(2); dx.set_xlim(0, 33); dx.set_ylim(dh, 0)
for i, (lab, key) in enumerate(WC):
    y = 0.1 + 0.217 * i + (0.05 if key == "no_wet_check" else 0); k = int(CNT[key]); lo, hi = wilson_counts(k, len(R))
    words(fig, dl - 0.07, dt + y, lab, A, ha="right")
    dx.errorbar([k], [y], xerr=[[k - lo], [hi - k]], **EB)
    dx.scatter([k], [y], s=50, color=S0 if key == "no_wet_check" else M, edgecolor=K, lw=0.8, zorder=6)
    words(fig, dl + dw * hi / 33 + 0.04, dt + y, str(k), A, kind="number")
    add("c", f"{lab} (95% CI, studies)", f"{lo:.1f}-{hi:.1f}"); add("c", lab, k)
dx.set_yticks([]); dx.set_xticks([0, 10, 20, 30]); dx.set_xlabel("Number of studies", labelpad=1)

# ---------- (d) attribution is not evidence of a reactive species ----------
yi = YD + 0.64
draw(fig, "shap", 0.38, yi, 0.46); e = words(fig, 0.69, yi, "Attribution", N, True, "R")
words(fig, 1.78, yi, "≠", 18, True, ha="center", kind="formula")
draw(fig, "epr", 2.26, yi, 0.56); words(fig, 2.62, yi, "Species", N, True)
x = 0.15
for c, lab in ((F, "Read as mechanism"), (G, "Attribution only"), (S0, "None")):
    S.add_patch(Rectangle((x, YD + 1.04), 0.15, 0.13, fc=c, ec=K, lw=0.7, zorder=3)); x = words(fig, x + 0.19, YD + 1.105, lab, A, kind="legend") + 0.11
WET = lambda r: rc.has(r, "E1", "quenching", "chemical_probe", "epr")
ATT = lambda r: rc.has(r, "E2", "shap", "feature_importance", "sensitivity_or_anova", "partial_dependence")
ASM = lambda r: r.get("E3_value") == "yes"
cl, cw, ct, ch = 3.86, 2.98, YD + 0.14, 0.78
cx = axes_in(fig, cl, ct, cw, ch); clean(cx, "left", "right", "top"); cx.set_zorder(2); cx.set_xlim(0, 39); cx.set_ylim(ch, 0)
for i, (gname, wfn, lab) in enumerate((("Quenching, probe or EPR", WET, "Quenching, probe, or EPR"), ("None of these", lambda r: not WET(r), "None of these"))):
    sub = [r for r in R if wfn(r)]; y = 0.09 + 0.37 * i; yb = y + 0.185; left = 0
    words(fig, cl, ct + y - 0.015, lab, A)
    for k, c, tc, name in ((sum(ATT(r) and ASM(r) for r in sub), F, "W", "read as mechanism"), (sum(ATT(r) and not ASM(r) for r in sub), G, "K", "attribution only"),
                           (sum(not ATT(r) for r in sub), S0, "K", "no attribution")):
        cx.barh(yb, k, left=left, height=0.18, color=c, edgecolor="white", lw=0.8)
        words(fig, cl + cw * (left + k / 2) / 39, ct + yb + 0.015, str(k), A, color=tc, ha="center", kind="number")
        add("d", f"{gname} ({len(sub)}): {name}", k); left += k
    km = sum(ATT(r) and ASM(r) for r in sub); lo, hi = wilson_counts(km, len(sub))
    cx.errorbar([km], [yb - 0.09], xerr=[[km - lo], [hi - km]], **EB)
    add("d", f"{gname}: read as mechanism (95% CI, studies)", f"{lo:.1f}-{hi:.1f}")
cx.set_yticks([]); cx.set_xticks([0, 10, 20, 30]); cx.set_xlabel("Number of studies", labelpad=1)

raise SystemExit(finish(fig, "fig5_why_gap_stays", out))
