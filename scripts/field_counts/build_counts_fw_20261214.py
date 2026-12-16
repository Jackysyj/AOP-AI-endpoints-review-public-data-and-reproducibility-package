#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Counts and Table S7 (third part) for the field-level estimates of the other coded fields: additional codings w1,
token prefix "fw" in the builds.

Rules:
  -   "carbon" only for organic carbon. The modeled-endpoint share is printed as "TOC or COD"; the package's column
      counts TOC, COD, or another bulk measure, so this script checks study by study (C1 codes) that no eligible study
      read models another bulk measure without TOC or COD, which makes the two shares the same estimate.
  -   Field estimates enter the main text at three places: 82.9% (95% CI 75.8-88.2%) of eligible studies modeled a
      target loss and 12.7% (7.9-19.9%) TOC or COD; 11.0% (6.7-17.3%) reported a grouped split or external data.
      The practical-application claim (50.0%) and random split or cross-validation only (83.5%) go only into Table S7,
      third part (include:estimates_fw).
  -   Wet-check codes unchanged: ambiguous wet checks count as reported (43.4%, 32.3% in the main text). SI Section
      S6.5 gives the values without them: 35.3% (27.5-44.0%) and 27.0% (20.0-35.5%) field-wide; of the 53, 19 re-ran
      the optimum, 11 tested new conditions, 24 reported none.
  -   What the wet checks tested (46.9%, 20.0%, 7.1%, 73, 16, seven, five) belongs to package w3, not here.
  -   The values without ambiguous wet checks are computed by the build with the package's estimator (ratio
      estimator over the census and ten strata, Wilson interval at the effective sample size P(1-P)/V), after the
      estimator reproduces the package's 43.4% (35.1-52.2%) and 32.3% (24.7-41.0%).

Estimator: scripts/sample100_20261122/estimate.py (design_estimate, wilson_eff, the bounds of run()), rewritten here
with the standard library (statistics.variance for numpy var ddof=1; Z95 = 1.959964 of scripts/figures/ci.py).
Every column of the package's estimates that does not depend on random numbers (estimate, Wilson CI, bounds, frame
only, census and sample counts, n_eff) is recomputed and asserted equal to the package's table for every row outside
item A7 (A7 domains are design variables, whose bounds need the period, group, and journal of the studies not
obtained; not used here). The bootstrap interval needs numpy's generator (seed 20261122) and is copied from the
package's table. The package's own reproduction (fieldest_A0_reproduction.csv, all True) is checked, and the published
Table S7 first part (none of the six, all eligible and claimants) is reproduced from the package's study features.

Reads (tracked in git, or committed outputs of package w1):
  data/field_estimates/fieldest_A_study_features.csv  per-study 0/1 of the package (46 census, 95 sample,
                                                               13 uncertain records read)
  data/field_estimates/fieldest_A_estimates.csv       the package's estimates (asserted; bootstrap copied)
  data/field_estimates/fieldest_A0_reproduction.csv   the package's reproduction check
  data/tables/sample100_20261122.csv           the drawn sample (main rows in order are M001-M100): strata of the
                                                  main-sample studies not obtained
  data/tables/sample100_coded_20261122.csv     sample codes: C1, D3 and D3 status (ambiguous)
  data/tables/uncertain15_coded_20261207.csv, data/uncertain_records/uncertain15_sample_20261201.csv  uncertain stratum
  data/tables/sample100_estimates_10strata_20261207.csv  published Table S7, first part
  data/tables/recode_counts_20261122.csv, data/tables/field_estimate_counts_20261123.csv  printed counts
One input is not tracked: data/coded_studies/coded_studies.csv, read through scripts/figures/recode_common.load(),
for C1, D3, D3 status, and A2 of the 53 coded studies (no tracked file holds D3 for all 53). It is in the build computer build
mirror and build_recode_counts.py reads it in the same build.

Writes (to --out, default data/tables):
  field_wide_counts_20261214.csv     name,value,definition (token prefix "fw" in scripts/build_si_20261125.py TABLES)
  field_wide_table_s7c_20261214.csv  one row per field of Table S7, third part (include:estimates_fw), with Chinese
                                     labels for the Chinese SI
Standard library only, Python 3.9. Run from the project root (place: scripts/sample100_20261122/, in build_all after
build_recode_counts.py and before build_si_counts_20261125.py):
  python3 scripts/field_counts/build_counts_fw_20261214.py [--out data/tables]
