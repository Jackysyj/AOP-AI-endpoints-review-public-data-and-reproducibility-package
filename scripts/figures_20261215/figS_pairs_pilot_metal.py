"""Figure S2 (panel d added on 2026-12-15): evidence behind Table 2 and Figures 4 and 5. matplotlib;
run from the project root with PYTHONPATH=scripts:scripts/figures:scripts/figures_20261215.
(a) Former Figure 2c: parent or color removal and TOC or COD removal in the eleven coded studies of Table 2
(figures/supporting/data/fig2a_endpoint_pairs_same_solution.csv, fig2b_endpoint_pairs_other.csv). (b) Former
Figure 2e: the PMS pilot, one page per paper (data/tables/pms531_pilot30_counts_20261122.csv). (c) Former Figure 3e:
dissolved metal against the limit each paper cites; values and limits from data/tables/figure_source_values_20261215.csv
(source and locator of each), checked against field H6 of the three records in data/coded_studies/env_records.
(d) Former Figure 5e, the loop: PMS papers of the pilot with no bulk organic measure, the six columns missing from the two
released tables, what the studies of compiled data model, and the optima run again; blue elements as in Figure 4.
Open markers: read from a source figure. Numbers: figures/data/figS_pairs_pilot_metal.csv."""
import csv
import json

from plot_config import SEM, FONT_SIZES, apply_plot_style, axes_in
apply_plot_style()
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import elements as el
import recode_common as rc
from mpl_kit import arrow, clean, draw, finish, panel, sheet, words

A, N = FONT_SIZES["annotation"], FONT_SIZES["tick"]
K, M, G, P, B = SEM["ink"], SEM["muted"], SEM["neutral"], SEM["target"], SEM["evidence"]
D = "figures/supporting/data/"
rd = lambda f: list(csv.DictReader(open(f, encoding="utf-8")))
out = []
add = lambda p, item, value, of="": out.append({"panel": p, "item": item, "value": value, "of": of})

H = 6.46; HA = 5.14; XR = 4.2; YC = 2.83                         # panels a to c end at HA
fig = plt.figure(figsize=(7.0, H)); S = sheet(fig)
panel(fig, 0.03, 0.03, XR - 0.07, HA - 0.06, "grey", "(a)", "Eleven coded studies")
panel(fig, XR + 0.04, 0.03, 2.73, YC - 0.11, "blue", "(b)", "30 PMS papers")
panel(fig, XR + 0.04, YC, 2.73, HA - YC - 0.03, "blue", "(c)", "Coded studies")
panel(fig, 0.03, HA + 0.05, 6.94, H - HA - 0.08, "purple", "(d)")


def mark(ax, x, y, kind, est=False, s=50, z=3):
    c = P if kind == "parent" else B
    ax.scatter([x], [y], s=s * (0.84 if kind == "COD" else 1), marker="s" if kind == "COD" else "o", color="white" if est else c,
               edgecolor=c if est else K, lw=1.4 if est else 0.8, zorder=z)


# ---------- (a) parent or color against TOC or COD ----------
x = 0.22
for kind, est, lab in (("parent", False, "Parent or color"), ("TOC", False, "TOC"), ("COD", False, "COD")):
    mark(S, x, 0.47, kind, est); x = words(fig, x + 0.11, 0.47, lab, A, kind="legend") + 0.22
S.scatter([x], [0.47], s=50, color="white", edgecolor=K, lw=1.4, zorder=3); words(fig, x + 0.11, 0.47, "Read from figure", A, kind="legend")
same = {r["label"]: r for r in rd(D + "fig2a_endpoint_pairs_same_solution.csv")}
other = rd(D + "fig2b_endpoint_pairs_other.csv")
yes = lambda r, k: {"yes": True, "no": False}[r[k]]
GR = [("Same target and system", [(n, float(same[n]["parent_pct"]), yes(same[n], "parent_estimate"), [(float(same[n]["mineral_pct"]), same[n]["metric"], yes(same[n], "mineral_estimate"))])
                                  for n in sorted(same, key=lambda n: -float(same[n]["mineral_pct"]))]), ("Other water", []), ("Lumped or minor target", [])]
