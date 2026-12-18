#!/usr/bin/env python3
"""Build data/tables/sample100_coded_20261122.csv from data/field_sample/records/<sid>.json (or an
adjudicated copy in records_final/ when present). Derived checks follow protocols/sample100_scheme_20261122.md
section 6, which mirrors scripts/figures/env_common.py. Run from the project root."""
import csv, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WD = ROOT / "data/field_sample"
FIELDS = ["E0", "A3", "A6", "B1", "C1", "C4", "D1", "D3", "F1", "H1", "H2", "H6", "H7", "H8", "H12"]


def vals(f):
    v = (f or {}).get("value") or []
    return set(v if isinstance(v, list) else [v])


# Rule 3 of SI Section S3 (as CATALYST_ONLY_TOX in scripts/figures/env_common.py): a toxicity test of the catalyst
# alone is not a bioassay of the treated water. Applied to the sample after the blind human check: the reader flagged M055; reading the other sampled studies coded with a bioassay found M099.
CATALYST_ONLY_TOX = {"M055", "M099"}

QUOTED = re.compile(r"(['\"‘“])([^'\"‘’“”]{12,}?)(['\"’”])")


def strip_quotes(s):
    """Drop verbatim passages the reader quoted inside `detail` (text between quote marks, 12+ characters), so the
    shared table carries no wording copied from subscription papers; the local records keep them."""
    return QUOTED.sub("[quote omitted]", s)


def locators(f):
    """Evidence locators only (file label + [pN.K], 'fig' when read from a figure). Quotes stay in the local
    records under working/ because many come from subscription papers and must not be pushed."""
    out = []
    for e in (f or {}).get("evidence") or []:
        out.append(f"{e.get('file', '')}{e.get('locator', '')}" + (" fig" if e.get("figure_read") else ""))
    return "; ".join(out)


def derive(F):
    st = lambda k: (F.get(k) or {}).get("status")
    d = {}
    d["eligible"] = int("eligible" in vals(F.get("E0")))
    d["toc_cod"] = int(bool(vals(F.get("C4")) & {"toc_doc", "cod"}))
    d["products"] = int(bool(vals(F.get("H8")) & {"quantified", "confirmed_standards", "tentative_ms"}))
    d["bioassay"] = int(bool(vals(F.get("H7")) & {"bacteria", "invertebrate", "algae_or_plant", "cell_or_in_vitro"}))
    d["real_water"] = int(bool(vals(F.get("A6")) & {"real_wastewater", "spiked_real_water"}) or "real_water_challenge" in vals(F.get("D3")))
    d["byproducts"] = int(bool(vals(F.get("H1")) & {"halogenated_organic", "bromate", "chlorate_or_perchlorate", "nitrogenous"}) and st("H1") == "reported")
    d["solid"] = int((F.get("H6") or {}).get("value") not in ("not_applicable", ["not_applicable"]))
    d["leaching"] = int(d["solid"] and bool(vals(F.get("H6")) & {"compared_to_limit", "measured_no_limit"}))
    d["six"] = d["toc_cod"] + d["products"] + d["bioassay"] + d["real_water"] + d["byproducts"] + d["leaching"]
    d["none"] = int(d["six"] == 0)
    d["treat"] = int("predicting_treatment_performance" in vals(F.get("F1")))
    for c in ("practical_application", "environmentally_friendly", "safe_or_detoxified"):
        d[f"claim_{c}"] = int(c in vals(F.get("H12")) and st("H12") == "reported")
    d["val_random_or_cv"] = int(bool(vals(F.get("D1")) & {"random_split", "k_fold_cv"}))
    d["val_grouped"] = int("grouped_split" in vals(F.get("D1")))
    d["val_external"] = int("external_dataset" in vals(F.get("D1")))
    d["wet_check_any"] = int(bool(vals(F.get("D3")) - {"none_found"}))
    d["halide_present"] = int(bool(vals(F.get("H2")) & {"chloride", "bromide", "iodide"}))
    return d


def main():
    ids = {r["sid"]: r for r in csv.DictReader(open(WD / "ids.csv", encoding="utf-8"))}
    rep = {r["replaced_sid"]: r for r in csv.DictReader(open(WD / "replacements.csv", encoding="utf-8"))} if (WD / "replacements.csv").exists() else {}
    out = []
    for sid in sorted(ids):
        fp = WD / "records_final" / f"{sid}.json"
        if not fp.exists():
            fp = WD / "records" / f"{sid}.json"
        if not fp.exists():
            continue
        r = json.load(open(fp, encoding="utf-8"))
        F = r["fields"]
        row = {"sid": sid, "UT": ids[sid]["UT"], "DOI": ids[sid]["DOI"], "stratum": ids[sid]["stratum"],
               "role": ids[sid]["role"], "replaces": next((k for k, v in rep.items() if v.get("by_sid") == sid), ""),
               "year": ids[sid]["year"], "journal": ids[sid]["journal"], "title": ids[sid]["title"],
               "text_version": r.get("text_version", ""), "si_missing": ";".join(r.get("si_missing") or []),
               "reader_id": r.get("reader_id", ""), "record": str(fp.relative_to(ROOT))}
        row.update(derive(F))
        if sid in CATALYST_ONLY_TOX:
            assert row["bioassay"] == 1, sid
            row["bioassay"] = 0
            row["six"] -= 1
            row["none"] = int(row["six"] == 0)
        for k in FIELDS:
            f = F.get(k) or {}
            v = f.get("value")
            row[f"{k}_status"] = f.get("status", "")
            row[f"{k}_value"] = ";".join(v) if isinstance(v, list) else (v or "")
            row[f"{k}_detail"] = strip_quotes(f.get("detail") or "")[:300]
            row[f"{k}_locators"] = locators(f)
        out.append(row)
    dst = ROOT / "data/tables/sample100_coded_20261122.csv"
    with open(dst, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    print(f"{len(out)} rows -> {dst.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
