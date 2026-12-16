#!/usr/bin/env python3
"""Check sample-100 full-text records (scheme: protocols/sample100_scheme_20261122.md): JSON shape, all
15 fields present with a valid status, evidence for reported/ambiguous fields, and every quote found verbatim
(whitespace collapsed; '...' splits a quote into ordered fragments) in the block it names, in the file whose
sha256 the manifest lists. Also reports, per file, which slices the reader's READER_ID printed (read_paper.py
coverage). Usage: check_records.py [records|records_r2] [SID ...]; writes data/field_sample/check_<dir>.json."""
import json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WD = ROOT / "data/field_sample"
CACHE = Path.home() / ".cache/paper-reading"
RP = Path.home() / ".claude/skills/paper-reading/scripts/read_paper.py"
FIELDS = ["E0", "A3", "A6", "B1", "C1", "C4", "D1", "D3", "F1", "H1", "H2", "H6", "H7", "H8", "H12"]
STATUS = {"reported", "not_found", "ambiguous", "not_applicable"}
ABSENT = {"not_stated", "none_found", "no", "not_measured", "not_found", "none_reported"}
_blocks = {}


def norm(s):
    s = s.replace(" ", " ").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = re.sub(r"[-\x00-\x08\x0b-\x1f\x7f]", "", s)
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


def check_ev(files, ev, where, problems, stats):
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


def coverage(reader, path):
    out = subprocess.run(["python3", str(RP), "coverage", reader, path], capture_output=True, text=True).stdout
    return out.strip()


sub = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].startswith("records") else "records"
man = json.load(open(WD / "manifest.json", encoding="utf-8"))
sids = [a for a in sys.argv[1:] if not a.startswith("records")] or sorted(p.stem for p in (WD / sub).glob("*.json"))
report, total = {}, {"ok": 0, "moved": 0, "bad": 0, "figure_only": 0}
for s in sids:
    problems, stats = [], {"ok": 0, "moved": 0, "bad": 0, "figure_only": 0}
    fp = WD / sub / f"{s}.json"
    if not fp.exists():
        report[s] = {"status": "missing"}
        continue
    try:
        r = json.load(open(fp, encoding="utf-8"))
    except Exception as e:
        report[s] = {"status": f"bad json: {e}"}
        continue
    files = {f["label"]: f for f in man[s]["files"]}
    cov = {}
    for f in man[s]["files"]:
        c = coverage(r.get("reader_id", ""), f["path"])
        cov[f["label"]] = c
    for fid in FIELDS:
        fd = r.get("fields", {}).get(fid)
        if not fd:
            problems.append(f"{fid}: missing")
            continue
        if fd.get("status") not in STATUS:
            problems.append(f"{fid}: status {fd.get('status')!r}")
        v = fd.get("value")
        vs = set(v if isinstance(v, list) else [v])
        if fd.get("status") in ("reported", "ambiguous") and not fd.get("evidence") and not (vs <= ABSENT):
            problems.append(f"{fid}: {fd.get('status')} without evidence")
        for ev in fd.get("evidence") or []:
            check_ev(files, ev, fid, problems, stats)
    for kk in total:
        total[kk] += stats[kk]
    report[s] = {"status": "ok" if not problems else "problems", "quotes": stats, "problems": problems, "coverage": cov}
(WD / f"check_{sub}.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
from collections import Counter
print(Counter(v["status"] for v in report.values()), total)
for k, v in report.items():
    if v.get("problems"):
        print(k, len(v["problems"]), v["problems"][:4])
    for lab, c in (v.get("coverage") or {}).items():
        print(k, lab, c.replace("\n", " | ")[:200])
