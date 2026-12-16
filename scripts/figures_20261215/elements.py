"""Solid two-tone elements of the main figures.

One definition per element, two renderers. element(name, ...) returns a list of layers on a 100 x 100 grid (y down);
svg_kit.py turns the layers into SVG paths and mpl_kit.py turns the same layers into matplotlib paths, so both routes
draw the same shape. Standard library only (this module is imported on both machines).

Layer: dict(d=[(cmd, numbers...)], fill=key|None, stroke=key|None, sw=(grid units, points), dash=None|(on, off) points)
       commands M L C Z only, absolute coordinates.
Text:  dict(t=markup, x, y, u=size in grid units, pt=floor in points, min=smallest element size in points at which the
       text is drawn, color=key, weight, anchor)  (x, y) is the middle of the text; markup as in parse() below.
Colours are keys of COL, read from scripts/plot_config.py (SEM, PALETTE_LIGHT, PALETTE); nothing is typed here.
House style: ink outline 1.1 pt at every size, round joins, corner radius 5 grid units, flat fills in a main and a light
tone of one hue.
One colour, one meaning: purple is the target (parent) endpoint; blue is the organic matter left and the environmental
evidence that shows it (TOC or COD); red is a matrix anion; reactive species are neutral, dark for radicals and light for
selective oxidants; water is the palest blue (WATER), process parts are neutral."""
import ast
import math
from pathlib import Path


def find_root():
    for p in [Path.cwd(), *Path(__file__).resolve().parents]:
        if (p / "scripts" / "plot_config.py").exists():
            return p
    raise SystemExit("scripts/plot_config.py not found")


ROOT = find_root()


def literals(path, names):
    """Literal assignments of a module, read without importing it (plot_config imports matplotlib)."""
    out = {}
    for node in ast.parse(Path(path).read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id in names:
            out[node.targets[0].id] = ast.literal_eval(node.value)
    return out


_pc = literals(ROOT / "scripts/plot_config.py", {"SEM", "SEQ_BLUE", "PALETTE_LIGHT", "PALETTE", "FONT_SIZES", "FIGURE_WIDTH_DOUBLE", "DPI"})
SEM, PL, PALETTE, FONT = _pc["SEM"], _pc["PALETTE_LIGHT"], _pc["PALETTE"], _pc["FONT_SIZES"]
TINT = literals(ROOT / "scripts/figures/mpl_schematic.py", {"TINT"})["TINT"]   # zone fills of Figures 1-4
COL = {"P": SEM["target"], "Pm": PALETTE["iris"], "Pl": PL["iris"], "B": SEM["evidence"], "Bl": PL["sky"],
       "R": SEM["flag"], "Rl": PL["salmon"], "G": SEM["claim"], "Gl": PL["lemon"], "K": SEM["ink"], "M": SEM["muted"],
       "N": SEM["neutral"], "S": SEM["none"], "Sd": PL["sand"], "W": "#FFFFFF", "A": TINT["blue"],
       "Bd": _pc["SEQ_BLUE"][3], "Bm": _pc["SEQ_BLUE"][1]}
LW = 1.1  # points, every outline
HUE = {"purple": ("P", "Pl"), "blue": ("B", "Bl"), "grey": ("N", "S"), "red": ("R", "Rl"), "muted": ("M", "N")}

# ---------- path helpers ----------
KAPPA = 0.5522847498


def circ(cx, cy, r, ry=None):
    ry = r if ry is None else ry
    k, m = KAPPA * r, KAPPA * ry
    return [("M", cx + r, cy), ("C", cx + r, cy + m, cx + k, cy + ry, cx, cy + ry),
            ("C", cx - k, cy + ry, cx - r, cy + m, cx - r, cy), ("C", cx - r, cy - m, cx - k, cy - ry, cx, cy - ry),
            ("C", cx + k, cy - ry, cx + r, cy - m, cx + r, cy), ("Z",)]


def rrect(x, y, w, h, r=5):
    r = min(r, w / 2, h / 2)
    return rpoly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], r)


