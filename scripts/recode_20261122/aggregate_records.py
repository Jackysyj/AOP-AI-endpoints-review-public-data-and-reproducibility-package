#!/usr/bin/env python3
"""Flatten the 2026-11-22 re-read records into tables for figures and text.
Outputs (data/coded_studies/): coded_studies.csv (one row per coded study; list values joined with ';'),
coded_evidence.csv (one row per field evidence item: doi, field, status, value, file, locator, quote),
claim_checks.csv (one row per manuscript unit and paper).
Post-review corrections in data/coded_studies/corrections_20261211.json are applied to the coded values."""
import csv, hashlib, json, os, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WD = ROOT / "data/coded_studies"
LIB = Path(os.environ.get("AOP_LITLIB", Path.home() / "research/literature_library"))
FIELDS = ["A1", "A2", "A3", "A4", "A5", "A6", "A7", "B1", "B2", "B3", "B4", "C1", "C2", "C3", "C4", "C5", "C6",
          "D1", "D2", "D3", "D4", "E1", "E2", "E3", "E4", "F1", "F2", "F3"]
plan = {p["key"]: p for p in json.load(open(WD / "read_plan.json"))}
works = {r["doi"].lower(): r for r in csv.DictReader(open(LIB / "catalog/works.csv", encoding="utf-8")) if r["doi"]}
app = {r["doi"].lower(): r for r in csv.DictReader(open(ROOT / "data/processed/application_corpus.csv", encoding="utf-8"))
       if r.get("doi")}


def val(fd):
    v = fd.get("value")
    if isinstance(v, list):
        return ";".join(str(x) for x in v)
    return "" if v is None else str(v)


def correct(k, r):
    """Post-review corrections (data/coded_studies/corrections_20261211.json); the records stay as read."""
    for c in CORR.get(k, []):
        fd = r["fields"][c["field"]]
        assert val(fd) == c["from_value"], (k, c["field"], val(fd))
        fd["value"], fd["status"] = c["to_value"], c["status"]
        fd["detail"] = fd.get("detail", "") + f" [Corrected {c['date']}, {c['decision'].split(' (')[0]}: {c['reason']}]"
    return r


CORR = {}
for c in json.load(open(WD / "corrections_20261211.json", encoding="utf-8")):
    CORR.setdefault(c["key"], []).append(c)

studies, evid, claims = [], [], []
for k, p in plan.items():
    fp = WD / "records_si" / f"{k}.json"  # copy updated by the SI reading of 2026-12, when one exists
    if not fp.exists():
        fp = WD / "records" / f"{k}.json"
    if not fp.exists():
        continue
    r = correct(k, json.load(open(fp, encoding="utf-8")))
    d = p["doi"].lower()
    meta = works.get(d, {})
    year = meta.get("year") or app.get(d, {}).get("year", "")
    for c in r.get("claim_checks", []):
        claims.append({"doi": p["doi"], "key": k, "unit_id": c.get("unit_id"), "verdict": c.get("verdict"),
                       "concerns": c.get("concerns", ""), "numbers": json.dumps(c.get("numbers", []), ensure_ascii=False),
                       "corrected_wording": c.get("corrected_wording", ""), "note": c.get("note", "")})
    if p["role"] != "coded":
        continue
    row = {"doi": p["doi"], "key": k, "layer": p["layer"], "title": p["title"], "year": year,
           "journal": meta.get("journal", ""), "reader": r.get("reader_id", "")}
    for f in FIELDS:
        fd = r.get("fields", {}).get(f, {})
        row[f + "_status"] = fd.get("status", "")
        row[f + "_value"] = val(fd)
        row[f + "_detail"] = fd.get("detail", "")
        for ev in fd.get("evidence") or []:
            evid.append({"doi": p["doi"], "field": f, "status": fd.get("status", ""), "value": val(fd),
                         "file": ev.get("file", ""), "locator": ev.get("locator", ""), "quote": ev.get("quote", ""),
                         "figure_read": ev.get("figure_read", False)})
    studies.append(row)


def dump(name, rows):
    if not rows:
        return
    with open(WD / name, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


dump("coded_studies.csv", studies)
dump("coded_evidence.csv", evid)
dump("claim_checks.csv", claims)
from collections import Counter
print("coded studies:", len(studies), "evidence items:", len(evid), "claim checks:", len(claims),
      Counter(c["verdict"] for c in claims))
