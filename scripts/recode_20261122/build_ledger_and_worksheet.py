#!/usr/bin/env python3
"""Redo of the October 13-paper field ledger and 20-paper diagnostic from the Claude re-read records,
and the second-reader worksheet for every ledger field the re-read coded ambiguous or not found.
Mapping is fixed in protocols/recode_coding_scheme_20261122.md ("Derived sets").
Outputs: data/tables/ledger13_redo_20261122.csv, data/tables/diagnostic20_redo_20261122.csv,
data/human_second_reader/second_reader_worksheet_20261122.csv (replaces the October-ledger version)."""
import csv, json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WD = ROOT / "data/coded_studies"
plan = {p["doi"].lower(): p for p in json.load(open(WD / "read_plan.json"))}
L13 = [json.loads(l) for l in open(ROOT / "working/incoming_literature_20261019/incoming_model_led_evidence_20261019.jsonl") if l.strip()]
P20 = list(csv.DictReader(open(ROOT / "data/interim/priority20_semantic_audit_20261010.csv", encoding="utf-8")))
MAP = {"aop_type": "A3", "pollutant_name": "A4", "catalyst_or_electrode": "A5", "water_matrix": "A6", "data_basis": "B1",
       "model_family": "B3", "model_task": "B4", "removal_percent": "C2", "apparent_rate_constant": "C3",
       "validation_scheme": "D1", "external_or_experimental_validation": "D3", "reported_ros_or_mechanism": "E1"}
ST = {"reported": "reported", "not_found": "not_reported_in_checked_text", "ambiguous": "ambiguous",
      "not_applicable": "not_applicable"}
ZH = {"aop_type": "AOP 类型", "pollutant_name": "目标污染物", "catalyst_or_electrode": "催化剂或电极",
      "water_matrix": "水体基质", "data_basis": "建模数据来源", "model_family": "模型类别", "model_task": "模型任务",
      "removal_percent": "去除率（%）及其终点和时间", "apparent_rate_constant": "表观速率常数 k",
      "validation_scheme": "数据划分与交叉验证方式", "external_or_experimental_validation": "外部或湿实验验证",
      "reported_ros_or_mechanism": "活性物种或机理的湿化学证据"}


def rec(doi):
    p = plan[doi.lower()]
    return p, json.load(open(WD / "records" / f"{p['key']}.json", encoding="utf-8"))


def vals(fd):
    v = fd.get("value")
    return v if isinstance(v, list) else ([v] if v else [])


ledger, ws = [], []
for old in L13:
    p, r = rec(old["doi"])
    for name, f in MAP.items():
        fd = r["fields"][f]
        st = ST[fd["status"]]
        ev = fd.get("evidence") or []
        ledger.append({"doi": p["doi"], "field": name, "scheme_field": f, "status": st, "value": ";".join(map(str, vals(fd))),
                       "detail": fd.get("detail", ""), "locator": " | ".join(f"{e.get('file')} {e.get('locator')}" for e in ev),
                       "october_status": old["fields"].get(name, {}).get("status", "")})
        if st in ("ambiguous", "not_reported_in_checked_text"):
            ws.append({"doi": p["doi"], "paper_title": p["title"], "field_name": name, "field_meaning_zh": ZH[name],
                       "files": " ; ".join(f"{x['label']}: {x['path']}" for x in p["files"]),
                       "claude_status": st, "claude_value_or_detail": fd.get("detail", "") or ";".join(map(str, vals(fd))),
                       "claude_locator": " | ".join(f"{e.get('file')} {e.get('locator')}" for e in ev),
                       "claude_quote": " | ".join(e.get("quote", "") for e in ev),
                       "reviewer_status": "", "reviewer_value": "", "reviewer_page_or_table": "", "reviewer_comment": "",
                       "time_spent_min": ""})
diag = []
for old in P20:
    p, r = rec(old["doi"])
    d1, d3 = set(vals(r["fields"]["D1"])), set(vals(r["fields"]["D3"]))
    diag.append({"doi": p["doi"], "internal_partition_or_cv": bool(d1 & {"random_split", "k_fold_cv", "grouped_split"}),
                 "same_system_experimental_check": bool(d3 & {"confirmation_at_optimum", "new_conditions_prospective"}),
                 "new_condition_or_added_wet_check": bool(d3 & {"new_conditions_prospective", "new_material_tested",
                                                                "real_water_challenge", "other_lab_or_scale"}),
                 "D1": ";".join(sorted(d1)), "D3": ";".join(sorted(d3))})


def dump(path, rows):
    with open(path, "w", encoding="utf-8-sig" if "worksheet" in str(path) else "utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), quoting=csv.QUOTE_ALL if "worksheet" in str(path) else csv.QUOTE_MINIMAL)
        w.writeheader()
        w.writerows(rows)


for i, row in enumerate(ws, 1):
    row["item_no"] = i
dump(ROOT / "data/tables/ledger13_redo_20261122.csv", ledger)
dump(ROOT / "data/tables/diagnostic20_redo_20261122.csv", diag)
ORDER = ["item_no", "doi", "paper_title", "field_name", "field_meaning_zh", "files", "reviewer_status", "reviewer_value",
         "reviewer_page_or_table", "reviewer_comment", "time_spent_min", "claude_status", "claude_value_or_detail",
         "claude_locator", "claude_quote"]
dump(ROOT / "data/human_second_reader/second_reader_worksheet_20261122.csv", [{k: r[k] for k in ORDER} for r in ws])
c = Counter(r["status"] for r in ledger)
print("ledger13:", len(ledger), "field objects", dict(c))
print("agreement with October status:", sum(r["status"] == r["october_status"] for r in ledger), "of", len(ledger))
print("diagnostic20:", {k: sum(d[k] for d in diag) for k in ("internal_partition_or_cv", "same_system_experimental_check",
                                                              "new_condition_or_added_wet_check")})
print("worksheet items:", len(ws))
