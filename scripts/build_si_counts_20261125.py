#!/usr/bin/env python3
"""Counts printed only in the Supporting Information (2026-11-25), computed from the primary tables and records.

Each row: name, value, definition, source. The SI build (scripts/build_si_20261125.py) prints a number only through
a token that names a row of this table or of the other counts tables, so every SI number has a recorded source.
Output: data/tables/si_counts_20261125.csv
Run from the project root: python3 scripts/build_si_counts_20261125.py
"""
import csv
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from lib.retracted_20261215 import is_retracted  # noqa: E402 
T = ROOT / "data/tables"
rows = []


def add(name, value, definition, source):
    rows.append({"name": name, "value": value, "definition": definition, "source": source})


def read(p):
    return list(csv.DictReader(open(p, encoding="utf-8-sig")))


# --- quote checks of the two reading rounds (deterministic check of every quote at its page and block)
for tag, f in (("r1", "check_report.json"), ("r2", "env_check_report.json")):
    rep = {k: v for k, v in json.load(open(ROOT / "data/coded_studies" / f, encoding="utf-8")).items() if not is_retracted(k)}
    ok = sum(v["quotes"]["ok"] for v in rep.values())
    fig = sum(v["quotes"]["figure_only"] for v in rep.values())
    bad = sum(v["quotes"]["bad"] + v["quotes"]["moved"] for v in rep.values())
    assert bad == 0 and all(v["status"] == "ok" for v in rep.values())
    add(f"quotes_{tag}_ok", ok, f"round {tag[1]} quotes found verbatim at their page and block", f"data/coded_studies/{f}")
    add(f"quotes_{tag}_figure_only", fig, f"round {tag[1]} evidence items read only from a figure image (no text quote)",
        f"data/coded_studies/{f}")
    add(f"quotes_{tag}_records", len(rep), f"round {tag[1]} records checked", f"data/coded_studies/{f}")

# --- title and abstract screening of the 3,908 records
scr = read(T / "wos_screening_20261122.csv")
by = Counter((r["decision"], r["reason_code"]) for r in scr)
for (d, code), n in by.items():
    add(f"screen_{code}", n, f"records with decision {d} and reason {code}", "data/tables/wos_screening_20261122.csv")
rel = [r for r in scr if r["reliability_sample"] in ("1", "yes", "True", "true")]
add("screen_reread_n", len(rel), "records in the screening re-read sample", "data/tables/wos_screening_20261122.csv")


# --- strata of the sampling frame (688 eligible records outside the coded studies)
def period(y):
    y = int(y)
    return "<=2021" if y <= 2021 else ("2022-2024" if y <= 2024 else "2025-2027")


def group(fams):
    f = set(x for x in re.split(r"[;,|]\s*", fams) if x)
    return "persulfate" if "persulfate" in f else ("photocatalysis" if "photocatalysis" in f else "other")


elig = [r for r in scr if r["decision"] == "include"]
frame = [r for r in elig if r["known_coded53"] == "no"]
assert len(elig) == 733 and len(frame) == 688  # 734 before (one eligible record retracted)
assert not any(is_retracted(r["DOI"]) for r in elig)
NH = Counter((period(r["year"]), group(r["aop_family"])) for r in frame)
# N_h fixed in protocols/sample100_scheme_20261122.md section 8 (≤2021 other, persulfate, photocatalysis; 2022–2024; 2025–2027)
expected = [81, 18, 79, 74, 26, 95, 126, 54, 135]
order = [(p, g) for p in ("<=2021", "2022-2024", "2025-2027") for g in ("other", "persulfate", "photocatalysis")]
assert [NH[k] for k in order] == expected, [NH[k] for k in order]
drawn = read(T / "sample100_20261122.csv")
coded = read(T / "sample100_coded_20261122.csv")
key = lambda s: (s.split("|")[0][2:], s.split("|")[1])  # 'a_<=2021|other' -> ('<=2021', 'other')
main_n = Counter(key(r["stratum"]) for r in drawn if r["role"] == "main")
res_n = Counter(key(r["stratum"]) for r in drawn if r["role"] == "reserve")
read_n = Counter(key(r["stratum"]) for r in coded)
elig_n = Counter(key(r["stratum"]) for r in coded if r["eligible"] in ("1", "True", "yes"))
for p, g in order:
    k = f"{p}|{g}"
    add(f"stratum_N[{k}]", NH[(p, g)], f"frame records in stratum {k}", "data/tables/wos_screening_20261122.csv")
    add(f"stratum_main[{k}]", main_n[(p, g)], f"studies drawn into the main sample, stratum {k}", "data/tables/sample100_20261122.csv")
    add(f"stratum_reserve[{k}]", res_n[(p, g)], f"reserves drawn, stratum {k}", "data/tables/sample100_20261122.csv")
    add(f"stratum_read[{k}]", read_n[(p, g)], f"drawn studies obtained and read, stratum {k}", "data/tables/sample100_coded_20261122.csv")
    add(f"stratum_eligible[{k}]", elig_n[(p, g)], f"studies eligible on full text, stratum {k}", "data/tables/sample100_coded_20261122.csv")