def rpoly(pts, r=5, close=True):
    """Polygon with rounded corners."""
    n, d = len(pts), []
    for i, (x, y) in enumerate(pts):
        (ax, ay), (bx, by) = pts[i - 1], pts[(i + 1) % n]
        la, lb = math.hypot(ax - x, ay - y), math.hypot(bx - x, by - y)
        q = min(r, la / 2, lb / 2)
        p1 = (x + (ax - x) / la * q, y + (ay - y) / la * q)
        p2 = (x + (bx - x) / lb * q, y + (by - y) / lb * q)
        d.append(("L" if d else "M", *p1))
        d.append(("C", p1[0] + (x - p1[0]) * KAPPA, p1[1] + (y - p1[1]) * KAPPA,
                  p2[0] + (x - p2[0]) * KAPPA, p2[1] + (y - p2[1]) * KAPPA, *p2))
    return d + [("Z",)]


def line(*pts):
    return [("M" if i == 0 else "L", *p) for i, p in enumerate(pts)]


def wave(x0, x1, y, amp, n):
    """n half-waves from x0 to x1 around y (open path)."""
    s = (x1 - x0) / n
    d = [("M", x0, y)]
    for i in range(n):
        a = amp if i % 2 else -amp
        d.append(("C", x0 + s * (i + 0.36), y + a * 1.33, x0 + s * (i + 0.64), y + a * 1.33, x0 + s * (i + 1), y))
    return d


def rot(d, deg, cx, cy):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    out = []
    for cmd, *v in d:
        w = []
        for i in range(0, len(v), 2):
            x, y = v[i] - cx, v[i + 1] - cy
            w += [cx + x * c - y * s, cy + x * s + y * c]
        out.append((cmd, *w))
    return out


def shape(d, fill=None, stroke="K", u=0.0, pt=LW, dash=None):
    return dict(d=d, fill=fill, stroke=stroke, sw=(u, pt), dash=dash)


def flat(d, fill):
    return dict(d=d, fill=fill, stroke=None, sw=(0, 0), dash=None)


def rod(d, color, u):
    """A thick line with the house outline on both sides (bonds, curves, handles). In ink the outline is the whole line: the
    inner stroke could not be seen and was thinner than the 0.5 pt that ES&T allows."""
    return [shape(d, None, "K", u, 2 * LW)] + ([] if color == "K" else [shape(d, None, color, u, 0)])


def label(t, x, y, u, color="K", pt=10, mn=0, weight="bold", anchor="middle"):
    return dict(t=t, x=x, y=y, u=u, pt=pt, min=mn, color=color, weight=weight, anchor=anchor)


# ---------- molecules: carbon is a solid ball, oxygen a white ball, hydrogen a small white ball ----------
def hexpts(cx, cy, r):
    return [(cx + r * math.sin(math.radians(60 * i)), cy - r * math.cos(math.radians(60 * i))) for i in range(6)]


def ring(cx, cy, r, main, light, ball=7.0):
    h = hexpts(cx, cy, r)
    closed = line(*h) + [("Z",)]
    out = [flat(closed, light)] + rod(closed, main, 5.5) + [shape(circ(cx, cy, r * 0.46), None, "W", 4.0, 0)]
    return out + [shape(circ(x, y, ball), main) for x, y in h], h


def parent(hue="purple"):
    m, l = HUE[hue]
    out, h = ring(38, 60, 29, m, l)
    (x, y) = h[1]
    bond = rod(line((x, y), (x + 13, y - 11)), "K", 1.5)
    return bond + out + [label("R", 88, 22, 28)]


def parent_ghost():
    h = hexpts(38, 60, 29)
    dash = (2.6, 2.4)
    return [shape(line(*h) + [("Z",)], None, "P", 0, 1.3, dash), shape(circ(38, 60, 13.3), None, "P", 0, 1.3, dash),
            shape(line((h[1][0], h[1][1]), (h[1][0] + 13, h[1][1] - 11)), None, "P", 0, 1.3, dash),
            label("R", 88, 22, 28, color="Pl")]


