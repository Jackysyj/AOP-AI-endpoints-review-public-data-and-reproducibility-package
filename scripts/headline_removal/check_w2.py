#!/usr/bin/env python3
"""Program check of w2 reader records (protocol protocols/2026-12-13_sample_headline_removal_protocol.md, section 4).

For every record in a records folder:
  1. shape and allowed values (via headline_rules: HR/CONC status, metric, form, water, basis, unit; rule problems);
  2. every quote found verbatim in the block it names (normalization and '...' fragments as in
     scripts/sample100_20261122/check_records.py), in the file whose sha256 the assignment lists;
  3. every number (number, number_high, printed molar_mass) appears in one of its quotes (spaces, LaTeX braces and
     thousands commas removed), except figure-read entries, which are counted apart;
  4. the slice holding each cited block is in that file's slices_read;
  5. coverage from the model instance transcripts: each slice in slices_read was printed by this reader through
     read_paper.py and was visible (result <= 8,000 characters, the skill's visible_coverage rule); also flags shell
     commands that touch paper text other than through read_paper.py slice / slicemap.py.
Usage: check_w2.py <cal|sample> TRANSCRIPT_DIR [TRANSCRIPT_DIR ...]
Writes scripts/headline_removal/check_<part>.json and prints a summary."""
import glob
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

WD = Path(__file__).resolve().parent
sys.path.insert(0, str(WD))
sys.path.insert(0, str(Path.home() / ".claude/skills/paper-reading/scripts"))
import headline_rules as R  # noqa: E402
from read_paper import slices  # noqa: E402

CACHE = Path.home() / ".cache/paper-reading"
_blocks, _slmap = {}, {}


def norm(s):
    s = s.replace(" ", " ").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = re.sub(r"[­\x00-\x08\x0b-\x1f\x7f]", "", s)
    return re.sub(r"\s+", " ", s).strip()


def load(sha):
    if sha not in _blocks:
        text = (CACHE / sha[:2] / sha / "reading.md").read_text(encoding="utf-8")
        d, cur = {}, None
        for line in text.splitlines(keepends=True):
            m = re.match(r"^\[(p\d+\.\d+)\]\s?(.*)", line)
            if m:
                cur = m.group(1)
                d[cur] = d.get(cur, "") + " " + m.group(2)
            elif cur:
                d[cur] += " " + line
        _blocks[sha] = {k: norm(v) for k, v in d.items()}
        sm = {}
        for k, s in enumerate(slices(text), 1):
            for line in s.splitlines():
                m = re.match(r"^\[(p\d+\.\d+)(?: cont\.)?\]", line)
                if m:
                    sm.setdefault(m.group(1), set()).add(k)
        _slmap[sha] = sm
    return _blocks[sha], _slmap[sha]


def found(text, quote):
    pos = 0
    for frag in [f for f in re.split(r"\s*(?:\.\.\.|…)\s*", norm(quote)) if f]:
        i = text.find(frag, pos)
        if i < 0:
            return False
        pos = i + len(frag)
    return True


def squash(q):
    q = re.sub(r"\\[,;:! ]", "", q)
    q = re.sub(r"[\s{}]", "", q)
    return re.sub(r"(?<=\d),(?=\d{3})", "", q)


def num_forms(x):
    x = float(x)
    out = {repr(x), f"{x:g}"}
    if x == int(x):
        out.add(str(int(x)))
    s = f"{x:.6f}".rstrip("0").rstrip(".")
    out.add(s)
    if s.startswith("0."):
        out.add(s[1:])
    return out