assert sum(main_n.values()) == 100 and sum(res_n.values()) == 30 and sum(read_n.values()) == 95 and sum(elig_n.values()) == 93

# --- composition: the coded studies against the eligible records
works = {r["doi"].lower(): r for r in read(Path(os.environ.get("AOP_LITLIB", Path.home() / "research/literature_library")) / "catalog/works.csv") if r["doi"]}
keys53 = [k for k in json.load(open(ROOT / "data/coded_studies/study_keys_53.json", encoding="utf-8")) if not is_retracted(k)]  # record file stems
recs = {}
for k in keys53:
    fp = ROOT / f"data/coded_studies/records_si/{k}.json"  # copy with the SI files read in 2026-12
    d = json.load(open(fp if fp.exists() else ROOT / f"data/coded_studies/records/{k}.json", encoding="utf-8"))
    recs[d["doi"].lower()] = d
dois53 = list(recs)
assert len(dois53) == 52, len(dois53)  # 53 before 
# SI files read only in part (some slices read; an unread peer-review file is not SI)
add("si_files_partial", sum(1 for d in recs.values() for x in d.get("files_read", []) if x.get("label") != "main"
                            and 0 < len(set(x.get("slices_read") or [])) < (x.get("slices_total") or 0)),
    "SI files of the coded studies read only in part (records files_read)", "data/coded_studies/records*/*.json")
FOUR = {"water research", "environmental science & technology", "environmental science and technology",
        "journal of hazardous materials", "chemical engineering journal"}


def jnorm(j):
    return re.sub(r"\s+", " ", j.strip().lower().replace("&amp;", "&"))


comp = {"eligible": Counter(), "coded53": Counter()}
LAB = {"eligible": "eligible", "coded53": "coded studies"}  # names keep coded53; the coded studies are fewer since 
for r in elig:
    comp["eligible"][period(r["year"])] += 1
    comp["eligible"][group(r["aop_family"])] += 1
    comp["eligible"]["four_journals"] += jnorm(r["journal"]) in FOUR
wos_by_doi = {r["DOI"].lower(): {"year": r["year"], "journal": r["journal"]} for r in scr if r["DOI"]}
for d in dois53:
    w = works.get(d) or wos_by_doi[d]  # two of the 53 are not in the library catalog; their WoS record gives year and journal
    a3 = recs[d]["fields"]["A3"]["value"]
    comp["coded53"][period(w["year"])] += 1
    comp["coded53"][group(";".join(a3 if isinstance(a3, list) else [a3]))] += 1
    comp["coded53"]["four_journals"] += jnorm(w["journal"]) in FOUR
for set_, c in comp.items():
    n = len(elig) if set_ == "eligible" else len(dois53)
    for k in ("<=2021", "2022-2024", "2025-2027", "persulfate", "photocatalysis", "other", "four_journals"):
        add(f"comp_{set_}[{k}]", c[k], f"{LAB[set_]}: records in {k}" + (" (Water Research, ES&T, J. Hazard. Mater., Chem. Eng. J.)"
            if k == "four_journals" else ""), "wos_screening_20261122.csv; coded studies: library catalog year and journal, record A3")
        add(f"comp_{set_}_pct[{k}]", f"{100 * c[k] / n:.0f}", f"{LAB[set_]}: percent in {k} (printed rounded)", "computed from the count")

