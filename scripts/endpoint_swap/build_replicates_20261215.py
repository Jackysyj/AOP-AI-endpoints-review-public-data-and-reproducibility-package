#!/usr/bin/env python3
"""Replicate runs in the analyzed sets of the endpoint test (item 乙 3; added after the results were seen).

Question: would the first choice change if replicate runs at one setting were averaged first, and is the TOC or COD removal
given up larger than the scatter of the study's own replicates?

Replicates: conditions of one analyzed set whose recorded level of every factor of the study's design is the same, compared as
numbers (factor expressions of endpoint_refit/design_specs_20261214.json; for M005 the five coded
levels). In sets without a design specification, conditions whose settings are recorded in the same words; there are none.
Conditions and conversions are those of the endpoint test (analyze_20261211.py with analyze_step2b_20261213.py), so a run left out there is left out here.
Replicate standard deviation: pooled within groups, sqrt(sum of squares / sum of (n - 1)), of TOC or COD removal.
A gap between two single runs is compared with 2 standard deviations and with the repeatability limit of ISO 5725, 2.8
standard deviations (1.96 times the square root of 2), the 95% limit for the difference of two single results.

Writes data/tables/endpoint_swap_replicates_20261215.csv        one row per study with replicates
       data/tables/endpoint_swap_replicate_counts_20261215.csv  name,value,definition
Runs on the reading computer (the records are not in the build computer mirror). python3.11 -I scripts/endpoint_swap/build_replicates_20261215.py
"""
import contextlib
import csv
import importlib.util
import io
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
T = ROOT / "data/tables"
W = ROOT / "data/endpoint_comparison"


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts/endpoint_swap" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


with contextlib.redirect_stdout(io.StringIO()):  # analyze_20261211 with the unit conversions of step 2b, as in build_counts_20261214.py
    _, _, _, A, PATHS = load("analyze_step2b_20261213").run_outcomes(None, "si")
SPEC = json.load(open(Path("endpoint_refit") / "design_specs_20261214.json", encoding="utf-8"))


def key_of(sid, settings):
    fs = [f for f in (SPEC.get(sid) or {}).get("factors", [])]
    if sid == "M005":
        m = re.search(r"=\s*((?:[-+\d.]+,\s*){4}[-+\d.]+)", settings)
        return tuple(float(x) for x in m.group(1).split(","))
    if fs:
        out = []
        for f in fs:
            m = re.search(f["regex"], settings)
            assert m, (sid, f["name"], settings)
            out.append(float(m.group(1).replace(",", ".")))
        return tuple(out)
    return re.sub(r"\s+", " ", settings).strip().lower()


def state(o):
    """yes / tied / no of Table S13: tied when several conditions share the highest parent removal and one of them has the
    highest TOC or COD removal, with some removal given up on average."""
    if o["carbon_given_up_pp"] == 0:
        return "yes"
    return "tied" if o["same_choice"] else "no"