def hydroxyl(x, y, r=15.0):
    return [shape(circ(x, y, r), "W"), label("OH", x, y, 14, mn=52)]


def aromatic(hue="blue"):
    """Hydroxylated ring; the ring carbon is all still there."""
    m, l = HUE[hue]
    out, h = ring(36, 56, 28, m, l)
    b = rod(line(h[1], (83, 28)), "K", 1.5) + rod(line(h[2], (83, 84)), "K", 1.5)
    return b + out + hydroxyl(83, 28) + hydroxyl(83, 84)


def acid(hue="blue"):
    """Short-chain carboxylic acid: a carbon next to a carboxyl group."""
    m, _ = HUE[hue]
    c1, c2, o1, o2 = (16, 72), (47, 54), (47, 16), (82, 73)
    dbl = rod(line((c2[0] - 4.5, c2[1]), (o1[0] - 4.5, o1[1])), "K", 1.0) + rod(line((c2[0] + 4.5, c2[1]), (o1[0] + 4.5, o1[1])), "K", 1.0)
    return (rod(line(c1, c2), m, 5.5) + dbl + rod(line(c2, o2), "K", 1.5)
            + [shape(circ(*c1, 13), m), shape(circ(*c2, 13), m), shape(circ(*o1, 13.5), "W"), label("O", *o1, 15, mn=48)]
            + hydroxyl(*o2))


def co2(hue="grey", y=50):
    m, _ = HUE[hue]
    out = []
    for dy in (-4.5, 4.5):
        out += rod(line((14, y + dy), (86, y + dy)), "K", 1.0)
    return out + [shape(circ(14, y, 12.5), "W"), shape(circ(86, y, 12.5), "W"), shape(circ(50, y, 15), m),
                  label("O", 14, y, 16, mn=50), label("O", 86, y, 16, mn=50), label("C", 50, y, 16, mn=42)]


def co2_water():
    w = rod(line((50, 72), (28, 88)), "K", 1.5) + rod(line((50, 72), (72, 88)), "K", 1.5)
    w += [shape(circ(27, 88, 9), "W"), shape(circ(73, 88, 9), "W"), shape(circ(50, 72, 15), "W"), label("O", 50, 72, 16, mn=42)]
    return co2(y=26) + w


# ---------- process ----------
def reactor(plain=False):
    """Beaker with a water line, bubbles and a stirrer bar; plain=True leaves the water free for drawn contents."""
    inner = [("M", 19, 14), ("L", 19, 82), ("C", 19, 89, 24, 94, 31, 94), ("L", 69, 94), ("C", 76, 94, 81, 89, 81, 82), ("L", 81, 14)]
    foot = [("L", 81, 82), ("C", 81, 89, 76, 94, 69, 94), ("L", 31, 94), ("C", 24, 94, 19, 89, 19, 82), ("Z",)]
    if plain:
        return [flat(inner + [("Z",)], "W"), flat(wave(19, 81, 30, 2.0, 6) + foot, "A"), shape(wave(19, 81, 30, 2.0, 6)),
                shape(inner), shape(rrect(14, 8, 72, 6, 3), "S")]
    return [flat(inner + [("Z",)], "W"), flat(wave(19, 81, 38, 3.2, 4) + foot, "A"),
            flat(wave(19, 81, 66, 3.2, 4) + foot, "S"),
            flat(circ(35, 56, 4.5), "W"), flat(circ(62, 50, 3.2), "W"), flat(circ(50, 66, 3.6), "W"), flat(circ(66, 72, 4.5), "W"),
            shape(wave(19, 81, 38, 3.2, 4)), shape(line((81, 26), (72, 26))), shape(line((81, 48), (72, 48))),
            shape(rrect(34, 80, 32, 8, 4), "W"), shape(inner), shape(rrect(12, 7, 76, 8, 4), "S")]


