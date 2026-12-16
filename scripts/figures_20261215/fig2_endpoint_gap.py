"""Figure 2: the parent endpoint is what studies model, it is near its ceiling, and
choosing by it can give up TOC or COD removal. matplotlib; run from the project root with
PYTHONPATH=scripts:scripts/figures:scripts/figures_20261215.
(a) Former Figure 2a, what each coded study modeled. (b) Former Figure 2b, headline parent or color removal under the
rule of SI Section S11, in 2-point bins. (c) The endpoint test: TOC or COD removal given up by taking the
condition first by parent (or color) removal, one marker per study (data/tables/endpoint_swap_table_s13_20261214.csv).
(d) The sets whose conditions are all operating choices and that hold two or more conditions within 1 percentage point of
the best parent removal (endpoint_swap_operating_split_20261214.csv): range of TOC or COD removal among those conditions.
Two sets of studies, each with 52: (a) and (b) are the coded studies, (c) and (d) the endpoint test ("another set of 52
studies comparing three or more conditions" in the main text; one study is in both). Each panel names its set.
Open markers in (c) and (d): largest set with a value read from a source figure (column figure_read). In (a) and (b) the
marker's shape gives the data origin, so that open and filled keep one meaning on the figure.
Counts are computed here and asserted against the registered counts and the main text; the numbers printed on the figure
are written to figures/data/fig2_endpoint_gap.csv (item names of the former figure kept for (a), (b))."""
import csv
import re
import statistics as st
from pathlib import Path

from plot_config import SEM, PALETTE_LIGHT, FONT_SIZES, DPI, apply_plot_style, axes_in
apply_plot_style()
import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path as MPath
import env_common as ev
import recode_common as rc
from mpl_icons import zone
from mpl_kit import check, draw, words

OUT = Path("figures"); (OUT / "data").mkdir(parents=True, exist_ok=True)
A, N, BIG = FONT_SIZES["annotation"], FONT_SIZES["tick"], 22
P, B, K, M, G, LP = SEM["target"], SEM["evidence"], SEM["ink"], SEM["muted"], SEM["neutral"], PALETTE_LIGHT["iris"]
T = "data/tables/"
rd = lambda f: list(csv.DictReader(open(f, encoding="utf-8")))
reg = lambda f: {r["name"]: r["value"] for r in rd(T + f)}
out = []
add = lambda panel, item, n, of="": out.append({"panel": panel, "item": item, "n": n, "of": of})

# ---------- data (a), (b): the rules of the former script ----------
R = ev.load()
ORIGIN = lambda r: {"own_experiments": "own", "literature_compiled": "lit", "mixed": "own", "simulated": "comp"}[r["B1_value"]]
ORD = ["own", "lit", "comp"]
TL, CB = {"parent_removal", "decolorization", "rate_constant"}, {"toc_doc_mineralization", "cod", "other_bulk"}
C1 = lambda r: rc.vals(r, "C1")
GROUPS = [("Target loss, no TOC or COD", lambda v: bool(v & TL) and not v & CB),
          ("Target loss and TOC or COD", lambda v: bool(v & TL) and bool(v & CB)),
          ("TOC/COD/bulk, no target loss", lambda v: bool(v & CB) and not v & TL),
          ("Other quantity", lambda v: not v & (TL | CB))]
SETS = {name: sorted((ORIGIN(r) for r in R if fn(C1(r))), key=ORD.index) for name, fn in GROUPS}
assert sum(map(len, SETS.values())) == len(R)
for name, v in SETS.items():
    add("a", name, len(v), len(R))
add("a", "Target loss modeled (any)", sum(bool(C1(r) & TL) for r in R), len(R))
add("a", "TOC, COD or bulk modeled (any)", sum(bool(C1(r) & CB) for r in R), len(R))
H53, hr = {r["key"]: r for r in rd(T + "headline_the53_20261214.csv")}, reg("headline_counts_20261214.csv")
assert set(H53) == {r["key"] for r in R}
HP = sorted(((float(H53[r["key"]]["value"]), ORIGIN(r)) for r in R if H53[r["key"]]["in_domain"] == "1"), key=lambda t: (t[0], t[1] != "own"))
k90 = sum(v >= 90 for v, _ in HP)
assert len(HP) == int(hr["t53_new_dom"]) and k90 == int(hr["t53_new_ge90"])
for v, o in HP:
    add("b", f"headline {v}% ({o})", 1, len(HP))
add("b", "headline 90% or more", k90, len(HP))
TEXT = Path("manuscript/critical_review_draft_20261122.md").read_text(encoding="utf-8")
MED = float(re.search(r"meta-analysis of PMS studies the median pollutant removal was ([\d.]+)%", TEXT)[1])
add("b marker", "PMS meta-analysis, median pollutant removal (%)", MED)

