#!/usr/bin/env python3
"""Counts printed in the review from the 2026-11-22 re-read of 53 AI-AOP studies.
Every count is computed here from data/coded_studies/coded_studies.csv and derived_fields.csv with the column
tests in scripts/figures/recode_common.py (the same tests the figures use). Writes
data/tables/recode_counts_20261122.csv (name, value, definition). The numbers registry reads this table."""
import csv, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/figures"))
import os
os.chdir(ROOT)
import recode_common as rc
from lib.retracted_20261215 import drop_retracted  # (scripts/ is put on the path by recode_common)

R = rc.load()
# the two studies coded "mixed" (own runs plus a minority of literature records, 90 + 14 and
# 563 + 37) are grouped with own experiments, by the bulk of their data; they were grouped with compiled data before
own = [r for r in R if r["B1_value"] in ("own_experiments", "mixed")]
lit = [r for r in R if r["B1_value"] == "literature_compiled"]
comp = [r for r in R if r["B1_value"] == "simulated"]
col = {h: fn for _, h, fn in rc.COLUMNS}
yes = lambda rows, h: sum(col[h](r) in ("yes", "flag") for r in rows)
WET = lambda r: rc.has(r, "E1", "quenching", "chemical_probe", "epr")
ATT = lambda r: col["Model attribution"](r) == "yes"
ASM = lambda r: r.get("E3_value") == "yes"
treat = [r for r in R if rc.has(r, "F1", "predicting_treatment_performance")]
mech = [r for r in R if rc.has(r, "F1", "mechanism_insight")]
design = [r for r in R if rc.has(r, "F1", "design_guidance", "screening_candidates")]
ctrl = [r for r in R if rc.has(r, "F1", "process_control_or_operation")]
h2 = [float(r["heldout_r2"]) for r in R if r.get("heldout_r2")]
P = drop_retracted(json.load(open("data/coded_studies/read_plan.json")), field="key")  # in no count
keys53 = {r["key"] for r in R}
records = {p["key"]: json.load(open(f"data/coded_studies/records/{p['key']}.json")) for p in P}
# SI reading of 2026-12 (scripts/checks/apply_si_deltas_20261207.py). The pass counts below (quotes,
# figures, claim units) stay those of the 2026-11-22 reading of the records.
si_pass = {r["key"]: r for r in csv.DictReader(open("data/tables/si_reading_studies_20261207.csv", encoding="utf-8"))}
# the 32 coded studies read without SI in the first pass, as the authors found them on the publishers' pages
# (data/human_second_reader/groupB_received_20261207.csv: a file name = SI obtained; note "WUFAXIAZAI" = SI listed but could not be
# downloaded; "WU" or "无" = no SI on the page)
b2 = {}
for r in csv.DictReader(open("data/human_second_reader/groupB_received_20261207.csv", encoding="utf-8")):
    if r["part"].startswith("B2"):
        st = "read" if r["file"] else ("not_obtained" if r["author_note_20261207"].strip().upper().startswith("WUFA") else "none")
        b2[r["doi"].lower()] = st
