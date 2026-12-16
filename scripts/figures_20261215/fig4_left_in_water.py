"""Figure 4: what a run can leave in the water and how often it was measured.
matplotlib; run from the project root with PYTHONPATH=scripts:scripts/figures:scripts/figures_20261215.
Former Figure 3 (scripts/figures/fig3_endpoints.py), panels (a) to (d), with the same tables, grades and item names; its
panel (e), dissolved metal in three studies, is now in the SI figure (figS_pairs_pilot_metal.py).
(a) What each coded study measured, graded 0 not found, 1 indirect, 2 partial, 3 direct (SI Section S8), and the halide
pathways documented in ozonation (10.1016/j.watres.2024.121148), Co(II)/PMS (10.1016/j.watres.2015.06.019) and
sulfate-radical oxidation of chloride (10.1016/j.watres.2014.10.006), cited in the caption. (b) Studies reporting none of
the six checks: the field sample (estimate, 95% CI, bounds) and the coded studies (Wilson 95% CI). (c) Checks per claimant
among the coded studies, by data origin. (d) Three kinds of claim and the evidence each needs; the element at the left of
a row is the evidence, drawn as in (a).
Numbers printed or drawn: figures/data/fig4_left_in_water.csv."""
import csv

from plot_config import SEM, SEQ_BLUE, FONT_SIZES, apply_plot_style, axes_in
apply_plot_style()
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import env_common as ev
import recode_common as rc
from ci import wilson_counts
from mpl_kit import arrow, clean, coin, coin_width, draw, finish, panel, sheet, words
import elements as el

A, N = FONT_SIZES["annotation"], FONT_SIZES["tick"]
K, M, G, B, F, C = SEM["ink"], SEM["muted"], SEM["neutral"], SEM["evidence"], SEM["flag"], SEM["claim"]
T = "data/tables/"
rd = lambda f: list(csv.DictReader(open(T + f, encoding="utf-8")))
reg = lambda f: {r["name"]: r["value"] for r in rd(f)}
out = []
add = lambda p, item, value, of="": out.append({"panel": p, "item": item, "value": value, "of": of})

# ---------- data: the rules of the former script ----------
R = ev.load(); CL = [r for r in R if ev.treat(r)]
ORIGIN = lambda r: {"own_experiments": "own", "literature_compiled": "lit", "mixed": "own", "simulated": "comp"}[r["B1_value"]]
envc = reg("env_counts_20261122.csv")
solid, dosed = [r for r in R if ev.solid(r)], [r for r in R if ev.oxidant_added(r)]
assert len(solid) == int(envc["env_solid"]) and len(dosed) == int(envc["env_oxidant_added"])
assert sum(ev.toc(r) for r in R) == int(reg("recode_counts_20261122.csv")["tocod_measured"])
assert sum(ev.byp(r) for r in R) == 0 and max(ev.six(r) for r in R) == 3
ROWS = [("TOC or COD", R, lambda r: 3 if ev.toc(r) else 0, "acid"),
        ("Residual oxidant", dosed, lambda r: 3 if ev.resid(r) else (2 if r.get("H3_value") == "quenched_before_analysis" else 0), "oxidant"),
        ("Transformation products", R, lambda r: {"predicted_only": 1, "tentative_ms": 2, "quantified": 3, "confirmed_standards": 3}.get(r.get("H8_value"), 0), "ms"),
        ("Toxicity", R, lambda r: 3 if ev.bio(r) else (1 if r.get("H7_value") not in ("none_found", "", None) else 0), "daphnia"),
        ("By-products of concern", R, lambda r: 3 if ev.byp(r) else 0, "halogen"),
        ("Dissolved metal", solid, lambda r: {"compared_to_limit": 3, "measured_no_limit": 2}.get(r.get("H6_value"), 0), "metal"),
        ("Energy and chemicals", R, lambda r: 3 if ev.energy(r) else (1 if r.get("H5_value") == "power_only" else 0), "bolt"),
        ("Real water", R, lambda r: 0 if not ev.rw(r) else (3 if "real_wastewater" in rc.vals(r, "A6") else 2), "real_water")]
HB = sum(r["group"] in ("bromide", "chloride_deliberate") for r in rd("halide_sources_20261201.csv"))

