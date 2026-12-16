# -*- coding: utf-8 -*-
"""Every file read for the review: DOI, role, SHA-256, converter and version, and the record layers that read it.
The page and block locators of the records refer to the conversion of the file with the listed hash. Hashes come from the
reading records (files_read), from the converter's own manifest, or from the file itself; the catalog of the literature
library gives the files of the other sources of the roster. Standard library only; run on the reading computer, where the converted files
are, from the project root: python3.11 scripts/release/build_files_read_20261216.py"""
import csv
import glob
import hashlib
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

CACHE = Path.home() / ".cache/paper-reading"
LIB = Path(os.environ.get("AOP_LITLIB", Path.home() / "research/literature_library"))
OUT = Path("data/tables/files_read_20261216.csv")
rows = lambda p, d=",": list(csv.DictReader(open(p, encoding="utf-8-sig"), delimiter=d))
doi = lambda s: re.sub(r"^https?://(dx\.)?doi\.org/", "", (s or "").strip().lower())
manifests, by_origin = {}, {}
for p in glob.glob(str(CACHE / "*/*/manifest.json")):
    m = json.load(open(p, encoding="utf-8"))
    manifests[m["sha256"]] = m
    for o in m.get("origins", []):
        by_origin[o] = m["sha256"]


def sha_of(path):
    m = re.search(r"([0-9a-f]{64})", path or "")
    if m:
        return m.group(1)
    if path and os.path.isfile(path):
        return hashlib.sha256(open(path, "rb").read()).hexdigest()
    return by_origin.get(path, "")


LAYERS = [("coding", "data/coded_studies/records"), ("coding", "data/coded_studies/records_si"),
          ("environmental coding", "data/coded_studies/env_records"), ("environmental coding", "data/coded_studies/env_records_si"),
          ("field sample", "data/field_sample/records"), ("field sample", "data/field_sample/records_r2"),
          ("endpoint comparison", "data/endpoint_comparison/records"), ("endpoint comparison", "data/endpoint_comparison/step2/records"),
          ("endpoint comparison", "data/endpoint_comparison/step2b/records"), ("endpoint comparison", "data/endpoint_comparison/step2b/records_2a_si"),
          ("uncertain records", "data/uncertain_records/b4_records")]
pilot_doi = {r["paper_id"]: doi(r["doi"]) for r in rows("data/tables/pms531_pilot30_20261122.csv")}
sys.path.insert(0, "scripts")
from lib.retracted_20261215 import is_retracted  # noqa: E402

got, problems = defaultdict(lambda: {"layers": set(), "labels": set()}), []


def add(d, label, sha, layer):
    if is_retracted(d):
        return
    if not d or not sha:
        problems.append((layer, d, label, sha)); return
    got[(d, sha)]["layers"].add(layer); got[(d, sha)]["labels"].add("main" if str(label).lower().startswith("main") else "si")


dirs = Counter()
UT = {r["aid"]: r["UT"].lower() for r in rows("data/endpoint_comparison/step2/frame.csv")}   # a record without a DOI goes by its accession number
for layer, folder in LAYERS:
    for p in sorted(Path(folder).glob("*.json")):
        rec = json.loads(p.read_text(encoding="utf-8")); dirs[folder] += 1
        for f in rec.get("files_read", []):
            add(doi(rec.get("doi")) or UT.get(rec.get("id"), ""), f.get("label", ""), f.get("sha256") or sha_of(f.get("path", "")), layer)
sample_doi = {r["doi"].lower() for r in rows("data/tables/fulltext_list_20261215.csv")}
keep = {p["paper_id"] for p in rows("data/tables/pms531_pilot30_20261122_coded.csv")}
for line in open("data/pilot/main_pdfs.tsv", encoding="utf-8"):
    pid, path = line.rstrip("\n").split("\t")[:2]
    if pid in keep:
        add(pilot_doi.get(pid, ""), "main", sha_of(path), "pilot")
works = {r["work_id"]: doi(r["doi"]) or ("celex 32024l3019" if "2024/3019" in r["title"] else "") for r in rows(LIB / "catalog/works.csv")}
# the catalog lists this file under the DOI of the journal version; the file read and cited is the preprint, version 2
works["w_0d2479166f496228"] = "10.26434/chemrxiv.15001674/v2"
roster = {doi(r["doi"]) for r in rows("data/tables/review_source_roster_20261122.csv")}
lib = defaultdict(list)
for r in rows(LIB / "catalog/files.csv"):
    if works.get(r["work_id"]) in roster and r["sha256"] in manifests:
        lib[works[r["work_id"]]].append(r)
for d in sorted(roster - {k[0] for k in got}):
    for r in lib[d]:
        add(d, "main" if r["role"].startswith("main") else "si", r["sha256"], "cited source")
out = []
for (d, s), v in got.items():
    m = manifests.get(s, {})
    out.append(dict(doi=d, role="main" if "main" in v["labels"] else "si", sha256=s, file_type=m.get("parse_suffix", ""),
                    converter="MinerU " + (m.get("producer") or {}).get("version", "") if m else "", pipeline=m.get("pipeline", ""), read_for="; ".join(sorted(v["layers"]))))
out.sort(key=lambda r: (r["doi"], r["role"], r["sha256"]))
if __name__ == "__main__":
    print(dirs); print("files", len(out), "dois", len({r["doi"] for r in out}), Counter(r["read_for"] for r in out).most_common(12))
    print("problems", len(problems), problems[:12]); print("no manifest", sum(not r["pipeline"] for r in out), Counter(r["pipeline"] for r in out), Counter(r["converter"] for r in out))
    have = {r["doi"] for r in out if r["role"] == "main"}
    print("full texts without a main file:", sorted(sample_doi - have - {""})[:20], len(sample_doi - have - {""}))
    print("roster without a file:", len(roster - have), sorted(roster - have)[:40])
    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
