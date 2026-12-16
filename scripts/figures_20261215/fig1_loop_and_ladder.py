"""Figure 1, final drawing from sketch A (chosen by the authors on 2026-12-15): the loop of an AI study takes back one line,
the parent loss; everything else leaves with the treated water and lands on the ladder step that asks for it.
Headless Chrome on the reading computer; standard library only. From the project root: python3.11 scripts/figures_20261215/fig1_loop_and_ladder.py
Line types, one meaning each: purple pipe, the loop; blue stream, the water (real water in, treated water out); gray pipe,
other inputs of the run; gold line, evidence for a claim; solid red line, where a weakness enters; dashed red line, the
score is not the outcome; thin gray line, where a count comes from.
Numbers from the registered tables (fig1_sketch_kit.py). Output: figures/fig1_overview.png, .svg and data/fig1_overview.csv (drawn first in
data/human_second_reader/figure_redraw_20261215/fig1_final_20261215/; after the independent check of 2026-12-15, tags
"Fig. 2" and "Figs. 3, 4", "Held-out groups", place of "Outcome", one line end, gray fill to the water surface). Changed in the
evening of 2026-12-15 after the authors read the copy: the score gauge in the middle of its step, and the full texts
examined beside the studies examined in detail."""
import csv

from fig1_sketch_kit import A, B, COL, G, K, M, N, NC, NE, NF, NT, NU, P, R, ROOT, TINT, W, Sketch, _f, el, element

OUT = ROOT / "figures"
GOLD, THIN = 2.0, 1.1
TEXTS, DETAIL = "full texts", "in detail"                        # labels beside the two numbers of the Methods box; follow the abstract
c = Sketch(504.0, 468.0)
X, TOP, SURF, GY = (4, 128, 232, 388, 500), (358, 326, 298, 262), 314.0, 442.0
BX, BY = 312, 206                                                # the run
SX = (X[0] + X[1]) / 2                                           # middle of the first step: gauge, "Score" and gold arrow


def stream(x, y0, y1, w=18):
    """Water falling from y0 to y1, with chevrons."""
    c.path([("M", x - w / 2, y0), ("L", x + w / 2, y0), ("L", x + w / 2, y1), ("L", x - w / 2, y1), ("Z",)], TINT["blue"])
    for s in (-1, 1):
        c.path(el.line((x + s * w / 2, y0), (x + s * w / 2, y1)), "none", B, 1.8)
    n = max(1, round((y1 - y0) / 24))
    for i in range(n):
        y = y0 + (y1 - y0) * (i + 0.5) / n
        c.path(el.line((x - 4, y - 2.5), (x, y + 2.5), (x + 4, y - 2.5)), "none", B, 1.8)


# ---------- zones ----------
c.zone(2, 12, 260, 36, M, TINT["grey"]); c.zone(2, 64, 58, 220, R, TINT["red"]); c.zone(68, 64, 194, 220, P, TINT["purple"])
c.zone(356, 108, 108, 132, M, TINT["grey"])
# ---------- the ladder: two dry steps, then one body of treated water behind two steps ----------
for i in (0, 1):
    c.path([("M", X[i], TOP[i]), ("L", X[i + 1], TOP[i]), ("L", X[i + 1], GY), ("L", X[i], GY), ("Z",)], TINT["grey"], K, 1.1)
c.path([("M", X[3], TOP[3]), ("L", X[4], TOP[3]), ("L", X[4], SURF + 5), ("L", X[3], SURF + 5), ("Z",)], TINT["grey"])
stream(BX, 246, SURF + 2); c.water(X[2], SURF, X[4] - X[2], GY - SURF)
for a, b, q in (((X[2], TOP[2]), (X[2], GY), None), ((X[4], TOP[3]), (X[4], GY), None), ((X[3], TOP[3]), (X[4], TOP[3]), None), ((X[3], TOP[3]), (X[3], SURF - 4), None), ((X[3], SURF + 4), (X[3], GY), (3, 3))):
    c.path(el.line(a, b), "none", K, 1.1, q)
