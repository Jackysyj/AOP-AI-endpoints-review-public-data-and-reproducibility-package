# -*- coding: utf-8 -*-
"""Model-side refit: copy the endpoint-swap result of each eligible study into endpoint_refit/, so the fitting script
reads files of that folder only.

Reads (read only):
  - endpoint_refit/out_20261214_b1b2b3/eligibility.csv (eligible studies)
  - the endpoint-swap outcomes file (default data/endpoint_comparison/working/
    endswap_step1_2a_2b_outcomes_si_all_b1b2b3_20261214.csv), primary sets only
  - scripts/endpoint_swap/analyze_step2b_20261213.py: first_class() (yes / tied / no, the Table S13 classes), imported,
    not copied; no bytecode is written
Writes endpoint_refit/fit_inputs_20261214/swap_rows.csv (one row per eligible study) and prints the SHA-256 of
the inputs.
Usage: python3.11 -B endpoint_refit/scripts/prep_swap_rows_20261214.py [--outcomes CSV]
Standard library only.
"""
import argparse, csv, hashlib, importlib.util, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REFIT = ROOT / "endpoint_refit"
COLS = ["id", "set", "n", "parent_type", "carbon_type", "solution", "parent_best", "carbon_best", "same_choice",
        "parent_best_tied_n", "carbon_given_up_pp", "carbon_at_parent_best_min", "carbon_at_parent_best_max", "spearman"]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outcomes", default=str(ROOT / "data/endpoint_comparison/working/"
                                              "endswap_step1_2a_2b_outcomes_si_all_b1b2b3_20261214.csv"))
    ap.add_argument("--eligibility", default=str(REFIT / "out_20261214_b1b2b3/eligibility.csv"))
    ap.add_argument("--out", default=str(REFIT / "fit_inputs_20261214/swap_rows.csv"))
    a = ap.parse_args()
    sys.dont_write_bytecode = True
    p = ROOT / "scripts/endpoint_swap/analyze_step2b_20261213.py"
    spec = importlib.util.spec_from_file_location("s2b", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    el = [r["id"] for r in csv.DictReader(open(a.eligibility, encoding="utf-8")) if r["eligible"] == "True"]
    prim = {r["id"]: r for r in csv.DictReader(open(a.outcomes, encoding="utf-8")) if r["role"] == "primary"}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(COLS + ["first_choice_class"])
        for sid in sorted(el):
            r = prim[sid]
            w.writerow([r[c] for c in COLS] + [m.first_class(r)])
    print(f"{len(el)} studies -> {a.out}")
    for q in (a.outcomes, a.eligibility, p, a.out):
        print(f"sha256 {sha(q)[:16]}  {Path(q).relative_to(ROOT)}")


if __name__ == "__main__":
    main()
