"""Wilson 95% confidence intervals for the proportions quoted with an interval in the manuscript.
Reads the counts tables; writes data/tables/ci_wilson_20261122.csv with one row per printed value (percent, low,
high, rounded to whole percent as printed). Run from the project root."""
import csv, sys
sys.path.insert(0, "scripts/figures")
from ci import wilson

counts = {}
for f in ("data/tables/recode_counts_20261122.csv", "data/tables/env_counts_20261122.csv"):
    for r in csv.DictReader(open(f, encoding="utf-8")):
        counts[r["name"]] = float(r["value"])
PAIRS = [("treat_none_of_six", "env_treat_none_of_six", "env_treat_n", "claimants reporting none of the six checks"),
         ("byproducts", "env_byproducts", "env_n_coded", "studies measuring by-products of concern"),
         ("leaching", "env_leaching", "env_solid", "solid-catalyst studies measuring leached metal"),
         ("energy", "env_energy_metric", "env_n_coded", "studies reporting an energy or cost metric"),
         ("bioassay", "env_tox_bioassay", "env_n_coded", "studies with a bioassay of treated water or products")]
rows = []
for key, kn, nn, what in PAIRS:
    k, n = int(counts[kn]), int(counts[nn])
    lo, hi = wilson(k, n)
    for part, v in (("pct", 100 * k / n), ("low", 100 * lo), ("high", 100 * hi)):
        rows.append({"name": f"ci_{key}_{part}", "value": f"{v:.0f}", "definition": f"{what}: {k} of {n}, Wilson 95% interval, {part} (%)"})
with open("data/tables/ci_wilson_20261122.csv", "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["name", "value", "definition"]); w.writeheader(); w.writerows(rows)
for r in rows:
    print(r["name"], r["value"])