# ---------- data (c), (d): recomputed, then checked against the registered counts and the text ----------
S = rd(T + "endpoint_swap_table_s13_20261214.csv")
CLS = {r["id"]: r["class"] for r in rd(T + "endpoint_swap_operating_split_20261214.csv")}
REG = reg("endpoint_swap_counts_20261214.csv")
PRIM = {r["id"]: r for r in rd(T + "endpoint_swap_step1_2a_2b_combined_outcomes_20261214.csv") if r["role"] == "primary" and r["tier"] == "tier1"}
fig_read = {r["id"]: {"True": True, "False": False}[r["figure_read"]] for r in S}
loss = sorted((float(PRIM[i]["carbon_given_up_pp"]), fr, i) for i, fr in fig_read.items())
pos = [v for v, _, _ in loss if v > 0]
n, n1 = len(loss), len(pos); n0 = n - n1
tie = sorted((float(PRIM[i]["near_tie_carbon_max"]) - float(PRIM[i]["near_tie_carbon_min"]), fig_read[i], i) for i in PRIM
             if CLS[i] == "operating" and int(PRIM[i]["near_tie_n"]) >= 2)
lo, hi, med = f"{min(pos):.1f}", f"{max(pos):.1f}", f"{st.median(pos):.1f}"
s0, s1 = f"{tie[0][0]:.1f}", f"{tie[-1][0]:g}"
assert len(S) == len(PRIM) == int(REG["tier1_studies"]) == n
assert all(abs(float(r["given_up_pp"]) - float(PRIM[r["id"]]["carbon_given_up_pp"])) <= 0.051 for r in S)
assert (n0, n1) == (int(REG["no_carbon_given_up"]), int(REG["carbon_given_up"]))
assert (lo, hi, med) == (REG["given_up_min"], REG["given_up_max"], REG["given_up_median"])
assert len(tie) == int(REG["near_tie_choice_sets"]) and (s0, s1) == (REG["near_tie_choice_spread_min"], REG["near_tie_choice_spread_max"])
assert sum(fig_read.values()) == int(REG["primary_figure_read"])
W2N = {"fourteen": 14}
# wording
m = re.search(r"first by TOC or COD removal in (\d+); in \w+ it shared first place .*?In these (\d+), its TOC or COD removal, .*?was ([\d.]+) to ([\d.]+) percentage points below the best \(median ([\d.]+)\)", TEXT)
assert (int(m[1]), int(m[2]), m[3], m[4], m[5]) == (n0, n1, lo, hi, med)
m = re.search(r"In (fourteen) sets in which every condition was an operating choice.*?differed by ([\d.]+) to ([\d.]+) percentage points within a set", TEXT)
assert (W2N[m[1]], m[2], m[3]) == (len(tie), s0, s1)
FR = lambda f: " (read from figure)" if f else ""
for v, f, i in loss:
    add("c", f"TOC or COD given up, {i}{FR(f)} (percentage points)", v)
for item, v in (("no TOC or COD given up", n0), ("TOC or COD given up", n1)):
    add("c", item, v, n)
for item, v in (("smallest given up above 0", lo), ("largest given up", hi), ("median of those given up", med)):
    add("c", item + " (percentage points)", v)
for v, f, i in tie:
    add("d", f"range of TOC or COD removal, {i}{FR(f)} (percentage points)", round(v, 2))
add("d", "near-tied sets", len(tie)); add("d", "smallest range (percentage points)", s0); add("d", "largest range (percentage points)", s1)

# ---------- canvas ----------
H, SPLIT, R1 = 6.45, 4.2, 2.39
# the two sets of studies, named on every panel; the counts come from the tables
WHO = {"(a)": f"{len(R)} coded studies", "(b)": "Coded studies", "(c)": f"{n} paired-endpoint studies", "(d)": f"Paired-endpoint, {len(tie)} sets"}
fig = plt.figure(figsize=(7.0, H))
for x, y, w, h, key, lab in ((0.03, 0.03, SPLIT - 0.07, R1 - 0.03, "purple", "(a)"), (SPLIT + 0.04, 0.03, 2.73, R1 - 0.03, "purple", "(b)"),
                             (0.03, R1 + 0.08, SPLIT - 0.07, H - R1 - 0.11, "blue", "(c)"), (SPLIT + 0.04, R1 + 0.08, 2.73, H - R1 - 0.11, "blue", "(d)")):
    zone(fig, x, y, w, h, key); e = words(fig, x + 0.08, y + 0.18, lab, FONT_SIZES["panel_label"], True, kind="panel")
    words(fig, e + 0.1, y + 0.19, WHO[lab], N, True)


def clean(ax, *hide):
    ax.set_facecolor("none")
    for s in hide:
        ax.spines[s].set_visible(False)


