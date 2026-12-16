"""Text helpers for the SVG schematics: width of Arial text, word wrap, and sub- and superscripts drawn as Arial tspans
(so no glyph falls back to another font)."""
from __future__ import annotations

from html import escape

from PIL import ImageFont

ARIAL = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 100)
SCRIPT = {"¹": ("super", "1"), "₂": ("sub", "2"), "ₓ": ("sub", "x")}


def width(s: str, size: float = 10, bold: bool = False) -> float:
    """Printed width in points of s in Arial at size (bold approximated)."""
    return ARIAL.getlength(s) / 100 * size * (1.06 if bold else 1.0)


def wrap(s: str, w: float, size: float = 10) -> list[str]:
    """Greedy word wrap of s to lines no wider than w points; a no-break space (U+00A0) never breaks."""
    out, line = [], ""
    for word in (t for t in s.split(" ") if t):          # only ordinary spaces break; NBSP keeps words together
        trial = f"{line} {word}".strip()
        if width(trial, size) <= w or not line:
            line = trial
        else:
            out.append(line)
            line = word
    return out + [line] if line else out


def keep(s: str) -> str:
    """Bind a trailing count to the word before it ('treatment test 12' never breaks before '12')."""
    head, _, tail = s.rpartition(" ")
    return f"{head}\u00a0{tail}" if head and tail.rstrip(",.;:)").isdigit() else s


def rich(s: str, size: float = 10) -> str:
    """Escaped SVG text with the characters of SCRIPT as raised or lowered Arial tspans."""
    out = escape(s).replace("\u00a0", " ")
    for ch, (shift, glyph) in SCRIPT.items():
        out = out.replace(ch, f'<tspan baseline-shift="{shift}" font-size="{size * 0.7:.1f}">{glyph}</tspan>')
    return out