def oxidant():
    """Reagent bottle; the label carries a peroxide pair (two linked oxygen balls)."""
    body = [("M", 39, 22), ("L", 39, 28), ("C", 39, 37, 19, 38, 19, 54), ("L", 19, 86), ("C", 19, 92, 23, 95, 28, 95),
            ("L", 72, 95), ("C", 77, 95, 81, 92, 81, 86), ("L", 81, 54), ("C", 81, 38, 61, 37, 61, 28), ("L", 61, 22), ("Z",)]
    return [flat(body, "Sd"), flat([("M", 62, 33), ("C", 68, 38, 81, 40, 81, 54), ("L", 81, 86), ("C", 81, 92, 77, 95, 72, 95),
                                    ("L", 62, 95), ("Z",)], "N"),
            shape(body), shape(rrect(33, 5, 34, 18, 4), "M"), shape(rrect(19, 53, 62, 28, 0.01), "W")] \
        + rod(line((39, 67), (61, 67)), "K", 2) + [shape(circ(39, 67, 8.5), "N"), shape(circ(61, 67, 8.5), "N")]


def catalyst():
    """Catalyst grains with facets and active sites."""
    def grain(cx, cy, r, a0, main, light):
        p = [(cx + r * math.cos(math.radians(a0 + 60 * i)), cy + r * math.sin(math.radians(a0 + 60 * i))) for i in range(6)]
        q = [(cx + (x - cx) * 0.36 - r * 0.12, cy + (y - cy) * 0.36 - r * 0.12) for x, y in p]
        return [flat(rpoly(p, r * 0.2), main), flat(rpoly([p[3], p[4], p[5], q[5], q[4], q[3]], 1), light), shape(rpoly(p, r * 0.2))]
    out = grain(73, 30, 21, 12, "Sd", "S") + grain(37, 46, 33, 4, "N", "S") + grain(70, 72, 25, 20, "N", "S")
    return out + [flat(circ(x, y, q), "M") for x, y, q in ((20, 52, 2.6), (29, 63, 3.6), (43, 67, 2.4), (47, 53, 3.4), (57, 44, 2.2),
                                                           (60, 80, 2.4), (72, 84, 3.4), (82, 74, 2.4), (74, 70, 1.8), (80, 38, 2.6), (73, 42, 1.8))]


def electrodes():
    """Two plates, cathode and anode, on a supply."""
    out = [shape(line((28, 30), (28, 12), (40, 12))), shape(line((72, 30), (72, 12), (60, 12))),
           shape(rrect(38, 4, 24, 16, 4), "W"), shape(line((44, 12), (47, 12)), None, "K", 0, 1.4),
           shape(line((53, 12), (58, 12)), None, "K", 0, 1.4), shape(line((55.5, 9.5), (55.5, 14.5)), None, "K", 0, 1.4)]
    for x, a, b in ((16, "N", "S"), (60, "M", "N")):
        out += [flat(rrect(x, 28, 24, 66, 5), a), flat(rrect(x, 28, 10, 66, 5), b), shape(rrect(x, 28, 24, 66, 5))]
    return out + [shape(circ(50, 82, 4), "W"), shape(circ(48, 64, 3.2), "W"), shape(circ(52, 48, 2.6), "W")]


def clock():
    return [shape(rrect(43, 3, 14, 12, 3), "M"), shape(circ(50, 55, 40), "N"), shape(circ(50, 55, 30), "W"),
            flat([("M", 50, 55), ("L", 50, 27), ("C", 65.5, 27, 78, 39.5, 78, 55), ("Z",)], "Sd"),
            shape(line((50, 31), (50, 55), (67, 55)), None, "K", 0, 1.8), shape(circ(50, 55, 2.6), "K")]