# --- abstract coding of the eligible records on the six checks (734 abstracts coded; the retracted record is left out)
elig_rid = {r["rid"] for r in elig}
ab = [r for r in read(T / "abstract_six_checks_734_20261122.csv") if r["rid"] in elig_rid]
assert len(ab) == len(elig)
for col in ("toc_cod", "products", "toxicity_bioassay", "real_water", "byproducts_concern", "metal_leaching", "treatment_claim"):
    for v, n in Counter(r[col] for r in ab).items():
        add(f"abstract_{col}[{v}]", n, f"eligible abstracts coded {v} on {col}", "data/tables/abstract_six_checks_734_20261122.csv")

# --- PMS pilot: second reading including the added paper
cmp_ = json.load(open(ROOT / "data/pilot/second_reader_compare.json", encoding="utf-8"))
add("pilot_reread_all_papers", len(cmp_), "papers re-read, protocol set plus the added paper", "data/pilot/second_reader_compare.json")
add("pilot_reread_all_agree", sum(v["agree"] for v in cmp_.values()), "coded items agreeing, all re-read papers",
    "data/pilot/second_reader_compare.json")
add("pilot_reread_all_items", sum(v["total"] for v in cmp_.values()), "coded items compared, all re-read papers",
    "data/pilot/second_reader_compare.json")

rc_ = {r["name"]: r["value"] for r in read(T / "recode_counts_20261122.csv")}
add("further_sources", int(rc_["papers_read"]) - int(rc_["studies_coded"]), "sources read in the first pass for citation checks only",
    "data/tables/recode_counts_20261122.csv (papers_read minus studies_coded)")
ros = read(T / "review_source_roster_20261122.csv")
R_ = "data/tables/review_source_roster_20261122.csv"
add("roster_n", len(ros), "sources in the roster, all read in full", R_)
add("roster_cited", sum(bool(r["reference_no"].strip()) for r in ros), "roster sources cited in the main text", R_)
add("roster_own", sum(r["own_work"] == "yes" for r in ros), "roster sources by the authors' group", R_)
add("roster_si", sum(r["si"] == "yes" for r in ros), "roster sources with an SI file available to us", R_)
add("roster_own_coded", sum(r["own_work"] == "yes" and r["doi"].lower() in {d.lower() for d in dois53} for r in ros),
    "coded studies by the authors' group (A9)", R_)
for role, n in Counter(r["role"] for r in ros).items():
    add(f"roster_role[{role}]", n, f"roster sources with role {role}", R_)

pc = read(T / "pms531_pilot30_20261122_coded.csv")
P = "data/tables/pms531_pilot30_20261122_coded.csv"
add("pilot_reserve_used", sum(r["role"] == "reserve" for r in pc), "reserves used in the analysis set", P)
add("pilot_no_degradation", sum(r["has_degradation_experiment"] == "no" for r in pc), "papers with own experiments but no degradation run", P)
add("pilot_toc_only", sum("TOC" in r["toc_metric_types"].split(";") for r in pc), "papers reporting TOC itself (not only DOC, COD or unspecified)", P)
add("pilot_two_or_more", sum(r["toc_reporting"] == "two_or_more_conditions" for r in pc), "papers reporting carbon removal for two or more conditions", P)
add("pilot_choice_excl_control", sum(r["has_design_choice_set_excl_control"] == "yes" for r in pc), "choice sets left when system controls are not counted", P)
add("pilot_choice_excl_control_matrix", sum(r["has_choice_set_excl_control_and_matrix"] == "yes" for r in pc),
    "choice sets left when system controls and water-matrix changes are not counted", P)
