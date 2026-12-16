"""Numbers the review prints about the field-level estimate, recomputed from the primary tables.
Inputs: data/tables/wos_screening_20261122.csv (frozen-query rerun, 3,908 records, screening and re-read),
data/tables/abstract_six_checks_734_20261122.csv (six checks coded from each eligible abstract),
data/tables/sample100_20261122.csv (the stratified draw), protocols/sample100_scheme_20261122.md (section 7 re-read list),
and the 53-study full-text codes through scripts/figures/env_common.py.
Output: data/tables/field_estimate_counts_20261123.csv (name, value as printed, definition).
Full-text sample numbers (added 2026-11-23 when that reading was complete) come from data/tables/sample100_{coded,estimates,agreement}_20261122.csv
(since 2026-12-07, the ten-stratum estimate sample100_estimates_10strata_20261207.csv, with the uncertain records
of data/tables/uncertain15_*_20261207.csv),
recomputed independently by the lead run before use. Run from the project root."""
import csv
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, f"{ROOT}/scripts/figures")
import env_common as ec  # noqa: E402
from lib.retracted_20261215 import is_retracted  # noqa: E402  (scripts/ is put on the path by recode_common)

scr = list(csv.DictReader(open(f"{ROOT}/data/tables/wos_screening_20261122.csv", encoding="utf-8")))
dec = [r["decision"] for r in scr]
rel = [r for r in scr if r["reliability_sample"] == "yes"]
rel_agree = sum(r["reader1_decision"] == r["reader2_decision"] for r in rel)
assert not any(is_retracted(r["DOI"]) for r in scr if r["decision"] == "include")
in46 = [r for r in scr if r["decision"] == "include" and r["known_coded53"] == "yes"]

ab = list(csv.DictReader(open(f"{ROOT}/data/tables/abstract_six_checks_734_20261122.csv", encoding="utf-8-sig")))
ab = [r for r in ab if not is_retracted(r["DOI"])]  # 734 abstracts coded, one since retracted
assert len(ab) == dec.count("include")
any_yes = sum(int(r["n_checks_yes"]) > 0 for r in ab)
# abstracts of the eligible coded studies against their full-text codes, six checks (leaching only for a solid catalyst or electrode)
CHK = ["toc_cod", "products", "toxicity_bioassay", "real_water", "byproducts_concern", "metal_leaching"]
ft = {r["doi"].lower(): r for r in ec.load()}
ab46 = [r for r in ab if r["DOI"].lower() in ft]
assert len(ab46) == len(in46)
ft_pos = abs_and_ft = 0
for r in ab46:
    for c, (_, fn) in zip(CHK, ec.CHECKS):
        if fn(ft[r["DOI"].lower()]):
            ft_pos += 1
            abs_and_ft += r[c] == "yes"

draw = list(csv.DictReader(open(f"{ROOT}/data/tables/sample100_20261122.csv", encoding="utf-8-sig")))
main = [r for r in draw if r["role"] == "main"]
scheme = open(f"{ROOT}/protocols/sample100_scheme_20261122.md", encoding="utf-8").read()
reread = re.findall(r"M\d{3}", scheme.split("## 7. Reliability")[1].split("(`numpy")[0])
ci_level = re.search(r"^- (\d+)% interval: Wilson interval with effective sample size", scheme, re.M).group(1)

rerun = open(f"{ROOT}/protocols/wos_rerun_20261122.md", encoding="utf-8").read()
run_d, run_m, run_y = re.search(r"written and run on (\d+) (\w+) (\d{4})", rerun).groups()
py_from = re.search(r"PY=\((\d{4})-\d{4}\)", rerun).group(1)

