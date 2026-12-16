#!/usr/bin/env python3
"""W3 program checks (protocol protocols/2026-12-13_wet_check_scope_protocol.md, section 8).

For every record in scripts/wet_checks/records/:
  - JSON shape, allowed values and statuses; evidence on every reported/ambiguous item (W5: on every pair)
  - every quote verbatim in the block it names, in the file whose sha256 frame_w3.json lists
    (norm/blocks/found copied from scripts/sample100_20261122/check_records.py, which is not import-safe)
  - every W5 number (predicted, measured, replicate values) present in that pair's quotes, spaces removed, unless figure_read
  - every cited block inside a slice listed in files_read.slices_read
  - every original D3 value linked to a check set
  - coverage measured from the model instance transcripts (visibility rule of paper-reading visible_coverage.py): every slice
    in slices_read and every default slice seen by the reader who wrote the record
Usage: python3.11 check_w3.py [TRANSCRIPT_DIR ...]; writes scripts/wet_checks/check_report.json. Run from the project root."""
import glob, json, re, sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WD = ROOT / "scripts/wet_checks"
CACHE = Path.home() / ".cache/paper-reading"
sys.path.insert(0, str(Path.home() / ".claude/skills/paper-reading/scripts"))
import read_paper as rp  # noqa: E402  (slices(), stdlib only)

STATUS = {"reported", "not_found", "ambiguous", "not_applicable"}
V = {"W1": {"recommended_optimum", "heldout_conditions", "other"},
     "model_tested": {"ai_model", "non_ai_model_only", "both_separately", "not_stated"},
     "replicates": {"yes", "no", "not_stated"},
     "W3": {"same", "different", "not_stated"},
     "W4": {"within", "outside", "not_stated", "not_applicable"},
     "predicting_model": {"ai_model", "non_ai_model"},
     "source": {"text", "table", "figure_read"},
     "endpoint": {"parent", "color", "toc_cod", "other"},
     "six_at_check": {"toc_cod", "products", "bioassay", "real_water", "byproducts", "leaching", "none_found"},
     "d3_note": {"consistent", "value_questionable", "no_model_check_found"}}
DIMS = ["water", "pollutant", "material", "scale"]
_blocks = {}


def norm(s):  # copied from scripts/sample100_20261122/check_records.py
    s = s.replace(" ", " ").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = re.sub(r"[-\x00-\x08\x0b-\x1f\x7f]", "", s)
    return re.sub(r"\s+", " ", s).strip()


def blocks(sha):  # copied from scripts/sample100_20261122/check_records.py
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


def found(text, quote):  # copied from scripts/sample100_20261122/check_records.py
    pos = 0
    for frag in [f for f in re.split(r"\s*(?:\.\.\.|…)\s*", norm(quote)) if f]:
        i = text.find(frag, pos)
        if i < 0:
            return False
        pos = i + len(frag)
    return True


_slmap = {}


def block_slices(sha):
    """{'pN.K': {slice numbers}} from the slicing of read_paper.py."""
    if sha not in _slmap:
        sl = rp.slices((CACHE / sha[:2] / sha / "reading.md").read_text(encoding="utf-8"))
        m = defaultdict(set)
        for k, s in enumerate(sl, 1):
            for line in s.splitlines():
                t = re.match(r"^\[(p\d+\.\d+)(?: cont\.)?\]", line)
                if t:
                    m[t.group(1)].add(k)
        _slmap[sha] = m
    return _slmap[sha]


def num_forms(v):
    out = set()
    if isinstance(v, bool) or v is None:
        return out
    if isinstance(v, (int, float)):
        s = repr(float(v)) if isinstance(v, float) else str(v)
        out.add(s)
        if isinstance(v, float) and v.is_integer():
            out.add(str(int(v)))
        if s.endswith(".0"):
            out.add(s[:-2])
        out |= {x.replace(".", ",") for x in list(out)}
    else:
        out.add(str(v))
    return {x.lstrip("-") for x in out}


