#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Counts of the external check of the field search (token prefix "rec"), for the main text and SI Section S6.1.

the studies tabulated in Table S1 of Farooq 2026 (J. Environ. Manage. 420, 131436; 10.1016/j.jenvman.2026.131436) are
matched by DOI to the 3,908 records of the rerun Web of Science search; SI Section S6.1 gives how many were retrieved
and the main wording of those that were not, and one clause of the main-text Methods gives the retrieved count.

Reads (all tracked in git):
  data/human_second_reader/farooq_recall_20261214/farooq_table_s1_20261214.csv     the 86 studies of Farooq Table S1, as read in
      full from the SI file with the paper-reading pipeline (two independent readings gave the same 86 DOIs); doi_used
      replaces one printed DOI that resolves to another paper (Crossref) by the DOI found for the cited title
  data/tables/wos_screening_20261122.csv                               the 3,908 records and their screening decisions
  data/human_second_reader/farooq_recall_20261214/farooq_not_retrieved_20261214.csv the studies not among the records: online
      publication date, whether an abstract was found (OpenAlex or Semantic Scholar), which blocks of the query have no
      term in the title and abstract (scripts/checks/farooq_recall_20261214/emulate2.py), and the process wording
Writes:
  data/tables/search_recall_counts_20261214.csv   name,value,definition
  data/tables/search_recall_match_20261214.csv    one row per study of Farooq Table S1, with the match
