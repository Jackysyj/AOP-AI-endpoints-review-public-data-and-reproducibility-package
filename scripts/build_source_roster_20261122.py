#!/usr/bin/env python3
"""Supporting Information Table S8 for the 2026-11-22 revision: all 89 full-text sources.

Rows: the 66-source layer (data/tables/review_fulltext_scope_20261022.csv) plus the
23 sources added in revision from the literature library. Reference numbers come from
the built manuscript. Writes data/tables/review_source_roster_20261122.csv and
manuscript_sources/si_table_S8_source_roster_20261122.md.
"""
import csv, glob, json, os, re, sys
from pathlib import Path

LIB = Path(os.environ.get("AOP_LITLIB", Path.home() / "research/literature_library"))
works = {r["doi"].lower(): r for r in csv.DictReader(open(LIB / "catalog/works.csv", encoding="utf-8")) if r["doi"]}
wid2doi = {r["work_id"]: d for d, r in works.items()}
si_read = {wid2doi.get(r["work_id"], "") for r in csv.DictReader(open(LIB / "catalog/files.csv", encoding="utf-8"))
           if r["role"] == "si"}  # the library holds an SI file for these works
# 2026-11-25: an SI file read in the November re-read also counts (two sources had SI read there but none in the library)
for f in glob.glob("data/coded_studies/records/*.json"):
    _r = json.load(open(f, encoding="utf-8"))
    if any(x["label"].startswith("si") and x.get("slices_read") for x in _r.get("files_read", [])):
        si_read.add(_r["doi"].lower())
ms = Path("manuscript/critical_review_draft_20261122.md").read_text(encoding="utf-8").split("## References")[1]
refno = {m.group(2).lower().rstrip("."): int(m.group(1))
         for m in re.finditer(r"^(\d+)\. .*https://doi\.org/(\S+?)(?:\s|$)", ms, re.M)}
# roles named by content, no "added" column
ROLE = {"core_application": "AI application to an AOP", "kinetics_context": "Machine learning for reaction kinetics",
        "methodology_comparator": "AI method outside AOPs", "boundary_comparator": "Machine learning in adjacent water treatment"}
CODED_AS_AI = {"10.1038/s44221-026-00634-9"}  # listed as a methodology comparator in the 2026-10 layer, coded among the 53
OWN = {"10.1016/j.jhazmat.2024.134309", "10.1016/j.jhazmat.2026.142422", "10.1016/j.jhazmat.2026.141330",
       "10.1016/j.jhazmat.2026.143594", "10.1038/s41545-026-00610-6", "10.1016/j.envres.2025.122811"}