k_any = sum(r["toc_reporting"] != "none" for r in pc)
z = 1.959963984540054
ph, nn = k_any / len(pc), len(pc)
cen, half = (ph + z * z / (2 * nn)) / (1 + z * z / nn), z * ((ph * (1 - ph) / nn + z * z / (4 * nn * nn)) ** 0.5) / (1 + z * z / nn)
add("pilot_any_min_pct", f"{100 * ph:.0f}", "papers reporting any carbon measure, percent of 30 (printed rounded)", P)
add("pilot_any_min_ci_low", f"{100 * (cen - half):.1f}", "same, Wilson 95% interval, low (%)", P)
add("pilot_any_min_ci_high", f"{100 * (cen + half):.1f}", "same, Wilson 95% interval, high (%)", P)
# like-for-like check of the pilot's TOC share against the meta-analysis
k_toc = sum("TOC" in r["toc_metric_types"].split(";") for r in pc)
pt = k_toc / nn
cen_t, half_t = (pt + z * z / (2 * nn)) / (1 + z * z / nn), z * ((pt * (1 - pt) / nn + z * z / (4 * nn * nn)) ** 0.5) / (1 + z * z / nn)
add("pilot_toc_pct", f"{100 * pt:.1f}", "papers reporting TOC itself, percent of 30", P)
add("pilot_toc_ci_low", f"{100 * (cen_t - half_t):.1f}", "same, Wilson 95% interval, low (%)", P)
add("pilot_toc_ci_high", f"{100 * (cen_t + half_t):.1f}", "same, Wilson 95% interval, high (%)", P)
add("meta_toc_pct", f"{100 * 311 / 531:.1f}", "papers of the meta-analysis with a TOC removal value, 311 of 531 (%)",
    "manuscript_sources/factsheet (doi 10.1016/j.jhazmat.2026.142422: 311 studies with TOC; 531 studies)")
assert float(f"{100 * (cen_t + half_t):.1f}") < 100 * 311 / 531  # the meta-analysis share lies above the pilot's TOC interval
# (A2): the endpoint pairs of Table 2 by tier and run
EP = json.load(open(ROOT / "manuscript_sources/endpoint_pairs.json", encoding="utf-8"))["pairs"]
EPF = "manuscript_sources/endpoint_pairs.json"
add("pairs_n", len(EP), "coded studies and kinetics-context sources reporting both a parent (or color) and a TOC or COD removal", EPF)
# census studies judged on their full texts after the estimate (sensitivity, not the reported estimate)
CFE = read(ROOT / "data/tables/census_fulltext_eligibility_20261202.csv")
CFS = {(r["domain"], r["outcome"]): r for r in read(T / "census_fulltext_sensitivity_20261202.csv")}
EST = {(r["domain"], r["outcome"]): r for r in read(T / "sample100_estimates_10strata_20261207.csv")}
CFF = "data/tables/census_fulltext_sensitivity_20261202.csv (scripts/sample100_20261122/census_fulltext_check_20261202.py)"
add("census_claimants", EST[("claims treatment", "None of the six")]["census_n"], "census studies that claim treatment (sample100 estimates, census_n)", "data/tables/sample100_estimates_10strata_20261207.csv")
add("census_ft_eligible", sum(r["eligible_on_full_text"] == "yes" for r in CFE), "census studies meeting the screening criteria on their full texts (judged 12-02)",
    "data/tables/census_fulltext_eligibility_20261202.csv")
for nm, col in (("pct", "population_pct"), ("ci_low", "pop_ci_low"), ("ci_high", "pop_ci_high")):
    add(f"census_ft_none_{nm}", CFS[("all", "None of the six")][col], f"none of the six, all eligible, census without the study not eligible on full text ({col})", CFF)
assert CFS[("claims treatment", "None of the six")]["population_pct"] == EST[("claims treatment", "None of the six")]["population_pct"]
add("census_ft_max_shift", f'{max(abs(float(CFS[k][c]) - float(EST[k][c])) for k in CFS for c in ("population_pct", "pop_ci_low", "pop_ci_high")):.1f}',
    "largest change of a Table S7 field estimate or interval limit when the census study not eligible on full text is left out (points)", CFF)
