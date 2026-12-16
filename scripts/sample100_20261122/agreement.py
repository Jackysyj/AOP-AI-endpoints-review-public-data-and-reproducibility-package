#!/usr/bin/env python3
"""Inter-reader agreement for the re-read studies (scheme section 7): first-reader records (records/) against
independent second readers (records_r2/), before adjudication. Items are the derived per-study indicators of
aggregate.derive plus B1 (data source, exact value set). Writes data/tables/sample100_agreement_20261122.csv and
data/field_sample/disagreements.csv. Run from the project root."""
import csv, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WD = ROOT / "data/field_sample"
sys.path.insert(0, str(Path(__file__).parent))
from aggregate import derive, vals  # noqa: E402

ITEMS = ["eligible", "toc_cod", "products", "bioassay", "real_water", "byproducts", "leaching", "none", "treat",
         "claim_practical_application", "claim_environmentally_friendly", "claim_safe_or_detoxified",
         "val_random_or_cv", "val_grouped", "val_external", "wet_check_any", "halide_present", "B1"]


def kappa(pairs):
    n = len(pairs)
    if not n:
        return float("nan")
    po = sum(a == b for a, b in pairs) / n
    cats = sorted({x for p in pairs for x in p}, key=str)
    pe = sum((sum(a == c for a, _ in pairs) / n) * (sum(b == c for _, b in pairs) / n) for c in cats)
    return None if pe == 1 else (po - pe) / (1 - pe)  # one category in both readings: kappa undefined


def load(d, s):
    r = json.load(open(WD / d / f"{s}.json", encoding="utf-8"))["fields"]
    out = derive(r)
    out["B1"] = ";".join(sorted(vals(r.get("B1"))))
    return out


sids = sorted(p.stem for p in (WD / "records_r2").glob("*.json") if (WD / "records" / p.name).exists())
pairs = {i: [] for i in ITEMS}
dis = []
for s in sids:
    a, b = load("records", s), load("records_r2", s)
    for i in ITEMS:
        pairs[i].append((a[i], b[i]))
        if a[i] != b[i]:
            dis.append({"sid": s, "item": i, "reader_a": a[i], "reader_b": b[i]})
rows = []
for i in ITEMS:
    p = pairs[i]
    rows.append({"item": i, "n": len(p), "agree": sum(x == y for x, y in p),
                 "pct_agree": round(100 * sum(x == y for x, y in p) / len(p), 1) if p else "",
                 "kappa": ("undefined" if kappa(p) is None else round(kappa(p), 2)) if p else "",
                 "prevalence_a": sum(1 for x, _ in p if x in (1, "1")) if i != "B1" else ""})
with open(ROOT / "data/tables/sample100_agreement_20261122.csv", "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
with open(WD / "disagreements.csv", "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["sid", "item", "reader_a", "reader_b"]); w.writeheader(); w.writerows(dis)
print(f"{len(sids)} studies re-read")
for r in rows:
    print(f"{r['item']:32s} {r['agree']}/{r['n']}  {r['pct_agree']}%  kappa {r['kappa']}")
print(len(dis), "disagreements -> data/field_sample/disagreements.csv")
