"""Sources a printed number can be traced to: fact sheets, endpoint pairs, the 2026-11-22 re-read records
(rounds 1 and 2) and Claude full-text readings in the literature library. Shared by the numbers registry of the
main text (scripts/build_numbers_registry_20261122.py) and the SI build (scripts/build_si_20261125.py).
Paths are relative to the project root, as in the scripts that import it."""
import json
import os
from pathlib import Path

W = Path("manuscript_sources")

EXTRA = {
    "15755": ("10.1038/s41597-023-02511-6", "[p1.6]"), "47357": ("10.1038/s41597-023-02511-6", "[p1.6]"),
    "98.4": ("10.1515/ijcre-2015-0220", "Table 7 [p10.5], printed as the fraction 0.984 (endpoint_pairs.json)"),
    "150000": ("celex:32024l3019", "Article 8(1) [p24.3], printed as 150 000 p.e."),
    "10000": ("celex:32024l3019", "Article 8(4) [p25.5] and Article 11(2), printed as 10 000 p.e."),
    "80": ("celex:32024l3019", "Annex I Table 3 [p49.7] and Part C 4(d) [p46.15]"),
    "12": ("celex:32024l3019", "Annex I Table 3: 8 substances in category 1 [p49.9] and 4 in category 2 [p49.18]"),
}

# (number, doi): locator, for numbers that EXTRA already traces to another source (the TRIDENT
# figures of Loeffler 2025, checked by the lead run with the paper-reading block command on the library copy)
EXTRA_DOI = {
    ("150000", "10.1021/acs.est.5c06790"): "[p5.9], printed as almost 150 000 experimental data",
    ("6657", "10.1021/acs.est.5c06790"): "[p5.9], printed as 6657 unique chemicals",
    # , checked by the lead run: bromate yield against pH in Co(II)/PMS treatment of pure water
    ("3.3", "10.1016/j.watres.2015.06.019"): "[p4.8], yield of bromate after 30 min less than 3.3% at pH 9.5",
    ("9.5", "10.1016/j.watres.2015.06.019"): "[p4.8], highest pH tested",
    ("5", "10.1016/j.watres.2014.10.006"): "[p4.8], no conversion of chloride to chlorate within 100 min at pH 5 or above",
    ("4", "10.3390/molecules28114536"): "[p5.6], adding PMS lowered the pH from 5.4 to 3.4, that is below 4",
}


def load_facts():
    """Return [(doi, locator, text), ...]."""
    facts = []  # (doi, locator, text)
    for f in sorted(W.glob("factsheet_group*.json")):
        for p in json.load(open(f, encoding="utf-8")):
            for x in p.get("facts", []):
                facts.append((p["doi"], x["locator"], x["quote"] + " || " + x["paraphrase"]))
            for k in ("endpoint", "data_origin", "validation_object", "mechanism_evidence", "note", "reference_standard"):
                v = p.get(k)
                if v:
                    facts.append((p["doi"], k, json.dumps(v, ensure_ascii=False)))
    ep = W / "endpoint_pairs.json"
    if ep.exists():
        d = json.load(open(ep, encoding="utf-8"))
        for x in d.get("pairs", []):
            facts.append((x["doi"], "endpoint_pairs", json.dumps(x, ensure_ascii=False)))
    # 2026-11-22 Claude re-read: records of 64 papers and the counts table replace the October draft as a source
    RD = Path("data/coded_studies/records")
    for f in sorted(RD.glob("*.json")):
        r = json.load(open(f, encoding="utf-8"))
        d = r["doi"].lower()
        for fid, fd in r.get("fields", {}).items():
            txt = " || ".join([json.dumps(fd.get("value"), ensure_ascii=False), fd.get("detail", "")] +
                              [e.get("quote", "") for e in fd.get("evidence") or []])
            facts.append((d, f"re-read {fid}", txt))
        for c in r.get("claim_checks", []):
            txt = " || ".join([json.dumps(c.get("numbers", []), ensure_ascii=False), c.get("concerns", ""), c.get("corrected_wording", ""),
                               c.get("note", "")] + [e.get("quote", "") for e in c.get("evidence") or []])
            facts.append((d, f"re-read claim check {c.get('unit_id')}", txt))
    for f in sorted(Path("data/coded_studies/env_records").glob("*.json")):
        r = json.load(open(f, encoding="utf-8"))
        d = r["doi"].lower()
        for fid, fd in r.get("fields", {}).items():
            txt = " || ".join([json.dumps(fd.get("value"), ensure_ascii=False), fd.get("detail", "")] +
                              [e.get("quote", "") for e in fd.get("evidence") or []])
            facts.append((d, f"re-read round 2 {fid}", txt))
    # Claude full-text readings in the literature library (paper-reading pipeline) for sources added during revision
    LIBR = Path(os.environ.get("AOP_LITLIB", Path.home() / "research/literature_library")) / "readings"
    NODOI = {"w_69bc97fb0c4b091f": "celex:32024l3019"}  # Directive (EU) 2024/3019, cited as [doi:celex:32024l3019]
    for f in sorted(LIBR.glob("*.jsonl")):
        for line in open(f, encoding="utf-8"):
            try:
                r = json.loads(line)
            except ValueError:
                continue
            key = (r.get("doi") or NODOI.get(r.get("work_id", ""), "")).lower()  # sources without a DOI are cited by an alias
            if str(r.get("reader", "")).startswith("claude") and key and str(r.get("pipeline", "")).startswith("paper-reading"):
                facts.append((key, f"library reading {r.get('reading_id', '')}", (r.get("quote") or "") + " || " + (r.get("claim") or "")))
    return facts