# the search of 11-22 covered the original layer; the coded studies outside it were checked later
add("pairs_n_original", sum(x.get("layer", "original") == "original" for x in EP), "of these, found by the search of the original layer (11-22)", EPF)
add("pairs_added", sum(x.get("layer") == "added_20261202" for x in EP), "of these, found among the coded studies outside the original layer (12-02)", EPF)
ros_layer = {r["doi"].lower(): r["source_layer"] for r in read(T / "review_source_roster_20261122.csv")}
add("coded_outside_search", sum(not ros_layer.get(d.lower(), "").startswith("original") or d.lower() == "10.1038/s44221-026-00634-9" for d in dois53),
    "coded studies outside the search of the original layer: those added in revision and the methods comparator [7]", "data/tables/review_source_roster_20261122.csv")
PA = {r["doi"]: [] for r in read(ROOT / "figures/supporting/data/fig2a_endpoint_pairs_same_solution.csv")}
for r in read(ROOT / "figures/supporting/data/fig2a_endpoint_pairs_same_solution.csv"):
    PA[r["doi"]].append(float(r["parent_pct"]))
add("pairs_near_complete", sum(min(v) >= 95 for v in PA.values()), "studies with both endpoints for the same target and system whose parent removal is 95% or more for every target (Table 2 data)", "figures/supporting/data/fig2a_endpoint_pairs_same_solution.csv")
assert len(PA) == sum(x["tier"] == "A_same_solution" for x in EP)
add("pairs_same_solution", sum(x["tier"] == "A_same_solution" for x in EP), "of these, both endpoints for the same target and water", EPF)
add("pairs_same_run", sum(x["tier"] == "A_same_solution" and x["same_conditions"] == "yes" for x in EP),
    "of those, both under the same stated conditions (same_conditions yes)", EPF)
add("pairs_run_unclear", sum(x["tier"] == "A_same_solution" and x["same_conditions"] == "unclear" for x in EP),
    "of those, the carbon run not described", EPF)
# (A13): halide sources of the studies with a halide in the test water (27 after the SI reading)
HS = read(T / "halide_sources_20261201.csv")
assert len(HS) == int({r["name"]: r["value"] for r in read(T / "env_counts_20261122.csv")}["env_halide_present"]), \
    "rerun scripts/checks/halide_sources_20261201.py: its groups do not cover env_halide_present"
for g in ("bromide", "chloride_deliberate", "chloride_ph_only", "compiled_only", "catalyst_only"):
    add(f"halide_{g}", sum(r["group"] == g for r in HS), f"studies with a halide in the test water, group {g}",
        "data/tables/halide_sources_20261201.csv (scripts/checks/halide_sources_20261201.py)")
add("halide_own_deliberate", sum(r["group"] in ("bromide", "chloride_deliberate") for r in HS),
    "bromide, or chloride added on purpose or native to a real water, in the authors' own test water", "data/tables/halide_sources_20261201.csv")
add("halide_own_water", sum(r["group"] != "compiled_only" for r in HS), "studies with a halide in the water of their own experiments (all groups but compiled data only)", "data/tables/halide_sources_20261201.csv")
# (A3): leaching measured as a dissolved concentration; one study reports weight percentages only (H6 detail)
LEACH_WT = {"10.1038/s41467-025-65500-w"}
ER = [json.load(open(f, encoding="utf-8")) for f in sorted((ROOT / "data/coded_studies/env_records").glob("*.json")) if not is_retracted(f.stem)]
h6 = lambda r: r["fields"]["H6"].get("value") if isinstance(r["fields"]["H6"].get("value"), str) else ",".join(r["fields"]["H6"].get("value") or [])
lch = [r["doi"].lower() for r in ER if h6(r) in ("compared_to_limit", "measured_no_limit")]
assert LEACH_WT <= set(lch)
add("leach_dissolved", len(set(lch) - LEACH_WT), "studies measuring leaching as a dissolved concentration", "data/coded_studies/env_records (H6)")
# (A3, A15): figure values printed in the text, named here so the text can cite them by name
# (figures redrawn; names no longer carry panel letters, 12-15: redrawn again, files of the new figures)
F2 = {(r["panel"], r["item"]): r for r in read(ROOT / "figures/data/fig2_endpoint_gap.csv")}
F2S = "figures/data/fig2_endpoint_gap.csv"
F3R = {(r["panel"], r["item"]): r for r in read(ROOT / "figures/data/fig4_left_in_water.csv")}
F3S = "figures/data/fig4_left_in_water.csv"
add("read53_none_of_six", F3R[("b", "read in full, none of six, all")]["value"], "of the coded studies, studies reporting none of the six checks", F3S)
for tag, lab in (("own", "Own data"), ("lit", "Literature data")):
    add(f"claim_{tag}_none", F3R[("c", f"{lab}: 0 checks")]["value"], f"claimants modeling {lab.lower()} with none of the six checks", F3S)
    add(f"claim_{tag}_n", F3R[("c", f"{lab}: 0 checks")]["of"], f"claimants modeling {lab.lower()}", F3S)
