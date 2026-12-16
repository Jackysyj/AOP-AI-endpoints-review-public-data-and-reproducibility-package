"""Shared loading for figures built on the 2026-11-22 Claude re-read (53 AI-AOP studies coded; 52 since 2026-12-15, when
the study retracted on 2026-12-07 was set not eligible, scripts/lib/retracted_20261215.py).
Reads data/coded_studies/coded_studies.csv (from scripts/recode_20261122/aggregate_records.py),
study_labels.csv (short row labels written by the lead run from each paper's title and record) and
derived_fields.csv (score basis and R-for-R2 flags, classified by the lead run from each record's D2 text)."""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WD = ROOT / "data/coded_studies"
sys.path.insert(0, str(ROOT / "scripts"))  # also when run with python -I (w1 package)
from lib.retracted_20261215 import is_retracted  # noqa: E402


def vals(row, f):
    return {v for v in (row.get(f + "_value") or "").split(";") if v}


def load():
    rows = list(csv.DictReader(open(WD / "coded_studies.csv", encoding="utf-8")))
    labels = {r["key"]: r for r in csv.DictReader(open(WD / "study_labels.csv", encoding="utf-8"))}
    derived = {r["key"]: r for r in csv.DictReader(open(WD / "derived_fields.csv", encoding="utf-8"))}
    rows = [r for r in rows if r["key"] in labels and not is_retracted(r["key"])]  # the coded application studies
    for r in rows:
        r["label"] = labels[r["key"]]["label"]
        r["group"] = labels[r["key"]]["group"]
        r.update({k: v for k, v in derived.get(r["key"], {}).items() if k != "key"})
    return rows


def has(row, f, *values):
    return bool(vals(row, f) & set(values))


# evidence columns: (block, header, test(row) -> "yes" | "no" | "flag" | "na")
def _yes(b):
    return "yes" if b else "no"


def real_water(r):
    return _yes(has(r, "A6", "real_wastewater", "spiked_real_water") or has(r, "D3", "real_water_challenge"))


COLUMNS = [
    ("System", "Real water", real_water),
    ("System", "Pilot scale", lambda r: _yes(has(r, "A7", "pilot", "full_scale"))),
    ("Endpoint", "TOC or COD measured", lambda r: _yes(has(r, "C4", "toc_doc", "cod"))),
    ("Endpoint", "Products measured", lambda r: _yes(has(r, "C5", "measured"))),
    ("Endpoint", "Toxicity tested", lambda r: "yes" if has(r, "C6", "measured_bioassay") else ("half" if has(r, "C6", "predicted_in_silico") else "no")),
    ("Validation", "Random split or CV", lambda r: _yes(has(r, "D1", "random_split", "k_fold_cv"))),
    ("Validation", "Grouped split", lambda r: _yes(has(r, "D1", "grouped_split"))),
    ("Validation", "External data", lambda r: _yes(has(r, "D1", "external_dataset"))),
    ("Validation", "Preprocessed before split", lambda r: "flag" if has(r, "D4", "stated_before_split") else "no"),
    ("Wet check", "Run at the optimum", lambda r: _yes(has(r, "D3", "confirmation_at_optimum"))),
    ("Wet check", "New conditions", lambda r: _yes(has(r, "D3", "new_conditions_prospective"))),
    ("Wet check", "Proposed material made", lambda r: _yes(has(r, "D3", "new_material_tested") or r.get("A2_value") == "yes")),
    ("Wet check", "Real-water test", lambda r: _yes(has(r, "D3", "real_water_challenge"))),
    ("Wet check", "Other lab data or scale", lambda r: _yes(has(r, "D3", "other_lab_or_scale"))),
    ("Mechanism", "Quenching, probe or EPR", lambda r: _yes(has(r, "E1", "quenching", "chemical_probe", "epr"))),
    ("Mechanism", "DFT", lambda r: _yes(has(r, "E1", "dft_or_computation"))),
    ("Mechanism", "Model attribution", lambda r: _yes(has(r, "E2", "shap", "feature_importance", "sensitivity_or_anova", "partial_dependence"))),
    ("Mechanism", "Attribution as mechanism", lambda r: "flag" if r.get("E3_value") == "yes" else "no"),
    ("Practice", "Reuse or leaching", lambda r: "na" if r.get("E4_value") == "not_applicable" else _yes(has(r, "E4", "reuse_cycles", "metal_leaching"))),
    ("Claim", "Treatment performance", lambda r: _yes(has(r, "F1", "predicting_treatment_performance"))),
    ("Claim", "Optimizing conditions", lambda r: _yes(has(r, "F1", "optimizing_conditions"))),
    ("Claim", "Design or screening", lambda r: _yes(has(r, "F1", "design_guidance", "screening_candidates"))),
    ("Claim", "Mechanism insight", lambda r: _yes(has(r, "F1", "mechanism_insight"))),
    ("Claim", "Operation or control", lambda r: _yes(has(r, "F1", "process_control_or_operation"))),
    ("Reporting", "Data available", lambda r: _yes(has(r, "F2", "public_repository", "full_dataset_in_paper_or_si"))),
    ("Reporting", "Code public", lambda r: _yes(has(r, "F3", "public_repository"))),
]