# ---------- evidence ----------
def real_water():
    """Grab sample bottle standing in running water, with particles."""
    body = rrect(27, 22, 46, 70, 9)
    out = [flat(body, "W"), flat([("M", 27, 46), *[c for c in wave(27, 73, 46, 2.6, 4)[1:]], ("L", 73, 83), ("C", 73, 88, 69, 92, 64, 92),
                                  ("L", 36, 92), ("C", 31, 92, 27, 88, 27, 83), ("Z",)], "Sd"),
           flat(circ(38, 58, 3.6), "M"), flat(circ(56, 54, 2.8), "M"), shape(circ(62, 63, 3.4), "N"), flat(circ(47, 66, 2.6), "M"),
           shape(wave(27, 73, 46, 2.6, 4)), shape(body), shape(rrect(31, 8, 38, 15, 4), "B")]
    river = wave(3, 97, 76, 4.2, 6) + [("L", 97, 90), ("C", 97, 94, 94, 97, 90, 97), ("L", 10, 97), ("C", 6, 97, 3, 94, 3, 90), ("Z",)]
    return out + [shape(river, "Bl"), shape(wave(10, 90, 88, 2.6, 6), None, "B", 4.2, 0)]


def daphnia():
    """Water flea, the common test animal of acute toxicity tests."""
    body = [("M", 33, 22), ("C", 41, 9, 60, 12, 67, 26), ("C", 84, 40, 85, 68, 68, 82), ("C", 56, 91, 42, 85, 37, 73),
            ("C", 31, 60, 35, 50, 31, 42), ("C", 26, 36, 27, 28, 33, 22), ("Z",)]
    out = rod(line((66, 82), (79, 97)), "Bl", 2.0)
    out += [shape(line((37, 37), (20, 24), (7, 24))), shape(line((20, 24), (10, 11))), shape(line((20, 24), (21, 7)))]
    out += [shape(body, "Bl")]
    out += rod([("M", 41, 38), ("C", 56, 42, 57, 58, 50, 76)], "B", 5.0)
    out += [shape(circ(68, 44, 6), "W"), shape(circ(71, 57, 6), "W"), shape(circ(65, 69, 6), "W")]
    return out + [flat(circ(42, 25, 7), "K"), flat(circ(39.8, 22.6, 2.2), "W")]


def model():
    """A data table feeding a fitted curve."""
    out = [shape(rrect(5, 8, 56, 60, 5), "W"), flat(rrect(5, 8, 56, 15, 5), "P"), flat([("M", 5, 16), ("L", 61, 16), ("L", 61, 23), ("L", 5, 23), ("Z",)], "P"),
           shape(line((5, 23), (61, 23))), shape(line((5, 38), (61, 38))), shape(line((5, 53), (61, 53))),
           shape(line((24, 23), (24, 68))), shape(line((42, 23), (42, 68))), shape(rrect(5, 8, 56, 60, 5))]
    out += [shape(rrect(33, 34, 62, 60, 5), "W"), shape(line((43, 43), (43, 84), (87, 84)))]
    curve = [("M", 46, 80), ("C", 54, 52, 64, 50, 86, 47)]
    return out + [shape(curve, None, "P", 3.6, 0)] + [shape(circ(x, y, 4.8), "Pl") for x, y in ((51, 72), (58, 56), (70, 55), (81, 45))]


def lens(hue="blue"):
    m, l = HUE[hue]
    handle = line((69, 69), (90, 90))
    return rod(line((62, 62), (72, 72)), "N", 7) + rod(handle, "M", 13) + [shape(circ(40, 40, 33), m), shape(circ(40, 40, 24), "W"),
        shape([("M", 23, 40), ("C", 23, 30.5, 30.5, 23, 40, 23)], None, l, 5.5, 0)]


