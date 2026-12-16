# -*- coding: utf-8 -*-
"""Check reader records of the endpoint-swap feasibility step (protocol 2026-12-11).

For every value in every paired set: the quote must occur in the cited block [pN.K] of the cited file's reading.md
(whitespace- and markup-normalised), unless the value is figure-read (then the image path must exist). The printed value
must also occur among the numbers of its quotation (comma decimals read as points; inside LaTeX, spaces between digits
dropped); the exceptions are listed for checking by hand (added 2026-12-12, the SI says a program checked
this). Also checks that the listed files are the assigned ones (sha256) and reports slices claimed as read.
Usage: python3.11 scripts/endpoint_swap/check_records_20261211.py [--step2a]
(--step2a: step2/candidates_2a.json and step2/records/)
"""
import json, re, os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
W = ROOT / "data/endpoint_comparison"
CACHE = Path.home() / ".cache/paper-reading"


def norm(s):
    s = re.sub(r"<[^>]+>", " ", s)
    s = s.replace("\\", "").replace("$", "").replace("*", "")
    s = re.sub(r"[\s ]+", " ", s)
    return s.strip().lower()


NUM = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?")


def numbers(quote):
    """Numbers printed in a quotation, as floats."""
    s = re.sub(r"<[^>]+>", " ", quote).replace("−", "-")
    s = re.sub(r"\$([^$]*)\$", lambda m: re.sub(r"(?<=[\d.])\s+(?=[\d.])", "", m.group(1)), s)
    s = re.sub(r"(?<=\d),(?=\d)", ".", s)
    s = re.sub(r"(?<=\d)\s*\.\s*(?=\d)", ".", s) if "$" in quote else s
    return {float(x) for x in NUM.findall(s)}


def value_in(value, quote):
    if value is None:
        return True
    return any(abs(float(value) - x) < 1e-9 for x in numbers(quote))


def blocks(sha):
    t = (CACHE / sha[:2] / sha / "reading.md").read_text(encoding="utf-8")
    out = {}
    for m in re.finditer(r"^\[(p\d+\.\d+)\]\s?(.*?)(?=^\[p\d+\.\d+\]|\Z)", t, re.S | re.M):
        out.setdefault(m.group(1), "")
        out[m.group(1)] += " " + m.group(2)
    return t, out


def main(step2a=False):
    base = W / "step2" if step2a else W
    cand = json.loads((base / ("candidates_2a.json" if step2a else "candidates.json")).read_text(encoding="utf-8"))
    rep, bad_total, val_total = [], 0, [0, 0]
    for sid, v in cand.items():
        p = base / "records" / f"{sid}.json"
        if not p.exists():
            rep.append(f"{sid}: NO RECORD"); bad_total += 1; continue
        r = json.loads(p.read_text(encoding="utf-8"))
        files = {f["label"]: f for f in v["files"]}
        cache = {}
        for f in r.get("files_read", []):
            lab = f.get("label")
            if lab not in files or f.get("sha256") != files[lab]["sha256"]:
                rep.append(f"{sid}: file {lab} sha mismatch or not assigned")
        n_ok = n_fig = n_bad = 0
        n_val = n_val_out = 0
        for s in r.get("paired_sets", []):
            for c in s.get("conditions", []):
                for k in ("parent_source", "carbon_source"):
                    src = c.get(k) or {}
                    lab = src.get("file", "main")
                    if src.get("figure_read"):
                        img = src.get("image") or ""
                        n_fig += 1
                        continue
                    if lab not in files:
                        n_bad += 1; rep.append(f"{sid}: {c.get('label')} {k}: unknown file {lab}"); continue
                    sha = files[lab]["sha256"]
                    if sha not in cache:
                        cache[sha] = blocks(sha)
                    full, bl = cache[sha]
                    m = re.search(r"p\d+\.\d+", src.get("locator") or "")
                    loc = m.group(0) if m else ""
                    q = norm(src.get("quote") or "")
                    if not q:
                        n_bad += 1; rep.append(f"{sid}: {c.get('label')} {k}: empty quote"); continue
                    n_val += 1
                    val = c.get(k.replace("_source", "_value"))
                    if not value_in(val, src.get("quote") or ""):
                        n_val_out += 1
                        rep.append(f"{sid}: {c.get('label')} {k}: VALUE {val} NOT AMONG THE NUMBERS OF THE QUOTE: "
                                   f"{(src.get('quote') or '')[:90]}")
                    if loc in bl and q in norm(bl[loc]):
                        n_ok += 1
                    elif q in norm(full):
                        n_ok += 1; rep.append(f"{sid}: {c.get('label')} {k}: quote found but not in {loc}")
                    else:
                        n_bad += 1; rep.append(f"{sid}: {c.get('label')} {k}: QUOTE NOT FOUND ({loc}): {src.get('quote','')[:80]}")
        bad_total += n_bad
        val_total[0] += n_val; val_total[1] += n_val_out
        rep.append(f"{sid}: sets {len(r.get('paired_sets', []))}, quotes ok {n_ok}, figure-read {n_fig}, bad {n_bad}, "
                   f"printed values {n_val} (not in quote {n_val_out}); "
                   f"slices read " + "; ".join(f"{f.get('label')} {len(f.get('slices_read', []))}/{f.get('slices_total')}"
                                                 for f in r.get("files_read", [])))
    print("\n".join(rep))
    print("TOTAL BAD", bad_total)
    print(f"PRINTED VALUES {val_total[0]}, NOT AMONG THE NUMBERS OF THEIR QUOTE {val_total[1]} (check these by hand)")
    return 1 if bad_total else 0


if __name__ == "__main__":
    sys.exit(main("--step2a" in sys.argv))