SH = {"own": "o", "lit": "D", "comp": "s"}                       # data origin by shape
SZ = {"o": 1.0, "D": 0.62, "s": 0.8}                             # equal visual weight
dot = lambda ax, x, y, o, c, d, **k: ax.scatter([x], [y], marker=SH[o], s=SZ[SH[o]] * (d * 72) ** 2, color=c, edgecolor=K, lw=0.7, **k)
# value markers of (c), (d): filled as printed, open when read from a figure
val = lambda ax, x, y, c, f, s, **k: ax.scatter([x], [y], s=s, facecolor="white" if f else c, edgecolor=c if f else K, lw=1.3 if f else 0.8, **k)

# ---------- (a) one marker per study, the large group above the three small ones ----------
ax = axes_in(fig, 0, 0, SPLIT, R1); clean(ax, "left", "right", "top", "bottom")
ax.set_xlim(0, SPLIT); ax.set_ylim(R1, 0); ax.set_xticks([]); ax.set_yticks([]); ax.patch.set_visible(False)
x = 0.22
for o, lab in (("own", "Own data"), ("lit", "Literature"), ("comp", "Computed")):
    dot(ax, x, 0.5, o, G, 0.14); x = words(fig, x + 0.13, 0.5, lab, N, kind="legend") + 0.24
PX, MD = 0.2, 0.165


