"""Draw the pilot sample: 30 main + 10 reserve papers from the 531 PMS studies (P001-P531).
Rules are frozen in protocols/pms531_pilot30_protocol_20261122.md (committed before this draw).
Input: manuscript_sources/pms531_folder_map.csv (paper_id, doi, list_year, title, folder).
Output: data/tables/pms531_pilot30_20261122.csv."""
import csv
import random

SEED = 20261122
rows = list(csv.DictReader(open("manuscript_sources/pms531_folder_map.csv", encoding="utf-8")))
assert len(rows) == 531
by_id = {r["paper_id"]: r for r in rows}
ids = sorted(by_id)
drawn = random.Random(SEED).sample(ids, 40)
with open("data/tables/pms531_pilot30_20261122.csv", "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["draw_order", "role", "paper_id", "doi", "list_year", "title", "folder"])
    for i, pid in enumerate(drawn, 1):
        r = by_id[pid]
        w.writerow([i, "main" if i <= 30 else "reserve", pid, r["doi"], r["list_year"], r["title"], r["folder"]])
print("main", sorted(drawn[:30]))
print("reserve in order", drawn[30:])
