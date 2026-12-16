"""Environmental-evidence predicates shared by the counts table (scripts/recode_20261122/aggregate_env.py) and the
figures. Round-1 codes come from recode_common.load(); round-2 codes (H1-H12) from data/coded_studies/env_studies.csv.
Adjudication rules: protocols/recode_env_adjudication_20261122.md."""
import csv
import recode_common as rc

NOT_OWN_H1 = {"10.1038/s41545-025-00530-x", "10.1016/j.materresbull.2026.114379"}
CATALYST_ONLY_TOX = {"10.1016/j.materresbull.2026.114379"}


def load():
    env = {r["key"]: r for r in csv.DictReader(open(rc.WD / "env_studies.csv", encoding="utf-8"))}
    rows = rc.load()
    for r in rows:
        for k, v in env.get(r["key"], {}).items():
            if k.startswith("H"):
                r[k] = v
    return rows


V = lambda r, h: set(x for x in r.get(h + "_value", "").split(";") if x)
toc = lambda r: rc.has(r, "C4", "toc_doc", "cod")
prod = lambda r: r.get("H8_value") in ("quantified", "confirmed_standards", "tentative_ms")
bio = lambda r: bool(V(r, "H7") & {"bacteria", "invertebrate", "algae_or_plant", "cell_or_in_vitro"}) and r["doi"].lower() not in CATALYST_ONLY_TOX
rw = lambda r: rc.real_water(r) == "yes"
byp = lambda r: (bool(V(r, "H1") & {"halogenated_organic", "bromate", "chlorate_or_perchlorate", "nitrogenous"})
                 and r.get("H1_status") == "reported" and r["doi"].lower() not in NOT_OWN_H1)
solid = lambda r: r.get("H6_value") != "not_applicable"
leach = lambda r: r.get("H6_value") in ("compared_to_limit", "measured_no_limit")
energy = lambda r: bool(V(r, "H5") & {"eeo", "energy_per_volume", "energy_per_mass", "cost"}) and r.get("H5_status") == "reported"
halide = lambda r: bool(V(r, "H2") & {"chloride", "bromide", "iodide"})
resid = lambda r: r.get("H3_value") in ("measured", "both") and r["doi"].lower() != "10.1016/j.cej.2023.147266"
claim = lambda r, c: c in V(r, "H12") and r.get("H12_status") == "reported"
treat = lambda r: rc.has(r, "F1", "predicting_treatment_performance")
# an oxidant added to the water: a dose coded in H4, or ozone fed as a gas, which H4 codes not_applicable because no
# dissolved dose is printed (12-11)
oxidant_added = lambda r: (r.get("H4_value") in ("printed", "range_only", "ambiguous") or r.get("H4_status") == "ambiguous"
                           or "ozone" in rc.vals(r, "A3"))
CHECKS = [("TOC or COD", toc), ("Products identified", prod), ("Toxicity bioassay", bio), ("Real water", rw),
          ("By-products of concern", byp), ("Metal leaching", lambda r: leach(r) if solid(r) else False)]
six = lambda r: sum(fn(r) for _, fn in CHECKS)
