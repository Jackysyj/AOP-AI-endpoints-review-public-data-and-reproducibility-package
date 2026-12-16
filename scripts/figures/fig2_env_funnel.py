"""SUPERSEDED 2026-12-15 by scripts/figures_20261215/fig2_endpoint_gap.py (Figure 2), fig3_mechanism.py (Figure 3) and figS_pairs_pilot_metal.py (Figure S3); kept as the former version, not run by the build.
Figure 2 (results step one and two): parent removal is near its ceiling; carbon removal is not.
(a) What each of the 53 studies modeled, one marker per study by data origin. (b) Headline parent or color removal of the
studies whose headline is such a removal under the rule of SI Section S11 (data/tables/headline_the53_20261214.csv,
), with the median of our group's PMS meta-analysis (98.7%, 10.1016/j.jhazmat.2026.142422). (c) Parent or color
removal against TOC or COD removal, the studies of Table 2 (data/fig2a_*.csv and data/fig2b_*.csv, values as printed;
moved here from the 12-10 Figure 3a). (d) Radicals and selective oxidants, schematic; rate constants with acetaminophen
and the statements as reported in 10.1021/acs.est.3c05153 (cited in the text and caption). (e) The PMS pilot, one icon
per paper (data/tables/pms531_pilot30_counts_20261122.csv). (f) Selective pathways: shares reporting a nonradical
pathway as dominant in the meta-analysis (as printed, 10.1016/j.jhazmat.2026.142422) and the 53 AI studies by
publication period, with the selective-oxidant statements.
The script keeps its 12-10 name, which the build and the reading-copy builders use. Colours from plot_config SEM; data
written to figures/supporting/data/fig2_env.csv (build_si_counts reads panel a).
2026-12-13: zones laid out row by row with aligned edges (mpl_icons.zone_layout); (b)
median as a marker above the dots; (c) close markers set apart; (d) no on-figure title, rate constants as dots (no bars
on a log axis), formulas by chem(), selective oxidants in neutral grey instead of the purple that means "what AI studies
optimize", radicals and selective oxidants as two stacked cards; (f) values without a trailing .0; all text at 10 pt or
more (ticks and legends 11 pt). Data and counts unchanged.
2026-12-14: (b) draws the 24 of the 53 studies whose headline (abstract, or
conclusions where the abstract prints none) is a parent or color removal, 21 of them at 90% or more, from the table
written by scripts/field_counts/build_counts_hr_20261214.py; the counts are asserted against hr tokens
(data/tables/headline_counts_20261214.csv). The rule (33 studies) stays in SI Section S3 only."""
import csv, sys
sys.path.insert(0, "scripts")
sys.path.insert(0, "scripts/figures")
from plot_config import SEM, SEQ_BLUE, FONT_SIZES, LINE_WIDTHS, apply_plot_style, save_figure, label_panels, axes_in
apply_plot_style()
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.transforms import ScaledTranslation
import env_common as ev
import recode_common as rc
from mpl_icons import zone_layout
from mpl_schematic import C, F, TINT, sch, box, txt, paper, chem, chem_width

A, N = FONT_SIZES["annotation"], FONT_SIZES["tick"]
SEL_C = SEM["muted"]  # selective oxidants: neutral, not the purple of "what AI studies optimize"
D = "figures/supporting/data/"
R = ev.load()
ORIGIN = lambda r: {"own_experiments": "own", "literature_compiled": "lit", "mixed": "own", "simulated": "comp"}[r["B1_value"]]
counts = {r["name"]: r["value"] for r in csv.DictReader(open("data/tables/recode_counts_20261122.csv", encoding="utf-8"))}
pilot = {r["name"]: int(float(r["value"])) for f in ("pms531_pilot30_counts_20261122.csv", "si_counts_20261125.csv")
         for r in csv.DictReader(open("data/tables/" + f, encoding="utf-8")) if r["name"].startswith("pilot_")}
out = []