def sha_of(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def transcripts(dirs):
    """(reader id) -> {sha256: set of visible slices}; plus flagged commands per reader."""
    seen, flags, cmd_sha = {}, {}, {}
    pat = re.compile(r"READER_ID=(\S+)\s+python3\s+\S*read_paper\.py\s+slice\s+(\"[^\"]+\"|'[^']+'|\S+)\s+(\d+)")
    for d in dirs:
        for f in sorted(glob.glob(str(Path(d) / "agent-*.jsonl"))):
            uses = {}
            rid_of_agent = None
            for line in open(f, encoding="utf-8"):
                msg = json.loads(line).get("message", {})
                if not isinstance(msg.get("content"), list):
                    continue
                for c in msg["content"]:
                    if c.get("type") == "tool_use":
                        inp = c.get("input") or {}
                        cmd = inp.get("command", "")
                        m = pat.search(cmd)
                        if m:
                            path = m.group(2).strip("\"'")
                            path = str(Path(path).expanduser())
                            if path not in cmd_sha:
                                cmd_sha[path] = sha_of(path) if Path(path).exists() else None
                            uses[c["id"]] = (m.group(1), cmd_sha[path], int(m.group(3)))
                            rid_of_agent = m.group(1)
                        elif cmd and re.search(r"reading\.md|paper-reading/(?!scripts)|pdftotext|PyPDF|textutil|"
                                               r"\bgrep\b|\brg\b|\bcat\b.*\.(pdf|md)\b", cmd):
                            flags.setdefault(f, []).append(cmd[:200])
                        fp = inp.get("file_path", "")
                        if c.get("name") == "Read" and ".cache/paper-reading" in fp and not re.search(
                                r"\.(png|jpe?g|gif|webp|bmp|tiff?)$", fp, re.I):
                            flags.setdefault(f, []).append("Read " + fp)
                    elif c.get("type") == "tool_result" and c.get("tool_use_id") in uses:
                        rid, sha, k = uses[c["tool_use_id"]]
                        t = c.get("content")
                        t = t if isinstance(t, str) else "".join(x.get("text", "") for x in t if isinstance(x, dict))
                        h = re.search(r"=== slice (\d+)/(\d+) of ", t)
                        if h and int(h.group(1)) == k and len(t) <= 8000:
                            seen.setdefault(rid, {}).setdefault(sha, set()).add(k)
            if rid_of_agent and f in flags:
                flags[rid_of_agent] = flags.pop(f)
    return seen, flags


def main():
    part, tdirs = sys.argv[1], sys.argv[2:]
    asg = json.load(open(WD / ("assignments_cal.json" if part == "cal" else "assignments_sample.json")))
    rdir = WD / ("records_cal" if part == "cal" else "records_sample")
    expected = {s["id"]: (rid, s) for rid, ss in asg.items() for s in ss}
    seen, flags = transcripts(tdirs)
    report, tot = {}, Counter()
    for sid, (rid, st) in sorted(expected.items()):
        fp = rdir / f"{sid}.json"
        P, stats = [], Counter()
        if not fp.exists():
            report[sid] = {"status": "missing", "reader": rid}
            tot["missing"] += 1
            continue
        try:
            rec = json.load(open(fp, encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            report[sid] = {"status": f"bad json: {e}", "reader": rid}
            tot["bad_json"] += 1
            continue
        if rec.get("reader_id") != rid:
            P.append(f"reader_id {rec.get('reader_id')!r}, assigned {rid}")
        afiles = {f["label"]: f for f in st["files"]}
        rfiles = {f.get("label"): f for f in rec.get("files_read") or []}
        for lab, f in rfiles.items():
            if lab not in afiles:
                P.append(f"files_read has unknown label {lab!r}")
                continue
            if "do_not_open" in afiles[lab] and f.get("slices_read"):
                P.append(f"{lab}: do_not_open file has slices_read")
        hl = R.headline(rec)
        cc = R.conc(rec, hl)
        P += hl["problems"] + cc["problems"]
        flds = rec.get("fields") or {}
        # evidence items with their numbers
        items = []
        hr, cn = flds.get("HR") or {}, flds.get("CONC") or {}
        for i, e in enumerate(hr.get("values") or []):
            items.append((f"HR.values[{i}]", e, [e.get("number"), e.get("number_high")]))
        for i, e in enumerate(hr.get("also_printed") or []):
            items.append((f"HR.also[{i}]", e, [e.get("number"), e.get("number_high")]))
        for i, e in enumerate(cn.get("entries") or []):
            nums = [e.get("number"), e.get("number_high")] + ([e.get("molar_mass")] if e.get("mw_source") == "printed" else [])
            items.append((f"CONC.entries[{i}]", e, nums))
        items.append(("HR", hr, []))
        items.append(("CONC", cn, []))
        for where in ("HR", "CONC"):
            fd = flds.get(where) or {}
            if fd.get("status") == "ambiguous" and not fd.get("evidence") and not any(
                    x[1].get("evidence") for x in items if x[0].startswith(where + ".")):
                P.append(f"{where}: ambiguous without evidence")
        for where, e, nums in items:
            evs = e.get("evidence") or []
            if where.startswith(("HR.values", "CONC.entries")) and not evs:
                P.append(f"{where}: no evidence")
            quotes_ok = []
            for ev in evs:
                lab = ev.get("file", "")
                loc = (ev.get("locator") or "").strip().strip("[]").split(",")[0].strip()
                if ev.get("figure_read") and not ev.get("quote"):
                    stats["figure_only"] += 1
                    continue
                af = afiles.get(lab)
                if not af:
                    P.append(f"{where}: unknown file label {lab!r}")
                    stats["bad"] += 1
                    continue
                blocks, smap = load(af["sha256"])
                q = ev.get("quote", "")
                if len(q.split()) > 50:
                    P.append(f"{where}: quote over 50 words")
                if loc in blocks and found(blocks[loc], q):
                    stats["ok"] += 1
                    quotes_ok.append(q)
                    rs = set((rfiles.get(lab) or {}).get("slices_read") or [])
                    if not (smap.get(loc, set()) & rs):
                        P.append(f"{where}: block [{loc}] lies in slice(s) {sorted(smap.get(loc, []))}, not in slices_read of {lab}")
                        stats["slice_not_listed"] += 1
                else:
                    alt = [k for k, v in blocks.items() if found(v, q)]
                    stats["moved" if alt else "bad"] += 1
                    P.append(f"{where}: quote " + (f"is in {alt[:3]}, not [{loc}]" if alt else f"not found in {lab}: {q[:80]!r}"))
            if e.get("figure_read"):
                stats["figure_read_items"] += 1
                continue
            for n in nums:
                if n in (None, ""):
                    continue
                forms = num_forms(n)
                if not any(any(fm in squash(q) for fm in forms) for q in quotes_ok):
                    P.append(f"{where}: number {n} not in its quotes")
                    stats["number_missing"] += 1
        # coverage
        cov = {}
        for lab, f in rfiles.items():
            if lab not in afiles:
                continue
            listed = set(f.get("slices_read") or [])
            vis = seen.get(rid, {}).get(afiles[lab]["sha256"], set())
            miss = sorted(listed - vis)
            cov[lab] = f"{len(listed & vis)}/{len(listed)} listed slices seen" + (f"; not seen {miss}" if miss else "")
            if miss:
                P.append(f"{lab}: listed slices not seen in transcript {miss}")
                stats["cov_missing"] += len(miss)
            extra = sorted(vis - listed)
            if extra:
                cov[lab] += f"; printed but not listed {extra}"
        for k in stats:
            tot[k] += stats[k]
        report[sid] = {"status": "ok" if not P else "problems", "reader": rid, "quotes": dict(stats), "coverage": cov,
                       "problems": P}
    report["_flags"] = flags
    (WD / f"check_{part}.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(Counter(v["status"] for k, v in report.items() if not k.startswith("_")), dict(tot))
    for k, v in report.items():
        if not k.startswith("_") and v.get("problems"):
            print(k, v["reader"], len(v["problems"]), v["problems"][:5])
    for rid, fl in flags.items():
        print("FLAG", rid, fl[:5])


if __name__ == "__main__":
    main()