# grades shown in Figure 4a and not printed elsewhere, and what each count rests on
for name, item, d in (("fig4a_oxidant_partial", "Residual oxidant: level 2", "coded studies that added a quencher before analysis and did not measure the residual oxidant"),
                      ("fig4a_energy_indirect", "Energy and chemicals: level 1", "coded studies giving applied power or current only"),
                      ("fig4a_products_indirect", "Transformation products: level 1", "coded studies that predicted transformation products only")):
    add(name, F3R[("a", item)]["value"], d, F3S)
lim = {r["doi"].lower() for r in ER if h6(r) == "compared_to_limit"}
assert LEACH_WT <= lim
add("leach_limit_wt", len(lim & LEACH_WT), "studies comparing leaching with a named limit from weight percentages only", "data/coded_studies/env_records (H6)")
add("leach_limit_dissolved", len(lim - LEACH_WT), "studies comparing a dissolved concentration with a named limit (Figure S2c)", "data/coded_studies/env_records (H6)")
r1, r2 = (set(json.load(open(ROOT / "data/coded_studies" / f, encoding="utf-8"))) for f in ("check_report.json", "env_check_report.json"))
r1, r2 = ({k for k in s if not is_retracted(k)} for s in (r1, r2))
assert r2 < r1
add("quotes_r1_other_records", len(r1 - r2), "round 1 records of sources that are not coded studies (read with the same scheme)", "data/coded_studies/check_report.json")
add("pilot_borderline_if_counted", 4, "choice-set papers if the borderline batch-and-flow paper were counted (sensitivity)",
    "data/pilot/adjudication.md")
# protocol constants, fixed before sampling or reading
PR = "protocols/"
for name, v, d, s in (
        ("pilot_drawn", 40, "papers drawn in the pilot (30 main, then reserves in draw order)", PR + "pms531_pilot30_protocol_20261122.md"),
        ("pilot_reserves", 10, "reserves drawn in the pilot", PR + "pms531_pilot30_protocol_20261122.md"),
        ("pilot_gate", 4, "choice-set papers needed to read all 531", PR + "pms531_pilot30_protocol_20261122.md"),
        ("pilot_random_extra", 5, "papers re-read at random besides the choice-set papers", PR + "pms531_pilot30_protocol_20261122.md"),
        ("seed_pilot", 20261122, "seed of the pilot draw (Python random.Random)", PR + "pms531_pilot30_protocol_20261122.md"),
        ("seed_pilot_reread", 20261123, "seed of the pilot re-read draw", PR + "pms531_pilot30_protocol_20261122.md"),
        ("seed_sample", 20261122, "seed of the stratified draw (numpy default_rng)", PR + "sample100_protocol_20261122.md"),
        ("seed_reread", 2026112215, "seed of the sample re-read draw", PR + "sample100_scheme_20261122.md"),
        ("seed_uncertain", 2026120124, "seed of the draw of the uncertain records (Python random.Random)", PR + "groupB_reading_20261201.md"),
        ("boot_reps", 2000, "bootstrap replicates", PR + "sample100_scheme_20261122.md"),
        ("quote_max_words", 50, "maximum words in a quote", PR + "recode_coding_scheme_20261122.md"),
        ("slice_max_chars", 6000, "maximum characters in a reading slice", "SKILL.md")):
    add(name, v, d, s)
# the coded studies in the rerun search
d53 = set(dois53)
in_wos = [r for r in scr if r["DOI"].lower() in d53]
add("coded53_in_wos", len(in_wos), "of the coded studies, records in the 3,908", "data/tables/wos_screening_20261122.csv")
for dec, n in Counter(r["decision"] for r in in_wos).items():
    add(f"coded53_wos_{dec}", n, f"of those, screened {dec}", "data/tables/wos_screening_20261122.csv")