"""
import argparse
import copy
import csv
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path("scripts/figures")))
import recode_common as rc  # noqa: E402

T = Path("data/tables")
W1 = Path("data/field_estimates")
Z95 = 1.959964  # scripts/figures/ci.py, used by estimate.py

# values printed in the integration draft, second version (manuscript_sources/
# edit list: W1-1, W1-2, wet, W1-SI-1 / si_ambiguous_sentence), asserted below;
# 2026-12-15: set from the rerun without the retracted census study where they changed
DRAFT = {"ep_target_loss": ("82.9", "75.8", "88.2"), "ep_tocod": ("12.7", "7.9", "19.9"),
         "val_grp_ext": ("11.0", "6.7", "17.4"), "wet_any": ("43.5", "35.1", "52.2"), "wet_choice": ("32.3", "24.7", "41.1"),
         "amb_wet_any": ("35.3", "27.5", "44.0"), "amb_wet_choice": ("27.1", "20.0", "35.5"),
         "amb_sample": 8, "amb_coded53": 3, "amb53_optimum": 19, "amb53_new": 11, "amb53_none": 23,
         # kept for Table S7 only
         "A5_claim_practical_application": "49.9", "A2_val_random_cv_only": "83.4"}
# the ambiguous wet checks named in the task of the integration step (checked against the D3 status codes)
AMB_SAMPLE = {"M003", "M005", "M048", "M058", "M068", "M077", "M084", "M086"}
AMB_53 = {"10_1007_s11356_022_19230_x", "10_3390_w18080945", "10_5004_dwt_2017_21501"}

# Table S7, third part (integration draft, W1-SI-3: 21 rows; data source rows and the two rows whose interval the
# package flags are left out): (package id, domain, domain zh, field, field zh)
ALL, ALL_ZH = "All eligible", "全部符合条件"
CLAIM = " (abstract or conclusions)"
CLAIM_ZH = "（摘要或结论中明说）"
ROWS = [
    ("A1_ep_target_loss", ALL, ALL_ZH, "Models a target loss (parent compound, color, or rate constant)",
     "建模目标物消失（母体化合物、颜色或速率常数）"),
    ("A1_ep_tocod_bulk", ALL, ALL_ZH, "Models TOC or COD", "建模 TOC 或 COD"),
    ("A1_ep_target_and_tocod", ALL, ALL_ZH, "Models both a target loss and TOC or COD", "同时建模目标物消失和 TOC 或 COD"),
    ("A1_ep_other_only", ALL, ALL_ZH, "Models neither (another quantity only)", "两者都不建模（只建模其他量）"),
    ("A2_val_random_cv_only", ALL, ALL_ZH, "Random split or cross-validation only", "只用随机划分或交叉验证"),
    ("A2_val_status_ambiguous", ALL, ALL_ZH, "Split stated without how it was drawn, or conflicting statements",
     "说明了划分但没说怎样划分，或说法矛盾"),
    ("A2_val_grouped", ALL, ALL_ZH, "Grouped split", "分组划分"),
    ("A2_val_external", ALL, ALL_ZH, "External data", "外部数据"),
    ("A2_val_grouped_or_external", ALL, ALL_ZH, "Grouped split or external data", "分组划分或外部数据"),
    ("A2_val_none_of_three", ALL, ALL_ZH, "No random split, cross-validation, grouped split, or external data",
     "随机划分、交叉验证、分组划分和外部数据都没有"),
    ("A3_wet_any", ALL, ALL_ZH, "Any wet check", "任一湿实验检验"),
    ("A3_wet_at_model_choice", ALL, ALL_ZH, "Wet check at a condition or material chosen by the model",
     "在模型所选的条件或材料下的湿实验检验"),
    ("A3_wet_prospective", ALL, ALL_ZH, "Prospective wet check (new conditions, new material, real water, or another laboratory's data or a larger scale)",
     "前瞻性湿实验检验（新条件、新材料、实际水体，或另一实验室或更大规模的数据）"),
    ("A3_wet_optimum_only", ALL, ALL_ZH, "Only a run at the model-selected optimum", "只在模型选出的最优条件下重跑"),
    ("A5_claim_practical_application", ALL, ALL_ZH, "Claim: practical application" + CLAIM, "说法：实际应用" + CLAIM_ZH),
    ("A5_claim_environmentally_friendly", ALL, ALL_ZH, "Claim: green or sustainable" + CLAIM, "说法：绿色或可持续" + CLAIM_ZH),
    ("A5_claim_safe_or_detoxified", ALL, ALL_ZH, "Claim: safe or detoxified" + CLAIM, "说法：安全或已解毒" + CLAIM_ZH),
    ("A5_claim_any", ALL, ALL_ZH, "Any of the three claims" + CLAIM, "三类说法中任一" + CLAIM_ZH),
    ("A5_practical_application_six_eq_0", "Claim: practical application", "说法：实际应用", "None of the six", "六项都没有"),
    ("A5_environmentally_friendly_six_eq_0", "Claim: green or sustainable", "说法：绿色或可持续", "None of the six", "六项都没有"),
    ("A5_safe_bioassay", "Claim: safe or detoxified", "说法：安全或已解毒", "Toxicity bioassay", "毒性生物测试"),
]
TARGET = {"parent_removal", "decolorization", "rate_constant"}
TOCOD = {"toc_doc_mineralization", "cod"}
AT_CHOICE = {"confirmation_at_optimum", "new_material_tested", "real_water_challenge"}
PROSPECTIVE = {"new_conditions_prospective", "new_material_tested", "real_water_challenge", "other_lab_or_scale"}


def read(p):
    return list(csv.DictReader(open(p, encoding="utf-8-sig")))


def counts_table(p):
    return {r["name"]: r["value"] for r in read(p)}


def vals(row, f):
    return {v for v in (row.get(f + "_value") or "").split(";") if v}


def r1(x):
    """As estimate.py writes a share: round(100 * x, 1), printed with one decimal."""
    return f"{round(100 * x, 1):.1f}"


def wilson_eff(P, V, n_fallback):
    """estimate.py wilson_eff: Wilson interval at the effective sample size P(1-P)/V."""
    neff = P * (1 - P) / V if V > 0 else n_fallback
    if not neff or neff <= 0 or P != P:
        return float("nan"), float("nan"), neff
    den = 1 + Z95 * Z95 / neff
    mid = (P + Z95 * Z95 / (2 * neff)) / den
    half = Z95 * math.sqrt(P * (1 - P) / neff + Z95 * Z95 / (4 * neff * neff)) / den
    return max(0.0, mid - half), min(1.0, mid + half), neff


def design(F, ykey, dkey, missing=(), fill=None):
    """estimate.py design_estimate over the census (layer census, no variance) and the strata of the sample and the
    uncertain records (weight N_h / n_h). With fill = 0 or 1 the studies not obtained enter their strata as eligible,
    in the domain, and with the outcome set to fill (the bounds)."""
    cen = [r for r in F if r["layer"] == "census"]
    ce = sum(int(r[dkey]) for r in cen)
    cy = sum(int(r[dkey]) * int(r[ykey]) for r in cen)
    by, Nh = defaultdict(list), {}
    for r in F:
        if r["layer"] != "census":
            by[r["stratum"]].append((int(r["eligible"]) * int(r[dkey]), int(r[ykey])))
            Nh[r["stratum"]] = float(r["N_h"])
    if fill is not None:
        for _, h in missing:
            by[h].append((1, fill))
    Yf = Ef = 0.0
    for h, rs in by.items():
        w = Nh[h] / len(rs)
        Yf += w * sum(d * y for d, y in rs)
        Ef += w * sum(d for d, _ in rs)
    E = ce + Ef
    P = (cy + Yf) / E
    pf = Yf / Ef

    def var(R, denom):
        v = 0.0
        for h, rs in by.items():
            n, N = len(rs), Nh[h]
            z = [d * (y - R) for d, y in rs]
            if n > 1:
                v += N * N * (1 - n / N) * statistics.variance(z) / n
        return v / denom ** 2

    n_dom = sum(d for rs in by.values() for d, _ in rs)
    k_dom = sum(d * y for rs in by.values() for d, y in rs)
    return {"P": P, "V": var(P, E), "E": E, "pf": pf, "vf": var(pf, Ef), "Ef": Ef, "ce": ce, "cy": cy,
            "n_dom": n_dom, "k_dom": k_dom}


def estimate(F, ykey, dkey, missing):
    d = design(F, ykey, dkey)
    lo, hi, neff = wilson_eff(d["P"], d["V"], d["n_dom"] + d["ce"])
    flo, fhi, _ = wilson_eff(d["pf"], d["vf"], d["n_dom"])
    blo = design(F, ykey, dkey, missing, 0)["P"]
    bhi = design(F, ykey, dkey, missing, 1)["P"]
    return {"combined_pct": r1(d["P"]), "combined_ci_low": r1(lo), "combined_ci_high": r1(hi),
            "bound_low_pct": r1(blo), "bound_high_pct": r1(bhi),
            "frame_pct": r1(d["pf"]), "frame_ci_low": r1(flo), "frame_ci_high": r1(fhi),
            "census_k": str(d["cy"]), "census_n": str(d["ce"]), "sample_k": str(d["k_dom"]), "sample_n": str(d["n_dom"]),
            "n_eff": f"{round(neff, 1):.1f}", "population_domain_size_est": f"{round(d['E'], 1):.1f}"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(T))
    out = Path(ap.parse_args().out)
    out.mkdir(parents=True, exist_ok=True)

    F = read(W1 / "fieldest_A_study_features.csv")
    EST = {r["id"]: r for r in read(W1 / "fieldest_A_estimates.csv")}
    fe = counts_table(T / "field_estimate_counts_20261123.csv")
    rcc = counts_table(T / "recode_counts_20261122.csv")
    for r in F:  # domain "all": every study read (eligibility enters through the eligible column)
        assert r["all"] == "1", r["id"]
    layers = defaultdict(list)
    for r in F:
        layers[r["layer"]].append(r)
    assert len(layers["census"]) == int(fe["field_coded_in_eligible"]), "census stratum"
    assert len(layers["uncertain"]) == int(fe["unc_read"]), "uncertain records read"
    strata = sorted({r["stratum"] for r in F if r["layer"] != "census"})
    assert len(strata) == int(fe["field_strata"]) + 1, strata  # nine strata of the frame and the uncertain records

    # studies not obtained (estimate.py NOT_OBTAINED, NOT_OBTAINED_UNC): main-sample rows of the drawn sample in order
    # are M001-M100; the uncertain records drawn are U01-U15 by their order
    sample = {r["sid"]: r for r in read(T / "sample100_coded_20261122.csv")}
    unc = {r["sid"]: r for r in read(T / "uncertain15_coded_20261207.csv")}
    mains = [r for r in read(T / "sample100_20261122.csv") if r["role"] == "main"]
    by_doi = {r["DOI"].lower(): s for s, r in sample.items()}
    missing = []
    for i, r in enumerate(mains, 1):
        sid = f"M{i:03d}"
        if r["DOI"].lower() in by_doi:
            assert by_doi[r["DOI"].lower()] == sid, (sid, r["DOI"])
        else:
            missing.append((sid, r["stratum"]))
    unc_drawn = [f"U{int(r['order']):02d}" for r in read(Path("data/uncertain_records/uncertain15_sample_20261201.csv"))]
    assert len(unc_drawn) == int(fe["unc_drawn"])
    missing += [(s, "u_uncertain") for s in unc_drawn if s not in unc]
    assert len([m for m in missing if m[1] != "u_uncertain"]) == int(fe["field_sample_missing"]), missing
    assert len(missing) == int(fe["field_bound_n_missing"]), missing
    assert {r["id"] for r in layers["sample"]} == set(sample) and {r["id"] for r in layers["uncertain"]} == set(unc)

    # the package's study features against the coded tables (eligible studies): modeled endpoint (C1) and wet check
    # (D3); and the TOC-or-COD check
    R53 = {r["key"]: r for r in rc.load()}
    assert len(R53) == int(rcc["studies_coded"])
    src = {"census": R53, "sample": sample, "uncertain": unc}
    for r in F:
        if r["eligible"] != "1":
            continue
        c = src[r["layer"]][r["id"]]
        c1, d3 = vals(c, "C1"), vals(c, "D3") - {"none_found"}
        derived = {"ep_target_loss": bool(c1 & TARGET), "ep_tocod_bulk": bool(c1 & (TOCOD | {"other_bulk"})),
                   "wet_any": bool(d3), "wet_at_model_choice": bool(d3 & AT_CHOICE), "wet_prospective": bool(d3 & PROSPECTIVE)}
        for k, v in derived.items():
            assert int(v) == int(r[k]), (r["id"], k)
        # TOC or COD alone gives the same study-level value as TOC, COD, or another bulk measure
        assert int(bool(c1 & TOCOD)) == int(r["ep_tocod_bulk"]), (r["id"], "another bulk measure without TOC or COD")

    # 1. the package's reproduction check, and the published Table S7 first part from the package's features
    assert all(x["match"] == "True" for x in read(W1 / "fieldest_A0_reproduction.csv")), "fieldest_A0_reproduction.csv"
    pub = {(r["domain"], r["outcome"]): r for r in read(T / "sample100_estimates_10strata_20261207.csv")}
    PUB = {"combined_pct": "population_pct", "combined_ci_low": "pop_ci_low", "combined_ci_high": "pop_ci_high",
           "bound_low_pct": "bound_low_pct", "bound_high_pct": "bound_high_pct", "frame_pct": "frame_pct",
           "frame_ci_low": "frame_ci_low", "frame_ci_high": "frame_ci_high", "census_k": "census_k", "census_n": "census_n",
           "sample_k": "sample_k_domain", "sample_n": "sample_n_domain", "n_eff": "n_eff"}
    for dom, dkey in (("all", "all"), ("claims treatment", "treat")):
        e = estimate(F, "none", dkey, missing)
        for a, b in PUB.items():
            assert e[a] == pub[(dom, "None of the six")][b], (dom, a, e[a], pub[(dom, "None of the six")][b])

    # 2. every package row outside item A7, all non-random columns
    checked = 0
    for i, row in EST.items():
        if row["item"] == "A7":
            continue
        assert row["bound_missing_in_domain"] == str(len(missing)), i
        e = estimate(F, row["outcome_feature"], row["domain_feature"], missing)
        for k, v in e.items():
            assert v == row[k], (i, k, v, row[k])
        checked += 1

    # 3. Table S7, third part
    table = []
    for i, dom, dom_zh, field, field_zh in ROWS:
        p = EST[i]
        assert not p["interval_note"] and p["combined_counts_only"] == "False", i
        assert int(p["studies_read_combined"]) >= 10, i
        table.append({"id": i, "domain": dom, "domain_zh": dom_zh, "field": field, "field_zh": field_zh,
                      "pct": p["combined_pct"], "ci_low": p["combined_ci_low"], "ci_high": p["combined_ci_high"],
                      "boot_low": p["boot_low"], "boot_high": p["boot_high"],
                      "bound_low": p["bound_low_pct"], "bound_high": p["bound_high_pct"],
                      "frame_pct": p["frame_pct"], "frame_ci_low": p["frame_ci_low"], "frame_ci_high": p["frame_ci_high"],
                      "census_k": p["census_k"], "census_n": p["census_n"], "sample_k": p["sample_k"], "sample_n": p["sample_n"]})
    for k in ("A5_claim_practical_application", "A2_val_random_cv_only"):
        assert EST[k]["combined_pct"] == DRAFT[k], k

    # 4. without the ambiguous wet checks: D3 of the studies whose D3 status is ambiguous is set
    # to no wet check; the field estimate is rerun on the package's features so changed, and the 53 are recounted
    amb_s = {s for s, r in sample.items() if r["D3_status"] == "ambiguous" and r["eligible"] == "1"}
    amb_u = {s for s, r in unc.items() if r["D3_status"] == "ambiguous" and r["eligible"] == "1"}
    amb_53 = {k for k, r in R53.items() if r["D3_status"] == "ambiguous"}
    assert amb_s == AMB_SAMPLE and amb_53 == AMB_53 and not amb_u, (amb_s, amb_53, amb_u)
    census_ids = {r["id"] for r in layers["census"]}
    assert amb_53 <= census_ids  # all three are in the census stratum of the field estimate
    F2 = copy.deepcopy(F)
    for r in F2:
        if r["id"] in amb_s | amb_53:
            for k in ("wet_any", "wet_prospective", "wet_optimum_only", "wet_at_model_choice"):
                r[k] = "0"
            r["wet_none"] = "1"
    amb_any = estimate(F2, "wet_any", "all", missing)
    amb_choice = estimate(F2, "wet_at_model_choice", "all", missing)

    def count53(drop):
        """build_recode_counts.py: at_optimum, new_conditions, no_wet_check (D3 empty and no proposed material made)."""
        opt = new = none = 0
        for k, r in R53.items():
            d3 = set() if k in drop else vals(r, "D3") - {"none_found"}
            opt += "confirmation_at_optimum" in d3
            new += "new_conditions_prospective" in d3
            none += (not d3) and r.get("A2_value") != "yes"
        return opt, new, none

    assert count53(set()) == (int(rcc["at_optimum"]), int(rcc["new_conditions"]), int(rcc["no_wet_check"])), count53(set())
    opt, new, none = count53(amb_53)

    tri = lambda i: (EST[i]["combined_pct"], EST[i]["combined_ci_low"], EST[i]["combined_ci_high"])
    got = {"ep_target_loss": tri("A1_ep_target_loss"), "ep_tocod": tri("A1_ep_tocod_bulk"),
           "val_grp_ext": tri("A2_val_grouped_or_external"), "wet_any": tri("A3_wet_any"),
           "wet_choice": tri("A3_wet_at_model_choice"),
           "amb_wet_any": (amb_any["combined_pct"], amb_any["combined_ci_low"], amb_any["combined_ci_high"]),
           "amb_wet_choice": (amb_choice["combined_pct"], amb_choice["combined_ci_low"], amb_choice["combined_ci_high"]),
           "amb_sample": len(amb_s), "amb_coded53": len(amb_53), "amb53_optimum": opt, "amb53_new": new, "amb53_none": none}
    for k, v in got.items():
        assert v == DRAFT[k], (k, v, DRAFT[k])

    src_est = "data/field_estimates/fieldest_A_estimates.csv"
    C = []

    def share(name, vals3, what):
        C.extend([(f"{name}_pct", vals3[0], what + ", % (ratio estimator, census and ten strata)"),
                  (f"{name}_lo", vals3[1], what + ": lower limit of the Wilson 95% CI at the effective sample size, %"),
                  (f"{name}_hi", vals3[2], what + ": upper limit of the Wilson 95% CI, %")])

    share("ep_target_loss", got["ep_target_loss"], f"eligible studies modeling a target loss (parent compound, color, or rate constant), {src_est} id A1_ep_target_loss")
    share("ep_tocod", got["ep_tocod"], f"eligible studies modeling TOC or COD ({src_est} id A1_ep_tocod_bulk; no eligible study read models another bulk measure without TOC or COD, checked study by study)")
    share("val_grp_ext", got["val_grp_ext"], f"eligible studies reporting a grouped split or external data, {src_est} id A2_val_grouped_or_external")
    share("wet_any", got["wet_any"], f"eligible studies reporting any wet check, ambiguous codes counted, {src_est} id A3_wet_any")
    share("wet_choice", got["wet_choice"], f"eligible studies with a wet check at a condition or material chosen by the model (optimum, proposed material, real-water test), ambiguous codes counted, {src_est} id A3_wet_at_model_choice")
    share("amb_wet_any", got["amb_wet_any"], "eligible studies reporting any wet check, without the wet checks coded ambiguous (computed here)")
    share("amb_wet_choice", got["amb_wet_choice"], "eligible studies with a wet check at a condition or material chosen by the model, without the wet checks coded ambiguous (computed here)")
    C += [
        ("amb_sample", len(amb_s), "eligible sampled studies whose wet check (D3) is coded ambiguous: " + ", ".join(sorted(amb_s)) + " (printed as a word)"),
        ("amb_coded53", len(amb_53), "of the coded studies, those whose wet check (D3) is coded ambiguous, all in the census stratum: " + ", ".join(sorted(amb_53)) + " (printed as a word)"),
        ("amb53_optimum", opt, "of the coded studies, wet run at the model-selected optimum without the ambiguous wet checks (rc:at_optimum with them)"),
        ("amb53_new", new, "of the coded studies, prospective new conditions without the ambiguous wet checks (rc:new_conditions with them)"),
        ("amb53_none", none, "of the coded studies, no wet check of any kind without the ambiguous wet checks (rc:no_wet_check with them)"),
        ("strata", len(strata), "strata of the reported field estimate besides the census: three publication periods by three process groups, and the uncertain records (printed as a word)"),
        ("s7c_rows", len(table), "rows of Table S7, third part (field_wide_table_s7c_20261214.csv)"),
        ("rows_checked", checked, f"rows of {src_est} outside item A7 recomputed here, every column but the bootstrap"),
    ]
    with open(out / "field_wide_counts_20261214.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["name", "value", "definition"])
        w.writerows(C)
    with open(out / "field_wide_table_s7c_20261214.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(table[0]))
        w.writeheader()
        w.writerows(table)
    for n, v, _ in C:
        print(f"fw:{n} = {v}")
    print(f"checked {checked} package rows; wrote {out / 'field_wide_counts_20261214.csv'} and "
          f"{out / 'field_wide_table_s7c_20261214.csv'} ({len(table)} rows)")


if __name__ == "__main__":
    main()