assert sum(v == "read" for v in b2.values()) == len(si_pass)
C = [
    ("studies_coded", len(R), "AI studies of AOPs coded on the 28-field scheme"),
    ("own_experiments", len(own), "studies modelling the authors' own experiments (two with a minority of literature records)"),
    ("own_mixed", sum(r["B1_value"] == "mixed" for r in R), "of these, studies that add a minority of literature records"),
    ("literature_compiled", len(lit), "studies modelling literature-compiled data"),
    ("first_year", min(int(r["year"]) for r in R), "earliest publication year among the coded studies"),
    ("computed_descriptors", len(comp), "studies modelling computed descriptors"),
    ("with_si_files", sum(1 for p in P if p["key"] in keys53 and (any(f["label"] != "main" for f in p["files"]) or p["key"] in si_pass)),
     "coded studies with at least one SI file available (first pass, plus SI files read in 2026-12)"),
    ("with_si_files_first_pass", sum(1 for p in P if p["key"] in keys53 and any(f["label"] != "main" for f in p["files"])), "coded studies with an SI file in the first reading pass"),
    ("si_pass_checked", len(b2), "coded studies without an SI file in the first pass, whose publisher pages were checked for SI in 2026-12"),
    ("si_pass_read", len(si_pass), "coded studies whose SI files were read in 2026-12"),
    ("si_pass_no_si", sum(v == "none" for v in b2.values()), "of those checked, studies whose publisher page offers no SI (printed as a word)"),
    ("si_pass_not_obtained", sum(v == "not_obtained" for v in b2.values()), "of those checked, studies whose SI could not be downloaded; coded from the main text (printed as a word)"),
    ("si_pass_changed", sum(int(s["fields_changed"]) > 0 for s in si_pass.values()), "of these, records with at least one field changed by the SI"),
    ("si_pass_field_changes", sum(int(s["fields_changed"]) for s in si_pass.values()), "fields changed by the SI reading of 2026-12"),
    ("files_read", sum(len(p["files"]) for p in P), "main-text and SI files in the reading pass"),
    ("papers_read", len(P), "papers read in the pass (the coded studies and 11 read for claim checks only)"),
    ("quotes_checked", sum(len(fd.get("evidence") or []) for r in records.values() for fd in r.get("fields", {}).values())
     + sum(len(c.get("evidence") or []) for r in records.values() for c in r.get("claim_checks", [])), "verbatim quotes checked at their page and block"),
    ("figures_opened", sum(len(r.get("figures_opened", [])) for r in records.values()), "figure images opened by readers"),
    ("claim_units_checked", len({c["unit_id"] for r in records.values() for c in r.get("claim_checks", [])}), "manuscript statements checked against cited sources"),
    ("claim_units_partly", len({c["unit_id"] for r in records.values() for c in r.get("claim_checks", []) if c["verdict"] != "supported"}), "statements found only partly supported and rewritten"),
    ("claim_treatment", len(treat), "studies claiming treatment-performance prediction"),
    ("claim_treatment_tocod", sum(col["TOC or COD measured"](r) == "yes" for r in treat), "of these, TOC or COD measured"),
    ("claim_treatment_realwater", sum(col["Real water"](r) == "yes" for r in treat), "of these, any real water"),
    ("claim_treatment_grouped_external", sum(rc.has(r, "D1", "grouped_split", "external_dataset") for r in treat), "of these, grouped or external test"),
    ("claim_treatment_prospective", sum(rc.has(r, "D3", "new_conditions_prospective", "new_material_tested", "real_water_challenge", "other_lab_or_scale") for r in treat), "of these, prospective wet test"),
    ("claim_mechanism", len(mech), "studies claiming mechanism insight"),
    ("claim_mechanism_wet", sum(WET(r) for r in mech), "of these, quenching, probe or EPR"),
    ("claim_design", len(design), "studies claiming design guidance or screening"),
    ("claim_design_made", sum(col["Proposed material made"](r) == "yes" for r in design), "of these, proposed material made"),
    ("claim_control", len(ctrl), "studies claiming operation or control"),
    ("tocod_measured", yes(R, "TOC or COD measured"), "TOC or COD measured"),
    ("products_measured", yes(R, "Products measured"), "transformation products measured"),
    ("toxicity_bioassay", yes(R, "Toxicity tested"), "toxicity by bioassay"),
    ("real_water", yes(R, "Real water"), "any real water"),
    ("real_water_only", sum(bool(rc.vals(r, "A6")) and rc.vals(r, "A6") <= {"real_wastewater", "spiked_real_water"} for r in R), "A6 coded only real wastewater or only real water dosed with the target (12-11 checker)"),
    ("lab_water_trigger", len(R) - sum(bool(rc.vals(r, "A6")) and rc.vals(r, "A6") <= {"real_wastewater", "spiked_real_water"} for r in R), "Table 3 trigger: studies not using only a real water (all coded studies minus real_water_only)"),
    ("lab_trigger_realww", sum(not (rc.vals(r, "A6") and rc.vals(r, "A6") <= {"real_wastewater", "spiked_real_water"}) and rc.has(r, "A6", "real_wastewater") for r in R), "Table 3 lab-water row: of the lab_water_trigger studies, those that also used a real wastewater (12-11 recheck)"),
    ("lab_trigger_spiked", sum(not (rc.vals(r, "A6") and rc.vals(r, "A6") <= {"real_wastewater", "spiked_real_water"}) and rc.has(r, "A6", "spiked_real_water") and not rc.has(r, "A6", "real_wastewater") for r in R), "Table 3 lab-water row: of the lab_water_trigger studies, those that also used a real water dosed with the target and no real wastewater"),
    ("pilot", yes(R, "Pilot scale"), "pilot scale"),
    ("random_or_cv", yes(R, "Random split or CV"), "random split or cross-validation"),
    ("grouped", yes(R, "Grouped split"), "grouped split"),
    ("external", yes(R, "External data"), "external data"),
    ("pre_split", yes(R, "Preprocessed before split"), "preprocessing on all data before the split"),
    ("pre_split_lit", yes(lit, "Preprocessed before split"), "of literature-data studies, preprocessing before split"),
    ("at_optimum", yes(R, "Run at the optimum"), "wet run at the model-selected optimum"),
    ("at_optimum_own", yes(own, "Run at the optimum"), "of own-data studies, wet run at the optimum"),
    ("new_conditions", yes(R, "New conditions"), "prospective new conditions"),
    ("material_made", yes(R, "Proposed material made"), "model-proposed material made and tested"),
    ("realwater_test", yes(R, "Real-water test"), "model choice tested in real water"),
    ("other_lab", yes(R, "Other lab data or scale"), "another laboratory's published data or a larger scale used to test the model"),
    ("no_wet_check", sum(not (rc.vals(r, "D3") - {"none_found"}) and r.get("A2_value") != "yes" for r in R), "no wet check of any kind"),
    ("no_wet_check_own", sum(not (rc.vals(r, "D3") - {"none_found"}) for r in own), "of own-data studies, no wet check"),
    ("score_test_own", sum(r["score_basis"] == "held_out" for r in own), "own-data studies whose printed score is a test-set score"),
    ("score_unstated_own", sum(r["score_basis"] == "pooled_or_unstated" for r in own), "own-data studies whose printed score is pooled or not tied to a split"),
    ("score_test_lit", sum(r["score_basis"] == "held_out" for r in lit), "literature-data studies with a test-set score"),
    ("r_as_r2_own", sum(r["r_reported_as_r2"] == "yes" for r in own), "own-data studies printing R where R2 is stated"),
    ("r_flag_own", sum(r["r_reported_as_r2"] in ("yes", "r_only", "unclear") for r in own), "own-data studies printing R as or instead of R2, or where R and R2 cannot be told apart"),
    ("heldout_r2_n", len(h2), "studies with a held-out R2 printed as R2"),
    ("heldout_r2_min", round(min(h2), 4), "lowest held-out R2 printed"),
    ("heldout_r2_max", round(max(h2), 4), "highest held-out R2 printed"),
    ("attribution", sum(ATT(r) for r in R), "model attribution (SHAP, importance, sensitivity, partial dependence)"),
    ("attribution_wet", sum(ATT(r) and WET(r) for r in R), "attribution with quenching, probe or EPR"),
    ("attribution_nowet", sum(ATT(r) and not WET(r) for r in R), "attribution without quenching, probe or EPR"),
    ("as_mechanism", sum(ASM(r) for r in R), "attribution read as mechanism"),
    ("as_mechanism_nowet", sum(ASM(r) and not WET(r) for r in R), "attribution read as mechanism, no quenching, probe or EPR"),
    ("wet_mechanism", sum(WET(r) for r in R), "quenching, probe or EPR"),
    ("data_available", yes(R, "Data available"), "data in a repository or in full in the paper or SI"),
    ("code_public", yes(R, "Code public"), "code in a public repository"),
    ("min_not_measured", sum(r.get("mineralization_relation") == "not_measured" for r in R), "TOC or COD not measured"),
    ("min_is_endpoint", sum(r.get("mineralization_relation") == "is_modeled_endpoint" for r in R), "TOC or COD is the modelled endpoint"),
    ("min_same_solution", sum(r.get("mineralization_relation") == "same_solution" for r in R), "TOC or COD on the same solution as the modelled parent or color"),
    ("min_other_matrix", sum(r.get("mineralization_relation") == "different_matrix" for r in R), "TOC or COD only in another matrix"),
    ("min_unclear", sum(r.get("mineralization_relation") == "unclear" for r in R), "TOC or COD, relation to the modelled endpoint not stated"),
]
import statistics
# derived fields of 2026-12-10 (scripts/recode_20261122/derive_selectivity_saturation_20261210.py)
DS = {r["key"]: r for r in csv.DictReader(open("data/coded_studies/derived_selectivity_saturation_20261210.csv", encoding="utf-8"))}
WS = drop_retracted(csv.DictReader(open("data/human_second_reader/second_reader_worksheet_20261122.csv", encoding="utf-8-sig")))
L13 = {r["doi"].lower() for r in drop_retracted(csv.DictReader(open("data/tables/ledger13_redo_20261122.csv", encoding="utf-8-sig")))}
nown =[float(r["B2_value"]) for r in own if r["B2_value"] not in ("", "None")]
nlit = [float(r["B2_value"]) for r in lit if r["B2_value"] not in ("", "None")]
C += [("records_median_own", statistics.median(nown), "median modelling records, own-data studies printing a count"),
      ("records_median_lit", statistics.median(nlit), "median modelling records, literature-data studies"),
      ("records_max_lit", int(max(nlit)), "largest literature-compiled dataset"),
      ("as_mechanism_lit", sum(ASM(r) for r in lit), "literature-data studies reading attribution as mechanism"),
      ("as_mechanism_own", sum(ASM(r) for r in own), "own-data studies reading attribution as mechanism"),
      ("as_mechanism_wet", sum(ASM(r) and WET(r) for r in R), "attribution read as mechanism, with quenching, probe or EPR"),
      ("parent_endpoint", sum(bool(rc.vals(r, "C1") & {"parent_removal"}) for r in R), "studies modelling a parent compound"),
      ("parent_tocod", sum(bool(rc.vals(r, "C1") & {"parent_removal"}) and rc.has(r, "C4", "toc_doc", "cod") for r in R), "of these, TOC or COD"),
      ("parent_products", sum(bool(rc.vals(r, "C1") & {"parent_removal"}) and rc.has(r, "C5", "measured") for r in R), "of these, products"),
      ("parent_tox", sum(bool(rc.vals(r, "C1") & {"parent_removal"}) and rc.has(r, "C6", "measured_bioassay") for r in R), "of these, bioassay toxicity"),
      # the 531-paper analysis [1] modelled no TOC (correction in corrections_20261211.json); the text says "none"
      ("lit_model_tocod", sum(bool(rc.vals(r, "C1") & {"toc_doc_mineralization", "cod", "other_bulk"}) for r in lit), "literature-data studies modelling TOC, COD or a bulk measure"),
      ("lit_model_products", sum("product_or_pathway" in rc.vals(r, "C1") for r in lit), "literature-data studies modelling products or pathways"),
      ("lit_model_toxicity", sum("toxicity" in rc.vals(r, "C1") for r in lit), "literature-data studies modelling toxicity"),
      ("headline_parent", sum(DS[r["key"]]["headline_class"] == "parent_or_color" for r in R), "headline removal is a parent, color or lumped-parent removal"),
      ("headline_parent_ge90", sum(DS[r["key"]]["headline_class"] == "parent_or_color" and float(DS[r["key"]]["headline_value"]) >= 90 for r in R), "of these, headline 90% or more"),
      ("headline_parent_ge95", sum(DS[r["key"]]["headline_class"] == "parent_or_color" and float(DS[r["key"]]["headline_value"]) >= 95 for r in R), "of these, headline 95% or more"),
      # the rule of Section S3 at 99%, printed beside the new rule in SI Sections S3 and S11
      ("headline_parent_ge99", sum(DS[r["key"]]["headline_class"] == "parent_or_color" and float(DS[r["key"]]["headline_value"]) >= 99 for r in R), "of these, headline 99% or more"),
      ("selective_studies", sum(DS[r["key"]]["selective"] == "yes" for r in R), "studies stating a selective oxidant dominates or contributes, or modelling one"),
      ("selective_tocod", sum(DS[r["key"]]["selective"] == "yes" and rc.has(r, "C4", "toc_doc", "cod") for r in R), "of these, TOC or COD measured"),
      # 12-11: the selective studies by publication year (coded_studies year)
      ("studies_since2024", sum(int(r["year"]) >= 2024 for r in R), "studies published in 2024 or later"),
      ("studies_before2024", sum(int(r["year"]) < 2024 for r in R), "studies published before 2024"),
      ("selective_since2024", sum(DS[r["key"]]["selective"] == "yes" and int(r["year"]) >= 2024 for r in R), "selective studies published in 2024 or later"),
      ("selective_before2024", sum(DS[r["key"]]["selective"] == "yes" and int(r["year"]) < 2024 for r in R), "selective studies published before 2024"),
      ("selective_model_only", sum(DS[r["key"]]["selective"] == "yes" and not WET(r) for r in R), "selective studies with no quenching, probe or EPR test of their own (E1 has none of these; 12-11 checker: counted by E1, not by the note)"),
      ("coded_fields", 28, "fields in the coding scheme"),
      ("worksheet_items", len(WS), "second-reader items (12 core fields; the items of the retracted study are left out)"),
      ("ledger_studies", len(L13), "studies in the second-reader subset (without the retracted study)"),
      ("ledger_fields", 12, "core fields in the second-reader subset")]
out = ROOT / "data/tables/recode_counts_20261122.csv"
assert dict((n, v) for n, v, _ in C)["lit_model_tocod"] == 0  # the text says "none modeled TOC or COD"
with open(out, "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["name", "value", "definition"])
    w.writerows(C)
for n, v, d in C:
    print(f"{n:34s} {v}")