def block(name, c, x, y, wrap=13):
    for j, o in enumerate(SETS[name]):
        dot(ax, x + PX * (j % wrap), y + PX * (j // wrap), o, c, MD, zorder=3)


big, both, toc, other = (g[0] for g in GROUPS)
draw(fig, "parent", 0.44, 0.97, 0.52); words(fig, 0.96, 0.96, str(len(SETS[big])), BIG, True, P, "center", "number")
words(fig, 0.7, 1.34, "Target loss", N, ha="center"); block(big, P, 1.46, 0.84)
for name, lab, c, x in ((toc, "TOC, COD, or bulk", B, 0.22), (both, "Both", P, 1.95), (other, "Other", G, 2.72)):
    e = words(fig, x - MD / 2, 1.76, str(len(SETS[name])), N + 3, True, K if c in (P, G) else c, kind="number")
    words(fig, e + 0.07, 1.765, lab, N); block(name, c, x, 2.03)
    if not SETS[name]:
        ax.scatter([x], [2.03], s=(MD * 72) ** 2, facecolor="none", edgecolor=M, lw=1.0, ls=(0, (2, 1.6)), zorder=3)

# ---------- (b) headline removal, 2-point bins ----------
L, Wd, x0, x1, base, Ht = 4.4, 2.36, 68.5, 101.5, 1.78, 1.36
ux = Wd / (x1 - x0); d = 2 * ux
bx = axes_in(fig, L, base - Ht, Wd, Ht); clean(bx, "left", "right", "top")
bx.set_xlim(x0, x1); bx.set_ylim(0, Ht / d)
bx.axvspan(90, 101, color=LP, alpha=0.35, lw=0, zorder=0)
pile = {}
for v, o in HP:
    b = min(int(v // 2) * 2, 98); h = pile.get(b, 0); pile[b] = h + 1
    dot(bx, b + 1, 0.52 + h, o, P, d * 0.95, zorder=3)
top = max(pile.values())
bx.scatter([MED], [top + 0.75], marker="v", s=52, color=P, edgecolor=K, lw=0.7, zorder=4)
X = lambda v: L + (v - x0) * ux
words(fig, X(89.2), 1.1, f"{k90} of {len(HP)}", 16, True, P, "right", "number"); words(fig, X(89.2), 1.31, "at 90% or more", A, ha="right")
ym = base - (top + 0.75) * d
words(fig, X(89.2), ym + 0.02, "PMS meta-analysis", A, ha="right"); words(fig, X(89.2), ym + 0.18, f"median {MED:g}%", A, ha="right")
bx.plot([89.6, MED - 1.1], [top + 0.75 - 0.02 / d] * 2, color=M, lw=0.9, zorder=2)
bx.set_yticks([]); bx.set_xticks([70, 80, 90, 100]); bx.set_xlabel("Headline removal (%)")

# ---------- (c) ranked drops, the hero ----------
t0 = R1 + 0.08
ct, ch, cl, cw = t0 + 0.48, H - t0 - 0.84, 0.98, 3.05
cx = axes_in(fig, cl, ct, cw, ch); clean(cx, "bottom", "right", "top")
for i, (v, f, _) in enumerate(loss):
    if v > 0:
        cx.plot([i, i], [0, v], color=LP, lw=2.8, solid_capstyle="butt", zorder=2)
    val(cx, i, v, P, f, 25, zorder=3)
cx.plot([-1, n], [0, 0], color=B, lw=3.2, solid_capstyle="round", zorder=1)
cx.set_xlim(-1.2, n + 0.2); cx.set_ylim(32.6, -1.2); cx.set_yticks([0, 10, 20, 30]); cx.set_xticks([]); cx.spines["left"].set_bounds(0, 32)
cx.set_ylabel("TOC or COD removal given up\n(percentage points)"); cx.set_xlabel("Studies, ranked", labelpad=1)
words(fig, 1.72, ct + 0.62, str(n0), BIG, True, B, "center", "number"); words(fig, 1.72, ct + 0.87, "also best", A, ha="center")
words(fig, 2.75, ct + 1.2, str(n1), BIG, True, P, "center", "number"); words(fig, 2.75, ct + 1.45, f"give up {lo}–{hi}", A, ha="center")
words(fig, 2.75, ct + 1.62, f"median {med}", A, ha="center")
draw(fig, "parent", 1.34, ct + 2.1, 0.62); words(fig, 1.7, ct + 2.04, "Chosen by", A); words(fig, 1.7, ct + 2.21, "parent removal", A)
kx = axes_in(fig, 1.26, ct + 2.62, 0.16, 0.16); clean(kx, "left", "right", "top", "bottom"); kx.set_xticks([]); kx.set_yticks([])
kx.set_xlim(-1, 1); kx.set_ylim(-1, 1); val(kx, 0, 0, K, True, 28)
words(fig, 1.48, ct + 2.7, "Read from figure", N, kind="legend")

# ---------- (d) near-tied by parent removal, spread by TOC or COD ----------
fl, fw, ft, fh = 5.08, 1.22, t0 + 0.42, H - t0 - 1.3
dx = axes_in(fig, fl, ft, fw, fh); clean(dx, "right", "top", "bottom")
YM = 50.0
for a, f, _ in tie:
    path = MPath([(0.0, 0.5), (0.45, 0.5), (0.55, a), (1.0, a)], [MPath.MOVETO] + [MPath.CURVE4] * 3)
    dx.add_patch(PathPatch(path, fc="none", ec=B, lw=1.6, alpha=0.75, zorder=2))
col = []                                                         # close values side by side, in columns
for a, f, _ in tie:
    k = next(k for k in range(4) if all(abs(a - v) > 1.8 for v, q in col if q == k)); col.append((a, k))
    if k:
        dx.plot([1, 1 + 0.085 * k], [a, a], color=B, lw=1.6, alpha=0.75, clip_on=False, zorder=2)
    val(dx, 1 + 0.085 * k, a, B, f, 34, zorder=3 + 0.1 * k, clip_on=False)
dx.add_patch(Rectangle((-0.09, 0), 0.18, 1, fc=P, ec=K, lw=0.8, zorder=4))
dx.set_xlim(-0.2, 1.05); dx.set_ylim(-0.6, YM); dx.set_xticks([]); dx.set_yticks([0, 20, 40])
dx.set_ylabel("Range within a set\n(percentage points)")
yv = lambda v: ft + fh * (1 - (v + 0.6) / (YM + 0.6))
words(fig, 6.42, yv(tie[-1][0]), s1, N, True, B, kind="number"); words(fig, 6.55, yv(tie[0][0]), s0, N, True, B, kind="number")
words(fig, 5.25, yv(1) - 0.12, "≤1", N, True, P, "center", "number")
yi = ft + fh + 0.3
draw(fig, "parent", 5.28, yi, 0.5); words(fig, 5.28, yi + 0.4, "Parent removal", A, ha="center")
draw(fig, "aromatic", 6.14, yi, 0.44); draw(fig, "acid", 6.62, yi, 0.42); words(fig, 6.4, yi + 0.4, "TOC or COD", A, ha="center")

# ---------- checks, files ----------
bad = check(fig)
print("CHECK:", *(bad or ["no text under 10 pt, outside the canvas or overlapping"]), sep="\n  ")
cnt = {}
for k, s in fig._words:
    cnt.setdefault(k, []).append(s)
cnt["axis"] = [a.get_text().replace("\n", " ") for e in fig.axes for a in (e.xaxis.label, e.yaxis.label) if a.get_text()]
for k, v in cnt.items():
    print(k, sum(len(s.split()) for s in v), v)
print("words, all text but numbers, ticks and formulas:", sum(len(s.split()) for k, v in cnt.items() for s in v if k in ("word", "axis", "legend")))
with open(OUT / "data/fig2_endpoint_gap.csv", "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["panel", "item", "n", "of"]); w.writeheader(); w.writerows(out)
fig.savefig(OUT / "fig2_endpoint_gap.png", dpi=DPI, facecolor="white")   # fixed canvas, no tight crop
print(f"fig2_endpoint_gap.png {fig.get_figwidth():.2f} x {fig.get_figheight():.2f} in")
raise SystemExit(1 if bad else 0)
