# -*- coding: utf-8 -*-
"""POST HOC (protocol section 12, 2026-12-14): the section 10 counts and ranges again without A731.

Why: A731 stays in the main numbers; the model-side refit
also reports the numbers without it, labelled post hoc. In A731's printed design table, 20 of the 29 rows have the TOC
removal exactly 5.00 percentage points below the ciprofloxacin removal.

How: the same section 10 code as fit_refit_20261214.py (copied below, reading the written CSVs instead of the in-memory
rows). The script first recomputes the summary for all 12 studies and stops unless it is byte-identical to
fit_20261214/summary.csv; only then it writes the summary without A731. The fit outputs are not changed.

Usage (the reading computer, stdlib only): python3.11 -B endpoint_refit/scripts/summary_post_hoc_20261214.py
Output: endpoint_refit/fit_20261214_posthoc/summary_without_A731.csv
"""
import csv
import io
import sys
from pathlib import Path

REFIT = Path(__file__).resolve().parents[1]
FIT = REFIT / "fit_20261214"
OUT = REFIT / "fit_20261214_posthoc"
FACTOR_KIND = {"A354": "catalyst preparation variables"}     # as in fit_refit_20261214.py
EXCLUDE = "A731"


def load(name):
    with open(FIT / name, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def fmt(x):                                                   # fmt() of fit_refit_20261214.py without numpy types
    if x is None:
        return ""
    if isinstance(x, bool):
        return str(x)
    if isinstance(x, int):
        return str(x)
    if isinstance(x, str):
        return x
    x = float(x)
    return "0" if x == 0 else f"{x:.6g}"


def summary(res_rows, peq_rows):
    t = lambda s: s == "True"

    def rng_of(key, rows):
        v = [float(r[key]) for r in rows if r.get(key) not in (None, "")]
        return (min(v), max(v)) if v else (None, None)
    summ = []
    groups = {"all": res_rows, "printed values only": [r for r in res_rows if "figure-read" not in r["flags"]],
              "poor fit": [r for r in res_rows if t(r["poor_fit"])],
              "operating conditions only (without A354)": [r for r in res_rows if r["id"] not in FACTOR_KIND]}
    for gname, rs in groups.items():
        summ.append({"group": gname, "name": "studies", "value": len(rs)})
        summ.append({"group": gname, "name": "same optimum", "value": sum(t(r["same_optimum"]) for r in rs)})
        summ.append({"group": gname, "name": "different optimum", "value": sum(not t(r["same_optimum"]) for r in rs)})
    rs = res_rows
    for key in ("carbon_given_up_pp", "distance", "near_max_C_span", "near_max_fraction"):
        lo_, hi_ = rng_of(key, rs)
        summ.append({"group": "all", "name": f"{key} min", "value": lo_})
        summ.append({"group": "all", "name": f"{key} max", "value": hi_})
    pp = [r for r in rs if r["parent_given_up_unit"] == "pp"]
    lo_, hi_ = rng_of("parent_given_up", pp)
    summ.append({"group": "all, parent as removal", "name": "parent_given_up_pp min", "value": lo_})
    summ.append({"group": "all, parent as removal", "name": "parent_given_up_pp max", "value": hi_})
    for cls in ("yes", "tied", "no"):
        sub = [r for r in rs if r["swap_first_choice"] == cls]
        summ.append({"group": f"endpoint-swap first choice = {cls}", "name": "studies", "value": len(sub)})
        summ.append({"group": f"endpoint-swap first choice = {cls}", "name": "refit same optimum",
                     "value": sum(t(r["same_optimum"]) for r in sub)})
    used = [r for r in peq_rows if r["status"] == "used"]
    summ.append({"group": "authors' equations", "name": "studies with both equations used", "value": len(used)})
    summ.append({"group": "authors' equations", "name": "same optimum", "value": sum(t(r["same_optimum"]) for r in used)})
    summ.append({"group": "authors' equations", "name": "agrees with the refit on same/different",
                 "value": sum(r["same_optimum"] == r["refit_same_optimum"] for r in used)})
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["group", "name", "value"])
    for r in summ:
        w.writerow([fmt(r.get(h)) for h in ("group", "name", "value")])
    return buf.getvalue()


def main():
    res, peq = load("results.csv"), load("paper_equations.csv")
    if summary(res, peq) != (FIT / "summary.csv").read_text(encoding="utf-8"):
        sys.exit("the recomputed 12-study summary differs from fit_20261214/summary.csv: stop")
    print("12-study summary reproduced byte for byte")
    OUT.mkdir(exist_ok=True)
    text = summary([r for r in res if r["id"] != EXCLUDE], [r for r in peq if r["id"] != EXCLUDE])
    (OUT / "summary_without_A731.csv").write_text(text, encoding="utf-8")
    print(text)
    print("POSTHOC_DONE")


if __name__ == "__main__":
    main()