# ---------- thin lines ----------
c.thin([(252, 48), (252, 103), (245, 103)], M, THIN); c.thin([(370, 148), (370, 175), (376, 175)], M, THIN); c.thin([(374, 240), (374, SURF)], M, THIN)
c.thin([(98, 248), (98, 306), (SX, 306), (SX, TOP[0])], G, GOLD, end="arrow"); c.thin([(285, 242), (285, 266), (180, 266), (180, TOP[1])], G, GOLD, end="arrow")
c.thin([(411, 42), (443, 42)], G, GOLD, end=None); c.thin([(473, 52), (473, TOP[3])], G, GOLD, end="arrow")
c.thin([(46, 98), (64, 98), (64, 132), (80, 132)], R, 1.4); c.thin([(46, 172), (64, 172), (64, 218), (75, 218)], R, 1.4); c.thin([(46, 243), (80, 243)], R, 1.4)
c.thin([(SX + 17, 400), (247, 400)], R, 1.4, (4, 3))
# ---------- the loop ----------
c.pipe([(274, 182), (246, 182), (246, 133), (131, 133)], P); c.pipe([(98, 159), (98, 200)], P); c.pipe([(132, 228), (272, 228)], P)
c.text(160, 82, "What AI optimizes", N, True, K, "middle"); e = c.text(94, 103, f"{NT} of {NC}", 14, True, P, kind="number"); c.text(e + 5, 103, "model target loss", A)
c.draw(element("table", hue="purple"), 104, 133, 44); c.text(112, 165, "Data", A)
c.draw(element("model"), 104, 226, 50); c.text(112, 260, "Model", A)
c.draw(element("parent"), 190, 134, 46); c.text(190, 165, "Parent loss", A, anchor="middle"); c.text(200, 213, "Next run", A, anchor="middle")
# ---------- what enters the run, the run ----------
stream(292, 60, 166)
c.path(el.line((398, 62), (398, 78)), "none", K, 7.2); c.pipe([(450, 60), (450, 80), (334, 80), (334, 160)], COL["N"], 5, 13, 9); c.path(el.line((398, 62), (398, 79)), "none", COL["N"], 5)
c.draw(element("reactor", plain=True), BX, BY, 104); c.text(BX, BY + 8, "AOP run", A, True, anchor="middle")
for name, x, s, lab in (("real_water", 292, 42, "Real water"), ("oxidant", 398, 40, "Chemicals"), ("bolt", 460, 36, "Energy")):
    c.draw(element(name), x, 42, s); c.text(x, 14, lab, A, anchor="middle")
# ---------- where the counts come from ----------
c.draw(element("paper", back=True), 56, 30, 28); e = c.text(75, 30, NF, 16, True, K, kind="number"); e = c.text(e + 5, 30, TEXTS, A)
e = c.text(e + 18, 30, NC, 16, True, K, kind="number"); c.text(e + 5, 30, DETAIL, A)
c.draw(element("search"), 373, 133, 30)
for y, v, lab in ((126, NE, "eligible"), (142, NU, "uncertain")):
    e = c.text(391, y, v, 12, True, K, kind="number"); c.text(e + 3, y, lab, A)
c.pages(388, 165, 19, 12.8, 20); c.text(410, 210, "About half: none", A, True, anchor="middle"); c.text(410, 224, "of six checks", A, True, anchor="middle")
# ---------- why a score is not an outcome ----------
for name, k, y, lab in (("table", {"hue": "red"}, 100, "Best|conditions"), ("split", {"main": "R"}, 171, "Random|splits"), ("shap", {}, 245, "Attribution")):
    c.pic(name, 31, y, 30, lab, 22, **k)
c.draw(element("gauge", hue="red"), SX, 398, 44); c.text(SX, 374, "Score", A, True, R, "middle"); c.unequal(150, 400); c.text(228, 388, "Outcome", A, True, B, "end")
c.draw(element("tick", hue="purple"), 180, 346, 24); c.text(180, 367, "Confirmed run", A, anchor="middle")
# ---------- in the treated water ----------
for name, x, y, lab in (("ms", 258, 341, "Products"), ("halogen", 310, 341, "By-products"), ("daphnia", 362, 341, "Toxicity"), ("acid", 268, 397, "TOC or COD"), ("oxidant", 342, 397, "Residual oxidant"), ("metal", 444, 356, "Dissolved metal")):
    c.pic(name, x, y, 38, lab, 27)
c.pic("split", 428, 281, 28, "Held-out groups", 20, kind="grouped")
for i, name in enumerate(("Screening candidate", "Optimized setting", "Cleaner water", "Deployable treatment")):
    c.plate(X[i], GY, X[i + 1] - X[i], name)
for x in X[1:4]:
    c.plus(x, GY - 5)
for x, y, s, col in ((240, 12, "Methods", M), (456, 108, "Fig. 4b", M), (54, 64, "Fig. 5", R), (236, 64, "Fig. 2", P), (492, 423, "Figs. 3, 4", B)):
    c.tag(x, y, s, col)

bad = c.check(); cn = c.counts()
print("words:", sum(n for k, (n, _) in cn.items() if k in ("word", "legend")), "| numbers:", cn["number"][1], "| tags:", cn["tag"][1])
with open(OUT / "data/fig1_overview.csv", "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["panel", "item", "value", "of"]); w.writeheader()
    w.writerows({"panel": "", "item": i, "value": v, "of": o} for i, v, o in (("full texts examined", NF, ""), ("coded studies", NC, ""), ("eligible records", NE, ""), ("uncertain records", NU, ""),
                ("coded studies modeling a target loss", NT, NC), ("field estimate, none of six checks (%), drawn as about half", _f["field_none_pct"], "")))
c.save(OUT / "fig1_overview.png")
raise SystemExit(1 if bad else 0)