# ---------- canvas ----------
H = 6.78; Y2 = 4.27; HB2 = H - Y2 - 0.03
fig = plt.figure(figsize=(7.0, H))
S = sheet(fig)
e = panel(fig, 0.03, 0.03, 6.94, Y2 - 0.1, "blue", "(a)", f"{len(R)} coded studies")
panel(fig, 0.03, Y2, 2.22, HB2, "blue", "(b)")
panel(fig, 2.32, Y2, 2.04, HB2, "blue", "(c)", "Coded claimants")
panel(fig, 4.43, Y2, 2.54, HB2, "grey", "(d)", "Coded studies")


def swatch(x, y, c, lab, size=N):
    S.add_patch(Rectangle((x, y - 0.07), 0.2, 0.14, fc=c, ec=K, lw=0.7, zorder=3))
    return words(fig, x + 0.26, y, lab, size, kind="legend") + 0.19


for x, c, lab in zip((2.78, 3.97, 5.04, 6.02), SEQ_BLUE, ("Not found", "Indirect", "Partial", "Direct")):
    swatch(x, 0.22, c, lab)                                      # "Direct" heads the column of direct counts below it

# ---------- (a) the run: what enters, what can leave ----------
Y0, PIT = 0.66, 0.338
ys = [Y0 + PIT * i for i in range(len(ROWS))]
INP = (("parent", "Target", {}), ("oxidant", "Oxidant", {}), ("catalyst", "Catalyst", {}), ("bolt", "Energy", {"hue": "grey"}), ("real_water", "Water", {}))
yi = [0.76 + 0.54 * i for i in range(len(INP))]
mid = (ys[0] + ys[-1]) / 2
for (name, lab, k), y in zip(INP, yi):
    draw(fig, name, 0.36, y, 0.42, **k); words(fig, 0.64, y, lab, N)
    S.plot([1.27, 1.34], [y, y], color=M, lw=1.2, solid_capstyle="round")
S.plot([1.34, 1.34], [yi[0], yi[-1]], color=M, lw=1.2, solid_capstyle="round")
arrow(fig, 1.36, mid, 1.56, mid, "M")
draw(fig, "reactor", 1.97, mid, 1.04); words(fig, 1.97, mid - 0.66, "AOP run", N, True, ha="center")
arrow(fig, 2.39, mid, 2.58, mid, "B")
S.plot([2.6, 2.6], [ys[0], ys[-1]], color=B, lw=1.2, solid_capstyle="round")
BX0, BW = 4.66, 1.56
ax = axes_in(fig, BX0, Y0 - PIT / 2, BW, PIT * len(ROWS)); clean(ax, "left", "right", "top"); ax.set_zorder(2)
ax.set_xlim(0, len(R)); ax.set_ylim(len(ROWS) - 0.5, -0.5)
for i, (name, base, fn, icon) in enumerate(ROWS):
    S.plot([2.6, 2.67], [ys[i]] * 2, color=B, lw=1.2, solid_capstyle="round")
    draw(fig, icon, 2.88, ys[i], 0.33); words(fig, 3.1, ys[i], name, A)
    left = 0
    for lev in range(4):
        k = sum(fn(r) == lev for r in base)
        add("a", f"{name}: level {lev}", k, len(base))
        if k:
            ax.barh(i, k, left=left, height=0.62, color=SEQ_BLUE[lev], edgecolor="white", lw=0.6)
            if k >= 3:
                words(fig, BX0 + BW * (left + k / 2) / len(R), ys[i], str(k), A, color="W" if lev >= 2 else "K", ha="center", kind="number")
        left += k
    direct = sum(fn(r) == 3 for r in base)
    words(fig, 6.28, ys[i], f"{direct} of {len(base)}", A, not direct, F if not direct else K, kind="number")
ax.set_yticks([]); ax.set_xticks([0, 20, 40]); ax.set_xlabel("Number of studies", labelpad=1)

# the halide pathways, one line of reaction
yh = Y2 - 0.36
S.add_patch(plt.matplotlib.patches.FancyBboxPatch((0.13, yh - 0.24), 6.74, 0.46, boxstyle="round,pad=0,rounding_size=0.08", fc=el.COL["W"], ec=F, lw=1.0, zorder=1))
draw(fig, "halogen", 0.38, yh, 0.38)
x = 0.66
CH = 0.355


def put(item, x):
    if item.startswith(">"):                                     # an arrow, with its condition above
        arrow(fig, x + 0.02, yh, x + 0.4, yh, "R", 5, 12, 8)
        if item[1:]:
            words(fig, x + 0.2, yh - 0.145, item[1:], A, ha="center", kind="formula")
        return x + 0.46
    if item in el.SPECIES:
        w = coin_width(fig, item, CH); coin(fig, item, x + w / 2, yh, CH); return x + w + 0.04
    return words(fig, x + 0.01, yh, item, A, kind="formula") + 0.05