add("wos_with_doi", sum(bool(r["DOI"]) for r in scr), "records with a DOI", "data/tables/wos_screening_20261122.csv")
sc = read(T / "sample100_coded_20261122.csv")
add("sample_vor", sum(r["text_version"] == "version_of_record" for r in sc), "sample studies read in the version of record",
    "data/tables/sample100_coded_20261122.csv")
add("sample_si_missing", sum(bool(r["si_missing"]) for r in sc), "sample studies with a listed SI not obtained",
    "data/tables/sample100_coded_20261122.csv")

# abstract coding: second reading of a random 10% (data/abstract_codes/reliability.json)
rel_ = {r["field"]: r for r in json.load(open(ROOT / "data/abstract_codes/reliability.json", encoding="utf-8"))}
six = ["toc_cod", "products", "toxicity_bioassay", "real_water", "byproducts_concern", "metal_leaching"]
RJ = "data/abstract_codes/reliability.json"
add("abs_rel_n", rel_["toc_cod"]["n"], "abstracts read a second time (random 10%)", RJ)
agree_n = [round(rel_[f]["agree"] * rel_[f]["n"]) for f in six]
add("abs_rel_agree_min", min(agree_n), "abstracts coded identically, lowest across the six checks", RJ)
add("abs_rel_agree_max", max(agree_n), "abstracts coded identically, highest across the six checks", RJ)
add("abs_rel_kappa_min", f"{min(rel_[f]['kappa'] for f in six):.2f}", "Cohen's kappa, lowest across the six checks", RJ)
add("abs_rel_kappa_max", f"{max(rel_[f]['kappa'] for f in six):.2f}", "Cohen's kappa, highest across the six checks", RJ)
# the authors' check of the model's codes for 40 abstracts (not blind; filled on the authors' word)
AO = read(T.parent / "review/abstract_check_40_20261122_owner.csv")
AOC = [k for k in AO[0] if k.startswith("author_") and k != "author_note"]
AOF = "data/human_second_reader/abstract_check_40_20261122_owner.csv"
add("abs_author_n", len(AO), "abstracts whose model codes the authors checked", AOF)
add("abs_author_yes_stratum", sum(r["stratum"] == "at_least_one_yes" for r in AO), "of these, drawn among abstracts with at least one check coded yes", AOF)
add("abs_author_no_stratum", sum(r["stratum"] == "no_yes" for r in AO), "of these, drawn among abstracts with no check coded yes", AOF)
add("abs_author_items", len(AOC), "codes checked per abstract (six checks, solid, treatment claim, environmental claims)", AOF)
add("abs_author_correct", sum(r[k] == "对" for r in AO for k in AOC), "codes the authors judged correct", AOF)
add("abs_author_codes", len(AO) * len(AOC), "codes checked in all", AOF)
add("seed_abs_owner", 4040, "seed of the draw of the 40 abstracts", "data/tables/abstract_six_checks_734_20261122.md")
add("pilot_rank_units", 7, "catalysts in the largest choice set (rate constant and TOC at 60 min)", "data/tables/pms531_pilot30_20261122.md")
add("pilot_rank_rho", "0.964", "Spearman rank correlation of the two orders in that set", "data/tables/pms531_pilot30_20261122.md")

# own counts printed in the main text that no other row names, so the numbers registry binds them by name
add("coded53_not_eligible", len(d53) - sum(r["decision"] == "include" for r in in_wos),
    "of the coded studies, those not among the eligible records (not in the 3,908, or screened uncertain)",
    "data/tables/wos_screening_20261122.csv")
add("model_target_loss", F2[("a", "Target loss modeled (any)")]["n"],
    "of the coded studies, studies modeling the loss of a target (parent compound, color, or rate constant)", F2S)
