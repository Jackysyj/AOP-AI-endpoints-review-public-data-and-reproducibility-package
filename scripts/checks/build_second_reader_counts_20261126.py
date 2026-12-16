"""Counts for the second reading of the 23 values, registered before they are written.
2026-12-15: the four values of the study retracted on 2026-12-07 are left out (23 -> 19 values, 12 -> 11 studies).
Inputs: data/human_second_reader/second_reader_worksheet_20261122.csv (the 23 items and Claude's record),
        data/human_second_reader/second_reader_returned_20261124.csv (the second reader's table, 11-24),
        data/human_second_reader/second_reader_returned_20261126.csv (the expert's check of that table, 11-26),
        data/tables/recode_counts_20261122.csv (the 53-study counts the disagreements could move).
Output: data/tables/second_reader_counts_20261126.csv (name, value, definition, source)."""
import csv
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, f"{ROOT}/scripts")
from lib.retracted_20261215 import is_retracted  # noqa: E402
R = lambda p: list(csv.DictReader(open(f"{ROOT}/{p}", encoding="utf-8-sig")))
ws = {r["item_no"]: r for r in R("data/human_second_reader/second_reader_worksheet_20261122.csv")}
rd = {r["item_no"]: r for r in R("data/human_second_reader/second_reader_returned_20261124.csv")}
ex = {r["item_no"]: r for r in R("data/human_second_reader/second_reader_returned_20261126.csv")}
rc = {r["name"]: r["value"] for r in R("data/tables/recode_counts_20261122.csv")}
NORM = {"reported": "reported", "ambiguous": "ambiguous", "not reported": "not_reported",
        "not_reported_in_checked_text": "not_reported", "not applicable": "not_applicable",
        "not_applicable": "not_applicable"}
assert set(ws) == set(rd) == set(ex)
keep = {i for i in ws if not is_retracted(ws[i]["doi"])}  # 
ws, rd, ex = ({i: r for i, r in t.items() if i in keep} for t in (ws, rd, ex))
cl = {i: NORM[ws[i]["claude_status"].strip()] for i in ws}
r1 = {i: NORM[rd[i]["reviewer_status"].strip()] for i in ws}
r2 = {i: NORM[ex[i]["reviewer_status"].strip()] for i in ws}
dis = sorted((i for i in ws if cl[i] != r1[i]), key=int)
assert dis == ["3", "4", "15"], dis
# rulings at the source against the coding scheme (D3 and E1 are closed lists), 11-26:
# item 3 real-urine runs at designed conditions, no comparison with predictions -> not reported (record kept);
# item 4 O2-exclusion run is none of the E1 values -> not reported (record's 'ambiguous' corrected);
# item 15 adsorption and sonolysis controls are none of the E1 values -> not reported (record kept).
ruling = {"3": "not_reported", "4": "not_reported", "15": "not_reported"}
src = "data/human_second_reader/second_reader_worksheet_20261122.csv; _returned_20261124.csv; _returned_20261126.csv"
rows = [
    ("sr_items", len(ws), "values re-read: coded ambiguous or not found in twelve core fields", src),
    ("sr_studies", len({ws[i]["doi"] for i in ws}), "studies these values come from", src),
    ("sr_record_ambiguous", sum(v == "ambiguous" for v in cl.values()), "of these values, coded ambiguous in the record", src),
    ("sr_record_not_found", sum(v == "not_reported" for v in cl.values()), "of these values, coded not found in the record", src),
    ("sr_status_agree", sum(cl[i] == r1[i] for i in ws), "statuses the second reader and the record agree on", src),
    ("sr_status_disagree", len(dis), "statuses they differ on", src),
    ("sr_expert_kept", sum(r1[i] == r2[i] for i in ws), "of the reader's statuses, kept by the expert's check", src),
    ("sr_ruled_for_record", sum(ruling[i] == cl[i] for i in dis), "differences settled for the record's status", src),
    ("sr_record_corrected", sum(ruling[i] not in (cl[i], r1[i]) for i in dis),
     "differences in which neither status stood (record corrected to not reported)", src),
    ("sr_no_wet_check_if_reader", int(rc["no_wet_check"]) - (r1["3"] == "reported"),
     "studies with no wet check of any kind if the reader's call on item 3 were taken", "recode_counts no_wet_check minus item 3"),
    ("sr_no_wet_check_own_if_reader", int(rc["no_wet_check_own"]) - (r1["3"] == "reported"),
     "own-data studies with no wet check if the reader's call on item 3 were taken", "recode_counts no_wet_check_own minus item 3"),
]
with open(f"{ROOT}/data/tables/second_reader_counts_20261126.csv", "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["name", "value", "definition", "source"])
    w.writerows(rows)
for r in rows:
    print(r[0], r[1])