for name in dict.fromkeys(r["label"] for r in other):
    rs = [r for r in other if r["label"] == name]
    GR[1 if name in ("Naproxen (ozonation)", "AB113 dye") else 2][1].append((name, float(rs[0]["parent_pct"]), False, [(float(r["mineral_pct"]), r["metric"], False) for r in rs]))
nrow = sum(len(g[1]) for g in GR); assert nrow == 15
studies = {r["doi"] for r in same.values()} | {r["doi"] for r in other}; assert len(studies) == 11, len(studies)
PIT, at, al, aw = 0.213, 0.66, 1.72, 2.26
ah = PIT * (nrow + 3) + 0.12
ax = axes_in(fig, al, at, aw, ah); clean(ax, "left", "right", "top"); ax.set_zorder(2); ax.set_xlim(26, 103); ax.set_ylim(ah, 0)
y = 0.08
for g, (head, rows) in enumerate(GR):
    y += 0.03 * bool(g); words(fig, 0.16, at + y, head, A, True); y += PIT
    for name, p, pest, mins in rows:
        words(fig, al - 0.06, at + y, name.replace("Fe3O4", "Fe_3O_4"), A, ha="right")
        for k, (m, metric, mest) in enumerate(mins):   # two carbon measures sit above and below the parent, one close to it below
            dy = (-0.05 if k == 0 else 0.05) if len(mins) > 1 else (0.06 if abs(m - p) < 4 else 0)
            ax.plot([p, m], [y + dy] * 2, color=M, lw=1.5, zorder=1); mark(ax, m, y + dy, metric, mest, 34 if len(mins) > 1 or abs(m - p) < 4 else 50)
            add("a", f"{head}: {name} {metric}", f"{p} / {m}")
        mark(ax, p, y, "parent", pest, 34 if len(mins) > 1 or any(abs(m - p) < 4 for m, _, _ in mins) else 50, 4)
        y += PIT
ax.set_yticks([]); ax.set_xticks([40, 60, 80, 100]); ax.set_xlabel("Removal (%)", labelpad=1)