out = [
    ("field_rerun_year", run_y, "year the frozen query was rerun (protocols/wos_rerun_20261122.md, run log)"),
    ("field_rerun_day", int(run_d), "day of month of the rerun (22 November)"),
    ("field_from_year", py_from, "first publication year of the rerun (PY limit)"),
    ("field_wos_reread_pct", round(100 * len(rel) / len(scr)), "re-read sample, percent of records (printed rounded)"),
    ("field_wos_records", f"{len(scr):,}", "records returned by the frozen Topic-field query rerun on 22 November 2026 (Article or Review, 2014-2027)"),
    ("field_wos_eligible", dec.count("include"), "records screened as eligible AI studies of AOPs for water"),
    ("field_wos_uncertain", dec.count("uncertain"), "records screened as uncertain (boundary cases, not decidable from the abstract)"),
    ("field_wos_excluded", f"{dec.count('exclude'):,}", "records excluded"),
    ("field_wos_reread_agree", rel_agree, "re-read records with the same screening decision"),
    ("field_wos_reread_n", len(rel), "records in the random 10% re-read"),
    ("field_coded_in_eligible", len(in46), "of the coded studies, those among the eligible records"),
    ("field_frame", dec.count("include") - len(in46), "eligible records outside the coded studies, the sampling frame"),
    ("field_strata", len({r["stratum"] for r in draw}), "strata: three publication periods by three process groups"),
    ("field_sample_main", len(main), "studies drawn for full-text reading"),
    ("field_sample_reread", len(reread), "studies drawn for an independent second reading"),
    ("field_ci_level", ci_level, "interval level of the field estimate (scheme section 8)"),
    ("field_abstract_any", any_yes, "eligible abstracts that report at least one of the six checks"),
    ("field_abstract_any_pct", round(100 * any_yes / len(ab)), "the same, percent of eligible abstracts (printed rounded)"),
    ("field_abstract46_ftpos", ft_pos, "checks the coded studies in the eligible set reported in full text (study-check pairs)"),
    ("field_abstract46_hit", abs_and_ft, "of those, checks their abstracts also report"),
]
# full-text sample (read and estimated in data/tables/sample100_20261122.md; estimator in scheme section 8)
coded = list(csv.DictReader(open(f"{ROOT}/data/tables/sample100_coded_20261122.csv", encoding="utf-8-sig")))
# (2026-12-07): the estimate with the 124 uncertain records as a tenth stratum is the reported one; the
# nine-stratum estimate (screened-eligible frame only) is kept for the SI (field9_*), with the readers' eligibility
# codes of the uncertain records as a sensitivity run (*_readerE0).
est = {(r["domain"], r["outcome"]): r for r in csv.DictReader(open(f"{ROOT}/data/tables/sample100_estimates_10strata_20261207.csv", encoding="utf-8"))}
est9 = {(r["domain"], r["outcome"]): r for r in csv.DictReader(open(f"{ROOT}/data/tables/sample100_estimates_20261122.csv", encoding="utf-8"))}
estR = {(r["domain"], r["outcome"]): r for r in csv.DictReader(open(f"{ROOT}/data/tables/sample100_estimates_10strata_readerE0_20261207.csv", encoding="utf-8"))}
unc = list(csv.reader(open(f"{ROOT}/data/tables/uncertain15_counts_20261207.csv", encoding="utf-8")))[1:]
agr = {r["item"]: r for r in csv.DictReader(open(f"{ROOT}/data/tables/sample100_agreement_20261122.csv", encoding="utf-8"))}
six_names = {name for name, _ in ec.CHECKS}
vsab = [r for r in csv.DictReader(open(f"{ROOT}/data/tables/sample100_vs_abstract_20261122.csv", encoding="utf-8")) if r["check"] in six_names]
assert len(vsab) == 6
yes = lambda v: str(v).strip().lower() in ("1", "yes", "true")
n_read = len(coded)
assert all(r["text_version"] == "version_of_record" for r in coded)
assert len(est) == 14 and float(est[("all", "None of the six")]["frame_minus_53_pp"]) < 0 and float(est[("claims treatment", "None of the six")]["frame_minus_53_pp"]) < 0
ne_all, ne_tr, bio = est[("all", "None of the six")], est[("claims treatment", "None of the six")], est[("all", "Toxicity bioassay")]
assert ne_tr["bound_n_missing"] == ne_all["bound_n_missing"]
six = ["toc_cod", "products", "bioassay", "real_water", "byproducts", "leaching", "none"]
# Newcombe-type intervals; every comparison, both domains, spans 0 (the Wald interval of the bioassay did not)
assert all(float(est[k]["diff_ci_low"]) <= 0 <= float(est[k]["diff_ci_high"]) for k in est)
assert max(est, key=lambda k: abs(float(est[k]["frame_minus_53_pp"]))) == ("all", "Toxicity bioassay")
assert len({agr[c]["n"] for c in six}) == 1 and all(agr[c]["agree"] == agr[c]["n"] for c in six)
out += [
    ("field_sample_read", n_read, "drawn studies obtained and read (version of record, main text and SI)"),
    ("field_sample_missing", int(est9[("all", "None of the six")]["bound_n_missing"]), "drawn studies not obtained, not replaced (printed as a word)"),
    ("field_bound_n_missing", int(ne_all["bound_n_missing"]), "studies in the bounds: sample studies plus uncertain records not obtained (printed as a word)"),
    ("field_sample_ineligible", sum(not yes(r["eligible"]) for r in coded), "studies read that were not eligible on reading (printed as a word)"),
    ("field_sample_eligible", sum(yes(r["eligible"]) for r in coded), "studies read that were eligible on reading (denominator of the abstract-against-full-text table; 12-11)"),
    ("field_reread_obtained", agr["none"]["n"], "second-reading studies obtained and read twice; both readings agree on each of the six checks and on none"),
    ("field_reread_treat_agree", agr["treat"]["agree"], "of those, readings agreeing on the treatment claim"),
    ("field_reread_elig_agree", agr["eligible"]["agree"], "of those, readings agreeing on eligibility"),
    ("field_none_pct", ne_all["population_pct"], "eligible studies reporting none of the six checks, field estimate (%)"),
    ("field_none_ci_low", ne_all["pop_ci_low"], "95% interval, lower (Wilson, effective n)"),
    ("field_none_ci_high", ne_all["pop_ci_high"], "95% interval, upper"),
    ("field_none_bound_low", ne_all["bound_low_pct"], "bound: the missing studies all report at least one check"),
    ("field_none_bound_high", ne_all["bound_high_pct"], "bound: the missing studies all report none"),
    ("field_none_treat_pct", ne_tr["population_pct"], "studies claiming to predict treatment performance reporting none, field estimate (%)"),
    ("field_none_treat_ci_low", ne_tr["pop_ci_low"], "95% interval, lower"),
    ("field_none_treat_ci_high", ne_tr["pop_ci_high"], "95% interval, upper"),
    ("field_none_treat_bound_low", ne_tr["bound_low_pct"], "bound: the missing studies all report at least one check"),
    ("field_none_treat_bound_high", ne_tr["bound_high_pct"], "bound: the missing studies all report none"),
    ("field_none_diff_pp", str(abs(float(ne_all["frame_minus_53_pp"]))), "frame minus 53, none of the six, all studies; printed as 'points lower' (value is negative)"),
    ("field_none_diff_ci_low", str(abs(float(ne_all["diff_ci_low"]))), "95% interval of the difference, lower, printed with a minus sign"),
    ("field_none_diff_ci_high", ne_all["diff_ci_high"], "95% interval of the difference, upper"),
    ("field_none_treat_diff_pp", str(abs(float(ne_tr["frame_minus_53_pp"]))), "frame minus 53, none of the six, claimants; printed as 'points lower' (value is negative)"),
    ("field_none_treat_diff_ci_low", str(abs(float(ne_tr["diff_ci_low"]))), "95% interval of the difference, lower, printed with a minus sign"),
    ("field_none_treat_diff_ci_high", ne_tr["diff_ci_high"], "95% interval of the difference, upper"),
    ("field_n_comparisons", len(est), "comparisons of the field (frame) with the coded studies: six checks and none of the six, all studies and claimants"),
    ("field_abs_sens_min", f"{min(float(r['abstract_sensitivity_pct']) for r in vsab):.0f}", "sample: lowest share of full-text checks that the abstract also reports, across the six checks (%)"),
    ("field_abs_sens_max", f"{max(float(r['abstract_sensitivity_pct']) for r in vsab):.0f}", "sample: highest share of full-text checks that the abstract also reports, across the six checks (%)"),
    ("field_bioassay_frame_pct", bio["frame_pct"], "eligible studies outside the coded studies (the frame) with a toxicity bioassay, estimate (%)"),
    ("field_bioassay_53_pct", bio["coded53_pct"], "the coded studies with a toxicity bioassay (%)"),
    ("field_bioassay_diff_pp", bio["frame_minus_53_pp"], "frame minus 53, percentage points; the largest of the 14 differences"),
    ("field_bioassay_diff_ci_low", str(abs(float(bio["diff_ci_low"]))), "95% interval of the difference, lower (Newcombe-type: design-based frame limits with Wilson limits of the coded studies), printed with a minus sign"),
    ("field_bioassay_diff_ci_high", bio["diff_ci_high"], "95% interval of the difference, upper"),
]
n9, t9 = est9[("all", "None of the six")], est9[("claims treatment", "None of the six")]
out += [(f"field9_{a}_{x}", r[b], f"nine-stratum estimate (screened-eligible frame only, SI): {d}")
        for a, r in (("none", n9), ("none_treat", t9))
        for b, x, d in (("population_pct", "pct", "none of the six (%)"), ("pop_ci_low", "ci_low", "95% interval, lower"),
                        ("pop_ci_high", "ci_high", "95% interval, upper"), ("bound_low_pct", "bound_low", "bound, low"),
                        ("bound_high_pct", "bound_high", "bound, high"))]
out += [(f"field_{a}_readerE0", estR[k]["population_pct"], f"ten strata with the readers' eligibility codes (U03, U09 eligible): {d} (%)")
        for a, k, d in (("none", ("all", "None of the six"), "none of the six, all"),
                        ("none_treat", ("claims treatment", "None of the six"), "none of the six, claimants"),
                        ("realwater", ("all", "Real water"), "real water, all"))]
out += [("field_realwater_pct", est[("all", "Real water")]["population_pct"], "eligible studies with real water, field estimate (%)"),
        ("field9_realwater_pct", est9[("all", "Real water")]["population_pct"], "the same, nine strata (%)")]
out += [(n, v, d) for n, v, d in unc]  # uncertain records read in full (scripts/checks/aggregate_uncertain15_20261207.py)
with open(f"{ROOT}/data/tables/field_estimate_counts_20261123.csv", "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["name", "value", "definition"])
    w.writerows(out)
for name, v, _ in out:
    print(name, v)
