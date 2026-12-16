# -*- coding: utf-8 -*-
"""Endpoint-swap feasibility: tiers and outcomes by the rules fixed in
protocols/2026-12-11_endpoint_swap_feasibility_protocol.md.

Reads data/endpoint_comparison/records/*.json (re-read studies) and existing_two_condition.json (two-condition
sets recorded from the earlier full-text records), converts every value to a removal on a 0-100 scale (or keeps a rate
constant), and writes data/endpoint_comparison/outcomes.csv plus a printed summary.
Step 2a (same rules): `--step2a` reads step2/records/*.json only and writes step2/outcomes_2a.csv;
`--combined` reads step 1 (records and the two-condition file) plus step 2a and writes step2/outcomes_combined.csv.
Usage: python3.11 scripts/endpoint_swap/analyze_20261211.py [--step2a | --combined]
"""
import csv, json, math, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
W = ROOT / "data/endpoint_comparison"
GATE = 8


# Baselines for values recorded as remaining concentrations (from the records' own notes and figures):
# M064 starts every run at 20 uM (figure axes); M065 raw algal water is 9.51 ug/L MC-LR and 2.47 mg/L DOC (sole-ozonation
# 0.0 condition, which reproduces the paper's own Fig. 2e percentages for O3/Mn-CM: 92.05% and 22.56%).
BASELINE = {("M064", "uM"): 20.0, ("M065", "ug/L MC-LR"): 9.51, ("M065", "mg/L DOC"): 2.47}
# Untreated raw water is a baseline, not a treatment condition.
DROP = {("M065", "0.0 mg/L ozone (labelled"): "untreated raw water (baseline, not a treatment)",
        # 2026-12-12: Table 2 [p7.2] leaves run 17's experimental COD cell empty; 88.18 is printed on a line below
        # the table (checked in the table image), so the row it belongs to is not certain. Not guessed.
        ("A405", "Run 17"): "COD value not placed in a row (empty cell, value printed below the table)"}
# Sets that do not meet the pairing definition of the reader brief ("same condition at the same reaction time").
# 2026-12-12: A673 parent degradation is the 50-min value, TOC the 120-min value (Table 6 [p9.1], [p8.10]).
SET_OTHER = {("A673", "Comparison of oxidation processes"): "parent at 50 min, TOC at 120 min: not the same time",
             # 2026-12-12: coagulation-flocculation runs without any oxidation step (A275 Figs. 2 and 6); they say
             # nothing about which endpoint an oxidation study optimizes. The ozonation set of A275 stays.
             ("A275", "Coagulation-flocculation only (no oxidation)"): "coagulation alone, no oxidation step"}


def to_removal(sid, value, unit):
    """Return (score, kind): removal in % (higher is better) or a rate constant (higher is better)."""
    u = unit or ""
    ul = u.lower()
    v = float(value)
    if ul.startswith("k_") or "min-1" in ul:
        return v, "rate"
    if "ln(c/c0)" in ul:
        return (1 - math.exp(v)) * 100, "removal"
    for (bid, key), c0 in BASELINE.items():
        if sid == bid and u.startswith(key):
            return (c0 - v) / c0 * 100, "removal"
    if "removal, fraction" in ul:
        return v * 100, "removal"
    if ("c/c0" in ul or "c/co" in ul) and "%" not in ul:
        return (1 - v) * 100, "removal"
    if "%" in ul:
        return v, "removal"
    raise ValueError(f"unknown unit for {sid}: {u}")


def spearman(a, b):
    def ranks(x):
        order = sorted(range(len(x)), key=lambda i: x[i])
        r = [0.0] * len(x)
        i = 0
        while i < len(x):
            j = i
            while j + 1 < len(x) and x[order[j + 1]] == x[order[i]]:
                j += 1
            for k in range(i, j + 1):
                r[order[k]] = (i + j) / 2 + 1
            i = j + 1
        return r
    ra, rb = ranks(a), ranks(b)
    n = len(a)
    ma, mb = sum(ra) / n, sum(rb) / n
    cov = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    va = sum((x - ma) ** 2 for x in ra) ** 0.5
    vb = sum((y - mb) ** 2 for y in rb) ** 0.5
    return cov / (va * vb) if va and vb else float("nan")