# ---------- second batch (Figures 1, 4, 5 and the SI figure): data, validation, evidence of mechanism, by-products ----------
def paper(hue="grey", back=False, fill=None, ink=None):
    """A page with a folded corner; back=True puts a second page behind it; fill colors the page, ink its lines and fold."""
    m, l = HUE[hue]

    def page(x, y, f):
        d = [("M", x + 5, y), ("L", x + 38, y), ("L", x + 56, y + 18), ("L", x + 56, y + 71), ("C", x + 56, y + 74, x + 54, y + 76, x + 51, y + 76),
             ("L", x + 5, y + 76), ("C", x + 2, y + 76, x, y + 74, x, y + 71), ("L", x, y + 5), ("C", x, y + 2, x + 2, y, x + 5, y), ("Z",)]
        return [shape(d, f), shape([("M", x + 38, y), ("L", x + 38, y + 18), ("L", x + 56, y + 18), ("Z",)], ink or m)]
    x, y = (28, 18) if back else (22, 12)
    m = ink or m
    out = (page(14, 6, l) if back else []) + page(x, y, fill or "W")
    return out + [flat(rrect(x + 10, y + 30 + 13 * i, w, 6, 3), m) for i, w in enumerate((36, 36, 24))]


def table(hue="grey"):
    m, _ = HUE[hue]
    body = rrect(7, 15, 86, 70, 6)
    return [shape(body, "W"), flat(rrect(7, 15, 86, 18, 6), m), flat([("M", 7, 24), ("L", 93, 24), ("L", 93, 33), ("L", 7, 33), ("Z",)], m)] \
        + [shape(line((7, y), (93, y))) for y in (33, 50, 67)] + [shape(line((x, 33), (x, 85))) for x in (36, 64)] + [shape(body)]


def search(hue="grey"):
    """A lens over pages: the literature search."""
    s = [{**L, "d": [(c, *[12 + v * 0.8 if i % 2 == 0 else 2 + v * 0.8 for i, v in enumerate(vs)]) for c, *vs in L["d"]]} for L in paper(hue, True)]
    k = [{**L, "d": [(c, *[(0 if i % 2 == 0 else 30) + (100 - v if i % 2 == 0 else v) * 0.68 for i, v in enumerate(vs)]) for c, *vs in L["d"]],
          "sw": (L["sw"][0] * 0.68, L["sw"][1])} for L in lens(hue)]
    return s + k


CELLS = {"random": ((0, 1), (1, 3), (2, 0), (3, 2), (4, 1)), "cv": tuple((c, r) for c in (1, 3) for r in range(4)),
         "grouped": tuple((4, r) for r in range(4)), "pooled": tuple((c, r) for c in range(5) for r in range(4)), "none": ()}


def split(kind="random", main="M", light="S"):
    """A data table whose test rows or cells are filled: how a score was computed."""
    out = [shape(rrect(4, 14, 92, 72, 6), "W")]
    for c in range(5):
        for r in range(4):
            out.append(flat(rrect(10.5 + 16.4 * c, 19.5 + 15.8 * r, 13.4, 13, 2), main if (c, r) in CELLS[kind] else light))
    if kind == "none":
        out += [shape(line((12, 80), (88, 20)), None, main, 0, 2.2)]
    return out + [shape(rrect(4, 14, 92, 72, 6))]


def studies(kind="random", main="R"):
    """Rows of four source studies A to D, six records each: the test records are filled, scattered or one whole study."""
    test = {"random": {(0, 4), (1, 1), (2, 5), (3, 2)}, "grouped": {(3, c) for c in range(6)}}[kind]
    out = []
    for r, s in enumerate("ABCD"):
        out.append(label(s, 8, 14 + 24 * r, 15, pt=10))
        for c in range(6):
            out.append(shape(rrect(18 + 13.6 * c, 5 + 24 * r, 11.8, 18, 3), main if (r, c) in test else "W", pt=0.9))
    return out


def shap(hue="red"):
    """Attribution bars: which inputs moved the model's output."""
    m, l = HUE[hue]
    return [shape(rrect(18, y, w, 15, 3), f) for y, w, f in ((8, 76, m), (30, 54, m), (52, 36, l), (74, 18, l))] + [shape(line((18, 3), (18, 95)), None, "K", 0, 1.6)]