FH = 9.3
fig = plt.figure(figsize=(7.0, FH))
ax = axes_in(fig, 1.42, 0.5, 1.95, 1.7)
bx = axes_in(fig, 4.3, 0.5, 2.5, 1.4)
cx = axes_in(fig, 1.85, 3.12, 1.88, 2.85)
dsch = sch(fig, 4.12, 2.95, 2.78, 3.36)
kx = axes_in(fig, 4.95, 2.98, 1.3, 0.7)
esch = sch(fig, 0.2, 6.94, 3.7, 2.22)
fx = axes_in(fig, 5.25, 6.94, 1.42, 0.7)
gx = axes_in(fig, 5.25, 8.27, 1.42, 0.45)

# (a) modeled endpoint, one marker per study (each study once)
TL = {"parent_removal", "decolorization", "rate_constant"}
CB = {"toc_doc_mineralization", "cod", "other_bulk"}
GROUPS = [("Target loss,\nno TOC or COD", lambda v: bool(v & TL) and not v & CB),
          ("Target loss and\nTOC or COD", lambda v: bool(v & TL) and bool(v & CB)),
          ("TOC/COD/bulk,\nno target loss", lambda v: bool(v & CB) and not v & TL),
          ("Other quantity", lambda v: not v & (TL | CB))]
MK = {"own": dict(marker="o", facecolor=SEM["neutral"]), "lit": dict(marker="o", facecolor="white"),
      "comp": dict(marker="s", facecolor="white")}