add("model_tocod", F2[("a", "TOC, COD or bulk modeled (any)")]["n"], "of the coded studies, studies whose modeled endpoints include TOC, COD or a bulk measure (Figure 2a)", F2S)
add("model_tocod_no_target", F2[("a", "TOC/COD/bulk, no target loss")]["n"], "of these, studies that do not also model a target loss (Figure 2a row)", F2S)
# the main text says "none of them together with a target loss"
assert F2[("a", "TOC, COD or bulk modeled (any)")]["n"] == F2[("a", "TOC/COD/bulk, no target loss")]["n"]
EPA = [x for x in EP if x["tier"] == "A_same_solution"]
toc_a = sum(x["mineralization"]["metric"].startswith("TOC") for x in EPA)
cod_a = sum(x["mineralization"]["metric"].startswith("COD") for x in EPA)
assert toc_a + cod_a == len(EPA)
add("pairs_same_solution_toc", toc_a, "of the studies with both endpoints for the same target and water, those measuring TOC", EPF)
add("pairs_same_solution_cod", cod_a, "of the studies with both endpoints for the same target and water, those measuring COD", EPF)
add("pairs_not_same_solution", len(EP) - len(EPA), "of the studies reporting both endpoints, those not for the same target and water (tiers B and C)", EPF)
add("pairs_other_matrix", sum(x["tier"] == "B_same_system_different_matrix" for x in EP),
    "of those, TOC or COD measured only in a real wastewater, not in the parent-compound solution (tier B)", EPF)
add("pairs_lumped", sum(x["tier"] == "C_real_wastewater_lumped_or_minor_target" for x in EP),
    "of those, the parent measure a lumped class or a minor constituent of a real wastewater (tier C)", EPF)
F3 = {k: r["value"] for k, r in F3R.items()}
add("products_tentative_ms", F3[("a", "Transformation products: level 2")],
    "studies identifying products tentatively from mass spectra, without standards (H8 tentative_ms; Figure 4a, partial)", F3S)
add("realwater_wastewater", F3[("a", "Real water: level 3")], "studies using a real wastewater (A6 real_wastewater; Figure 4a, direct)", F3S)
add("realwater_spiked", F3[("a", "Real water: level 2")],
    "studies using a real water dosed with the target and no real wastewater (Figure 4a, partial)", F3S)
envc = {r["name"]: int(r["value"]) for r in read(T / "env_counts_20261122.csv")}
assert int(F3[("a", "Transformation products: level 2")]) + envc["env_products_confirmed"] == envc["env_products_any"]
assert int(F3[("a", "Real water: level 3")]) + int(F3[("a", "Real water: level 2")]) == int(rc_["real_water"])
add("pilot_top_tie", sum("tie" in r["top_agree"] for r in pc if r["has_choice_set"] == "yes"),
    "choice-set papers in which the first choice by parent removal shared first place by carbon removal", P)
CS = [r for r in read(ROOT / "data/coded_studies/coded_studies.csv") if r["doi"].lower() in d53]
assert len(CS) == len(dois53)
# these two counts rest on Claude's reading of the records (2026-12-01), not on a keyword rule
OXYHALIDE_MODELED = {"10.1038/s41545-025-00530-x"}  # C1: the RL controller trained on chlorate and perchlorate values
assert OXYHALIDE_MODELED <= d53
add("oxyhalide_modeled", len(OXYHALIDE_MODELED), "coded studies whose modeled endpoint is chlorate or perchlorate (record C1)",
    "data/coded_studies/coded_studies.csv (C1), read by Claude 2026-12-01")
SACRIFICIAL = {"10.1007/s11270-026-09321-7", "10.3390/molecules28135119", "10.1016/j.jclepro.2018.05.267"}  # iron or steel anodes
ER_ = {r["doi"].lower(): r for r in ER}
assert all(h6(ER_[d]) == "not_measured" for d in SACRIFICIAL)
add("leach_sacrificial_not_measured", len(SACRIFICIAL),
    "studies with sacrificial iron or steel electrodes in which dissolved metal was not measured (H6 value; electrodes read in the records)",
    "data/coded_studies/env_records (H6), read by Claude 2026-12-01")

with open(T / "si_counts_20261125.csv", "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["name", "value", "definition", "source"])
    w.writeheader()
    w.writerows(rows)
print(len(rows), "rows")
