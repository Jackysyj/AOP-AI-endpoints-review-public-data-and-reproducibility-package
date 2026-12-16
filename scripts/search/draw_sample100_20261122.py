"""Stratified random sample of 100 (+30 reserves) from the 688 eligible, not-yet-coded WoS studies.
Protocol: protocols/sample100_protocol_20261122.md (written before the draw). Run from the project root."""
import csv
from collections import defaultdict
import numpy as np

R = [r for r in csv.DictReader(open("data/tables/wos_screening_20261122.csv", encoding="utf-8"))
     if r["decision"] == "include" and r["known_coded53"] == "no"]
assert len(R) == 688, len(R)


def yg(y):
    y = int(y)
    return "a_<=2021" if y <= 2021 else ("b_2022-2024" if y <= 2024 else "c_2025-2027")


def fam(s):
    f = {x.strip() for x in s.split(";")}
    return "persulfate" if "persulfate" in f else ("photocatalysis" if "photocatalysis" in f else "other")


strata = defaultdict(list)
for r in R:
    strata[(yg(r["year"]), fam(r["aop_family"]))].append(r)
keys = sorted(strata)


def alloc(total):
    q = {k: total * len(strata[k]) / len(R) for k in keys}
    n = {k: int(q[k]) for k in keys}
    for k in sorted(keys, key=lambda k: -(q[k] - n[k]))[: total - sum(n.values())]:
        n[k] += 1
    return n


main, res = alloc(100), alloc(30)
rng = np.random.default_rng(20261122)
out = []
for k in keys:
    pool = sorted(strata[k], key=lambda r: r["UT"])
    order = rng.permutation(len(pool))
    for rank, idx in enumerate(order[: main[k] + res[k]]):
        r = pool[idx]
        out.append({"stratum": f"{k[0]}|{k[1]}", "role": "main" if rank < main[k] else "reserve",
                    "order_in_stratum": rank + 1, "UT": r["UT"], "DOI": r["DOI"], "year": r["year"],
                    "journal": r["journal"], "title": r["title"], "aop_family": r["aop_family"]})
    print(f"{k}: frame {len(pool)}, main {main[k]}, reserve {res[k]}")
with open("data/tables/sample100_20261122.csv", "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
print("main", sum(o["role"] == "main" for o in out), "reserve", sum(o["role"] == "reserve" for o in out))
