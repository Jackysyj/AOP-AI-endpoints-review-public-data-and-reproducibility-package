#!/usr/bin/env python3
"""Census studies judged on their full texts: a sensitivity check of the field estimate.

The protocol (protocols/sample100_scheme_20261122.md, section 8) takes the census stratum as the 46 coded studies
screened eligible on their abstracts, while each sampled study was judged again on its full text (field E0). The
consistency audit of 2026-12-02 noted the asymmetry. Claude (claude-opus-5-5) read the model description in the coding
record of each census study (field B3, written from the full text with quotes; data/coded_studies/coded_studies.csv)
against the same rules (E0: RSM, ANOVA, MLR-only, kinetic models, or GA/PSO on an RSM polynomial alone are not ML); the
other three criteria hold for every coded study by the definition of the coded set. One study does not meet the
model criterion. The judgments are written to data/tables/census_fulltext_eligibility_20261202.csv and the estimates
without that study to data/tables/census_fulltext_sensitivity_20261202.csv. The reported estimate stays the
protocol's. Run from the project root."""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/sample100_20261122"))
import estimate as est  # noqa: E402

NOT_ELIGIBLE = {
    "10.1038/s41467-025-65500-w": "EX_NO_ML: the only model is a multivariate linear regression, with monotonicity "
                                  "constraints, of a DFT free energy on two DFT-derived indices for eight catalysts "
                                  "(record B3; the paper calls it least-squares-based machine learning)",
}


def main():
    coded = {r["doi"].lower(): r for r in csv.DictReader(open(ROOT / "data/coded_studies/coded_studies.csv", encoding="utf-8"))}
    all53, cen = est.census_rows()
    assert len(cen) == 45, len(cen)  # 46 before 
    assert set(NOT_ELIGIBLE) <= {r["doi"].lower() for r in cen}
    with open(ROOT / "data/tables/census_fulltext_eligibility_20261202.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["doi", "eligible_on_full_text", "reason", "model_family_record_B3"])
        for r in sorted(cen, key=lambda r: r["doi"].lower()):
            d = r["doi"].lower()
            w.writerow([d, "no" if d in NOT_ELIGIBLE else "yes",
                        NOT_ELIGIBLE.get(d, "an ML model built or trained by the authors (record B3)"), coded[d]["B3_value"]])
    cen2 = [r for r in cen if r["doi"].lower() not in NOT_ELIGIBLE]
    sample = list(csv.DictReader(open(ROOT / "data/tables/sample100_coded_20261122.csv", encoding="utf-8")))
    # the reported estimate has the uncertain records as a tenth stratum, so the check runs on it too
    sample += list(csv.DictReader(open(ROOT / "data/tables/uncertain15_coded_20261207.csv", encoding="utf-8")))
    est.N_H[est.UNC_STRATUM] = est.UNC_N
    elig = lambda r: int(r["eligible"])
    elig_treat = lambda r: int(r["eligible"]) * int(r["treat"])
    out = []
    for domain, dom, cset in [("all", elig, cen2), ("claims treatment", elig_treat, [r for r in cen2 if est.ec.treat(r)])]:
        for label, key in est.OUTCOMES:
            fn = est.CENSUS_FN[key]
            cy, ce = sum(bool(fn(r)) for r in cset), len(cset)
            P, V, E, n_dom, *_ = est.design_estimate(sample, cen_y=cy, cen_e=ce, ykey=key, dom=dom)
            lo, hi, _ = est.wilson_eff(P, V, n_dom + ce)
            out.append({"domain": domain, "outcome": label, "census_k": cy, "census_n": ce,
                        "population_pct": round(100 * P, 1), "pop_ci_low": round(100 * lo, 1), "pop_ci_high": round(100 * hi, 1)})
    with open(ROOT / "data/tables/census_fulltext_sensitivity_20261202.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    for r in out:
        print(f"{r['domain']:17s} {r['outcome']:24s} {r['census_k']}/{r['census_n']}  {r['population_pct']} "
              f"[{r['pop_ci_low']}, {r['pop_ci_high']}]")


if __name__ == "__main__":
    main()
