#!/usr/bin/env python3
"""Round 2 (environmental fields H1-H12) version of check_records.py. Check the 2026-11-22 re-read records: JSON shape, every field present for coded papers,
every listed claim unit answered, and every evidence quote found verbatim (whitespace
collapsed; '...' splits a quote into ordered fragments) in the block it names.
Usage: check_records.py [KEY ...]; writes data/coded_studies/check_report.json."""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WD = ROOT / "data/coded_studies"
CACHE = Path.home() / ".cache/paper-reading"
FIELDS = [f"H{i}" for i in range(1, 13)]
STATUS = {"reported", "not_found", "ambiguous", "not_applicable"}
VERDICT = {"supported", "partly_supported", "not_supported", "cannot_locate"}
plan = {p["key"]: p for p in json.load(open(WD / "read_plan.json"))}
_blocks = {}


def norm(s):
    s = s.replace(" ", " ").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = re.sub(r"[\ue000-\uf8ff\x00-\x08\x0b-\x1f\x7f]", "", s)  # private-use glyphs and control characters
    return re.sub(r"\s+", " ", s).strip()


def blocks(sha):
    if sha not in _blocks:
        d, cur = {}, None
        for line in open(CACHE / sha[:2] / sha / "reading.md", encoding="utf-8"):
            m = re.match(r"^\[(p\d+\.\d+)\]\s?(.*)", line)
            if m:
                cur = m.group(1)
                d[cur] = d.get(cur, "") + " " + m.group(2)
            elif cur:
                d[cur] += " " + line
        _blocks[sha] = {k: norm(v) for k, v in d.items()}
    return _blocks[sha]


def found(text, quote):
    pos = 0
    for frag in [f for f in re.split(r"\s*(?:\.\.\.|…)\s*", norm(quote)) if f]:
        i = text.find(frag, pos)
        if i < 0:
            return False
        pos = i + len(frag)
    return True


def check_ev(p, ev, where, problems, stats):
    files = {f["label"]: f for f in p["files"]}
    f = files.get(ev.get("file", ""))
    loc = (ev.get("locator") or "").strip().strip("[]").split(",")[0].strip()
    if ev.get("figure_read") and not ev.get("quote"):
        stats["figure_only"] += 1
        return
    if not f:
        problems.append(f"{where}: unknown file label {ev.get('file')!r}")
        stats["bad"] += 1
        return
    b = blocks(f["sha256"])
    q = ev.get("quote", "")
    if loc in b and found(b[loc], q):
        stats["ok"] += 1
        return
    alt = [k for k, v in b.items() if found(v, q)]
    if alt:
        stats["moved"] += 1
        problems.append(f"{where}: quote is in {alt[:3]}, not [{loc}]")
    else:
        stats["bad"] += 1
        problems.append(f"{where}: quote not found in {ev.get('file')}: {q[:90]!r}")


keys = sys.argv[1:] or sorted(json.load(open(WD / "study_keys_53.json")))
report, total = {}, {"ok": 0, "moved": 0, "bad": 0, "figure_only": 0}
for k in keys:
    p, problems, stats = plan[k], [], {"ok": 0, "moved": 0, "bad": 0, "figure_only": 0}
    fp = WD / "env_records" / f"{k}.json"
    if not fp.exists():
        report[k] = {"status": "missing"}
        continue
    try:
        r = json.load(open(fp, encoding="utf-8"))
    except Exception as e:
        report[k] = {"status": f"bad json: {e}"}
        continue
    if True:
        for fid in FIELDS:
            fd = r.get("fields", {}).get(fid)
            if not fd:
                problems.append(f"{fid}: missing")
                continue
            if fd.get("status") not in STATUS:
                problems.append(f"{fid}: status {fd.get('status')!r}")
            nothing = fd.get("value") in ("not_stated", "none_found", "no", "not_measured", "not_found", "none_reported", ["none_found"], ["not_stated"], ["no"], ["none_reported"], ["not_measured"])  # coded absence
            if fd.get("status") in ("reported", "ambiguous") and not fd.get("evidence") and not nothing:
                problems.append(f"{fid}: {fd.get('status')} without evidence")
            for ev in fd.get("evidence") or []:
                check_ev(p, ev, fid, problems, stats)
    want = set()
    got = {c.get("unit_id") for c in r.get("claim_checks", [])}
    if want - got:
        problems.append(f"claim units not answered: {sorted(want - got)}")
    for c in r.get("claim_checks", []):
        if c.get("verdict") not in VERDICT:
            problems.append(f"{c.get('unit_id')}: verdict {c.get('verdict')!r}")
        for ev in c.get("evidence") or []:
            check_ev(p, ev, c.get("unit_id"), problems, stats)
    for kk in total:
        total[kk] += stats[kk]
    report[k] = {"status": "ok" if not problems else "problems", "quotes": stats, "problems": problems}
(WD / "env_check_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
from collections import Counter
print(Counter(v["status"] for v in report.values()), total)
for k, v in report.items():
    if v.get("problems"):
        print(k, len(v["problems"]), v["problems"][:4])