# ---------- (b) the PMS pilot, one page per paper ----------
C = {r["name"]: int(float(r["value"])) for r in rd("data/tables/pms531_pilot30_counts_20261122.csv")}
C.update({r["name"]: int(r["value"]) for r in rd("data/tables/si_counts_20261125.csv") if r["name"].startswith("pilot_") and r["value"].isdigit()})
n, anym, single, two = C["pilot_sample_papers"], C["pilot_any_mineralization"], C["pilot_single_condition"], C["pilot_two_or_more"]
cs, changed = C["pilot_choice_set"], C["pilot_top_choice_changed"]
assert anym == single + two and two - cs == 1 and n == 30
KINDS = [("choice", cs, "Bd", "two or more conditions"), ("two", two - cs, "B", "batch and flow runs"), ("single", single, "Bl", "one condition"), ("none", n - anym, "W", "no bulk measure")]
page = lambda x, y, f, s: draw(fig, "paper", x, y, s, fill=f, ink="W" if f in ("Bd", "B") else "M")
for i, f in enumerate(f for _, k, f, _ in KINDS for _ in range(k)):
    page(XR + 0.27 + 0.252 * (i % 10), 0.57 + 0.33 * (i // 10), f, 0.32)
for j, (kind, k, f, lab) in enumerate(KINDS):
    y = 1.6 + 0.215 * j; page(XR + 0.24, y, f, 0.22); words(fig, XR + 0.55, y, str(k), A, True, ha="right", kind="number"); words(fig, XR + 0.62, y, lab, A, kind="legend")
    add("b", f"pilot papers: {kind}", k, n)
add("b", "choice sets with the first choice changed by carbon removal", changed, cs)
words(fig, XR + 0.16, 2.52, f"{changed} of {cs}", N, True, "B", kind="number"); words(fig, XR + 0.67, 2.52, "first choices changed", A)

# ---------- (c) dissolved metal against the cited limit ----------
SRC = {r["name"]: r for r in rd("data/tables/figure_source_values_20261215.csv") if r["panel"] == "S3c"}
LIM = {r["doi"]: float(r["value"]) for n, r in SRC.items() if n.endswith("_limit")}
CYC = {"fe_cat1_cycle1": "first", "fe_cat1_cycle2": "second", "fe_cat2_cycle1": "first", "fe_cat2_cycle2": "second", "co_flow_start": "first", "zn_cycle5": "highest"}
assert set(CYC) == {n for n in SRC if not n.endswith("_limit")}
REC = {SRC[n]["item"]: (SRC[n]["doi"].translate(str.maketrans("./-", "___")), LIM.get(SRC[n]["doi"])) for n in CYC}
MK = {"first": "o", "second": "D", "highest": "s"}
for x, y, mk, lab in ((0.22, 0.45, "o", "Cycle 1"), (1.0, 0.45, "D", "Cycle 2"), (1.8, 0.45, "s", "Cycle 5"), (0.22, 0.65, "|", "Cited limit"), (1.25, 0.65, "open", "Read from figure")):
    X, Y = XR + x, YC + y
    if mk == "|":
        S.plot([X, X], [Y - 0.075, Y + 0.075], color=K, lw=2.0, zorder=3)
    elif mk == "open":
        S.scatter([X], [Y], s=50, color="white", edgecolor=K, lw=1.4, zorder=3)
    else:
        S.scatter([X], [Y], s=50 if mk == "o" else 38, marker=mk, color=B, edgecolor=K, lw=0.8, zorder=3)
    words(fig, X + 0.11, Y, lab, A, kind="legend")
cl, cw, ct, ch = XR + 1.26, 1.38, YC + 0.78, 0.98
cx = axes_in(fig, cl, ct, cw, ch); clean(cx, "left", "right", "top"); cx.set_zorder(2); cx.set_xscale("log"); cx.set_xlim(0.012, 6); cx.set_ylim(ch, 0)
for i, (name, (rec, lim)) in enumerate(REC.items()):
    y = 0.13 + 0.23 * i; words(fig, cl - 0.06, ct + y, name, A, ha="right")
    H6 = json.load(open(f"data/coded_studies/env_records/{rec}.json", encoding="utf-8"))
    txt = json.dumps(H6, ensure_ascii=False); txt = txt[txt.index('"H6"'):][:6000]
    if lim:
        assert f"{lim} mg/L" in txt, name; cx.plot([lim, lim], [y - 0.085, y + 0.085], color=K, lw=2.0, zorder=2)
    else:
        words(fig, cl + 0.02, ct + y, "limit not printed", A, color="M")
    for n, r in ((n, SRC[n]) for n in CYC if SRC[n]["item"] == name):
        cyc, est, v = CYC[n], r["read_from_figure"] == "yes", float(r["value"])
        assert r["value"] in txt, (name, r["value"])
        cx.scatter([v], [y], s=50 if cyc == "first" else 38, marker=MK[cyc], color="white" if est else B, edgecolor=B if est else K, lw=1.4 if est else 0.8, zorder=4)
        add("c", f"{name} {cyc}{' (read from figure)' if est else ''}", r["value"])
assert len([r for r in out if r["panel"] == "c"]) == len(CYC) == 6
cx.set_yticks([]); cx.set_xticks([0.1, 1]); cx.set_xticklabels(["0.1", "1"]); cx.minorticks_off(); cx.set_xlabel("Dissolved metal (mg/L)", labelpad=1); cx.xaxis.set_label_coords(0.28, -0.27)
# ---------- (d) the loop passes on the parent endpoint (former 5e) ----------
R = rc.load()
CNT = {r["name"]: float(r["value"]) for r in rd("data/tables/recode_counts_20261122.csv")}
# columns of the two released tables (headers checked for the former figure): 531-paper table, 3,276-record table
COLS = [("Target removal", 1, 1), ("Rate constant", 1, 1), ("Reaction conditions", 1, 1), ("Catalyst descriptors", 1, 1), ("Pollutant descriptors", 1, 1),
        ("Reactive species", 1, 0), ("Reuse cycles", 1, 0), ("TOC or COD", 0, 0), ("Products", 0, 0), ("Toxicity", 0, 0), ("Water matrix", 0, 0),
        ("Leached metal", 0, 0), ("Energy or cost", 0, 0)]
for lab, a, b in COLS:
    add("d", f"{lab}: 531-paper table", a); add("d", f"{lab}: 3,276-record table", b)
ICON = {"TOC or COD": "acid", "Products": "ms", "Toxicity": "daphnia", "Water matrix": "real_water", "Leached metal": "metal", "Energy or cost": "bolt"}
missing = [c[0] for c in COLS if not (c[1] or c[2])]; assert missing == list(ICON)
lit = [r for r in R if r["B1_value"] == "literature_compiled"]
LM = {lab: sum(bool(rc.vals(r, "C1") & v) for r in lit) for lab, v in (("Parent, color or rate", {"parent_removal", "decolorization", "rate_constant"}),
      ("TOC, COD or bulk", {"toc_doc_mineralization", "cod", "other_bulk"}), ("Products or pathways", {"product_or_pathway"}), ("Toxicity", {"toxicity"}))}
assert LM["TOC, COD or bulk"] == int(CNT["lit_model_tocod"]) and LM["Products or pathways"] == int(CNT["lit_model_products"])
n0, n1 = C["pilot_sample_papers"] - C["pilot_any_mineralization"], C["pilot_sample_papers"]
add("d", "PMS pilot papers with no bulk organic measure", n0, n1)
for lab, v in LM.items():
    add("d", f"compiled-data models: {lab}", v, len(lit))
XS = [0.74, 2.42, 4.28, 6.06]; yl = HA + 0.44; TX = 0.3      # icon, then its name and count to the right
for x, name, kw, lab in ((XS[0], "paper", {"back": True}, "Papers"), (XS[1], "table", {"hue": "purple"}, "Tables"), (XS[2], "model", {}, "Models"), (XS[3], "rerun", {"hue": "purple"}, "Optima")):
    draw(fig, name, x, yl, 0.5, **kw); words(fig, x + TX, yl - 0.25, lab, A, True)
for a, b in ((XS[0] + 0.96, XS[1] - 0.32), (XS[1] + 1.16, XS[2] - 0.32), (XS[2] + 1.16, XS[3] - 0.32)):
    arrow(fig, a, yl, b, yl, "P")
y1, y2, y3 = yl - 0.08, yl + 0.09, yl + 0.25
words(fig, XS[0] + TX, y1, f"{n0} of {n1}", A, kind="number"); words(fig, XS[0] + TX, y2, "no bulk", A); words(fig, XS[0] + TX, y3, "measure", A)
words(fig, XS[1] + TX, y1, "lack", A)
for i, c in enumerate(missing):
    draw(fig, ICON[c], XS[1] + TX + 0.12 + 0.27 * (i % 3), y2 + 0.06 + 0.25 * (i // 3), 0.235)
words(fig, XS[2] + TX, y1, f"of {len(lit)}", A, kind="number")
for i, (lab, icon) in enumerate((("TOC, COD or bulk", "acid"), ("Products or pathways", "ms"), ("Toxicity", "daphnia"))):
    x = XS[2] + TX + 0.12 + 0.27 * i
    draw(fig, icon, x, y2 + 0.06, 0.235); words(fig, x, y2 + 0.27, str(LM[lab]), A, True, "B", "center", "number")
words(fig, XS[3] + TX, y1, f"{int(CNT['at_optimum'])} of {len(R)}", A, kind="number"); words(fig, XS[3] + TX, y2, "re-run", A)
yr = H - 0.21                                                    # the way back, carrying the parent endpoint
S.plot([XS[3], XS[3], XS[0]], [yl + 0.34, yr, yr], color=P, lw=2.6, solid_capstyle="round", solid_joinstyle="round", zorder=2)
arrow(fig, XS[0], yr, XS[0], yl + 0.32, "P")
S.add_patch(Rectangle((3.52, yr - 0.16), 1.24, 0.32, fc=el.TINT["purple"], ec="none", zorder=3))
draw(fig, "parent", 3.7, yr - 0.01, 0.34); words(fig, 3.93, yr, "Parent loss", A, True, "P")
raise SystemExit(finish(fig, "figS_pairs_pilot_metal", out))