def evidence_items(rec):
    """(where, item) for every evidence item in the record."""
    for cs in rec.get("check_sets", []):
        sid = cs.get("set_id", "?")
        for w in ["W1", "W2", "W4", "W6"]:
            for e in (cs.get(w) or {}).get("evidence", []):
                yield f"{sid}.{w}", e
        for d in DIMS:
            for e in ((cs.get("W3") or {}).get(d) or {}).get("evidence", []):
                yield f"{sid}.W3.{d}", e
        for e in (cs.get("W5") or {}).get("evidence", []):
            yield f"{sid}.W5", e
        for i, p in enumerate((cs.get("W5") or {}).get("pairs", []) or []):
            for e in p.get("evidence", []):
                yield f"{sid}.W5.pair{i + 1}", e
    for e in (rec.get("d3_original_note") or {}).get("evidence", []):
        yield "d3_note", e


def check_item(where, it, allowed_key, value, probs, need_ev=True):
    st = it.get("status")
    if st not in STATUS:
        probs.append(f"{where}: bad status {st!r}")
    if allowed_key and value is not None:
        vals = value if isinstance(value, list) else [value]
        bad = [x for x in vals if x not in V[allowed_key]]
        if bad:
            probs.append(f"{where}: value not allowed {bad}")
    if need_ev and st in ("reported", "ambiguous") and not it.get("evidence"):
        probs.append(f"{where}: {st} without evidence")
    if st == "not_found" and "parts read" not in (it.get("detail") or ""):
        probs.append(f"{where}: not_found detail lacks 'parts read'")


