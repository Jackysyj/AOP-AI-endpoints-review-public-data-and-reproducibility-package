#!/usr/bin/env python3
"""Per-study w2 values from the settled reader records (protocol sections 2 and 11; rules in headline_rules.py).

  python3.11 derive_w2.py cal     -> records_cal_final/ (or records_cal/ if no final copies) -> headline_derived_cal.csv
  python3.11 derive_w2.py sample  -> records_sample_final/ (or records_sample/)              -> headline_derived_sample.csv
Both CSVs go to scripts/headline_removal/ (inputs of estimate_w2.py, pushed to the build computer mirror), and a per-study
table with locators and quotes of the selected headline entry and the concentration entry goes to
data/headline_removal/headline_coded_<part>_20261213.csv (quotes internal only).
Standard library only; deterministic (rows sorted by id)."""
import csv
import json
import sys
from pathlib import Path

WD = Path(__file__).resolve().parent
ROOT = WD.parents[1]
OUT = ROOT / "data/headline_removal"
sys.path.insert(0, str(WD))
sys.path.insert(0, str(ROOT / "scripts"))
import headline_rules as R  # noqa: E402
from lib.retracted_20261215 import is_retracted  # noqa: E402


def metric_cat(hl):
    """Category for output 2: 'ambiguous' for an ambiguous HR; for a reported HR the selected entry's metric (parent and
    lumped parent class together as parent); else the reader's study-level metric (protocol 7, output 2)."""
    if hl["hr_status"] == "ambiguous":
        return "ambiguous"
    if hl["hr_status"] == "reported" and hl["value"] is not None:
        return {"parent": "parent", "lumped_parent_class": "parent", "color": "color"}.get(hl["_sel_metric"], "toc_cod")
    return hl["metric"] or "none"


def conc_cat(cc):
    c = cc["conc_class"]
    if c in ("mg_per_L_or_more", "ug_per_L", "ng_per_L", "not_single_compound", "not_found", "not_applicable"):
        return c
    return "ambiguous"  # ambiguous, spans_classes, problem


def quote_of(e):
    return " || ".join(f"{x.get('file')}{x.get('locator')}: {x.get('quote', '')}" for x in (e or {}).get("evidence") or [])


def main():
    part = sys.argv[1]
    base = "records_cal" if part == "cal" else "records_sample"
    rdir = WD / (base + "_final") if (WD / (base + "_final")).exists() else WD / base
    asg = json.load(open(WD / ("assignments_cal.json" if part == "cal" else "assignments_sample.json")))
    studies = {s["id"]: (rid, s) for rid, ss in asg.items() for s in ss if not is_retracted(s["id"])}  # 
    rows, qrows = [], []
    for sid in sorted(studies):
        rid, st = studies[sid]
        rec = json.load(open(rdir / f"{sid}.json", encoding="utf-8"))
        hl = R.headline(rec)
        # selected entry's own metric (parent, lumped_parent_class or color), for output 2
        hr = rec["fields"].get("HR") or {}
        sel = next((e for e in hr.get("values") or [] if e.get("printed", "") == hl["sel_printed"]
                    and e.get("target", "") == hl["sel_target"] and e.get("system", "") == hl["sel_system"]), None)
        hl["_sel_metric"] = (sel or {}).get("metric", "")
        cc = R.conc(rec, hl)
        pairs = hl["tocod_pairs"]
        row = {"id": sid, "doi": st["doi"], "reader": rec.get("reader_id", rid), "hr_status": hl["hr_status"],
               "hr_source": hr.get("source", ""), "hr_metric_reader": hl["metric"], "sel_metric": hl["_sel_metric"],
               "metric_cat": metric_cat(hl), "in_domain": hl["in_domain"],
               "value": "" if hl["value"] is None else hl["value"], "ge90": hl["ge90"], "ge95": hl["ge95"], "ge99": hl["ge99"],
               "from_complete_words": hl["from_complete_words"], "sel_printed": hl["sel_printed"], "sel_form": hl["sel_form"],
               "sel_basis": hl["sel_basis"], "sel_target": hl["sel_target"], "sel_system": hl["sel_system"],
               "sel_time": hl["sel_time"], "sel_water": hl["sel_water"], "sel_figure_read": hl["sel_figure_read"],
               "sel_locator": hl["sel_locator"], "water_synthetic": int(hl["in_domain"] and hl["sel_water"] == "synthetic_or_pure"),
               "tocod_same_place": int(bool(hl["in_domain"] and pairs)),
               "tocod_pairs": "; ".join(f"{p['tocod_printed']} ({p['tocod_value']})" for p in pairs),
               "conc_status": cc["conc_status"], "conc_class": cc["conc_class"], "conc_cat": conc_cat(cc),
               "conc_target": cc["conc_target"], "conc_printed": cc["conc_printed"], "conc_unit": cc["conc_unit"],
               "conc_basis": cc["conc_basis"], "conc_mw": "" if cc["conc_mw"] is None else cc["conc_mw"],
               "conc_mw_source": cc["conc_mw_source"], "mg_L_low": "" if cc["mg_L_low"] is None else cc["mg_L_low"],
               "mg_L_high": "" if cc["mg_L_high"] is None else cc["mg_L_high"], "conc_lumped": cc["conc_lumped"],
               "conc_figure_read": cc["conc_figure_read"], "conc_locator": cc["conc_locator"],
               "rule_problems": "; ".join(hl["problems"] + cc["problems"])}
        rows.append(row)
        ce = rec["fields"].get("CONC") or {}
        cent = next((e for e in ce.get("entries") or [] if e.get("target", "") == cc["conc_target"]), None)
        qrows.append({**{k: row[k] for k in ("id", "doi", "hr_status", "hr_source", "metric_cat", "in_domain", "value",
                                              "sel_printed", "sel_form", "sel_basis", "sel_target", "sel_time", "sel_water",
                                              "sel_locator", "tocod_pairs", "conc_status", "conc_class", "conc_printed",
                                              "mg_L_low", "mg_L_high", "conc_locator")},
                      "sel_quotes": quote_of(sel), "conc_quotes": quote_of(cent),
                      "hr_field_quotes": quote_of(hr) if hr.get("status") != "reported" else "",
                      "conc_field_quotes": quote_of(ce) if ce.get("not_single_compound") or ce.get("status") == "ambiguous" else "",
                      "all_values": " | ".join(f"{e.get('target')}/{e.get('system')}: {e.get('printed')} [{e.get('form')},{e.get('basis')},{e.get('metric')}]"
                                               for e in hr.get("values") or []),
                      "hr_detail": hr.get("detail", ""), "conc_detail": ce.get("detail", "")})
    with open(WD / f"headline_derived_{part}.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / f"headline_coded_{part}_20261213.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(qrows[0]))
        w.writeheader()
        w.writerows(qrows)
    print(part, "from", rdir.name, len(rows), "studies; problems:", sum(1 for r in rows if r["rule_problems"]))


if __name__ == "__main__":
    main()