WRAP, y, yt = 20, 0.0, []
assert sum(sum(fn(rc.vals(r, "C1")) for r in R) for _, fn in GROUPS) == len(R)  # every study in exactly one group
for name, fn in GROUPS:
    sub = sorted([r for r in R if fn(rc.vals(r, "C1"))], key=lambda r: ["own", "lit", "comp"].index(ORIGIN(r)))
    lines = max(1, -(-len(sub) // WRAP))
    for j, r in enumerate(sub):
        ax.scatter(j % WRAP, -(y + 0.42 * (j // WRAP)), s=20, edgecolor=SEM["ink"], lw=0.6, zorder=3, **MK[ORIGIN(r)])
    last = min(len(sub), WRAP) if lines == 1 else (len(sub) - 1) % WRAP + 1
    ax.text(last + 0.4, -(y + 0.42 * (lines - 1)), str(len(sub)), va="center", fontsize=N, color=SEM["ink"])
    yt.append((-(y + 0.21 * (lines - 1)), name))
    out.append({"panel": "a", "item": name.replace(chr(10), " "), "n": len(sub), "of": len(R)})
    y += 0.42 * (lines - 1) + 1.0
out.append({"panel": "a", "item": "Target loss modeled (any)", "n": sum(bool(rc.vals(r, "C1") & TL) for r in R), "of": len(R)})
out.append({"panel": "a", "item": "TOC, COD or bulk modeled (any)", "n": sum(bool(rc.vals(r, "C1") & CB) for r in R), "of": len(R)})
ax.set_yticks([t for t, _ in yt]); ax.set_yticklabels([n for _, n in yt])
ax.set_xlim(-0.8, WRAP + 2.5); ax.set_ylim(-(y - 0.45), 0.55)
ax.set_xticks([]); ax.tick_params(axis="y", length=0)
for sp in ax.spines.values():
    sp.set_visible(False)

# (b) headline parent or color removal under the rule of SI Section S11, one marker per study, stacked in
# 2-point bins; the ceiling band 90-100%. DS (rule) still gives the selective-oxidant codes of panel (f).
DS = {r["key"]: r for r in csv.DictReader(open("data/coded_studies/derived_selectivity_saturation_20261210.csv", encoding="utf-8"))}
H53 = {r["key"]: r for r in csv.DictReader(open("data/tables/headline_the53_20261214.csv", encoding="utf-8"))}
hr = {r["name"]: r["value"] for r in csv.DictReader(open("data/tables/headline_counts_20261214.csv", encoding="utf-8"))}
assert set(H53) == {r["key"] for r in R}
HP = [(float(H53[r["key"]]["value"]), ORIGIN(r)) for r in R if H53[r["key"]]["in_domain"] == "1"]
assert len(HP) == int(hr["t53_new_dom"]) and sum(v >= 90 for v, _ in HP) == int(hr["t53_new_ge90"])
bx.axvspan(90, 101, color="#E4DCEE", zorder=0, lw=0)
stack = {}
for v, o in sorted(HP, key=lambda t: (t[0], t[1] != "own")):
    b = min(int(v // 2) * 2, 98)
    k = stack.get(b, 0); stack[b] = k + 1
    bx.scatter(b + 1, 0.55 + k, s=26, edgecolor=SEM["ink"], lw=0.6, zorder=3, **MK[o])
    out.append({"panel": "b", "item": f"headline {v}% ({o})", "n": 1, "of": len(HP)})
# the meta-analysis median as a marker above the dots, not a line through them
ytop = max(stack.values()) + 0.75
bx.scatter([98.7], [ytop], marker="v", s=46, color=SEM["target"], edgecolor="white", lw=0.6, zorder=4)
k90 = sum(v >= 90 for v, _ in HP)
assert k90 == int(hr["t53_new_ge90"]) and 7.2 < ytop, (k90, ytop)  # "21 of 24"; the label stays inside the panel
bx.text(89.4, 7.2, f"{k90} of {len(HP)} at\n90% or more", ha="right", va="top", fontsize=A, color=SEM["target"])
bx.text(97.6, ytop, "PMS meta-analysis\nmedian, 98.7%", ha="right", va="center", fontsize=A, color=SEM["target"])
out.append({"panel": "b", "item": "headline 90% or more", "n": k90, "of": len(HP)})
bx.set_xlim(68, 101); bx.set_ylim(0, ytop + 0.9)
bx.set_xticks([70, 80, 90, 100]); bx.set_xlabel("Headline removal (%)")
bx.set_yticks([]); bx.spines["left"].set_visible(False)

# (c) dumbbells: parent (or color) and carbon removal, same solution first, then other water or lumped target


def mark(axis, x, y, kind, est=False, size=46, z=3):
    fc = "white" if est else (SEM["target"] if kind == "parent" else SEM["evidence"])
    axis.scatter([x], [y], s=size, marker="o" if kind in ("parent", "TOC") else "s", facecolors=fc,
                 edgecolors=SEM["ink"] if est else "white", lw=0.9, zorder=z)


same = {r["label"]: r for r in csv.DictReader(open(D + "fig2a_endpoint_pairs_same_solution.csv"))}
other = list(csv.DictReader(open(D + "fig2b_endpoint_pairs_other.csv")))
GR = [("Same target and system", [(n, float(same[n]["parent_pct"]), same[n]["parent_estimate"] == "yes",
                                   [(float(same[n]["mineral_pct"]), same[n]["metric"], same[n]["mineral_estimate"] == "yes")])
                                  for n in sorted(same, key=lambda n: -float(same[n]["mineral_pct"]))]),
      ("Other water", []), ("Lumped or minor target", [])]
for name in ["Naproxen (ozonation)", "AB113 dye", "Total phenols", "Phenol (ZnO)", "Phenol (ZnO–Fe3O4)"]:
    rs = [r for r in other if r["label"] == name]
    row = (name, float(rs[0]["parent_pct"]), False, [(float(r["mineral_pct"]), r["metric"], False) for r in rs])
    GR[1 if name in ("Naproxen (ozonation)", "AB113 dye") else 2][1].append(row)
y, ticks, tlabs = 0.0, [], []
for g, (header, rows_) in enumerate(GR):
    if g:
        cx.axhline(-(y - 0.35), color=SEM["neutral"], lw=0.6, zorder=0)
    cx.text(-0.03, -y, header, transform=cx.get_yaxis_transform(), ha="right", va="center", fontsize=A, fontweight="bold", color=SEM["ink"])
    y += 1.0
    for name, p, pest, mins in rows_:
        for k, (m, metric, mest) in enumerate(mins):
            # two carbon measures: one above, one below the parent; a single one close to the parent goes below it
            dy = (0.3 if k == 0 else -0.3) if len(mins) > 1 else (0.3 if abs(m - p) < 4 else 0.0)
            cx.plot([p, m], [-(y + dy)] * 2, color=SEM["muted"], lw=LINE_WIDTHS["connector"], zorder=1)
            mark(cx, m, -(y + dy), metric, mest, size=30 if abs(m - p) < 4 else 46)
            out.append({"panel": "c", "item": f"{header}: {name} {metric}", "n": f"{p} / {m}", "of": ""})
        mark(cx, p, -y, "parent", pest, size=30 if any(abs(m - p) < 4 for m, _, _ in mins) else 46, z=4)
        ticks.append(-y); tlabs.append(name.replace("Fe3O4", "Fe$_3$O$_4$"))
        y += 1.0
cx.set_yticks(ticks); cx.set_yticklabels(tlabs)
cx.set_xlim(25, 102); cx.set_ylim(-(y - 0.4), 0.6); cx.set_xlabel("Removal (%)")
cx.tick_params(axis="y", length=0); cx.spines["left"].set_visible(False)

# (d) radicals and selective oxidants (schematic); values and statements as reported in 10.1021/acs.est.3c05153.
# Rate constants as dots on the log axis (a bar's length there depends on an arbitrary start); no on-figure title (the
# caption names the quantity); formulas by chem(); the item names written to the data file are the 12-11 ones.
K = [(F["oh"], C["oh"], 7.1e9, "7.1 × 10^9"), (F["so4"], C["so4"], 1.3e9, "1.3 × 10^9"), (F["1o2"], C["1o2"], 3.4e5, "3.4 × 10^5")]
for i, (lab, clab, k, s) in enumerate(K):
    yy = len(K) - 1 - i
    col = SEM["evidence"] if i < 2 else SEL_C
    kx.axhline(yy, color=SEM["none"], lw=1.0, zorder=0)
    kx.scatter([k], [yy], s=58, color=col, edgecolor="white", lw=0.8, zorder=3)
    chem(kx, k, yy, s, size=A, transform=kx.transData + ScaledTranslation(0.09, 0, fig.dpi_scale_trans))
    chem(kx, -0.05, yy, clab, size=N, ha="right", transform=kx.get_yaxis_transform())
    out.append({"panel": "d", "item": f"k with acetaminophen, {lab}", "n": k, "of": ""})
kx.set_xscale("log"); kx.set_xlim(1e4, 1e12); kx.set_ylim(-0.6, 2.6)
kx.set_yticks([]); kx.spines["left"].set_visible(False)
kx.set_xticks([1e5, 1e7, 1e9, 1e11]); kx.set_xticklabels([]); kx.minorticks_off()
for tk, e in ((1e5, "5"), (1e7, "7"), (1e9, "9"), (1e11, "11")):
    chem(kx, tk, -0.13, "10^{" + e + "}", size=N, ha="center", va="top", transform=kx.get_xaxis_transform())
chem(kx, 0.5, -0.38, "k (" + C["per_m_s"] + ")", size=FONT_SIZES["axis_label"], ha="center", va="top", transform=kx.transAxes)
BW, LH = 2.74, 0.16  # card width (inches) and line step
CARDS = [("Radicals", SEM["evidence"], "blue", SEM["evidence"],
          [C["oh"] + ", " + C["so4"], "Attack most organic structures", "Mineralize more",
           "Scavenged by " + C["cl"] + ", " + C["hco3"] + ", " + C["co3"]]),
         ("Selective oxidants", SEL_C, "grey", SEM["ink"],
          [C["1o2"] + ", high-valent metal species,", "surface-activated persulfate",
           "Prefer electron-rich aromatics", "Mineralize less (" + C["1o2"] + ")",
           "Less affected at low anion concentrations"])]
yc = 1.32
for head, ec, tint, hc, lines in CARDS:
    h = 0.1 + LH * (len(lines) + 1)
    box(dsch, 0.02, yc, BW, h, ec=ec, fc=TINT[tint], lw=1.0)
    txt(dsch, 0.11, yc + 0.16, head, size=A, weight="bold", color=hc)
    for m, ln in enumerate(lines):
        assert chem_width(fig, ln, A) / 72 <= BW - 0.18, ln
        chem(dsch, 0.11, yc + 0.16 + LH * (m + 1), ln, size=A)
    yc += h + 0.08
assert yc - 0.08 <= 3.36, yc

# (e) the PMS pilot: one icon per paper (30 drawn at random from the 531 papers of the meta-analysis)
n, anym, single, two = pilot["pilot_sample_papers"], pilot["pilot_any_mineralization"], pilot["pilot_single_condition"], pilot["pilot_two_or_more"]
cs, changed = pilot["pilot_choice_set"], pilot["pilot_top_choice_changed"]
assert anym == single + two and two - cs == pilot["pilot_borderline_if_counted"] - cs == 1
KINDS = [("choice", cs), ("two", two - cs), ("single", single), ("none", n - anym)]
FILL = {"choice": SEQ_BLUE[3], "two": SEQ_BLUE[2], "single": SEQ_BLUE[1], "none": "white"}
seq = [k for k, m in KINDS for _ in range(m)]
for i, k in enumerate(seq):
    paper(esch, 0.08 + (i % 10) * 0.29, 0.1 + (i // 10) * 0.38, 0.2, 0.26, FILL[k], SEM["muted"] if k == "none" else SEM["ink"])
# the pilot class is a bulk organic measure (TOC, DOC, COD, or unspecified; one of the three is DOC and
# one of the nine unspecified), as in the caption and Figure 4e; the second line is worded to fit the zone
LEG = [("choice", f"{cs} parent and bulk organic for two or more catalysts", "or waters"),
       ("two", f"{two - cs} bulk organic, batch and flow runs, not comparable", None),
       ("single", f"{single} bulk organic for one condition only", None),
       ("none", f"{n - anym} no bulk organic measure", None)]
yy = 1.33
for k, l1, l2 in LEG:
    paper(esch, 0.08, yy - 0.09, 0.12, 0.16, FILL[k], SEM["muted"] if k == "none" else SEM["ink"], lw=0.6)
    txt(esch, 0.28, yy, l1, size=A)
    if l2:
        yy += 0.16
        txt(esch, 0.28, yy, l2, size=A)
    yy += 0.19
box(esch, 2.98, 0.1, 0.68, 1.02, ec=SEM["evidence"], fc=TINT["blue"])
for m, ln in enumerate(("First", "choice", "changed")):
    txt(esch, 3.32, 0.27 + 0.16 * m, ln, size=A, ha="center")
txt(esch, 3.32, 0.88, f"{changed} of {cs}", size=A + 1, weight="bold", ha="center", color=SEM["evidence"])
for k, m in KINDS:
    out.append({"panel": "e", "item": f"pilot papers: {k}", "n": m, "of": n})
out.append({"panel": "e", "item": "choice sets with the first choice changed by carbon removal", "n": changed, "of": cs})

# (f) selective pathways: the meta-analysis shares (as printed) and the AI studies by publication period
SH = [("Early period", 35.0), ("Recent period", 46.0), ("Single-atom", 71.1), ("Metal oxides", 31.1)]
for i, (lab, v) in enumerate(SH):
    yy = len(SH) - 1 - i + (0.35 if i < 2 else 0)
    fx.barh(yy, v, height=0.6, color=SEM["neutral"], edgecolor="white")
    fx.text(v + 2, yy, f"{v:g}", va="center", fontsize=A, color=SEM["ink"])
    out.append({"panel": "f", "item": f"meta-analysis, nonradical dominant: {lab} (%)", "n": v, "of": ""})
fx.set_yticks([len(SH) - 1 - i + (0.35 if i < 2 else 0) for i in range(len(SH))]); fx.set_yticklabels([l for l, _ in SH], fontsize=N)
fx.set_xlim(0, 100); fx.set_ylim(-0.55, 3.9); fx.set_xticks([0, 50, 100]); fx.tick_params(axis="x", labelsize=N)
fx.set_xlabel("Nonradical dominant (%)", fontsize=N, labelpad=1)
fx.tick_params(axis="y", length=0); fx.spines["left"].set_visible(False)
SEL = lambda r: DS[r["key"]]["selective"] == "yes"
TC = lambda r: rc.has(r, "C4", "toc_doc", "cod")
for i, (lab, fn) in enumerate((("Before 2024", lambda r: int(r["year"]) < 2024), ("2024 on", lambda r: int(r["year"]) >= 2024))):
    sub = sorted([r for r in R if fn(r)], key=lambda r: (not SEL(r), not TC(r)))
    for j, r in enumerate(sub):
        xx, yy = j % 16, -(i * 1.25 + 0.5 * (j // 16))
        gx.scatter(xx, yy, s=26, facecolor=SEL_C if SEL(r) else "white",
                   edgecolor=SEM["evidence"] if (SEL(r) and TC(r)) else (SEM["ink"] if SEL(r) else SEM["neutral"]),
                   lw=1.6 if (SEL(r) and TC(r)) else 0.6, zorder=3)
    out.append({"panel": "f", "item": f"AI studies {lab}", "n": len(sub), "of": len(R)})
    out.append({"panel": "f", "item": f"AI studies {lab}: selective oxidant stated", "n": sum(SEL(r) for r in sub), "of": len(sub)})
    out.append({"panel": "f", "item": f"AI studies {lab}: selective and TOC or COD", "n": sum(SEL(r) and TC(r) for r in sub), "of": len(sub)})
assert sum(SEL(r) for r in R) == int(counts["selective_studies"]) and sum(SEL(r) and TC(r) for r in R) == int(counts["selective_tocod"])
gx.set_yticks([0, -1.5]); gx.set_yticklabels(["Before 2024", "2024 on"], fontsize=N)
gx.set_xlim(-0.7, 16); gx.set_ylim(-2.05, 0.45); gx.set_xticks([])
gx.tick_params(axis="y", length=0)
for sp in gx.spines.values():
    sp.set_visible(False)

for a in fig.axes:
    a.set_facecolor("none")
D2 = lambda lab, m="o", fc=None, ec=SEM["ink"], lw=0.6: Line2D([], [], marker=m, ls="", mfc=fc, mec=ec, mew=lw, ms=7, label=lab)
M = lambda lab, mk="o", fc=SEM["evidence"], ec="white": Line2D([], [], marker=mk, ls="", mfc=fc, mec=ec, ms=7, label=lab)
LP = label_panels(fig, [
    dict(ax=ax, label="(a)", handles=[D2("Own data", fc=SEM["neutral"]), D2("Literature", fc="white"), D2("Computed", m="s", fc="white")], ncol=3),
    dict(ax=bx, label="(b)"),
    dict(ax=cx, label="(c)", handles=[M("Parent or color", fc=SEM["target"]), M("TOC"), M("COD", "s"),
                                      M("Read from figure", fc="white", ec=SEM["ink"])], ncol=2),
    dict(ax=dsch, label="(d)"),
    dict(ax=esch, label="(e)"),
    dict(ax=fx, label="(f)"),
])
hf = fig.text(0, 0, "PMS meta-analysis", fontsize=N, color=SEM["ink"], fontweight="bold", va="baseline")
ai = fig.text(4.12 / 7.0, (FH - 8.18) / FH, "AI studies here", fontsize=N, color=SEM["ink"], fontweight="bold", va="baseline")
gleg = fig.legend(handles=[D2("Selective oxidant stated", fc=SEL_C), D2("and TOC or COD", fc=SEL_C, ec=SEM["evidence"], lw=1.6)],
                  loc="upper left", bbox_to_anchor=(4.12 / 7.0, (FH - 8.82) / FH), ncol=1, frameon=False, fontsize=N,
                  handletextpad=0.3, columnspacing=0.8, handlelength=1.0, borderaxespad=0.0, borderpad=0.0)
G = lambda axes, k, key, **kw: dict(axes=axes, label=LP[k][0], legend=LP[k][1], key=key, **kw)
zone_layout(fig, [[G([ax], 0, "purple"), G([bx], 1, "purple")],
                  [G([cx], 2, "blue"), G([dsch, kx], 3, "blue")],
                  [G([esch], 4, "blue"), G([fx, gx], 5, "blue", extra=[ai, gleg], heading=hf)]], splits=4.0)
with open(D + "fig2_env.csv", "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["panel", "item", "n", "of"]); w.writeheader(); w.writerows(out)
wd = save_figure(fig, "figures/supporting/fig2_env_funnel.png", max_width_in=7.0)
print(f"fig2 width {wd:.2f} in")
