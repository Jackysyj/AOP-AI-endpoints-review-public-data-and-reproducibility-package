#!/usr/bin/env python3
"""Apply lead-run adjudications (data/field_sample/adjudication_changes.json) to copies of the reader
records: records/<sid>.json -> records_final/<sid>.json with the listed fields patched and an `adjudication` list
added. Reader records are never edited. The log with reasons is data/field_sample/adjudication_log.md."""
import json, shutil
from pathlib import Path

WD = Path(__file__).resolve().parents[2] / "data/field_sample"
changes = json.load(open(WD / "adjudication_changes.json", encoding="utf-8"))
out = WD / "records_final"
out.mkdir(exist_ok=True)
for p in out.glob("*.json"):
    p.unlink()
for sid, patches in changes.items():
    r = json.load(open(WD / "records" / f"{sid}.json", encoding="utf-8"))
    r["adjudication"] = []
    for fid, new in patches.items():
        old = r["fields"].get(fid, {})
        rec = {"field": fid, "from": {k: old.get(k) for k in ("status", "value")}, "to": {}, "reason": new.get("reason", "")}
        for k in ("status", "value"):
            if k in new:
                old[k] = new[k]
                rec["to"][k] = new[k]
        if new.get("detail_append"):
            old["detail"] = (old.get("detail") or "") + " [Adjudicated: " + new["detail_append"] + "]"
        if new.get("evidence_add"):
            old.setdefault("evidence", []).extend(new["evidence_add"])
        r["fields"][fid] = old
        r["adjudication"].append(rec)
    (out / f"{sid}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(changes), "records adjudicated ->", out)
