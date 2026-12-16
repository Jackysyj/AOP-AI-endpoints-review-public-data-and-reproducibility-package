"""Aggregate pilot reader codes into the coded tables (no quotes) and the gate numbers.
Input: data/pilot/final/<PID>.json (adjudicated codes; falls back to r1/<PID>.json).
Output: data/tables/pms531_pilot30_20261122_coded.csv (one row per paper),
        data/tables/pms531_pilot30_20261122_units.csv (one row per paired unit),
        printed gate counts with Wilson 95% CI."""
import csv, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, f"{ROOT}/scripts/figures")
from ci import wilson  # noqa: E402

W = f"{ROOT}/data/pilot"

# analysis set = 30 main draws with P064 (conversion failed twice, incl. --force) replaced by reserve 1, P269
_rows = {r["paper_id"]: r for r in csv.DictReader(open(f"{ROOT}/data/tables/pms531_pilot30_20261122.csv"))}
sample = [_rows[p] for p in open(f"{W}/analysis_set.txt").read().split()]
second = {}
if os.path.exists(f"{W}/second_reader_compare.json"):
    second = json.load(open(f"{W}/second_reader_compare.json"))


def load(pid):
    for d in ("final", "r1"):
        p = f"{W}/{d}/{pid}.json"
        if os.path.exists(p):
            return json.load(open(p)), d
    return None, None


def num(x):
    return "" if x is None else x


papers, units = [], []
for s in sample:
    pid = s["paper_id"]
    j, src = load(pid)
    if j is None:
        print("MISSING", pid)
        continue
    cs = [g for g in j.get("groups", []) if g.get("is_choice_set")]
    design_cs = [g for g in cs if set(g.get("varies", [])) - {"system_control"}]
    strict_cs = [g for g in cs if set(g.get("varies", [])) - {"system_control", "water_matrix"}]
    papers.append({
        "paper_id": pid, "doi": s["doi"], "draw_order": s["draw_order"], "role": s["role"],
        "own_experiments": j["own_experiments"],
        "has_degradation_experiment": j.get("has_degradation_experiment", ""),
        "toc_reporting": j["toc_reporting"],
        "toc_metric_types": ";".join(j.get("toc_metric_types") or []),
        "toc_locators": ";".join(sorted({t["locator"] for t in j.get("toc_results", []) if t.get("locator")})),
        "n_paired_units": len(j.get("paired_units", [])),
        "has_choice_set": j["has_choice_set"],
        "n_choice_sets": len(cs),
        "choice_set_factors": "|".join("+".join(g["varies"]) for g in cs),
        "top_agree": "|".join(f'{g["group_id"]}:{g["top_agree"]}' for g in cs),
        "rank_agree": "|".join(f'{g["group_id"]}:{g["rank_agree"]}' for g in cs),
        "has_design_choice_set_excl_control": "yes" if design_cs else "no",
        "has_choice_set_excl_control_and_matrix": "yes" if strict_cs else "no",
        "any_top_change": ("yes" if any(g["top_agree"] == "no" for g in cs) else "no") if cs else "",
        "n_slices": j.get("n_slices"),
        "codes_from": src,
        "second_reader": "yes" if pid in second else "no",
        "second_reader_cells_agree": second.get(pid, {}).get("agree", ""),
        "second_reader_cells_total": second.get(pid, {}).get("total", ""),
        "adjudicated": "yes" if j.get("adjudication") else "no",
    })
    for u in j.get("paired_units", []):
        units.append({
            "paper_id": pid, "unit_id": u["unit_id"], "label": u["label"], "pollutant": u["pollutant"],
            "parent_metric": u["parent_metric"], "parent_value": num(u["parent_value"]), "parent_unit": num(u.get("parent_unit")),
            "parent_time_min": num(u["parent_time_min"]), "parent_source": u["parent_source"], "parent_locator": u["parent_locator"],
            "toc_metric": u["toc_metric"], "toc_value_pct": num(u["toc_value_pct"]), "toc_time_min": num(u["toc_time_min"]),
            "toc_source": u["toc_source"], "toc_locator": u["toc_locator"],
            "choice_sets": ";".join(g["group_id"] for g in j.get("groups", []) if g.get("is_choice_set") and u["unit_id"] in g["units"]),
        })

for path, rows in ((f"{ROOT}/data/tables/pms531_pilot30_20261122_coded.csv", papers),
                   (f"{ROOT}/data/tables/pms531_pilot30_20261122_units.csv", units)):
    with open(path, "w", newline="") as o:
        w = csv.DictWriter(o, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

n = len(papers)
k = sum(p["has_choice_set"] == "yes" for p in papers)
k2 = sum(p["has_design_choice_set_excl_control"] == "yes" for p in papers)
k3 = sum(p["has_choice_set_excl_control_and_matrix"] == "yes" for p in papers)
toc_any = sum(p["toc_reporting"] != "none" for p in papers)
toc_strict = sum("TOC" in p["toc_metric_types"].split(";") for p in papers)
deg = sum(p["has_degradation_experiment"] == "yes" for p in papers)
ch = sum(p["any_top_change"] == "yes" for p in papers)
own = sum(p["own_experiments"] == "yes" for p in papers)


def fmt(k, n):
    lo, hi = wilson(k, n)
    return f"{k}/{n} = {100*k/n:.1f}% (Wilson 95% CI {100*lo:.1f}-{100*hi:.1f}%)"


print("papers coded:", n, " own experiments:", own, " with a degradation experiment:", deg)
print("choice set (protocol definition):", fmt(k, n), " gate >=4 ->", "EXPAND" if k >= 4 else "DO NOT EXPAND")
print("choice set excl. control-only sets:", fmt(k2, n))
print("choice set excl. control and water-matrix sets:", fmt(k3, n))
print("sensitivity, P269 counted:", fmt(k + 1, n))
print("any TOC/DOC/COD reported:", fmt(toc_any, n), " strict TOC:", fmt(toc_strict, n), " JHM: 311/531 = 58.6%")
print("toc_reporting:", {c: sum(p["toc_reporting"] == c for p in papers) for c in ("none", "single_condition", "two_or_more_conditions")})
print("papers with >=1 paired unit:", sum(p["n_paired_units"] > 0 for p in papers))
print("papers with a top-choice change (among choice-set papers):", ch, "/", k)
