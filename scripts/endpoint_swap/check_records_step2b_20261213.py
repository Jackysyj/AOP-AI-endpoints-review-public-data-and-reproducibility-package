# -*- coding: utf-8 -*-
"""Check the step-2b reader records with the step-1/2a checker unchanged (protocol
protocols/2026-12-13_endpoint_swap_step2b_protocol.md, section 4).

check_records_20261211.py reads <W>/step2/candidates_2a.json and <W>/step2/records/ when called with step2a=True. This
script builds a temporary folder view in which step2/candidates_2a.json holds the step-2b candidates (optionally one
batch) and step2/records points at data/endpoint_comparison/step2b/records, and runs that checker's main() on it; the
checker's code is imported, not copied or changed. For every value: the quote is in the cited block of the cited file's
reading.md, and a printed value is among the numbers of its quote (exceptions listed for checking by hand); files are the
assigned ones (SHA-256); slices claimed as read are reported (coverage itself is measured with visible_coverage.py).
Records of SI re-reads of step-2a papers (step2b/records_2a_si/) are checked in the same run. Also checked: every quote of
the SI side files (step2b/si_needed/<id>.json, protocol section 9.1) is in its cited block (the checker's own normalising).
SI re-reads (protocol 9.1 as changed 2026-12-13 22:30; readers es2b_s<k>_R<j>): every quoted block must lie in a slice
that this reader printed through the paper-reading tool (its receipts in reads.jsonl), since the
first record is a pointer and not evidence; slices are computed with the tool's own slicing.
The report is also written to data/endpoint_comparison/step2b/checks/check_records_<batch or all>_<YYYYMMDD-HHMM>.txt.
Usage: python3.11 -I scripts/endpoint_swap/check_records_step2b_20261213.py [--batch b1]
"""
import contextlib, datetime, importlib.util, io, json, re, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
S2B = ROOT / "data/endpoint_comparison/step2b"
BJ = datetime.timezone(datetime.timedelta(hours=8))
READS = Path.home() / ".cache/paper-reading/reads.jsonl"  # the paper-reading tool's slice receipts


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts/endpoint_swap" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(batch=None):
    C = load("check_records_20261211")
    cand = json.load(open(S2B / "candidates_2b.json", encoding="utf-8"))
    if batch:
        cand = {k: v for k, v in cand.items() if batch in (v["batch"], v.get("si_batch"))}
    with tempfile.TemporaryDirectory() as td:
        view = Path(td) / "step2"
        view.mkdir()
        (view / "records").mkdir()
        for d in (S2B / "records", S2B / "records_2a_si"):
            for p in sorted(d.glob("*.json")) if d.exists() else []:
                (view / "records" / p.name).symlink_to(p)
        json.dump(cand, open(view / "candidates_2a.json", "w", encoding="utf-8"), ensure_ascii=False)
        C.W = Path(td)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = C.main(step2a=True)
    # SI side files: quotes in their cited blocks
    side = []
    for p in sorted((S2B / "si_needed").glob("*.json")) if (S2B / "si_needed").exists() else []:
        s = json.loads(p.read_text(encoding="utf-8"))
        c = cand.get(s.get("id"))
        if not c:
            continue
        files = {f["label"]: f for f in c["files"]}
        for q in s.get("pointers", []):
            f = files.get(q.get("file", "main"))
            loc = (q.get("locator") or "").strip("[]")
            if not f:
                side.append(f"{s['id']}: SI side file: unknown file {q.get('file')}")
                continue
            full, bl = C.blocks(f["sha256"])
            ok = loc in bl and C.norm(q.get("quote") or "") in C.norm(bl[loc]) and C.norm(q.get("quote") or "")
            side.append(f"{s['id']}: SI side file {q.get('si_item')} [{loc}]: " + ("ok" if ok else "QUOTE NOT IN THE CITED BLOCK"))
    buf.write("\n".join(side) + ("\n" if side else "") + f"SI SIDE-FILE QUOTES NOT FOUND {sum('NOT IN' in x or 'unknown' in x for x in side)}\n")
    # SI re-reads: quoted blocks must be in slices this reader printed in this pass
    MC = load("make_candidates_step2b_20261213")
    log = READS
    printed = {}
    for line in log.read_text(encoding="utf-8").splitlines() if log.exists() else []:
        r = json.loads(line)
        printed.setdefault((r["reader"], r["sha256"]), set()).add(r["slice"])
    rr, rr_bad, bs_cache = [], 0, {}
    for aid, c in cand.items():
        rp = Path(c["record"])
        if not c.get("si_batch") or not rp.exists():
            continue
        r = json.loads(rp.read_text(encoding="utf-8"))
        rid = r.get("reader_id", "")
        if not re.fullmatch(r"es2b_s\d+_R\d+", rid):
            continue
        files = {f["label"]: f for f in c["files"]}
        n_ok = 0
        for st in r.get("paired_sets", []):
            for cond in st.get("conditions", []):
                for k in ("parent_source", "carbon_source"):
                    src = cond.get(k) or {}
                    if src.get("figure_read"):
                        continue
                    f = files.get(src.get("file", "main"))
                    m = re.search(r"p\d+\.\d+", src.get("locator") or "")
                    if not f or not m:
                        continue
                    if f["sha256"] not in bs_cache:
                        bs_cache[f["sha256"]] = MC.block_slices(f["sha256"])
                    where = bs_cache[f["sha256"]].get(m.group(0), set())
                    if where & printed.get((rid, f["sha256"]), set()):
                        n_ok += 1
                    else:
                        rr_bad += 1
                        rr.append(f"{aid}: {cond.get('label')} {k}: block {m.group(0)} of {f['label']} (slices {sorted(where)}) "
                                  f"NOT IN A SLICE {rid} PRINTED")
        main = files.get("main")
        got = sorted(printed.get((rid, main["sha256"]), set())) if main else []
        rr.append(f"{aid}: SI re-read by {rid}: quoted blocks in printed slices {n_ok}; main-text slices printed {got} "
                  f"of {main['slices'] if main else '?'}")
    buf.write("\n".join(rr) + ("\n" if rr else "") + f"SI RE-READ QUOTES OUTSIDE THE READER'S PRINTED SLICES {rr_bad}\n")
    rc = rc or (1 if rr_bad else 0)
    text = buf.getvalue()
    print(text, end="")
    out = S2B / "checks" / f"check_records_{batch or 'all'}_{datetime.datetime.now(BJ).strftime('%Y%m%d-%H%M')}.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print("written", out)
    return rc


if __name__ == "__main__":
    b = sys.argv[sys.argv.index("--batch") + 1] if "--batch" in sys.argv else None
    sys.exit(main(b))