def main():
    prim = [r for r in csv.DictReader(open(T / "endpoint_swap_step1_2a_2b_combined_outcomes_20261214.csv", encoding="utf-8"))
            if r["role"] == "primary"]
    recs = {}
    for p in [*(W / "records").glob("*.json"), *(q for q, _ in PATHS)]:
        recs[p.stem] = json.load(open(p, encoding="utf-8"))
    rows = []
    for r in prim:
        sid = r["id"]
        s, conds, _ = next(x for x in A.sets_from(recs[sid]) if x[0].get("set_label") == r["set"])
        raw = {c["label"]: c for c in s["conditions"]}
        assert len(raw) == len(s["conditions"]), sid
        o = A.outcome(conds)
        assert abs(o["carbon_given_up_pp"] - float(r["carbon_given_up_pp"])) < 1e-9 and str(o["same_choice"]) == r["same_choice"], sid
        groups = {}
        for c in conds:
            groups.setdefault(key_of(sid, raw[c["label"]]["settings"]), []).append(c)
        rep = [g for g in groups.values() if len(g) > 1]
        if not rep:
            continue
        ss = {"p": 0.0, "q": 0.0}
        df = 0
        for g in rep:
            df += len(g) - 1
            for k in ss:
                m = sum(c[k] for c in g) / len(g)
                ss[k] += sum((c[k] - m) ** 2 for c in g)
        sdq, sdp = (ss["q"] / df) ** 0.5, (ss["p"] / df) ** 0.5
        avg = [{"label": g[0]["label"] + (f" (mean of {len(g)})" if len(g) > 1 else ""), "p": sum(c["p"] for c in g) / len(g),
                "q": sum(c["q"] for c in g) / len(g), "pkind": g[0]["pkind"], "est": False} for g in groups.values()]
        a = A.outcome(avg)
        gap, gap_a = o["carbon_given_up_pp"], a["carbon_given_up_pp"]
        top = {c["label"] for c in conds if c["p"] == max(x["p"] for x in conds)}
        topq = {c["label"] for c in conds if c["q"] == max(x["q"] for x in conds)}
        inrep = {c["label"] for g in rep for c in g}
        rows.append({
            "id": sid, "n": len(conds), "replicate_groups": len(rep), "replicate_runs": sum(map(len, rep)), "df": df,
            "parent_best_is_replicate": bool(top & inrep), "carbon_best_is_replicate": bool(topq & inrep),
            "sd_parent": round(sdp, 3), "sd_carbon_pp": round(sdq, 3), "state": state(o), "given_up_pp": gap,
            "state_averaged": state(a), "given_up_averaged_pp": gap_a, "parent_best_averaged": a["parent_best"],
            "carbon_best_averaged": a["carbon_best"], "same_choice_changed": state(o) != state(a),
            "gap_over_sd": round(gap / sdq, 2) if sdq else "", "gap_averaged_over_sd": round(gap_a / sdq, 2) if sdq else "",
            "gap_gt_2sd": gap > 2 * sdq, "gap_gt_2.8sd": gap > 2.8 * sdq,
            "gap_averaged_gt_2sd": gap_a > 2 * sdq, "gap_averaged_gt_2.8sd": gap_a > 2.8 * sdq})
    rows.sort(key=lambda x: (-x["n"], x["id"]))
    with open(T / "endpoint_swap_replicates_20261215.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    g = [r for r in rows if r["given_up_pp"] > 0]
    sds = sorted(r["sd_carbon_pp"] for r in rows)
    assert not any(r["same_choice_changed"] for r in rows), "SI Section S10 says the first choice is unchanged in all of them; reword it"
    C = [("sets_with_replicates", len(rows), "analyzed sets with two or more runs at one setting of every design factor"),
         ("first_choice_changed", sum(r["same_choice_changed"] for r in rows),
          "of these, sets whose first choice (yes, tied, no) changes when replicate runs are averaged first"),
         ("with_gap", len(g), "of the sets with replicates, sets giving up some TOC or COD removal"),
         ("gap_gt_2sd", sum(r["gap_gt_2sd"] for r in g), "of these, the removal given up exceeds twice the pooled standard deviation of TOC or COD removal among the replicates"),
         ("gap_gt_rl", sum(r["gap_gt_2.8sd"] for r in g), "of these, it exceeds 2.8 standard deviations (repeatability limit, ISO 5725)"),
         ("sd_factor", 2, "threshold used to describe the removal given up against the replicate scatter (standard deviations)"),
         ("rl_factor", "2.8", "repeatability limit of ISO 5725: 2.8 times the repeatability standard deviation, the difference that two single results exceed in about 5% of cases"),
         ("best_is_replicate", sum(r["parent_best_is_replicate"] or r["carbon_best_is_replicate"] for r in rows),
          "of the sets with replicates, sets in which a replicated setting is first by the parent measure or by TOC or COD removal: "
          + ", ".join(r["id"] for r in rows if r["parent_best_is_replicate"] or r["carbon_best_is_replicate"])),
         ("sd_min", f"{min(sds):.1f}", "smallest pooled replicate standard deviation of TOC or COD removal, percentage points"),
         ("sd_max", f"{max(sds):.1f}", "largest pooled replicate standard deviation of TOC or COD removal, percentage points"),
         ("gap_gt_2sd_min", f"{min(r['given_up_pp'] for r in g if r['gap_gt_2sd']):.1f}", "smallest removal given up among the sets in which it exceeds two standard deviations, percentage points"),
         ("gap_gt_2sd_max", f"{max(r['given_up_pp'] for r in g if r['gap_gt_2sd']):.1f}", "largest removal given up among them, percentage points")]
    with open(T / "endpoint_swap_replicate_counts_20261215.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["name", "value", "definition"])
        w.writerows(C)
    for r in rows:
        print({k: v for k, v in r.items() if k not in ("parent_best_averaged", "carbon_best_averaged")})
    for c in C:
        print(c[:2])


if __name__ == "__main__":
    main()
