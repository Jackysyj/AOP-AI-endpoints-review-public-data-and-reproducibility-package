"""Figure 3 (authors: look B): what each endpoint sees, what widens the gap, and how
common the selective pathways are. Headless Chrome on the reading computer; standard library only. Run from the project root:
python3.11 scripts/figures_20261215/fig3_mechanism.py
(a) One treated water seen through two lenses, and the chain from the parent to CO2; the purple and blue bars under the
chain are the range of parent removal and of TOC or COD. Statements as in the caption of the former Figure 1c (main
text; 10.1021/acs.est.3c05153, 10.12913/22998624/215395). (b) Three factors; rate constants with acetaminophen
(10.1021/acs.est.3c05153). (c) Former Figure 2f: shares reporting a nonradical pathway as
dominant (10.1016/j.jhazmat.2026.142422, as printed) and the coded studies that state a selective oxidant.
The seven source values are read from data/tables/figure_source_values_20261215.csv (source and locator of each) and
checked against the main text; the counts come from the registered tables. Writes figures/fig3_mechanism.(svg|png) and data/fig3_mechanism.csv."""
import csv
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "figures")]
import elements as el
import env_common as ev
import recode_common as rc
from elements import COL, FONT, ROOT, TINT, element
from svg_kit import Canvas, text_width

OUT = ROOT / "figures"
(OUT / "data").mkdir(parents=True, exist_ok=True)
A, PANEL = FONT["annotation"], FONT["panel_label"]
K, M, P, B, N = COL["K"], COL["M"], COL["P"], COL["B"], COL["N"]
rd = lambda f: list(csv.DictReader(open(ROOT / f, encoding="utf-8")))
out = []

# ---------- data ----------
SRC = rd("data/tables/figure_source_values_20261215.csv")
TEXT = (ROOT / "manuscript/critical_review_draft_20261122.md").read_text(encoding="utf-8")
KEY = {"k_oh": ("oh", "•OH"), "k_so4": ("so4", "SO$_4$•$^-$"), "k_1o2": ("1o2", "$^1$O$_2$")}   # icon, item name of the former data file
RATE = {}
for r in SRC:
    if r["panel"] == "3b":
        k = float(r["value"]); m, e = f"{k:.1e}".split("e"); icon, lab = KEY[r["name"]]
        RATE[icon] = (k, f"{m} × 10^{int(e)}")
        out.append({"panel": "b", "item": f"k with acetaminophen, {lab}", "n": k, "of": ""})
SUP = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
assert set(RATE) == {i for i, _ in KEY.values()} and all(re.sub(r"\^(\d+)", lambda q: q[1].translate(SUP), s) in TEXT for _, s in RATE.values())
SHARE = []
for r in SRC:
    if r["panel"] == "3c":
        SHARE.append((r["item"], float(r["value"])))
        assert f"{SHARE[-1][1]:.1f}%" in TEXT, r
        out.append({"panel": "c", "item": f"meta-analysis, nonradical dominant: {r['item']} (%)", "n": SHARE[-1][1], "of": ""})
assert len(SHARE) == 4
R = ev.load()
DS = {r["key"]: r for r in rd("data/coded_studies/derived_selectivity_saturation_20261210.csv")}
CNT = {r["name"]: r["value"] for r in rd("data/tables/recode_counts_20261122.csv")}
SEL = lambda r: DS[r["key"]]["selective"] == "yes"
TC = lambda r: rc.has(r, "C4", "toc_doc", "cod")
assert sum(SEL(r) for r in R) == int(CNT["selective_studies"]) and sum(SEL(r) and TC(r) for r in R) == int(CNT["selective_tocod"])
PERIOD = []
for lab, fn in (("Before 2024", lambda r: int(r["year"]) < 2024), ("2024 on", lambda r: int(r["year"]) >= 2024)):
    sub = [r for r in R if fn(r)]; s, t = sum(map(SEL, sub)), sum(SEL(r) and TC(r) for r in sub)
    PERIOD.append((lab, len(sub), s, t))
    out += [{"panel": "c", "item": f"AI studies {lab}", "n": len(sub), "of": len(R)},
            {"panel": "c", "item": f"AI studies {lab}: selective oxidant stated", "n": s, "of": len(sub)},
            {"panel": "c", "item": f"AI studies {lab}: selective and TOC or COD", "n": t, "of": len(sub)}]

W, H = 504.0, 516.0
c = Canvas(W, H)

# ---------- (a) the same water through two lenses ----------
c.zone(2, 2, 500, 283, M, TINT["grey"])
c.text(10, 17, "(a)", PANEL, True, K, kind="panel")
LY, RO, RI = 84.0, 66.0, 57.0
LX = {"P": 98.0, "B": 406.0}
BX, BY, BS = 252.0, 114.0, 192.0
for hue, sx in (("P", 216.0), ("B", 288.0)):          # light cones from the water to the lenses
    lx, sy = LX[hue], 134.0
    d = math.hypot(lx - sx, LY - sy); a = math.atan2(LY - sy, lx - sx); g = math.acos(min(1, RO / d))
    t = [(lx + RO * math.cos(a + math.pi + q), LY + RO * math.sin(a + math.pi + q)) for q in (-g, g)]
    c.path(el.line((sx, sy), *t) + [("Z",)], "#FFFFFF", opacity=0.8)
