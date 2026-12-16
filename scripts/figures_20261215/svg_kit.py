"""SVG canvas for the schematics (points, y down), Arial metrics read from the font file, checks on every text
(floor 10 pt, inside the canvas, no two texts overlapping), and a 300 dpi PNG from headless Chrome as in
scripts/figures/fig1_framework.py. Standard library only."""
import struct
import subprocess
import tempfile
import zlib
from html import escape
from pathlib import Path

import elements as el
from elements import COL, LW

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
DPI = 300


class Font:
    def __init__(self, path):
        b = Path(path).read_bytes()
        tabs = {b[12 + 16 * i:16 + 16 * i].decode(): struct.unpack(">II", b[20 + 16 * i:28 + 16 * i]) for i in range(struct.unpack(">H", b[4:6])[0])}
        o = tabs["head"][0]; self.upm = struct.unpack(">H", b[o + 18:o + 20])[0]
        nh = struct.unpack(">H", b[tabs["hhea"][0] + 34:tabs["hhea"][0] + 36])[0]
        h = tabs["hmtx"][0]; self.adv = [struct.unpack(">H", b[h + 4 * i:h + 4 * i + 2])[0] for i in range(nh)]
        c = tabs["cmap"][0]; self.map = {}
        for i in range(struct.unpack(">H", b[c + 2:c + 4])[0]):
            so = c + struct.unpack(">I", b[c + 8 + 8 * i:c + 12 + 8 * i])[0]
            if struct.unpack(">H", b[so:so + 2])[0] != 4:
                continue
            n = struct.unpack(">H", b[so + 6:so + 8])[0] // 2
            U = lambda off: struct.unpack(f">{n}H", b[so + off:so + off + 2 * n])
            end, start, delta, ro = U(14), U(16 + 2 * n), U(16 + 4 * n), U(16 + 6 * n)
            for k in range(n):
                for ch in range(start[k], min(end[k], 0xFFFE) + 1):
                    if ro[k] == 0:
                        g = (ch + delta[k]) & 0xFFFF
                    else:
                        p = so + 16 + 6 * n + 2 * k + ro[k] + 2 * (ch - start[k])
                        g = struct.unpack(">H", b[p:p + 2])[0]
                        g = (g + delta[k]) & 0xFFFF if g else 0
                    if g:
                        self.map[ch] = g

    def width(self, s, size):
        assert all(ord(c) in self.map for c in s), f"glyph missing in Arial: {s!r}"
        return sum(self.adv[min(self.map[ord(c)], len(self.adv) - 1)] for c in s) / self.upm * size


_D = "/System/Library/Fonts/Supplemental/"
FONTS = {(b, i): Font(_D + f) for b, i, f in ((False, False, "Arial.ttf"), (True, False, "Arial Bold.ttf"),
                                              (False, True, "Arial Italic.ttf"), (True, True, "Arial Bold Italic.ttf"))}


def text_width(markup, size, bold=False):
    return el.pieces(markup, size, lambda t, s, it: FONTS[bold, it].width(t, s))[1]


