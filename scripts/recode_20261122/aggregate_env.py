#!/usr/bin/env python3
"""Join round-2 environmental fields (H1-H12) with round-1 codes for the 53 studies and compute the counts used for
the environmental framing. Writes data/coded_studies/env_studies.csv and data/tables/env_counts_20261122.csv.
Derived definitions follow protocols/recode_env_scheme_20261122.md ("Derived")."""
import csv, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/figures"))
import os
os.chdir(ROOT)
import recode_common as rc
import env_common as ec  # oxidant_added (12-11)

R = rc.load()
WD = ROOT / "data/coded_studies"
H = [f"H{i}" for i in range(1, 13)]
rows, missing = [], []
for r in R:
    fp = WD / "env_records_si" / f"{r['key']}.json"  # copy updated by the SI reading of 2026-12
    if not fp.exists():
        fp = WD / "env_records" / f"{r['key']}.json"
    if not fp.exists():
        missing.append(r["key"]); continue
    e = json.load(open(fp, encoding="utf-8"))
    for h in H:
        fd = e["fields"].get(h, {})
        v = fd.get("value")
        r[h + "_status"] = fd.get("status", "")
        r[h + "_value"] = ";".join(v) if isinstance(v, list) else ("" if v is None else str(v))
        r[h + "_detail"] = fd.get("detail", "")
    rows.append(r)
V = lambda r, h: set(x for x in r.get(h + "_value", "").split(";") if x)
toc = lambda r: rc.has(r, "C4", "toc_doc", "cod")
prod = lambda r: rc.has(r, "C5", "measured")
bio = lambda r: rc.has(r, "C6", "measured_bioassay")
rw = lambda r: rc.real_water(r) == "yes"
# adjudication rules: protocols/recode_env_adjudication_20261122.md
NOT_OWN_H1 = {"10.1038/s41545-025-00530-x", "10.1016/j.materresbull.2026.114379"}
byp = lambda r: (bool(V(r, "H1") & {"halogenated_organic", "bromate", "chlorate_or_perchlorate", "nitrogenous"})
                 and r["H1_status"] == "reported" and r["doi"].lower() not in NOT_OWN_H1)
CATALYST_ONLY_TOX = {"10.1016/j.materresbull.2026.114379"}
tox_bio = lambda r: bool(V(r, "H7") & {"bacteria", "invertebrate", "algae_or_plant", "cell_or_in_vitro"}) and r["doi"].lower() not in CATALYST_ONLY_TOX
resid = lambda r: r["H3_value"] in ("measured", "both") and r["doi"].lower() != "10.1016/j.cej.2023.147266"
leach = lambda r: r["H6_value"] in ("compared_to_limit", "measured_no_limit")
solid = lambda r: r["H6_value"] != "not_applicable"
energy = lambda r: bool(V(r, "H5") & {"eeo", "energy_per_volume", "energy_per_mass", "cost"}) and r["H5_status"] == "reported"
halide = lambda r: bool(V(r, "H2") & {"chloride", "bromide", "iodide"})
claim = lambda r, c: c in V(r, "H12") and r["H12_status"] == "reported"
T = [r for r in rows if rc.has(r, "F1", "predicting_treatment_performance")]
prodm = lambda r: r["H8_value"] in ("quantified", "confirmed_standards", "tentative_ms")
six = lambda r: sum([toc(r), prodm(r), tox_bio(r), rw(r), byp(r), leach(r) if solid(r) else False])
C = [("env_n_coded", len(rows), "studies with round-2 records"),
     ("env_byproducts", sum(byp(r) for r in rows), "any by-product measured (H1)"),
     ("env_halide_present", sum(halide(r) for r in rows), "halide present in a test water (H2)"),
     ("env_halide_no_byproduct", sum(halide(r) and not byp(r) for r in rows), "halide present, no by-product measured"),
     ("env_residual_oxidant_measured", sum(resid(r) for r in rows), "residual oxidant measured in treated samples (H3, rule 2)"),
     ("env_oxidant_added", sum(ec.oxidant_added(r) for r in rows), "studies with an added oxidant (H4 printed, range, or ambiguous, or ozone fed as a gas)"),
     ("env_energy_metric", sum(energy(r) for r in rows), "energy or cost metric reported (H5)"),
     ("env_solid", sum(solid(r) for r in rows), "studies with a solid catalyst or electrode material (H6 applicable)"),
     ("env_leaching", sum(leach(r) for r in rows if solid(r)), "of these, leaching measured"),
     ("env_leaching_limit", sum(r["H6_value"] == "compared_to_limit" for r in rows), "leaching compared with a limit"),
     ("env_tox_any", sum(bool(V(r, "H7") - {"none_found"}) for r in rows), "any toxicity test or prediction (H7)"),
     ("env_tox_bioassay", sum(tox_bio(r) for r in rows), "bioassay of treated water or products (H7, rule 3)"),
     ("env_tox_insilico_only", sum("in_silico" in V(r, "H7") and not tox_bio(r) for r in rows), "toxicity predicted in silico only"),
     ("env_products_any", sum(r["H8_value"] in ("quantified", "confirmed_standards", "tentative_ms") for r in rows), "products identified by measurement (H8)"),
     ("env_products_confirmed", sum(r["H8_value"] in ("quantified", "confirmed_standards") for r in rows), "products confirmed with standards or quantified"),
     ("env_matrix_any", sum(bool(V(r, "H9") - {"none_found"}) for r in rows), "any matrix constituent tested (H9)"),
     ("env_claim_practical", sum(claim(r, "practical_application") for r in rows), "claims practical application (H12)"),
     ("env_claim_green", sum(claim(r, "environmentally_friendly") for r in rows), "claims environmentally friendly or sustainable"),
     ("env_claim_safe", sum(claim(r, "safe_or_detoxified") for r in rows), "claims safe, less toxic or detoxified"),
     ("env_claim_safe_with_bioassay", sum(claim(r, "safe_or_detoxified") and tox_bio(r) for r in rows), "safety claims with a bioassay of treated water or products"),
     ("env_claim_practical_realwater", sum(claim(r, "practical_application") and rw(r) for r in rows), "practical claims with any real water"),
     ("env_claim_green_energy", sum(claim(r, "environmentally_friendly") and energy(r) for r in rows), "green claims with an energy or cost metric"),
     ("env_treat_none_of_six", sum(six(r) == 0 for r in T), "treatment-performance claimants with none of six environmental checks"),
     ("env_treat_n", len(T), "treatment-performance claimants (round-2 records available)"),
     ("env_treat_at_most_one", sum(six(r) <= 1 for r in T), "claimants with at most one of the six checks"),
     ("env_treat_max_six", max(six(r) for r in T), "most checks reported by any claimant (of six)"),
     ("env_max_six_all", max(six(r) for r in rows), "most checks reported by any of the coded studies (of six)"),
     ("env_any_three", sum(six(r) >= 3 for r in rows), "studies with at least three of the six checks")]
with open(ROOT / "data/tables/env_counts_20261122.csv", "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh); w.writerow(["name", "value", "definition"]); w.writerows(C)
cols = ["key", "doi", "label"] + [f"{h}_{x}" for h in H for x in ("status", "value", "detail")]
with open(WD / "env_studies.csv", "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(rows)
print("missing:", len(missing))
for n, v, d in C:
    print(f"{n:32s} {v:4}  {d}")