Run from the project root (build_all_20261202.sh).
"""
import collections
import csv
import datetime
import re
from pathlib import Path

D = Path("data/human_second_reader/farooq_recall_20261214")
S1, MISSED = D / "farooq_table_s1_20261214.csv", D / "farooq_not_retrieved_20261214.csv"
WOS = Path("data/tables/wos_screening_20261122.csv")
OUT = Path("data/tables/search_recall_counts_20261214.csv")
MATCH = Path("data/tables/search_recall_match_20261214.csv")
SEARCH_DAY = datetime.date(2026, 11, 22)  # day the field search was run (SI Section S6.1)
FAROOQ = "10.1016/j.jenvman.2026.131436"


def nd(d):
    d = (d or "").strip().lower()
    return re.sub(r"^https?://(dx\.)?doi\.org/", "", d).rstrip(".").strip()


s1 = list(csv.DictReader(open(S1, encoding="utf-8")))
wos = list(csv.DictReader(open(WOS, encoding="utf-8-sig")))
missed_rows = {nd(r["doi"]): r for r in csv.DictReader(open(MISSED, encoding="utf-8"))}
bydoi = {nd(r["DOI"]): r for r in wos if r["DOI"]}
assert len(s1) == len({nd(r["doi_used"]) for r in s1}), "duplicate DOI in Table S1"

rows, dec = [], collections.Counter()
for r in s1:
    d = nd(r["doi_used"])
    w = bydoi.get(d)
    k = w["decision"] if w else "not_retrieved"
    dec[k] += 1
    rows.append({"n": r["n"], "row_label": r["row_label"], "doi": d, "doi_printed": nd(r["doi_printed"]),
                 "decision": k, "wos_year": w["year"] if w else "", "wos_journal": w["journal"] if w else ""})
missed = [x["doi"] for x in rows if x["decision"] == "not_retrieved"]
assert set(missed) == set(missed_rows), (set(missed) ^ set(missed_rows))
assert dec["exclude"] == 0, dec

pub = [datetime.date.fromisoformat(missed_rows[d]["published"]) for d in missed]
assert all(p < SEARCH_DAY for p in pub), "a missed study went online after the search"
has_abs = [d for d in missed if missed_rows[d]["abstract_available"] == "True"]
title_only = [d for d in missed if missed_rows[d]["abstract_available"] != "True"]
absent = collections.Counter(missed_rows[d]["blocks_absent_in_title_and_abstract"] for d in has_abs)
assert set(absent) <= {"A", "B", "C", "none"}, absent  # with an abstract, at most one block is absent
all_three = [d for d in has_abs if missed_rows[d]["blocks_absent_in_title_and_abstract"] == "none"]
assert len(all_three) == 1 and missed_rows[all_three[0]]["journal"] == "Chemosphere"
chem_year = int(missed_rows[all_three[0]]["published"][:4])
# the SI names the two missed Chemosphere studies from that year: this one and the study of ultrasonic degradation
chem_missed = [d for d in missed if missed_rows[d]["journal"] == "Chemosphere" and int(missed_rows[d]["published"][:4]) >= chem_year]
assert len(chem_missed) == 2 and any("ultrasonic" in missed_rows[d]["process_wording"] for d in chem_missed), chem_missed

chem = collections.Counter(int(r["year"]) for r in wos if r["journal"].strip().lower() == "chemosphere")
assert all(chem[y] == 0 for y in range(chem_year, 2028)), chem  # none from the year of that study to the year limit
misprinted = [x for x in rows if x["doi"] != x["doi_printed"]]

V = [
    ("ref_total", len(rows), "studies tabulated in Table S1 of Farooq 2026 (" + FAROOQ + "), read in full from its SI file"),
    ("doi_replaced", len(misprinted), "DOIs printed in Farooq Table S1 that resolve to another paper (Crossref) and were "
                                      "replaced by the DOI found by Crossref title search for the cited title"),
    ("retrieved", len(rows) - len(missed), "Farooq Table S1 studies among the 3,908 records of the rerun search (DOI match)"),
    ("retrieved_eligible", dec["include"], "of the retrieved, screened as eligible"),
    ("retrieved_uncertain", dec["uncertain"], "of the retrieved, screened as uncertain"),
    ("missed", len(missed), "Farooq Table S1 studies not among the records; all published online before 22 November 2026"),
    ("missed_abstract", len(has_abs), "of the missed, abstract found in OpenAlex or Semantic Scholar"),
    ("missed_block_absent", len(has_abs) - len(all_three), "of the missed with an abstract, title and abstract with no "
                                                           "term of one of the three blocks of the query"),
    ("missed_absent_process", absent["A"], "of those, no term of the process block (AOP terms)"),
    ("missed_absent_ai", absent["B"], "of those, no term of the AI block"),
    ("missed_absent_water", absent["C"], "of those, no term of the water block (water, wastewater, aqueous, "
                                         "environmental, pollut*)"),
    ("missed_all_blocks", len(all_three), f"of the missed with an abstract, terms of all three blocks in the title "
                                          f"(published in Chemosphere in {chem_year})"),
    ("missed_title_only", len(title_only), "of the missed, no abstract in either source (title only)"),
    ("chem_2022", chem[2022], "records of the search published in Chemosphere in 2022"),
    ("chem_2023", chem[2023], "records of the search published in Chemosphere in 2023"),
    ("chem_from_2024", sum(chem[y] for y in range(2024, 2028)), "records of the search published in Chemosphere from 2024"),
]
assert sum(v for k, v, _ in V if k in ("missed_absent_process", "missed_absent_ai", "missed_absent_water")) == V[7][1]
with open(OUT, "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["name", "value", "definition"])
    for k, v, d in V:
        w.writerow([k, v, d + f" (scripts/checks/farooq_recall_20261214/build_counts_recall_20261214.py)"])
with open(MATCH, "w", encoding="utf-8", newline="") as fh:
    cols = ["n", "row_label", "doi", "doi_printed", "decision", "wos_year", "wos_journal", "published", "abstract_available",
            "blocks_absent_in_title_and_abstract", "process_wording"]
    w = csv.DictWriter(fh, fieldnames=cols)
    w.writeheader()
    for x in rows:
        m = missed_rows.get(x["doi"], {})
        w.writerow({**x, **{c: m.get(c, "") for c in cols[7:]}})
print("search recall:", {k: v for k, v, _ in V})