c.draw(element("reactor", plain=True), BX, BY, BS)
for n, x, y, s in (("aromatic", 227, 115, 44), ("acid", 273, 106, 38), ("acid", 233, 163, 38), ("aromatic", 280, 153, 44)):
    c.draw(element(n), x, y, s)
for x, y, s in ((232, 17, 34), (272, 13, 34), (256, 57, 34)):
    c.draw(element("co2"), x, y, s)
for hue, side in (("P", -1), ("B", 1)):
    lx = LX[hue]; q = math.sqrt(0.5)
    h0, h1 = [(lx + side * q * v, LY + q * v) for v in (RO + 2, RO + 34)]
    for L in el.rod(el.line((lx + side * q * (RO - 2), LY + q * (RO - 2)), h0), "N", 8) + el.rod(el.line(h0, h1), "M", 14):
        c.path(L["d"], "none", COL[L["stroke"]], L["sw"][0] + L["sw"][1])
    c.path(el.circ(lx, LY, RO), COL[hue], K, 1.1); c.path(el.circ(lx, LY, RI), "#FFFFFF", K, 1.1)
c.draw(element("parent_ghost"), LX["P"] + 1, LY - 1, 82)
c.draw(element("aromatic"), LX["B"] - 15, LY - 17, 60)
c.draw(element("acid"), LX["B"] + 31, LY + 6, 41); c.draw(element("acid"), LX["B"] - 7, LY + 35, 41)
for hue, l1, l2 in (("P", "Parent removal", "target gone"), ("B", "TOC or COD", "organic matter left")):
    x = LX[hue] + (12 if hue == "P" else -12)
    c.text(x, LY + RO + 15, l1, 11, True, COL[hue], "middle"); c.text(x, LY + RO + 29, l2, A, anchor="middle")
# the chain: dose and time push the run; the bars under it are the range of each measure
CY = 224.0
c.arrow(10, CY, 496, CY, COL["Sd"], 30, 48, 22)
c.draw(element("oxidant"), 28, CY - 0.5, 34); c.draw(element("clock"), 61, CY - 0.5, 32)
c.text(44.5, CY + 33, "Oxidant dose,", A, anchor="middle"); c.text(44.5, CY + 45, "reaction time", A, anchor="middle")
CX = [130.0, 230.0, 338.0, 440.0]
for x, n, lab in zip(CX, ("parent", "aromatic", "acid", "co2_water"), ("Parent", "Aromatic intermediates", "Short-chain acids", "CO_2 and water")):
    c.path(el.circ(x, CY, 24), "#FFFFFF", K, 1.1)
    c.draw(element(n), x + (0.5 if n == "parent" else 0), CY - 0.5, 34)
    c.text(x, CY + 33, lab, A, True, K, "middle")
for hue, x1, y in (("P", CX[0] + 24, CY + 42), ("B", CX[2] + 42, CY + 50)):
    c.path(el.rrect(CX[0] - 24, y, x1 - CX[0] + 24, 5, 2.5), COL[hue], K, 0.9)

# ---------- (b) three factors ----------
y0, hb = 290.0, 120.0
c.zone(2, y0, 500, hb, M, TINT["grey"])
c.text(10, y0 + 15, "(b)", PANEL, True, K, kind="panel")
TY, D1, D2 = y0 + 15, 228.0, 368.0
for x in (D1, D2):
    c.path(el.line((x, y0 + 9), (x, y0 + hb - 9)), "none", N, 0.9, (3, 3))
# radicals and a selective oxidant on the axis of rate constants
c.text(36, TY, "Radicals react faster, mineralize more", A)
AX0, DEC, AY, CH = 28.0, 36.0, y0 + 86, 25.5
xk = lambda v: AX0 + (math.log10(v) - 5) * DEC
c.path(el.line((AX0 - 12, AY), (AX0 + 5.3 * DEC, AY)), "none", K, 0.9)
for e in (5, 7, 9):
    c.path(el.line((AX0 + (e - 5) * DEC, AY), (AX0 + (e - 5) * DEC, AY + 4)), "none", K, 0.9)
    c.text(AX0 + (e - 5) * DEC, AY + 11, f"10^{e}", FONT["tick"], anchor="middle", kind="tick")
c.text(112, AY + 25, "~k~ with acetaminophen (M^{−1} s^{−1})", FONT["tick"], anchor="middle", kind="axis")
for key, y in (("oh", y0 + 41), ("so4", y0 + 69), ("1o2", y0 + 69)):
    x = xk(RATE[key][0]); c.path(el.line((x, y), (x, AY)), "none", K, 0.9)