def check_record(rec, fr, probs, stats):
    files = {lab: x for lab, x in fr["files"].items()}
    if rec.get("model") != "claude-opus-5-5":
        probs.append(f"model is {rec.get('model')!r}")
    read = {f["label"]: set(f.get("slices_read", [])) for f in rec.get("files_read", [])}
    for f in rec.get("files_read", []):
        if f["label"] not in files:
            probs.append(f"files_read label {f['label']!r} not in frame")
        elif f.get("sha256") and f["sha256"] != files[f["label"]]["sha256"]:
            probs.append(f"sha256 of {f['label']} differs from frame")
    linked = set()
    sets = rec.get("check_sets") or []
    if not sets:
        probs.append("no check_sets")
    for cs in sets:
        sid = cs.get("set_id", "?")
        linked |= set(cs.get("original_d3_values", []))
        w1 = cs.get("W1") or {}
        check_item(f"{sid}.W1", w1, "W1", w1.get("value") if w1.get("status") in ("reported", "ambiguous") else None, probs)
        if w1.get("model_tested") not in V["model_tested"]:
            probs.append(f"{sid}.W1.model_tested {w1.get('model_tested')!r}")
        w2 = cs.get("W2") or {}
        check_item(f"{sid}.W2", w2, None, None, probs)
        if w2.get("status") == "reported" and not isinstance(w2.get("n_conditions"), int):
            probs.append(f"{sid}.W2.n_conditions not an integer")
        if w2.get("replicates") not in V["replicates"]:
            probs.append(f"{sid}.W2.replicates {w2.get('replicates')!r}")
        for d in DIMS:
            it = (cs.get("W3") or {}).get(d)
            if not it:
                probs.append(f"{sid}.W3.{d} missing")
                continue
            check_item(f"{sid}.W3.{d}", it, "W3", it.get("value"), probs)
            if (it.get("status") == "not_found" and it.get("value") != "not_stated") or \
                    (it.get("value") == "not_stated" and it.get("status") == "reported"):
                probs.append(f"{sid}.W3.{d}: value {it.get('value')} with status {it.get('status')}")
        w4 = cs.get("W4") or {}
        check_item(f"{sid}.W4", w4, "W4", w4.get("value"), probs)
        if (w4.get("status") == "not_found" and w4.get("value") != "not_stated") or \
                (w4.get("value") == "not_stated" and w4.get("status") == "reported"):
            probs.append(f"{sid}.W4: value {w4.get('value')} with status {w4.get('status')}")
        w5 = cs.get("W5") or {}
        check_item(f"{sid}.W5", w5, None, None, probs, need_ev=False)
        pairs = w5.get("pairs") or []
        if w5.get("status") == "reported" and not pairs:
            probs.append(f"{sid}.W5 reported without pairs")
        for i, p in enumerate(pairs):
            wh = f"{sid}.W5.pair{i + 1}"
            for k in ("predicting_model", "source"):
                if p.get(k) not in V[k]:
                    probs.append(f"{wh}.{k} {p.get(k)!r}")
            if not p.get("evidence"):
                probs.append(f"{wh}: no evidence")
            if (p.get("predicted") is None or (p.get("measured") is None and not p.get("measured_replicates"))) \
                    and w5.get("status") != "ambiguous":
                probs.append(f"{wh}: predicted or measured missing")
            if p.get("source") != "figure_read" and not any(e.get("figure_read") for e in p.get("evidence", [])):
                qtxt = re.sub(r"\s+", "", "".join(norm(e.get("quote", "")) for e in p.get("evidence", [])))
                for k in ["predicted", "measured"]:
                    if p.get(k) is not None and not any(f in qtxt for f in num_forms(p[k])):
                        probs.append(f"{wh}: {k} {p[k]} not in the pair's quotes")
                        stats["num_missing"] += 1
                for x in p.get("measured_replicates") or []:
                    if not any(f in qtxt for f in num_forms(x)):
                        probs.append(f"{wh}: replicate {x} not in the pair's quotes")
                        stats["num_missing"] += 1
            else:
                stats["figure_pairs"] += 1
        w6 = cs.get("W6") or {}
        check_item(f"{sid}.W6", w6, "endpoint", w6.get("endpoint") or None, probs)
        bad = [x for x in (w6.get("six_at_check") or []) if x not in V["six_at_check"]]
        if bad:
            probs.append(f"{sid}.W6.six_at_check not allowed {bad}")
    missing = set(fr["original"]) - linked
    if missing:
        probs.append(f"original D3 values not linked: {sorted(missing)}")
    note = rec.get("d3_original_note") or {}
    if note.get("value") not in V["d3_note"]:
        probs.append(f"d3_original_note {note.get('value')!r}")
    for where, e in evidence_items(rec):
        lab = e.get("file", "")
        if lab not in files:
            probs.append(f"{where}: unknown file {lab!r}")
            stats["bad"] += 1
            continue
        sha = files[lab]["sha256"]
        loc = (e.get("locator") or "").strip().strip("[]").split(",")[0].strip().replace(" cont.", "")
        if e.get("figure_read") and not e.get("quote"):
            stats["figure_only"] += 1
            continue
        b = blocks(sha)
        q = e.get("quote", "")
        if len(re.sub(r"\$[^$]*\$", "X", norm(q)).split()) > 50:  # a LaTeX span counts as one word
            probs.append(f"{where}: quote over 50 words")
        if loc in b and found(b[loc], q):
            stats["ok"] += 1
        else:
            alt = [k for k, v in b.items() if found(v, q)]
            stats["moved" if alt else "bad"] += 1
            probs.append(f"{where}: quote " + (f"is in {alt[:3]}, not [{loc}]" if alt else f"not found in {lab}: {q[:90]!r}"))
        ks = block_slices(sha).get(loc, set())
        if ks and not (ks & read.get(lab, set())):
            probs.append(f"{where}: block [{loc}] is in slice(s) {sorted(ks)} of {lab}, not in slices_read")