ADDED = {  # added in revision; role in this review
    "10.1016/j.watres.2026.125990": "AI application to an AOP", "10.1021/acs.est.6c04918": "AI application to an AOP",
    "10.1016/j.watres.2026.127126": "AI application to an AOP", "10.1021/acs.est.6c07546": "AI application to an AOP",
    "10.1016/j.watres.2026.127086": "AI application to an AOP", "10.1016/j.ces.2026.124220": "AI application to an AOP",
    "10.1016/j.jhazmat.2026.142422": "AI application to an AOP", "10.1016/j.jhazmat.2026.141330": "AI application to an AOP",
    "10.1016/j.envres.2025.122811": "AI application to an AOP",
    "10.1038/s41545-026-00610-6": "Validation in water-treatment machine learning",
    "10.1016/j.jhazmat.2026.143594": "Validation in water-treatment machine learning",
    "10.1021/acs.est.6c09347": "Extraction and evidence-synthesis method", "10.66178/aie-0026-0019": "Extraction and evidence-synthesis method",
    "10.1016/j.watres.2026.127116": "Extraction and evidence-synthesis method", "10.3390/make7040152": "Extraction and evidence-synthesis method",
    "10.1017/rsm.2026.10080": "Extraction and evidence-synthesis method", "10.1002/jrsm.1710": "Extraction and evidence-synthesis method",
    "10.1038/s41467-024-45914-8": "Extraction and evidence-synthesis method",
    "10.1016/j.watres.2022.118730": "AOP chemistry and evaluation", "10.1021/acs.est.2c09338": "AOP chemistry and evaluation",
    "10.1021/acs.est.9b07082": "AOP chemistry and evaluation", "10.1021/acs.est.8b00586": "AOP chemistry and evaluation",
    "10.1038/s44221-026-00714-w": "AOP chemistry and evaluation",
}
# main-text references outside the source layer, each read in full in the
# authors' literature library with the paper-reading pipeline (MinerU 4.0.9 + Apple Vision; library readings/*.jsonl)
LIBRARY = {
    "10.1016/j.watres.2024.121148": "AOP chemistry and evaluation",
    "10.3390/catal15030282": "Review of AI in AOPs", "10.1016/j.cej.2025.172413": "Review of AI in AOPs",
    "10.1016/j.jwpe.2025.108760": "Review of AI in AOPs", "10.1016/j.cclet.2024.110526": "Review of AI in AOPs",
    "10.1021/acs.est.6c00957": "Review of AI in AOPs", "10.1016/j.mcat.2026.115889": "Review of AI in AOPs",
    "10.1016/j.dwt.2025.101338": "Review of AI in AOPs", "10.1016/j.psep.2023.10.013": "Review of AI in AOPs",
    "10.1021/acsestwater.6c00078": "Review of AI in AOPs", "10.3390/catal16070596": "Review of AI in AOPs",
    "10.1038/s41565-018-0216-x": "AOP chemistry and evaluation", "10.1016/j.heliyon.2024.e30402": "AOP chemistry and evaluation",
    "10.1021/acs.est.8b05041": "AOP chemistry and evaluation", "10.1016/j.watres.2015.05.020": "AOP chemistry and evaluation",
    "10.1016/j.watres.2014.10.006": "AOP chemistry and evaluation", "10.3390/molecules28114536": "AOP chemistry and evaluation",
    "10.1016/j.watres.2015.06.019": "AOP chemistry and evaluation", "10.1016/j.watres.2020.115725": "AOP chemistry and evaluation",
    "10.1039/d0ew01042a": "AOP chemistry and evaluation", "10.1351/pac200173040627": "AOP chemistry and evaluation",
    "10.1016/j.patter.2023.100804": "Machine-learning practice", "10.1126/sciadv.adk3452": "Machine-learning practice",
    "10.1021/acs.est.3c00026": "Machine-learning practice", "10.1007/978-3-031-04083-2_4": "Machine-learning practice",
    "10.1021/acs.est.4c09611": "Machine-learning practice", "celex:32024l3019": "Regulation",
    # non-AI studies of parent abatement and effect, read in full in the library
    "10.1021/es7023302": "AOP chemistry and evaluation", "10.1021/es8025424": "AOP chemistry and evaluation",
    "10.1021/es1030799": "AOP chemistry and evaluation", "10.1016/j.watres.2015.09.023": "AOP chemistry and evaluation",
    "10.1021/acs.est.9b00570": "AOP chemistry and evaluation", "10.1016/j.watres.2017.10.036": "AOP chemistry and evaluation",
    # oxidant selectivity, read in full in the library
    "10.1021/acs.est.3c05153": "AOP chemistry and evaluation",
    # 12-11: 10.1021/acs.est.1c05862 (imprinted photoelectrode) no longer cited; its paragraph was removed
    # worked example of the endpoint test in AI studies, a field-sample study read in full
    "10.1016/j.eti.2021.101550": "AI application to an AOP",
    # second example of the endpoint test (Fenton and photo-Fenton, textile wastewater), field sample
    "10.1016/j.jenvman.2025.124873": "AI application to an AOP",
    # review whose Table S1 the field search was checked against (Methods; SI Section S6.1)
    "10.1016/j.jenvman.2026.131436": "Review of AI in AOPs",
    # introduction, positive examples and outlook; positioning papers read in full in the library
    "10.1021/acs.est.5c18722": "AOP chemistry and evaluation", "10.1021/acs.est.6c03992": "AOP chemistry and evaluation",
    "10.1021/acs.est.6c09725": "Prediction of transformation products and toxicity",
    "10.1016/j.watres.2026.127124": "Prediction of transformation products and toxicity",
    "10.1021/acs.est.3c04086": "Prediction of transformation products and toxicity",
    "10.1021/acs.est.5c06790": "Prediction of transformation products and toxicity",
}
PIPE = {}  # library readings: pipeline of the full-text readings of each work (show how the 27 were read)
for f in glob.glob(str(LIB / "readings/*.jsonl")):
    for line in open(f, encoding="utf-8"):
        try:
            x = json.loads(line)
        except ValueError:
            continue
        d = (x.get("doi") or wid2doi.get(x.get("work_id"), "") or ("celex:32024l3019" if x.get("work_id") == "w_69bc97fb0c4b091f" else "")).lower()
        if x.get("read_scope") == "full_text" and x.get("check_status") != "needs_reread" and x.get("pipeline"):
            PIPE.setdefault(d, set()).add(x["pipeline"])