def epr(hue="grey"):
    """An EPR spectrum, the 1:2:2:1 quartet of a spin adduct of the hydroxyl radical."""
    m, l = HUE[hue]
    d = [("M", 10, 50)]
    for x, a in ((20, 13), (39, 27), (58, 27), (77, 13)):
        d += [("L", x - 6, 50), ("C", x - 3, 50, x - 3.6, 50 - a, x - 2, 50 - a), ("C", x - 0.5, 50 - a, x + 0.5, 50 + a, x + 2, 50 + a),
              ("C", x + 3.6, 50 + a, x + 3, 50, x + 6, 50)]
    return [shape(rrect(4, 14, 92, 72, 6), "W"), shape(d + [("L", 90, 50)], None, "M", 0, 2.0)]


def ms(hue="blue"):
    """A mass spectrum: products identified."""
    m, l = HUE[hue]
    out = [shape(rrect(4, 12, 92, 76, 6), "W")]
    for x, h, f in ((20, 22, l), (33, 44, m), (46, 16, l), (59, 56, m), (72, 28, l), (84, 12, l)):
        out.append(shape(rrect(x - 4, 78 - h, 8, h, 1.5), f, pt=0.9))
    return out + [shape(line((11, 78), (90, 78)))]


def metal(hue="blue"):
    """Ions leaving a catalyst grain: dissolved metal."""
    m, _ = HUE[hue]
    p = [(34 + 31 * math.cos(math.radians(6 + 60 * i)), 62 + 31 * math.sin(math.radians(6 + 60 * i))) for i in range(6)]
    out = [shape(rpoly(p, 6), "N"), flat(circ(24, 56, 3.4), "M"), flat(circ(38, 70, 4), "M"), flat(circ(42, 50, 2.6), "M"), flat(circ(26, 74, 2.6), "M")]
    for x, y, r in ((72, 68, 13), (60, 26, 15), (86, 38, 11)):
        out += [shape(circ(x, y, r), m), shape(line((x - r * 0.48, y), (x + r * 0.48, y)), None, "W", 0, 1.5), shape(line((x, y - r * 0.48), (x, y + r * 0.48)), None, "W", 0, 1.5)]
    return out


def bolt(hue="blue"):
    m, l = HUE[hue]
    return [shape(circ(50, 50, 44), l), shape(rpoly([(57, 13), (28, 55), (47, 55), (41, 87), (72, 43), (53, 43), (63, 13)], 3), m)]


def halogen(hue="red"):
    """A halogenated ring: by-products where halides are present."""
    m, l = HUE[hue]
    out, h = ring(38, 60, 29, m, l)
    return rod(line(h[1], (78, 24)), "K", 1.5) + out + [shape(circ(80, 22, 16), m), label("X", 80, 22, 18, color="W", mn=44)]


def gauge(hue="grey"):
    """A dial: the model score."""
    m, l = HUE[hue]
    arc = [("M", 8, 70), ("C", 8, 46.8, 26.8, 28, 50, 28), ("C", 73.2, 28, 92, 46.8, 92, 70)]
    return [shape(arc, None, "K", 17, 2 * LW), shape(arc, None, l, 17, 0), shape([("M", 50, 28), ("C", 73.2, 28, 92, 46.8, 92, 70)], None, m, 17, 0),
            shape(line((50, 70), (70, 42)), None, "K", 0, 2.4), shape(circ(50, 70, 8), "M")]


def tick(hue="grey"):
    """A check mark in a disk."""
    m, _ = HUE[hue]
    return [shape(circ(50, 50, 42), m), shape(line((30, 52), (44, 67), (71, 35)), None, "W", 10, 0)]