def transcript_coverage(dirs):
    """{reader_id: {path: set(seen slices)}} from model instance transcripts (visibility rule of visible_coverage.py)."""
    hdr = re.compile(r"=== slice (\d+)/(\d+) of (.+?) ===")
    cmd = re.compile(r"READER_ID=(\S+)\s+python3?\S*\s+\S*read_paper\.py\s+slice\s+(?:\"([^\"]+)\"|(\S+))\s+(\d+)\b")
    seen = defaultdict(lambda: defaultdict(set))
    for d in dirs:
        for f in sorted(glob.glob(d + "/agent-*.jsonl")):
            uses = {}
            for line in open(f):
                msg = json.loads(line).get("message", {})
                if not isinstance(msg.get("content"), list):
                    continue
                for c in msg["content"]:
                    if c.get("type") == "tool_use" and isinstance(c.get("input"), dict) and "command" in c["input"]:
                        m = cmd.search(c["input"]["command"].strip())
                        if m:
                            uses[c["id"]] = (m.group(1), m.group(2) or m.group(3), int(m.group(4)))
                    elif c.get("type") == "tool_result" and c.get("tool_use_id") in uses:
                        t = c.get("content")
                        t = t if isinstance(t, str) else "".join(x.get("text", "") for x in t if isinstance(x, dict))
                        h = hdr.search(t)
                        if not h:
                            continue
                        L = len(t)
                        if L <= 8000:  # one slice per result; visible_coverage.py rule for a single slice
                            rid, p, k = uses[c["tool_use_id"]]
                            if int(h.group(1)) == k:
                                seen[rid][p].add(k)
    return seen


def main():
    dirs = sys.argv[1:]
    frame = {f["id"]: f for f in json.load(open(WD / "frame_w3.json", encoding="utf-8"))}
    for f in frame.values():
        f["original"] = [v for v in f["D3_value"].split(";") if v]
    seen = transcript_coverage(dirs) if dirs else {}
    report, stats = {}, defaultdict(int)
    for fp in sorted((WD / "records").glob("*.json")):
        rid = fp.stem
        probs = []
        try:
            rec = json.load(open(fp, encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            report[rid] = {"problems": [f"JSON error: {e}"]}
            continue
        fr = frame.get(rid)
        if fr is None:
            report[rid] = {"problems": ["id not in frame"]}
            continue
        check_record(rec, fr, probs, stats)
        cov = {}
        if dirs:
            reader = rec.get("reader_id", "")
            for f in rec.get("files_read", []):
                path = fr["files"].get(f["label"], {}).get("path", f.get("path"))
                got = seen.get(reader, {}).get(path, set())
                claimed = set(f.get("slices_read", []))
                default = set(fr["default_slices"].get(f["label"], []))
                miss_claimed = sorted(claimed - got)
                miss_default = sorted(default - got)
                cov[f["label"]] = {"seen": sorted(got), "claimed_not_seen": miss_claimed, "default_not_seen": miss_default}
                if miss_claimed:
                    probs.append(f"coverage {f['label']}: claimed but not seen {miss_claimed}")
                if miss_default:
                    probs.append(f"coverage {f['label']}: default slices not seen {miss_default}")
            for lab, dflt in fr["default_slices"].items():
                if lab not in {f["label"] for f in rec.get("files_read", [])}:
                    probs.append(f"coverage {lab}: default slices {dflt} but file not in files_read")
            ext = len(rec.get("extensions", []))
            if ext > 6:
                probs.append(f"{ext} extension slices (cap 6)")
        report[rid] = {"reader": rec.get("reader_id"), "sets": len(rec.get("check_sets", [])), "problems": probs,
                       "coverage": cov}
    missing = sorted(set(frame) - set(report))
    out = {"records": len(report), "missing_records": missing, "stats": dict(stats), "per_record": report}
    json.dump(out, open(WD / "check_report.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"records {len(report)}/{len(frame)}; missing {missing}")
    print("quotes:", dict(stats))
    for k, v in report.items():
        if v["problems"]:
            print(k, v.get("reader"), len(v["problems"]), "|", " || ".join(v["problems"][:6]))


if __name__ == "__main__":
    main()