# every library source has a full-text reading made with the paper-reading pipeline (version 2 until 12-05, later 5)
assert all(PIPE.get(d) for d in LIBRARY), [d for d in LIBRARY if not PIPE.get(d)]
m90 = re.search(r"^(\d+)\. .*Directive \(EU\) 2024/3019", ms, re.M)
refno["celex:32024l3019"] = int(m90.group(1))
rows = []
sys.path.insert(0, "scripts")
from lib.retracted_20261215 import is_retracted  # noqa: E402  (the retracted study is no longer a source)
# 2026-12-14: the October table wrote this ChemRxiv DOI with ".v2"; the registered form is "/v2"
# (Crossref; the old form does not resolve). The October table is left as delivered.
DOI_FIX = {"10.26434/chemrxiv.15001674.v2": "10.26434/chemrxiv.15001674/v2"}
for r in csv.DictReader(open("data/tables/review_fulltext_scope_20261022.csv", encoding="utf-8")):
    r = {**r, "doi": DOI_FIX.get(r["doi"].lower().strip(), r["doi"])}
    d = r["doi"].lower().strip()
    if is_retracted(d):
        continue
    si = "yes" if (d in si_read or r["registered_si_available"] == "yes") else "no"
    rows.append({"doi": r["doi"], "title": r["title"], "role": "AI application to an AOP" if d in CODED_AS_AI else ROLE.get(r["review_layer"], r["review_layer"]),
                 "source_layer": "original (October 2026)", "own_work": "yes" if d in OWN else "",
                 "reference_no": refno.get(d, ""), "main_text": "read in full", "si": si})
for d, role in ADDED.items():
    w = works.get(d, {})
    title = w.get("title") or ("Large language models for environmental research: systematic literature screening, relational "
                               "knowledge mining, and quantitative data extraction" if d == "10.66178/aie-0026-0019" else "")
    rows.append({"doi": d, "title": title, "role": role, "source_layer": "added in revision (November 2026)",
                 "own_work": "yes" if d in OWN else "", "reference_no": refno.get(d, ""), "main_text": "read in full",
                 "si": "yes" if d in si_read else "no"})
for d, role in LIBRARY.items():
    w = works.get(d, {})
    title = w.get("title") or ("Directive (EU) 2024/3019 concerning urban wastewater treatment (recast)" if d.startswith("celex") else "")
    rows.append({"doi": "CELEX 32024L3019" if d.startswith("celex") else d, "title": title, "role": role,
                 "source_layer": "cited, read in the literature library", "own_work": "yes" if d in OWN else "",
                 "reference_no": refno.get(d, ""),
                 "main_text": f"read in full (library, {', '.join(sorted(PIPE[d]))}: MinerU 4.0.9, Apple Vision)",
                 "si": "yes" if d in si_read else "no"})
assert all(r["reference_no"] for r in rows if r["source_layer"].startswith("cited")), "a library source is not cited"
assert set(refno) <= {r["doi"].lower() for r in rows} | {"celex:32024l3019"}, set(refno) - {r["doi"].lower() for r in rows}
rows.sort(key=lambda x: (x["reference_no"] == "", x["reference_no"] or 0, x["doi"]))
cols = ["doi", "title", "role", "source_layer", "own_work", "reference_no", "main_text", "si"]
with open("data/tables/review_source_roster_20261122.csv", "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=cols); w.writeheader(); w.writerows(rows)
cited = sum(1 for r in rows if r["reference_no"])
md = ["### Table S8. Full-text sources read for this review", "",
      f"All {len(rows)} sources were read in full; {cited} are cited in the main text (reference number given). "
      "Roles describe how a source is used in this review. Sources by the authors' group are marked.", "",
      "| Ref. | DOI | Title | Role in this review | Authors' group | SI available |", "| --- | --- | --- | --- | --- | --- |"]
for r in rows:
    md.append(f"| {r['reference_no']} | {r['doi']} | {r['title']} | {r['role']} | {r['own_work']} | {r['si']} |")
Path("manuscript_sources/si_table_S8_source_roster_20261122.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print(len(rows), "sources;", cited, "cited;", sum(r["own_work"] == "yes" for r in rows), "own;",
      sum(r["si"] == "yes" for r in rows), "with SI available")