for item in ("br", "+", "o3", "or", "so4", ">", "bro3"):
    x = put(item, x)
x += 0.22
for item in ("cl", "+", "so4", ">pH 3", "clo3"):
    x = put(item, x)
words(fig, 5.72, yh - 0.095, f"{HB} with halides", A, kind="word"); words(fig, 5.72, yh + 0.085, f"{sum(ev.byp(r) for r in R)} measured", A, True, "R")
add("a", "bromide, or chloride added on purpose or native to a real water", HB, len(R))

# ---------- (b) none of the six checks: field sample and coded studies ----------
EB = dict(fmt="none", elinewidth=1.1, capsize=2.6, capthick=1.1, zorder=5)
est = {(r["domain"], r["outcome"]): r for r in rd("sample100_estimates_10strata_20261207.csv")}
fr = reg("field_estimate_counts_20261123.csv")
bt = Y2 + 0.72; bh = 1.24; PB = 0.62
bx = axes_in(fig, 0.2, bt, 1.9, bh); clean(bx, "left", "right", "top"); bx.set_zorder(2)
bx.set_xlim(34, 76); bx.set_ylim(bh, 0)
bx.plot([50, 50], [0.1, bh], color=G, lw=1.0, ls=(0, (3, 2)), zorder=1)
XB = lambda v: 0.2 + 1.9 * (v - 34) / 42
for k, (dom, lab) in enumerate((("all", "All studies"), ("claims treatment", "Claimants"))):
    s = est[(dom, "None of the six")]; pre = "field_none_" if dom == "all" else "field_none_treat_"
    for col, rn in (("population_pct", "pct"), ("pop_ci_low", "ci_low"), ("pop_ci_high", "ci_high"), ("bound_low_pct", "bound_low"), ("bound_high_pct", "bound_high")):
        assert s[col] == fr[pre + rn], (dom, col)
    p, lo, hi, b0, b1 = (float(s[c]) for c in ("population_pct", "pop_ci_low", "pop_ci_high", "bound_low_pct", "bound_high_pct"))
    y = 0.08 + PB * k
    words(fig, 0.17, bt + y - 0.02, lab, A); y1, y2 = y + 0.17, y + 0.37
    bx.add_patch(Rectangle((b0, y1 - 0.06), b1 - b0, 0.12, fc=G, ec="none", zorder=2))
    bx.errorbar([p], [y1], xerr=[[p - lo], [hi - p]], ecolor=K, **EB)
    bx.scatter([p], [y1], s=42, marker="D", color=K, edgecolor="white", lw=0.8, zorder=7)
    words(fig, XB(hi) + 0.05, bt + y1, f"{s['population_pct']}%", A, True, kind="number")
    kc, nc = int(s["coded53_k"]), int(s["coded53_n"]); wl, wh = wilson_counts(kc, nc); c = 100 * kc / nc
    bx.errorbar([c], [y2], xerr=[[c - 100 * wl / nc], [100 * wh / nc - c]], ecolor=M, **EB)
    bx.scatter([c], [y2], s=40, color=B, edgecolor=K, lw=0.8, zorder=6)
    add("b", f"field estimate, none of six, {dom} (%; 95% CI; bounds)",
        f"{s['population_pct']} ({s['pop_ci_low']}-{s['pop_ci_high']}; {s['bound_low_pct']}-{s['bound_high_pct']})", s["population_size_est"])
    add("b", f"read in full, none of six, {dom}", kc, nc)
bx.set_yticks([]); bx.set_xticks([40, 50, 60, 70]); bx.set_xlabel("None of six checks (%)", labelpad=1)
S.scatter([0.62], [Y2 + 0.2], s=42, marker="D", color=K, edgecolor="white", lw=0.8, zorder=3); words(fig, 0.74, Y2 + 0.2, "Field estimate", A, kind="legend")
S.scatter([0.2], [Y2 + 0.45], s=40, color=B, edgecolor=K, lw=0.8, zorder=3); e = words(fig, 0.3, Y2 + 0.45, "Coded studies", A, kind="legend")
S.add_patch(Rectangle((e + 0.12, Y2 + 0.39), 0.18, 0.12, fc=G, ec="none")); words(fig, e + 0.35, Y2 + 0.45, "Bounds", A, kind="legend")

