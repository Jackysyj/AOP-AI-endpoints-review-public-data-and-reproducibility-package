"""Numbers from the pilot that the review prints, recomputed from the coded table for the numbers registry.
Input: data/tables/pms531_pilot30_20261122_coded.csv (one row per paper of the 30-paper analysis set).
Output: data/tables/pms531_pilot30_counts_20261122.csv (name, value as printed, definition)."""
import csv
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, f"{ROOT}/scripts/figures")
from ci import wilson  # noqa: E402

rows = list(csv.DictReader(open(f"{ROOT}/data/tables/pms531_pilot30_20261122_coded.csv", encoding="utf-8-sig")))
n = len(rows)
assert n == 30
mineral = sum(r["toc_reporting"] != "none" for r in rows)
single = sum(r["toc_reporting"] == "single_condition" for r in rows)
choice = [r for r in rows if r["has_choice_set"] == "yes"]
changed = sum(r["any_top_change"] == "yes" for r in choice)
second = [r for r in rows if r["second_reader"] == "yes" and r["paper_id"] != "P269"]  # P269 was an added read, not in the protocol
agree = sum(int(r["second_reader_cells_agree"]) for r in second)
total = sum(int(r["second_reader_cells_total"]) for r in second)
lo, hi = wilson(len(choice), n)
# SI files of the 17 papers without carbon data in the main text, read in 2026-12 (part B3); the gate
# (at least 4 of 30 papers with a choice set) applied again on main text plus SI
si = list(csv.DictReader(open(f"{ROOT}/data/tables/pilot30_si_reading_20261207.csv", encoding="utf-8")))
si_ids = {r["paper_id"] for r in si}
assert si_ids == {r["paper_id"] for r in rows if r["toc_reporting"] == "none"}, "B3 papers are the 17 without carbon data"
choice_si = len(choice) + sum(r["has_choice_set_main_si"] == "yes" for r in si)
out = [
    ("pilot_frame_papers", 531, "PMS studies in the group's meta-analysis list (P001-P531), the sampling frame"),
    ("pilot_sample_papers", n, "papers in the analysis set (30 main draws, P064 replaced by reserve 1)"),
    ("pilot_any_mineralization", mineral, "papers reporting TOC, DOC, COD or unspecified mineralization for any condition"),
    ("pilot_single_condition", single, "of those, papers reporting it for one condition only"),
    ("pilot_choice_set", len(choice), "papers with a choice set: parent removal or rate and carbon removal for >=2 units differing in one design choice"),
    ("pilot_choice_set_pct", round(100 * len(choice) / n), "choice-set papers, percent of 30 (printed rounded)"),
    ("ci_pilot_choice_set_low", f"{100 * lo:.1f}", "choice-set papers, Wilson 95% interval, low (%)"),
    ("ci_pilot_choice_set_high", f"{100 * hi:.1f}", "choice-set papers, Wilson 95% interval, high (%)"),
    ("pilot_top_choice_changed", changed, "choice-set papers in which the first choice by parent removal was not first by carbon removal"),
    ("pilot_second_reader_papers", len(second), "papers re-read independently as the protocol set (3 choice-set papers + 5 random)"),
    ("pilot_second_reader_agree", agree, "coded items on which the two readers agreed, protocol set"),
    ("pilot_second_reader_items", total, "coded items compared, protocol set"),
    ("pilot_no_carbon_main", len(si), "papers with no TOC, DOC or COD value in the main text, whose SI was read in 2026-12"),
    ("pilot_si_carbon_added", sum(r["toc_reporting_main_si"] != "none" for r in si), "of these, papers whose SI gives a TOC, DOC or COD value"),
    ("pilot_choice_set_main_si", choice_si, "papers with a choice set on main text plus SI (gate: at least 4 of 30)"),
]
with open(f"{ROOT}/data/tables/pms531_pilot30_counts_20261122.csv", "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["name", "value", "definition"])
    w.writerows(out)
for name, v, _ in out:
    print(name, v)
