"""Where the halides in the test water of the 53 coded studies came from.

The 27 studies counted as having a halide in the test water (env_counts env_halide_present, record field H2) are
sorted here into five groups. Twenty-six were sorted on 2026-12-01; the SI reading of 2026-12 added
10.1016/j.seppur.2025.135277, whose SI Table S1 gives the chloride salts of its model wastewater, sorted on 2026-12-07. The groups were assigned by Claude (claude-opus-5-5) on 2026-12-01 by reading the H2
record of each study (value, detail, and quoted evidence with locators, data/coded_studies/env_records/), not by a
keyword rule; the note column says what the record shows. A check against the records is part of the
verification.

Groups:
  bromide              bromide in the test water (with or without chloride); for 10.3390/w18080945 the record does not
                       state whether its halide rows are in-house or literature data
  chloride_deliberate  chloride, no bromide, added on purpose as a reagent, electrolyte, or test anion, or native to
                       a real water whose chloride is reported or part of the design
  chloride_ph_only     chloride whose only stated source is hydrochloric acid used to adjust pH, or a dye counter-ion
                       at trace level; amounts not stated (two treat real wastewaters whose native halides are not reported)
  compiled_only        halides only in the literature data the study compiled; none in the authors' own experiments
  catalyst_only        no halide added to the water; chloride only from the catalyst (record status ambiguous)
Output: data/tables/halide_sources_20261201.csv (doi, group, note)
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GROUP = {
    "10.1007/s11244-020-01320-0": ("bromide", "BR46 dye drawn as a bromide salt; bromide stoichiometric with the dye"),
    "10.1016/j.watres.2015.03.023": ("bromide", "natural coastal seawater; chloride and bromide native"),
    "10.3390/w18080945": ("bromide", "chloride and bromide as test conditions; concentrations not stated; in-house or literature rows not stated (H2)"),
    "10.1007/s11270-026-09321-7": ("chloride_deliberate", "real pistachio wastewater, native chloride 602 mg/L"),
    "10.1016/j.cej.2024.152081": ("chloride_deliberate", "synthetic urine with NaCl 44 mM; chloride 0-56 mM tested; real urine"),
    "10.1016/j.cej.2026.178937": ("chloride_deliberate", "chloride added at 2 and 5 mM in anion tests; real waters"),
    "10.1016/j.envres.2020.109367": ("chloride_deliberate", "chloride added in the anion test; HCl also used for pH"),
    "10.1016/j.jwpe.2025.107014": ("chloride_deliberate", "KCl added at 1.0-5.0 mM"),
    "10.1016/j.watres.2026.125990": ("chloride_deliberate", "NaCl 100 mg/L in the simulated complex matrix"),
    "10.1021/acs.est.6c04918": ("chloride_deliberate", "chloride added at 1, 5, and 10 mM"),
    "10.1038/s41467-025-65500-w": ("chloride_deliberate", "chloride added in the coexisting-substance test; concentration not printed"),
    "10.3390/molecules28135119": ("chloride_deliberate", "NaCl 0.8% as electrolyte in every run"),
    "10.1016/j.seppur.2025.135277": ("chloride_deliberate", "model wastewater effluent with CaCl2, KCl and CuCl2, about 0.31 mM chloride (SI Table S1, read 2026-12)"),
    "10.1007/s11356-020-09674-4": ("chloride_ph_only", "HCl for pH adjustment; amount not stated"),
    "10.1007/s11356-021-17285-w": ("chloride_ph_only", "HCl for pH adjustment; halides of the real wastewater not reported"),
    "10.1016/j.cartre.2025.100571": ("chloride_ph_only", "HCl for pH adjustment; NaCl only for the point of zero charge"),
    "10.1016/j.dwt.2024.100721": ("chloride_ph_only", "HCl for pH adjustment; amount not stated"),
    "10.1016/j.rineng.2026.109818": ("chloride_ph_only", "HCl for pH adjustment; persulfate electrolyte, no NaCl"),
    "10.1021/acs.est.6c07546": ("chloride_ph_only", "HCl to set pH 3.0 in ultrapure water; amount not stated"),
    "10.1515/ijcre-2015-0220": ("chloride_ph_only", "HCl for pH adjustment; amount not stated"),
    "10.3390/catal11101206": ("chloride_ph_only", "HCl to adjust the pH of a municipal wastewater; its native halides not reported"),
    "10.3390/reactions6020023": ("chloride_ph_only", "HCl for pH adjustment, and the dye's chloride counter-ion at about 0.1 mM"),
    "10.3390/w17091364": ("chloride_ph_only", "HCl for pH adjustment; amount not stated"),
    "10.5004/dwt.2021.27340": ("chloride_ph_only", "HCl listed as pH reagent; whether used at pH 8 or 9 not stated"),
    "10.1021/acs.est.2c08771": ("compiled_only", "NaCl and NaBr among the electrolytes of the compiled records; own runs in Na2SO4"),
    "10.1038/s41545-025-00530-x": ("compiled_only", "chloride and iodide in the compiled source studies; no own experiments"),
    "10.1016/j.jphotochem.2025.116739": ("catalyst_only", "no halide added; structural chloride of the catalyst (ambiguous)"),
}

recs = {}
WD = ROOT / "data/coded_studies"
for f in sorted((WD / "env_records").glob("*.json")):
    fs = WD / "env_records_si" / f.name  # copy updated by the SI reading of 2026-12, as in aggregate_env.py
    r = json.load(open(fs if fs.exists() else f, encoding="utf-8"))
    v = r["fields"]["H2"].get("value") or []
    v = [v] if isinstance(v, str) else v
    if set(v) & {"chloride", "bromide", "iodide"}:
        recs[r["doi"].lower()] = r
assert set(recs) == set(GROUP), (set(recs) ^ set(GROUP))
with open(ROOT / "data/tables/halide_sources_20261201.csv", "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["doi", "group", "note"])
    for d in sorted(GROUP):
        w.writerow([d, *GROUP[d]])
from collections import Counter  # noqa: E402
print(len(GROUP), dict(Counter(g for g, _ in GROUP.values())))
