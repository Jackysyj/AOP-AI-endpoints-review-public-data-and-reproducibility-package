"""Shared drawing helpers and registered numbers for the Figure 1 sketches (2026-12-15). Standard library only.
Line types, one meaning each: purple block pipe, the loop of the AI study; gray pipe, what enters the run; blue water,
the treated water; gold line, evidence that supports a claim; red line, why a score is not an outcome; thin gray line,
where a count comes from."""
import csv
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import elements as el
from elements import COL, FONT, ROOT, TINT, element
from svg_kit import Canvas, text_width

OUT = ROOT / "data/human_second_reader/figure_redraw_20261215/fig1_sketch_20261215"; OUT.mkdir(parents=True, exist_ok=True)
A, N = FONT["annotation"], FONT["tick"]
K, M, P, B, R, G, W = (COL[k] for k in ("K", "M", "P", "B", "R", "G", "W"))
_reg = lambda f: {r["name"]: r["value"] for r in csv.DictReader(open(ROOT / "data/tables" / f, encoding="utf-8"))}
_c, _f, _s = _reg("recode_counts_20261122.csv"), _reg("field_estimate_counts_20261123.csv"), _reg("si_counts_20261125.csv")
NC, NE, NU, NT = _c["studies_coded"], _f["field_wos_eligible"], _f["field_wos_uncertain"], _s["model_target_loss"]
NF = _reg("fulltext_counts_20261215.csv")["ft_total"]   # 
assert 45 <= float(_f["field_none_pct"]) <= 55   # "About half", drawn as five of ten pages


class Sketch(Canvas):
    def pic(self, name, x, y, size, lab=None, dy=None, **k):
        self.draw(element(name, **k), x, y, size)
        for i, s in enumerate(lab.split("|") if lab else ()):
            self.text(x, y + (dy or size / 2 + 8) + 12 * i, s, A, anchor="middle")

    def tag(self, x1, y, s, color):
        w = text_width(s, A, True) + 14
        self.path(el.rrect(x1 - w, y - 8.5, w, 17, 8.5), W, color, 1.1); self.text(x1 - w / 2, y, s, A, True, K, "middle", "tag")

    def bend(self, pts, r=7):
        """Open polyline with rounded corners."""
        d = [("M", *pts[0])]
        for (ax, ay), (x, y), (bx, by) in zip(pts, pts[1:], pts[2:]):
            la, lb = math.hypot(ax - x, ay - y), math.hypot(bx - x, by - y); q = min(r, la / 2, lb / 2)
            p, s = (x + (ax - x) / la * q, y + (ay - y) / la * q), (x + (bx - x) / lb * q, y + (by - y) / lb * q)
            d += [("L", *p), ("C", p[0] + (x - p[0]) * el.KAPPA, p[1] + (y - p[1]) * el.KAPPA, s[0] + (x - s[0]) * el.KAPPA, s[1] + (y - s[1]) * el.KAPPA, *s)]
        return d + [("L", *pts[-1])]

    def pipe(self, pts, color, w=7.0, head=16.0, hl=11.0):
        """Outlined pipe along pts ending in a block arrowhead at the last point."""
        (x0, y0), (x1, y1) = pts[-2:]; L = math.hypot(x1 - x0, y1 - y0); ux, uy = (x1 - x0) / L, (y1 - y0) / L
        bx, by = x1 - ux * hl, y1 - uy * hl
        d = self.bend([*pts[:-1], (bx + ux, by + uy)])
        tri = el.rpoly([(bx - uy * head / 2, by + ux * head / 2), (x1, y1), (bx + uy * head / 2, by - ux * head / 2)], 1.4)
        self.path(d, "none", K, w + 2.2); self.path(tri, color, K, 1.1); self.path(d, "none", color, w)

    def thin(self, pts, color, sw=1.6, dash=None, end="dot", halo=None):
        """Thin line; end: dot, arrow or None. halo: a patch colour so the line bridges one it crosses."""
        d = self.bend(pts, 6)
        if halo:
            self.path(d, "none", halo, sw + 5)
        self.path(d, "none", color, sw, dash)
        (x0, y0), (x1, y1) = pts[-2:]; L = math.hypot(x1 - x0, y1 - y0); ux, uy = (x1 - x0) / L, (y1 - y0) / L
        if end == "dot":
            self.path(el.circ(x1, y1, 2.8), color, K, 0.9)
        elif end == "arrow":
            self.path(el.rpoly([(x1 - ux * 8 - uy * 4.6, y1 - uy * 8 + ux * 4.6), (x1 + ux, y1 + uy), (x1 - ux * 8 + uy * 4.6, y1 - uy * 8 - ux * 4.6)], 0.8), color, K, 0.9)

    def water(self, x, y, w, h, n=None):
        """A body of treated water with a waved surface at y."""
        top = el.wave(x, x + w, y, 2.6, n or max(2, round(w / 22)))
        self.path(top + [("L", x + w, y + h), ("L", x, y + h), ("Z",)], TINT["blue"]); self.path(top, "none", B, 1.8)

    def fall(self, x, y0, y1, w=18):
        """Treated water falling from y0 to y1."""
        self.path([("M", x - w / 2, y0), ("L", x + w / 2, y0), ("L", x + w / 2, y1), ("L", x - w / 2, y1), ("Z",)], TINT["blue"])
        for s in (-1, 1):
            self.path(el.line((x + s * w / 2, y0), (x + s * w / 2, y1)), "none", B, 1.8)
        for dx, a, b in ((-3, 0.18, 0.55), (3.5, 0.42, 0.85)):
            self.path(el.line((x + dx, y0 + (y1 - y0) * a), (x + dx, y0 + (y1 - y0) * b)), "none", B, 1.4)

    def plate(self, x, y, w, name, h=20):
        self.path(el.rrect(x, y, w, h, 3), G, K, 1.1); self.text(x + w / 2, y + h / 2, name, A, True, K, "middle")

    def plus(self, x, y):
        self.path(el.circ(x, y, 7), W, K, 1.1)
        self.path(el.line((x - 3.4, y), (x + 3.4, y)), "none", K, 1.6); self.path(el.line((x, y - 3.4), (x, y + 3.4)), "none", K, 1.6)

    def unequal(self, x, y, r=9.5):
        self.path(el.circ(x, y, r), W, R, 1.3); self.text(x, y, "≠", 14, True, R, "middle", "formula")

    def pages(self, x, y, s=20, dx=13.4, dy=21):
        for i in range(10):                                      # about half of ten pages flagged
            self.draw(element("paper", fill="Rl" if i < 5 else "W", ink="M"), x + dx * (i % 5), y + dy * (i // 5), s)

    def done(self, name):
        bad = self.check(); cn = self.counts()
        print(name, "words:", sum(n for k, (n, _) in cn.items() if k in ("word", "legend")), "| numbers:", cn["number"][1], "| tags:", cn["tag"][1])
        self.save(OUT / name); return bad