for key, y, dx, dy, an in (("so4", y0 + 69, -22, 0, "end"), ("oh", y0 + 41, -18, 0, "end"), ("1o2", y0 + 69, 0, -20, "middle")):
    x = xk(RATE[key][0]); c.coin(key, x, y, CH)
    c.text(x + dx, y + dy, RATE[key][1], A, anchor=an, kind="number")
c.text(xk(RATE["1o2"][0]), y0 + 37, "Selective", A, anchor="middle")
# matrix anions draw the radicals off the way to the organic matter
m2 = (D1 + D2) / 2
c.text(m2, TY, "Anions scavenge radicals", A, anchor="middle")
yu, yl = y0 + 47, y0 + 99
c.path(el.line((m2 + 4, yu), (D2 - 55, yu)), "none", N, 2.2, (3, 4))
c.path([("M", D2 - 52, yu - 4.5), ("L", D2 - 44, yu), ("L", D2 - 52, yu + 4.5), ("Z",)], N, N, 0.8)
xs, xb, r, wd = D1 + 38, m2 - 4, 13.0, 8.0                    # a block arrow that turns down into the anions
q = el.KAPPA
c.path([("M", xs, yu - wd / 2), ("L", xb - r, yu - wd / 2), ("C", xb - r + (r + wd / 2) * q, yu - wd / 2, xb + wd / 2, yu - wd / 2 + (r + wd / 2) * (1 - q), xb + wd / 2, yu + r),
        ("L", xb + wd / 2, yl - 25), ("L", xb + 9, yl - 25), ("L", xb, yl - 14), ("L", xb - 9, yl - 25), ("L", xb - wd / 2, yl - 25), ("L", xb - wd / 2, yu + r),
        ("C", xb - wd / 2, yu + wd / 2 + (r - wd / 2) * (1 - q), xb - r + (r - wd / 2) * q, yu + wd / 2, xb - r, yu + wd / 2), ("L", xs, yu + wd / 2), ("Z",)],
       COL["Rl"], K, 1.1)
c.coin("oh", D1 + 22, yu, CH); c.draw(element("aromatic"), D2 - 24, yu - 2.3, 38)
ws = [el.coin(k, CH, lambda *a: text_width(*a))[1] for k in ("cl", "hco3", "co3")]
x = m2 - (sum(ws) + 8) / 2
for k, w in zip(("cl", "hco3", "co3"), ws):
    c.coin(k, x + w / 2, yl, CH); x += w + 4
# acids react slowly with the hydroxyl radical
m3, ym = (D2 + 502) / 2, y0 + 78
c.text(m3, TY, "Acids react slowly", A, anchor="middle")
c.arrow(D2 + 40, ym, 502 - 54, ym, N, 3.5, 12, 8)
c.coin("oh", D2 + 23, ym, CH); c.draw(element("acid"), 502 - 30, ym - 2, 46); c.draw(element("clock"), m3 - 4, ym - 28, 32)

# ---------- (c) how common selective pathways are ----------
y1, hc = 415.0, 99.0
c.zone(2, y1, 500, hc, M, TINT["grey"])
c.text(10, y1 + 15, "(c)", PANEL, True, K, kind="panel")
c.text(36, y1 + 15, "PMS meta-analysis", A, True)
XB, SC = 92.0, 1.05
c.text(XB, y1 + 29, "Nonradical dominant (%)", A, kind="axis")
for (lab, v), y in zip(SHARE, (43, 56, 73, 86)):
    c.text(XB - 5, y1 + y, lab, A, anchor="end")
    c.path(el.rrect(XB, y1 + y - 4.75, v * SC, 9.5, 0.01), COL["N"], K, 1.0)
    c.text(XB + v * SC + 4, y1 + y, f"{v:g}", A, kind="number")
c.path(el.line((246, y1 + 9), (246, y1 + hc - 9)), "none", N, 0.9, (3, 3))
c.text(256, y1 + 15, "Coded studies", A, True)
DX, RD, PX = 10.7, 4.2, 16
y = y1 + 32
for lab, n, s, t in PERIOD:
    c.text(318, y + 5.5, lab, A, anchor="end")
    for j in range(n):
        cx, cy = 328 + DX * (j % PX), y + 11 * (j // PX)
        c.path(el.circ(cx, cy, RD), B if j < t else (COL["N"] if j < s else COL["S"]), K if j < s else N, 1.0)
    y += 27
for x, f, lab in ((260, "N", "Selective oxidant stated"), (387, "B", "also TOC or COD")):
    c.path(el.circ(x, y1 + 87, RD), COL[f], K, 1.0); c.text(x + 8, y1 + 87, lab, A, kind="legend")

# ---------- checks, files ----------
bad = c.check()
cnt = c.counts()
for a, b in cnt.items():
    print(a, b)
print("words, all text but numbers, ticks and formulas:", sum(v[0] for k, v in cnt.items() if k in ("word", "axis", "legend")))
with open(OUT / "data/fig3_mechanism.csv", "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["panel", "item", "n", "of"]); w.writeheader(); w.writerows(out)
c.save(OUT / "fig3_mechanism.png")
sys.exit(1 if bad else 0)