def outcome(conds):
    p = [c["p"] for c in conds]
    q = [c["q"] for c in conds]
    pmax, qmax = max(p), max(q)
    top = [i for i, x in enumerate(p) if x == pmax]
    q_at_pbest = sum(q[i] for i in top) / len(top)
    qbest = [i for i, x in enumerate(q) if x == qmax]
    same = bool(set(top) & set(qbest))
    near = [i for i, x in enumerate(p) if pmax - x <= 1.0] if conds[0]["pkind"] == "removal" else top
    return {
        "n": len(conds), "parent_best": "; ".join(conds[i]["label"] for i in top),
        "carbon_best": "; ".join(conds[i]["label"] for i in qbest), "same_choice": same,
        "carbon_given_up_pp": round(qmax - q_at_pbest, 2),
        "parent_best_tied_n": len(top), "carbon_at_parent_best_min": round(min(q[i] for i in top), 2),
        "carbon_at_parent_best_max": round(max(q[i] for i in top), 2),
        "near_tie_n": len(near), "near_tie_carbon_min": round(min(q[i] for i in near), 2),
        "near_tie_carbon_max": round(max(q[i] for i in near), 2),
        "spearman": round(spearman(p, q), 3) if len(conds) >= 4 else "",
    }


def sets_from(rec):
    for s in rec.get("paired_sets", []):
        conds, skipped = [], 0
        for c in s.get("conditions", []):
            if any(rec["id"] == d and (c.get("label") or "").startswith(lab) for d, lab in DROP):
                skipped += 1
                continue
            if c.get("parent_value") is None or c.get("carbon_value") is None:
                skipped += 1
                continue
            pv, pk = to_removal(rec["id"], c["parent_value"], c.get("parent_unit"))
            qv, qk = to_removal(rec["id"], c["carbon_value"], c.get("carbon_unit"))
            est = any((c.get(k) or {}).get("estimate") for k in ("parent_source", "carbon_source"))
            conds.append({"label": c.get("label", ""), "p": pv, "q": qv, "pkind": pk, "est": est})
        yield s, conds, skipped


def main(mode=""):
    rows = []
    recs = []
    if mode != "--step2a":
        recs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((W / "records").glob("*.json"))]
        ex = W / "existing_two_condition.json"
        if ex.exists():
            recs += json.loads(ex.read_text(encoding="utf-8"))
    if mode in ("--step2a", "--combined"):
        recs += [json.loads(p.read_text(encoding="utf-8")) for p in sorted((W / "step2/records").glob("*.json"))]
    out = {"": W / "outcomes.csv", "--step2a": W / "step2/outcomes_2a.csv",
           "--combined": W / "step2/outcomes_combined.csv"}[mode]
    tier1 = set()
    for r in recs:
        for s, conds, skipped in sets_from(r):
            printed = s.get("values_printed", True)
            tier = "tier1" if printed and len(conds) >= 3 else ("two_condition" if printed and len(conds) == 2 else "other")
            if any(r["id"] == d and (s.get("set_label") or "").startswith(lab) for d, lab in SET_OTHER):
                tier = "other"
            row = {"id": r["id"], "set": s.get("set_label", ""), "tier": tier, "values_printed": printed,
                   "conditions_numeric": len(conds), "conditions_skipped": skipped,
                   "parent_type": (s.get("parent_measure") or {}).get("type", ""),
                   "carbon_type": (s.get("carbon_measure") or {}).get("type", ""),
                   "sampling": s.get("sampling_relation", ""), "solution": s.get("solution", ""),
                   "carbon_dominated_by": s.get("carbon_dominated_by", ""),
                   "any_estimate": any(c["est"] for c in conds)}
            if len(conds) >= 2:
                row.update(outcome(conds))
            rows.append(row)
            if tier == "tier1":
                tier1.add(r["id"])
    # Primary set per study: most numeric conditions among tier-1 sets; ties broken by the reader's record order.
    best = {}
    for i, r in enumerate(rows):
        if r["tier"] == "tier1" and (r["id"] not in best or r["conditions_numeric"] > rows[best[r["id"]]]["conditions_numeric"]):
            best[r["id"]] = i
    for i, r in enumerate(rows):
        r["role"] = "primary" if best.get(r["id"]) == i else ("secondary" if r["tier"] == "tier1" else "")
    keys = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    print(f"tier-1 studies: {len(tier1)} ({', '.join(sorted(tier1))}); gate {GATE}: {'MET' if len(tier1) >= GATE else 'NOT MET'}")
    for r in rows:
        print({k: r.get(k) for k in ("id", "role", "set", "tier", "conditions_numeric", "parent_type", "carbon_type",
                                     "carbon_dominated_by", "same_choice", "carbon_given_up_pp", "near_tie_n",
                                     "near_tie_carbon_min", "near_tie_carbon_max", "spearman")})


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
