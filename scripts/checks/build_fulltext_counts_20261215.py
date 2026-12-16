# -*- coding: utf-8 -*-
"""(2026-12-15): how many full texts of the search and of the coded studies were examined for this review.
One row per paper, from the record tables of the five batches, without double counting (DOI, search accession number, and title).
Not included: the papers of the PMS pilot (Section S5) and the other sources of Table S1. Standard library only; run on the reading computer, where the
reading records of the endpoint comparison are, from the project root: python3.11 scripts/checks/build_fulltext_counts_20261215.py"""
import csv
import json
import re
from collections import Counter
from pathlib import Path

T, E = Path("data/tables"), Path("data/endpoint_comparison")
rows = lambda p: list(csv.DictReader(open(p, encoding="utf-8")))
doi = lambda s: re.sub(r"^https?://(dx\.)?doi\.org/", "", (s or "").strip().lower())
key = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())

search = {r["UT"]: r for r in rows(T / "wos_screening_20261122.csv")}
by_doi = {doi(r["DOI"]): r["UT"] for r in search.values() if r["DOI"].strip()}
coded = {doi(r["doi"]): r["title"] for r in rows("data/coded_studies/coded_studies.csv")}
out = []
for r in rows(T / "headline_the53_20261214.csv"):                      # the coded studies, without the retracted one
    d = doi(r["doi"])
    out.append(dict(batch="detail", id=r["key"], doi=d, UT=by_doi.get(d, ""), title=coded[d], eligible_on_full_text="yes"))
for batch, f in (("sample", "sample100_coded_20261122.csv"), ("uncertain", "uncertain15_coded_20261207.csv")):
    for r in rows(T / f):
        out.append(dict(batch=batch, id=r["sid"], doi=doi(r["DOI"]), UT=r["UT"], title=r["title"], eligible_on_full_text="yes" if r["eligible"] == "1" else "no"))
frame = {r["aid"]: r for r in rows(E / "step2/frame.csv")}
for batch, d in (("endpoint_open", "step2"), ("endpoint_closed", "step2b")):
    for p in sorted((E / d / "records").glob("*.json")):
        r = frame[json.loads(p.read_text(encoding="utf-8"))["id"]]
        out.append(dict(batch=batch, id=r["aid"], doi=doi(r["DOI"]), UT=r["UT"], title=r["title"], eligible_on_full_text="not judged (eligible on abstract)"))
for f in ("doi", "UT", "title"):
    v = [key(r[f]) for r in out if r[f]]
    assert len(v) == len(set(v)), (f, [x for x, k in Counter(v).items() if k > 1])
assert all(r["UT"] in search for r in out if r["batch"] != "detail")
n = Counter(r["batch"] for r in out)
swap = {r["name"]: r["value"] for r in rows(T / "endpoint_swap_counts_20261214.csv")}
assert (str(n["endpoint_open"]), str(n["endpoint_closed"])) == (swap["frame2_read"], swap["frame2b_read"])
src = "data/tables/fulltext_list_20261215.csv"
counts = [
    ("ft_total", len(out), f"full texts examined, the five batches together without double counting ({src})"),
    ("ft_detail", n["detail"], "coded studies, examined in detail (headline_the53_20261214.csv)"),
    ("ft_sampled", n["sample"] + n["uncertain"], "records drawn for the field estimate, obtained and examined: main sample and uncertain records"),
    ("ft_sample", n["sample"], "main sample, obtained and examined (sample100_coded_20261122.csv)"),
    ("ft_uncertain", n["uncertain"], "uncertain records drawn, obtained and examined (uncertain15_coded_20261207.csv)"),
    ("ft_endpoint", n["endpoint_open"] + n["endpoint_closed"], "further eligible records of the search examined for the endpoint comparison (steps 2a and 2b)"),
    ("ft_endpoint_open", n["endpoint_open"], "of these, open access (data/endpoint_comparison/step2/records)"),
    ("ft_endpoint_closed", n["endpoint_closed"], "of these, not open access (data/endpoint_comparison/step2b/records)"),
    ("ft_eligible", sum(r["eligible_on_full_text"] == "yes" for r in out), "judged eligible on the full text; the endpoint batches were screened on abstracts only"),
    ("ft_outside_search", sum(not r["UT"] for r in out), "coded studies not among the records of the search"),
]
with open(T / "fulltext_list_20261215.csv", "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
with open(T / "fulltext_counts_20261215.csv", "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh); w.writerow(["name", "value", "definition"]); w.writerows(counts)
print({a: b for a, b, _ in counts})
