"""Compare first (r1) and second (r2) reader codes cell by cell for the pilot.
Cells always compared (5): own_experiments, toc_reporting, toc_metric_types, n_paired_units, has_choice_set.
Cells compared when either reader found a choice set (3): choice-set factors, top_agree values, rank_agree values.
Writes data/pilot/second_reader_compare.json and prints a table."""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
W = f"{ROOT}/data/pilot"
sel = json.load(open(f"{W}/second_reader_selection.json"))
papers = sel["choice_set_papers"] + sel["random5_seed20261123"] + sel.get("extra_posthoc", [])


def cells(j):
    cs = [g for g in j.get("groups", []) if g.get("is_choice_set")]
    base = {
        "own_experiments": j["own_experiments"],
        "toc_reporting": j["toc_reporting"],
        "toc_metric_types": "+".join(sorted(j.get("toc_metric_types") or [])),
        "n_paired_units": len(j.get("paired_units", [])),
        "has_choice_set": j["has_choice_set"],
    }
    cset = {
        "choice_set_factors": "|".join(sorted("+".join(sorted(g["varies"])) for g in cs)) or "NA",
        "top_agree": "|".join(sorted(str(g["top_agree"]) for g in cs)) or "NA",
        "rank_agree": "|".join(sorted(str(g["rank_agree"]) for g in cs)) or "NA",
    }
    return base, cset


out = {}
for p in papers:
    f1, f2 = f"{W}/r1/{p}.json", f"{W}/r2/{p}.json"
    if not os.path.exists(f2):
        print(p, "r2 missing")
        continue
    b1, c1 = cells(json.load(open(f1)))
    b2, c2 = cells(json.load(open(f2)))
    diff = {k: (b1[k], b2[k]) for k in b1 if b1[k] != b2[k]}
    n_tot, n_ok = len(b1), len(b1) - len(diff)
    if b1["has_choice_set"] == "yes" or b2["has_choice_set"] == "yes":
        d2 = {k: (c1[k], c2[k]) for k in c1 if c1[k] != c2[k]}
        n_tot += len(c1)
        n_ok += len(c1) - len(d2)
        diff.update(d2)
    out[p] = {"agree": n_ok, "total": n_tot, "disagreements": diff}
    print(p, f"{n_ok}/{n_tot}", diff if diff else "")
tot = sum(v["total"] for v in out.values())
ok = sum(v["agree"] for v in out.values())
print("all cells:", ok, "/", tot)
json.dump(out, open(f"{W}/second_reader_compare.json", "w"), indent=1, ensure_ascii=False)
