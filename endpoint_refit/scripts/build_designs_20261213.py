# -*- coding: utf-8 -*-
"""Model-side refit, step 1: design tables and eligibility (no fitting).

Rules: protocols/2026-12-13_endpoint_refit_protocol.md (sections 2-3).
Inputs (read only):
  - endpoint-swap records: data/endpoint_comparison/records/*.json and .../step2/records/*.json (more with --records)
  - endpoint-swap outcomes file naming each study's primary set (role == primary): default
    data/endpoint_comparison/step2/outcomes_combined.csv (a longer list: pass --outcomes)
  - scripts/endpoint_swap/analyze_20261211.py: to_removal() and DROP, so values and dropped rows match the swap test
  - endpoint_refit/design_specs_20261213.json (one entry per study; a study without an entry is 'no_spec')
Outputs (endpoint_refit/out/ by default, or --out DIR):
  - designs/<id>.csv: one row per run of the primary set (label, actual factor values, coded values, parent, carbon,
    figure-read flags)
  - eligibility.csv: one row per tier-1 study (runs, distinct settings, levels per factor, model chosen, eligible, reason)
Usage: python3 endpoint_refit/scripts/build_designs_20261213.py [--outcomes CSV] [--records DIR ...] [--out DIR]
Standard library only (runs with python3.11 on the reading computer or the project Python on the build computer).
"""
import argparse, csv, hashlib, importlib.util, json, re, sys
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REFIT = ROOT / "endpoint_refit"
ES = ROOT / "data/endpoint_comparison"

# Protocol section 3: margins required of the chosen model.
MIN_RESID_DF = 5      # runs minus coefficients
MIN_LOF_DF = 3        # distinct settings minus coefficients
LADDER = ("quadratic", "main+squares", "linear")


