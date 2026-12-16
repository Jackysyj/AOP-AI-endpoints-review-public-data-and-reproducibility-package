#!/usr/bin/env python3
"""Full text (sample-100 coded table) against the abstract-only coding of the same studies
(data/tables/abstract_six_checks_734_20261122.csv). For each check: how many
full-text "yes" the abstract coding has as yes / unclear / no, and abstract "yes" that the full text does not
support. Eligible sampled studies only. Writes data/tables/sample100_vs_abstract_20261122.csv."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAIRS = [("TOC or COD", "toc_cod", "toc_cod"), ("Products identified", "products", "products"),
         ("Toxicity bioassay", "bioassay", "toxicity_bioassay"), ("Real water", "real_water", "real_water"),
         ("By-products of concern", "byproducts", "byproducts_concern"), ("Metal leaching", "leaching", "metal_leaching"),
         ("Claims treatment", "treat", "treatment_claim")]
full = {r["UT"]: r for r in csv.DictReader(open(ROOT / "data/tables/sample100_coded_20261122.csv", encoding="utf-8")) if r["eligible"] == "1"}
ab = {r["UT"]: r for r in csv.DictReader(open(ROOT / "data/tables/abstract_six_checks_734_20261122.csv", encoding="utf-8"))}
uts = [u for u in full if u in ab]
rows = []
for label, fk, ak in PAIRS:
    c = {"full_yes": 0, "full_yes_abs_yes": 0, "full_yes_abs_unclear": 0, "full_yes_abs_no": 0,
         "full_no": 0, "full_no_abs_yes": 0, "full_no_abs_unclear": 0}
    for u in uts:
        f, a = full[u][fk] == "1", ab[u][ak]
        if f:
            c["full_yes"] += 1
            c["full_yes_abs_" + ("yes" if a == "yes" else "unclear" if a == "unclear" else "no")] += 1
        else:
            c["full_no"] += 1
            if a == "yes":
                c["full_no_abs_yes"] += 1
            elif a == "unclear":
                c["full_no_abs_unclear"] += 1
    c["abstract_sensitivity_pct"] = round(100 * c["full_yes_abs_yes"] / c["full_yes"], 1) if c["full_yes"] else ""
    rows.append({"check": label, "n": len(uts), **c})
none_full = sum(full[u]["none"] == "1" for u in uts)
none_ab = sum(all(ab[u][k] != "yes" for _, _, k in PAIRS[:6]) for u in uts)
rows.append({"check": "None of the six (count)", "n": len(uts), "full_yes": none_full, "full_yes_abs_yes": none_ab})
dst = ROOT / "data/tables/sample100_vs_abstract_20261122.csv"
with open(dst, "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for r in rows:
    print(r)