# ---------- (c) checks per claimant, by data origin ----------
cl_, cw = 2.5, 1.7
cx = axes_in(fig, cl_, bt, cw, bh); clean(cx, "left", "right", "top"); cx.set_zorder(2); cx.set_xlim(0, 33); cx.set_ylim(bh, 0)
e = words(fig, 2.42, Y2 + 0.45, "Checks", A, kind="legend") + 0.08
for m in range(4):
    S.add_patch(Rectangle((e, Y2 + 0.38), 0.16, 0.14, fc=SEQ_BLUE[m], ec=K, lw=0.7, zorder=3)); e = words(fig, e + 0.2, Y2 + 0.45, str(m), A, kind="number") + 0.07
for i, (gname, key, lab) in enumerate((("Own data", "own", "Own data"), ("Literature data", "lit", "Literature data"))):
    sub = [r for r in CL if ORIGIN(r) == key]; left = 0; y = 0.08 + PB * i; yb = y + 0.29
    words(fig, cl_ - 0.01, bt + y - 0.02, lab, A)
    for m in range(4):
        k = sum(ev.six(r) == m for r in sub)
        add("c", f"{gname}: {m} checks", k, len(sub))
        if k:
            cx.barh(yb, k, left=left, height=0.24, color=SEQ_BLUE[m], edgecolor="white", lw=0.8)
            inside = k >= 2
            words(fig, cl_ + cw * ((left + k / 2) if inside else left + k + 1.2) / 33, bt + yb, str(k), A, color="W" if m >= 2 and inside else "K", ha="center", kind="number")
        left += k
    k0 = sum(ev.six(r) == 0 for r in sub); lo, hi = wilson_counts(k0, len(sub))
    cx.errorbar([k0], [yb - 0.12], xerr=[[k0 - lo], [hi - k0]], ecolor=K, **EB)
    add("c", f"{gname}: none of six (95% CI, studies)", f"{lo:.1f}-{hi:.1f}", len(sub))
cx.set_yticks([]); cx.set_xticks([0, 10, 20, 30]); cx.set_xlabel("Number of studies", labelpad=1)

# ---------- (d) claims against the evidence each needs ----------
dl, dw = 5.02, 1.83
dt, dh = bt - 0.06, bh + 0.06
dx = axes_in(fig, dl, dt, dw, dh); clean(dx, "left", "right", "top"); dx.set_zorder(2); dx.set_xlim(-2, 41); dx.set_ylim(dh, 0)
XD = lambda v: dl + dw * (v + 2) / 43
S.scatter([4.6], [Y2 + 0.45], s=52, color=C, edgecolor=K, lw=0.8, zorder=3); words(fig, 4.71, Y2 + 0.45, "Claim", A, kind="legend")
S.scatter([5.3], [Y2 + 0.45], s=52, color=B, edgecolor=K, lw=0.8, zorder=3); words(fig, 5.41, Y2 + 0.45, "Evidence", A, kind="legend")
PAIRS = [("Practical use", "practical_application", "with real water", ev.rw, "real_water"),
         ("Green or sustainable", "environmentally_friendly", "with an energy or cost metric", ev.energy, "bolt"),
         ("Safe or detoxified", "safe_or_detoxified", "with a bioassay", ev.bio, "daphnia")]
for i, (lab, key, elab, efn, icon) in enumerate(PAIRS):
    sub = [r for r in R if ev.claim(r, key)]; k = sum(efn(r) for r in sub); y = 0.06 + 0.42 * i; yd = y + 0.185
    words(fig, XD(0) - 0.08, dt + y - 0.02, lab, A); draw(fig, icon, 4.75, dt + yd - 0.06, 0.36)
    dx.plot([k, len(sub)], [yd, yd], color=M, lw=1.6, zorder=2)
    for v, c, tc in ((len(sub), C, "K"), (k, B, "W")):
        dx.scatter([v], [yd], s=176, color=c, edgecolor=K, lw=0.8, zorder=4); words(fig, XD(v), dt + yd, str(v), A, True, tc, "center", "number")
    lo, hi = wilson_counts(k, len(sub))
    dx.errorbar([k], [yd + 0.13], xerr=[[k - lo], [hi - k]], ecolor=K, **{**EB, "capsize": 2})
    add("d", f"{lab}: {elab} (95% CI, studies)", f"{lo:.1f}-{hi:.1f}", len(sub)); add("d", f"{lab}: claimed", len(sub), len(R)); add("d", f"{lab}: {elab}", k, len(sub))
dx.set_yticks([]); dx.set_xticks([0, 20, 40]); dx.set_xlabel("Number of studies", labelpad=1)
raise SystemExit(finish(fig, "fig4_left_in_water", out))