def load_swap_module():
    sys.dont_write_bytecode = True  # never write into scripts/endpoint_swap/__pycache__
    p = ROOT / "scripts/endpoint_swap/analyze_20261211.py"
    spec = importlib.util.spec_from_file_location("swap_analyze", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m, hashlib.sha256(p.read_bytes()).hexdigest()


def num(s):
    return float(s.replace(",", "."))


def terms(k, form):
    """Model terms as tuples of factor indices: () intercept, (i,) linear, (i, i) square, (i, j) interaction."""
    t = [()] + [(i,) for i in range(k)]
    if form in ("quadratic", "main+squares"):
        t += [(i, i) for i in range(k)]
    if form == "quadratic":
        t += [(i, j) for i, j in combinations(range(k), 2)]
    return t


def row_of(x, tt):
    out = []
    for t in tt:
        v = 1.0
        for i in t:
            v *= x[i]
        out.append(v)
    return out


def rank(rows, tol=1e-9):
    """Numerical rank by Gaussian elimination with partial pivoting (small matrices only)."""
    a = [list(r) for r in rows]
    if not a:
        return 0
    m, n = len(a), len(a[0])
    scale = max(abs(v) for r in a for v in r) or 1.0
    r = 0
    for c in range(n):
        piv = max(range(r, m), key=lambda i: abs(a[i][c]), default=None)
        if piv is None or abs(a[piv][c]) <= tol * scale:
            continue
        a[r], a[piv] = a[piv], a[r]
        for i in range(r + 1, m):
            f = a[i][c] / a[r][c]
            if f:
                for j in range(c, n):
                    a[i][j] -= f * a[r][j]
        r += 1
        if r == m:
            break
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outcomes", default=str(ES / "step2/outcomes_combined.csv"))
    ap.add_argument("--records", nargs="*", default=[str(ES / "records"), str(ES / "step2/records")])
    ap.add_argument("--specs", default=str(REFIT / "design_specs_20261213.json"))
    ap.add_argument("--out", default=str(REFIT / "out"))
    a = ap.parse_args()
    swap, swap_sha = load_swap_module()
    specs = json.loads(Path(a.specs).read_text(encoding="utf-8"))
    prim = {r["id"]: r["set"] for r in csv.DictReader(open(a.outcomes, encoding="utf-8")) if r.get("role") == "primary"}
    recs = {}
    for d in a.records:
        for p in sorted(Path(d).glob("*.json")):
            r = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(r, dict) and "id" in r:
                recs[r["id"]] = r
    out = Path(a.out)
    (out / "designs").mkdir(parents=True, exist_ok=True)
    rows = []
    for sid in sorted(prim):
        spec = specs.get(sid)
        row = {"id": sid, "doi": recs.get(sid, {}).get("doi", ""), "primary_set": prim[sid]}
        if spec is None:
            row.update(status="no_spec", eligible=False, reason="no design specification yet: classify first")
            rows.append(row)
            continue
        if spec["status"] != "design":
            row.update(status=spec["status"], eligible=False, reason=spec["reason"])
            rows.append(row)
            continue
        rec = recs[sid]
        s = [x for x in rec["paired_sets"] if x.get("set_label") == prim[sid]]
        assert len(s) == 1, (sid, "primary set not found once")
        s = s[0]
        facs = spec["factors"]
        k = len(facs)
        runs, dropped = [], []
        for c in s["conditions"]:
            lab = c.get("label") or ""
            if any(sid == d and lab.startswith(l) for d, l in swap.DROP):
                dropped.append(lab)
                continue
            if c.get("parent_value") is None or c.get("carbon_value") is None:
                dropped.append(lab)
                continue
            st = c.get("settings") or ""
            if "coded_regex" in spec:
                m = re.search(spec["coded_regex"], st)
                assert m, (sid, lab, st)
                coded_paper = [num(g) for g in m.groups()]
                actual = [f["centre"] + f["step"] * v for f, v in zip(facs, coded_paper)]
            else:
                actual = []
                for f in facs:
                    m = re.search(f["regex"], st)
                    assert m, (sid, lab, f["name"], st)
                    actual.append(num(m.group(1)))
            coded = [(v - (f["box_low"] + f["box_high"]) / 2) / ((f["box_high"] - f["box_low"]) / 2)
                     for f, v in zip(facs, actual)]
            pv, pk = swap.to_removal(sid, c["parent_value"], c.get("parent_unit"))
            qv, qk = swap.to_removal(sid, c["carbon_value"], c.get("carbon_unit"))
            fr_p = bool((c.get("parent_source") or {}).get("figure_read"))
            fr_q = bool((c.get("carbon_source") or {}).get("figure_read"))
            runs.append({"label": lab, "actual": actual, "coded": coded, "p": pv, "pkind": pk, "q": qv,
                         "fr_p": fr_p, "fr_q": fr_q})
        n = len(runs)
        distinct = sorted({tuple(round(v, 6) for v in r["actual"]) for r in runs})
        levels = [sorted({round(r["actual"][i], 6) for r in runs}) for i in range(k)]
        chosen, why = None, []
        for form in LADDER:
            tt = terms(k, form)
            p = len(tt)
            X = [row_of(r["coded"], tt) for r in runs]
            rk = rank(X)
            ok = rk == p and n - p >= MIN_RESID_DF and len(distinct) - p >= MIN_LOF_DF
            why.append(f"{form}: p={p}, rank={rk}, n-p={n - p}, distinct-p={len(distinct) - p}")
            if ok:
                chosen = (form, p)
                break
        n_fig = sum(r["fr_p"] or r["fr_q"] for r in runs)
        settings_printed = spec.get("settings_source") == "printed"
        eligible = chosen is not None and settings_printed
        reason = "" if eligible else ("settings not printed" if not settings_printed else "no model meets the margins")
        row.update(status="design", eligible=eligible, reason=reason, design=spec["design"], n_runs=n,
                   n_dropped=len(dropped), n_distinct=len(distinct), k_factors=k,
                   factors="; ".join(f"{f['name']} ({len(lv)} levels: {', '.join(f'{v:g}' for v in lv)})"
                                     for f, lv in zip(facs, levels)),
                   operating_factors=sum(1 for f in facs if f.get("operating", True)),
                   parent_kind=runs[0]["pkind"], runs_figure_read=n_fig,
                   values=("printed" if n_fig == 0 else f"{n_fig} of {n} runs figure-read"),
                   model=chosen[0] if chosen else "", n_coef=chosen[1] if chosen else "",
                   resid_df=(n - chosen[1]) if chosen else "", lof_df=(len(distinct) - chosen[1]) if chosen else "",
                   ladder="; ".join(why), runs_outside_box=sum(1 for r in runs if any(abs(v) > 1 + 1e-9 for v in r["coded"])))
        rows.append(row)
        with open(out / "designs" / f"{sid}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["label"] + [f"{x['name']} [{x['unit']}]" for x in facs] + [f"coded_{i + 1}" for i in range(k)]
                       + ["parent", "parent_kind", "carbon", "parent_figure_read", "carbon_figure_read"])
            for r in runs:
                w.writerow([r["label"]] + [f"{v:.6g}" for v in r["actual"]] + [f"{v:.6f}" for v in r["coded"]]
                           + [f"{r['p']:.6g}", r["pkind"], f"{r['q']:.6g}", r["fr_p"], r["fr_q"]])
    keys = []
    for r in rows:
        keys += [x for x in r if x not in keys]
    with open(out / "eligibility.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    el = [r for r in rows if r["eligible"]]
    el_printed = [r for r in el if r.get("runs_figure_read") == 0]
    print(f"analyze_20261211.py sha256 {swap_sha[:12]}; tier-1 studies with a primary set: {len(rows)}")
    print(f"eligible: {len(el)} ({', '.join(r['id'] for r in el)}); with printed values only: {len(el_printed)}")
    print(f"gate 8: {'MET' if len(el) >= 8 else 'NOT MET'}")
    for r in rows:
        print({k: r.get(k) for k in ("id", "eligible", "n_runs", "n_distinct", "k_factors", "model", "resid_df",
                                     "lof_df", "runs_outside_box", "values", "reason")})


if __name__ == "__main__":
    main()