class Canvas:
    def __init__(self, w, h):
        self.w, self.h, self.body, self.texts, self.defs = w, h, [], [], []

    def raw(self, s):
        self.body.append(s)

    def path(self, d, fill="none", stroke="none", sw=LW, dash=None, opacity=None, join="round"):
        s = " ".join(c + ",".join(f"{v:.2f}" for v in vs) for c, *vs in d)
        ex = (f' stroke-dasharray="{dash[0]},{dash[1]}"' if dash else "") + (f' opacity="{opacity}"' if opacity else "")
        self.body.append(f'<path d="{s}" fill="{fill}" stroke="{stroke}" stroke-width="{sw:.2f}" stroke-linecap="round" '
                         f'stroke-linejoin="{join}"{ex}/>')

    def text(self, x, y, markup, size=10, bold=False, color="#2F2F2F", anchor="start", kind="word", back=None):
        """Markup text whose middle height is at y (baseline = y + 0.36 size, as in mpl_schematic.chem)."""
        if size < 10:
            raise SystemExit(f"text below 10 pt: {markup!r} {size}")
        ps, w = el.pieces(markup, size, lambda t, s, it: FONTS[bold, it].width(t, s))
        x0 = x - {"start": 0, "middle": w / 2, "end": w}[anchor]
        base = y + 0.36 * size
        if back:   # a patch of the zone colour, so that a guide line does not run through the text
            self.path(el.rrect(x0 - 2, y - 0.5 * size, w + 4, size, 0.01), back)
        for t, sz, dx, dy, it in ps:
            self.body.append(f'<text x="{x0 + dx:.2f}" y="{base + dy:.2f}" font-family="Arial" font-size="{sz:.2f}" '
                             f'font-weight="{"bold" if bold else "normal"}" font-style="{"italic" if it else "normal"}" fill="{color}" xml:space="preserve">{escape(t)}</text>')
        self.texts.append(dict(t=el.plain(markup), box=(x0, y - 0.42 * size, x0 + w, y + 0.42 * size), size=size, kind=kind))
        return x0 + w

    def draw(self, layers, cx, cy, size, kind="element", opacity=None):
        """An element centred at (cx, cy), size points across its 100-unit grid."""
        k = size / 100
        if opacity:
            self.raw(f'<g opacity="{opacity}">')
        for L in layers:
            if "t" in L:
                if size >= L["min"]:
                    self.text(cx + (L["x"] - 50) * k, cy + (L["y"] - 50) * k, L["t"], max(L["pt"], L["u"] * k), L["weight"] == "bold",
                              COL[L["color"]], L["anchor"], kind)
                continue
            d = [(c, *[(cx if i % 2 == 0 else cy) + (v - 50) * k for i, v in enumerate(vs)]) for c, *vs in L["d"]]
            self.path(d, COL[L["fill"]] if L["fill"] else "none", COL[L["stroke"]] if L["stroke"] else "none",
                      L["sw"][0] * k + L["sw"][1], L["dash"])
        if opacity:
            self.raw("</g>")

    def coin(self, key, cx, cy, h=26, opacity=None):
        layers, w = el.coin(key, h, text_width)
        if opacity:
            self.raw(f'<g opacity="{opacity}">')
        for L in layers:
            if "t" in L:
                self.text(cx, cy, L["t"], L["u"], True, COL[L["color"]], "middle", "formula")
            else:
                self.path([(c, *[(cx if i % 2 == 0 else cy) + v for i, v in enumerate(vs)]) for c, *vs in L["d"]], COL[L["fill"]], COL["K"], LW)
        if opacity:
            self.raw("</g>")
        return w

    def zone(self, x, y, w, h, stroke, fill):
        self.path(el.rrect(x, y, w, h, 8), fill, stroke, 1.1, (4.5, 3))

    def arrow(self, x0, y0, x1, y1, color, w=7.0, head=16.0, hl=11.0, outline=True):
        """Solid block arrow from (x0, y0) to (x1, y1)."""
        import math
        L = math.hypot(x1 - x0, y1 - y0)
        pts = [(0, -w / 2), (L - hl, -w / 2), (L - hl, -head / 2), (L, 0), (L - hl, head / 2), (L - hl, w / 2), (0, w / 2)]
        a = math.atan2(y1 - y0, x1 - x0)
        P = [(x0 + x * math.cos(a) - y * math.sin(a), y0 + x * math.sin(a) + y * math.cos(a)) for x, y in pts]
        self.path(el.rpoly(P, 1.6), color, COL["K"] if outline else "none", LW)

    # ---------- checks, files ----------
    def check(self):
        bad = []
        for i, a in enumerate(self.texts):
            x0, y0, x1, y1 = a["box"]
            if x0 < 1 or y0 < 1 or x1 > self.w - 1 or y1 > self.h - 1:
                bad.append(f"outside the canvas: {a['t']!r}")
            for b in self.texts[i + 1:]:
                u0, v0, u1, v1 = b["box"]
                if min(x1, u1) - max(x0, u0) > 0.3 and min(y1, v1) - max(y0, v0) > 0.3:
                    bad.append(f"overlap: {a['t']!r} / {b['t']!r}")
        if bad:
            print("CHECK:", *bad, sep="\n  ")
        return bad

    def counts(self):
        """Words on the figure: plain words, numbers with their units, formulas and letters inside elements apart."""
        c = {}
        for t in self.texts:
            c.setdefault(t["kind"], []).append(t["t"])
        return {k: (sum(len(s.split()) for s in v), v) for k, v in c.items()}

    def save(self, png):
        """Write the PNG and, beside it, the SVG it was rendered from."""
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}pt" height="{self.h}pt" viewBox="0 0 {self.w} {self.h}">'
               f'<defs>{"".join(self.defs)}</defs><rect width="{self.w}" height="{self.h}" fill="white"/>' + "\n".join(self.body) + "</svg>")
        sp = Path(png).with_suffix(".svg"); sp.write_text(svg, encoding="utf-8")
        cw, ch = round(self.w / 72 * 96), round(self.h / 72 * 96)
        html = (f'<html><body style="margin:0;background:white"><img src="{sp.resolve().as_uri()}" '
                f'style="width:{cw}px;height:{ch}px;display:block"></body></html>')
        png = Path(png).resolve()
        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / "page.html"; page.write_text(html, encoding="utf-8")
            subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
                            f"--force-device-scale-factor={DPI / 96}", f"--window-size={cw},{ch}", f"--screenshot={png}",
                            page.as_uri()], check=True, capture_output=True)
        b = png.read_bytes()   # write the 300 dpi tag (pHYs) after IHDR
        i = 8 + 12 + struct.unpack(">I", b[8:12])[0]
        ppm = round(DPI / 0.0254)
        ck = b"pHYs" + struct.pack(">IIB", ppm, ppm, 1)
        png.write_bytes(b[:i] + struct.pack(">I", 9) + ck + struct.pack(">I", zlib.crc32(ck)) + b[i:])
        print(png.name, struct.unpack(">II", b[16:24]), f"{self.w / 72:.2f} x {self.h / 72:.2f} in")