def rerun(hue="grey"):
    """A beaker with a check mark: the model-selected setting run again."""
    r = [{**L, "d": [(c, *[v * 0.86 + (0 if i % 2 == 0 else 2) for i, v in enumerate(vs)]) for c, *vs in L["d"]]} for L in reactor()]
    t = [{**L, "d": [(c, *[(52 if i % 2 == 0 else 52) + v * 0.48 for i, v in enumerate(vs)]) for c, *vs in L["d"]], "sw": (L["sw"][0] * 0.48, L["sw"][1])} for L in tick(hue)]
    return r + t


NAMES = {"reactor": reactor, "oxidant": oxidant, "catalyst": catalyst, "electrodes": electrodes, "clock": clock,
         "parent": parent, "parent_ghost": parent_ghost, "aromatic": aromatic, "acid": acid, "co2": co2,
         "co2_water": co2_water, "paper": paper, "table": table, "search": search, "split": split,
         "studies": studies, "shap": shap, "epr": epr, "ms": ms, "metal": metal, "bolt": bolt, "halogen": halogen, "gauge": gauge,
         "tick": tick, "rerun": rerun, "real_water": real_water, "daphnia": daphnia, "model": model, "lens": lens}


def element(name, **k):
    return NAMES[name](**k)


# ---------- species coins: height fixed, width follows the formula ----------
SPECIES = {"oh": ("•OH", "radical"), "so4": ("SO_4•^−", "radical"), "1o2": ("^1O_2", "selective"), "cl": ("Cl^−", "anion"),
           "hco3": ("HCO_3^−", "anion"), "br": ("Br^−", "anion"), "bro3": ("BrO_3^−", "hazard"),
           "clo3": ("ClO_3^−", "hazard"), "o3": ("O_3", "selective"), "co3": ("CO_3^{2−}", "anion")}
COIN = {"radical": ("M", "W"), "selective": ("N", "K"), "anion": ("Rl", "K"), "hazard": ("R", "W")}


def coin(key, h, text_width):
    """Layers of a species coin of height h points (grid = points, origin at the centre); text_width(markup, size, bold)
    is supplied by the renderer. Returns layers and width."""
    t, kind = SPECIES[key]
    fill, ink = COIN[kind]
    size = max(10.0, 0.4 * h)
    w = max(h, text_width(t, size, True) + 0.34 * h)
    return [shape(rrect(-w / 2, -h / 2, w, h, h / 2), fill), label(t, 0, 0, size, color=ink)], w


# ---------- formula markup: _ subscript, ^ superscript, {} groups, ~k~ italic ----------
def parse(s):
    """Runs of (kind, text, italic); kind n (on the line), sub or sup."""
    out, buf, it, i = [], "", False, 0

    def flush():
        nonlocal buf
        if buf:
            out.append(("n", buf, it)); buf = ""
    while i < len(s):
        c = s[i]
        if c == "~":
            flush(); it = not it; i += 1
        elif c in "_^":
            flush(); i += 1
            if s[i] == "{":
                j = s.index("}", i); g = s[i + 1:j]; i = j + 1
            else:
                g = s[i]; i += 1
            out.append(("sub" if c == "_" else "sup", g, it))
        else:
            buf += c; i += 1
    flush()
    return out


def plain(s):
    """The markup string without its marks, for word counts."""
    return "".join(t for _, t, _ in parse(s))


def pieces(s, size, width):
    """(text, font size, dx, dy, italic) for each run, dx from the left end and dy from the baseline (y down);
    width(text, size, italic) comes from the renderer. A subscript and a superscript follow each other (not stacked: in
    bold at 7 pt the stacked digits of CO3 2- touch)."""
    dx, out = 0.0, []
    for kind, t, it in parse(s):
        if kind == "n":
            out.append((t, size, dx, 0.0, it)); dx += width(t, size, it)
        else:
            out.append((t, size * 0.7, dx, (0.18 if kind == "sub" else -0.36) * size, it))
            dx += width(t, size * 0.7, it) + 0.03 * size
    return out, dx
