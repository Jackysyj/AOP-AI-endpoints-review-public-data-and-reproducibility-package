#!/usr/bin/env python3
"""Field estimates for the w2 fields (protocol protocols/2026-12-13_sample_headline_removal_protocol.md, section 7
and sections 11 B, C and 12.1). Reuses scripts/sample100_20261122/estimate.py unchanged (design_estimate, wilson_eff,
bootstrap, N_H and the tenth, uncertain stratum): census of the 46 coded studies among the eligible records plus ten
sampled strata, and the sampled strata alone (frame-only columns). Section 12.1 (after calibration): the main number
uses the new w2 codes for the census as well as for the sample; the census with the old full-read codes is reported
side by side. Bounds: the seven studies not obtained (M002, M016,
M020, M052, M093, U11, U14) taken as eligible and in the domain, all with the outcome or all without it.

Inputs (repo-relative): data/tables/sample100_coded_20261122.csv, data/tables/uncertain15_coded_20261207.csv,
data/field_sample/ids.csv, data/coded_studies/derived_selectivity_saturation_20261210.csv (old headline codes of
the 53), data/coded_studies env codes through env_common (practical-application claim of the census), and this
folder's headline_derived_sample.csv and headline_derived_cal.csv (derive_w2.py).
Second version (2026-12-13, protocol 12.13, asked by a second check after it checked the first): the output-2
total row is renamed to what it counts (no rate constant), one output-2 row is added (headline not a removal percentage,
rate constant and ambiguous included), and one post-hoc sensitivity is added to output 1 (headlines coded ambiguous whose
metric is parent, lumped parent class or color, counted with the same selection rule on the values the reader listed;
computed here from records_<part>_final with headline_rules.headline). The first version is estimate_headline_v1.py.
Outputs (this folder, out/): headline_estimates_20261213_v2.csv (one row per output, version and category),
headline_weights_20261213_v2.csv (every row that enters: id, part, stratum, N_h, n_h, weight, eligibility, domains, outcomes;
columns *_amb for the post-hoc sensitivity),
headline_tocod_pairs_20261213.csv (output 6 pairs, listed only), headline_the53_old_new_20261213.csv (12.1: the 53 studies by old
and new domain, with the old values at or above 90).
Run from the repo root with the project environment: python scripts/headline_removal/estimate_w2.py"""
import csv
import json
import sys
from pathlib import Path

WD = Path(__file__).resolve().parent
ROOT = WD.parents[1]
sys.path.insert(0, str(ROOT / "scripts/sample100_20261122"))
sys.path.insert(0, str(ROOT / "scripts/figures"))
sys.path.insert(0, str(WD))
import estimate as est  # noqa: E402
import headline_rules as R  # noqa: E402
import env_common as ec  # noqa: E402
from ci import wilson  # noqa: E402

est.N_H[est.UNC_STRATUM] = est.UNC_N
OUT = WD / "out"
CONC_CATS = ["mg_per_L_or_more", "ug_per_L", "ng_per_L", "not_single_compound", "not_found", "ambiguous", "not_applicable"]
METRIC_CATS = ["parent", "color", "toc_cod", "rate_constant", "model_score", "cost_or_energy", "compiled_or_simulated",
               "other", "none", "ambiguous"]
AMBK = ("was_amb", "dom_amb", "ge90_amb", "ge95_amb", "ge99_amb", "value_amb")
METRIC5 = {"parent": "parent", "color": "color", "toc_cod": "toc_cod", "rate_constant": "rate_constant"}


def rd(p):
    return list(csv.DictReader(open(ROOT / p, encoding="utf-8")))


def sample_rows():
    der = {r["id"]: r for r in csv.DictReader(open(WD / "headline_derived_sample.csv", encoding="utf-8"))}
    rows = []
    for r in rd("data/tables/sample100_coded_20261122.csv") + rd("data/tables/uncertain15_coded_20261207.csv"):
        e = int(r["eligible"])
        d = der.get(r["sid"])
        assert (d is not None) == bool(e), r["sid"]
        d = d or {}
        g = lambda k: int(d.get(k) or 0)  # noqa: E731
        rows.append({"id": r["sid"], "part": "sample", "stratum": r["stratum"], "eligible": e,
                     "practical": int(r["claim_practical_application"]),
                     "dom": g("in_domain"), "ge90": g("ge90"), "ge95": g("ge95"), "ge99": g("ge99"),
                     "cw": g("from_complete_words"), "metric_cat": d.get("metric_cat", ""), "conc_cat": d.get("conc_cat", ""),
                     "water_syn": g("water_synthetic"), "tocod": g("tocod_same_place"), "value": d.get("value", "")})
    assert len(der) == sum(r["eligible"] for r in rows) == 95, (len(der), sum(r["eligible"] for r in rows))
    amb = amb_codes("sample")
    for r in rows:
        a = amb.get(r["id"])
        if r["eligible"]:
            assert a[5] or (a[0], a[1], a[2], a[3]) == (r["dom"], r["ge90"], r["ge95"], r["ge99"]), r["id"]
        r.update(zip(("dom_amb", "ge90_amb", "ge95_amb", "ge99_amb", "value_amb", "was_amb"), a or (0, 0, 0, 0, "", 0)))
    return rows


def census_rows():
    all53, cen = est.census_rows()
    old = {r["key"]: r for r in rd("data/coded_studies/derived_selectivity_saturation_20261210.csv")}
    new = {r["id"]: r for r in csv.DictReader(open(WD / "headline_derived_cal.csv", encoding="utf-8"))}
    out = []
    for r in sorted(cen, key=lambda x: x["key"]):
        o, n = old[r["key"]], new[r["key"]]
        ov = float(o["headline_value"]) if o["headline_value"] else None
        od = int(o["headline_class"] == "parent_or_color")
        g = lambda k: int(n.get(k) or 0)  # noqa: E731
        out.append({"id": r["key"], "part": "census", "stratum": "census", "eligible": 1,
                    "practical": int(bool(ec.claim(r, "practical_application"))),
                    "old_dom": od, **{f"old_ge{t}": int(od and ov is not None and ov >= t) for t in (90, 95, 99)},
                    "dom": g("in_domain"), "ge90": g("ge90"), "ge95": g("ge95"), "ge99": g("ge99"), "cw": g("from_complete_words"),
                    "metric_cat": n["metric_cat"], "conc_cat": n["conc_cat"], "water_syn": g("water_synthetic"),
                    "tocod": g("tocod_same_place"), "old_value": o["headline_value"], "value": n.get("value", "")})
    assert len(out) == 45  # 46 before (one census study retracted)
    amb = amb_codes("cal")
    for r in out:
        a = amb[r["id"]]
        assert a[5] or (a[0], a[1], a[2], a[3]) == (r["dom"], r["ge90"], r["ge95"], r["ge99"]), r["id"]
        r.update(zip(("dom_amb", "ge90_amb", "ge95_amb", "ge99_amb", "value_amb", "was_amb"), a))
    return all53, out


def amb_codes(part):
    """Post-hoc sensitivity (12.13): for an HR coded ambiguous whose study-level metric is parent, lumped parent class or
    color, apply the same selection rule (headline_rules.headline) to the values the reader listed, as if reported. Other
    records keep their codes. Returns id -> (in domain, ge90, ge95, ge99, value, was ambiguous)."""
    out = {}
    for p in sorted((WD / f"records_{part}_final").glob("*.json")):
        rec = json.load(open(p, encoding="utf-8"))
        hr = rec["fields"]["HR"]
        amb = int(hr.get("status") == "ambiguous" and hr.get("metric") in R.PC)
        if amb:
            rec = json.loads(json.dumps(rec))
            rec["fields"]["HR"]["status"] = "reported"
        h = R.headline(rec)
        out[p.stem] = (h["in_domain"], h["ge90"], h["ge95"], h["ge99"], "" if h["value"] is None else h["value"], amb)
    return out


def missing():
    ids = {r["sid"]: r for r in rd("data/field_sample/ids.csv")}
    m = [(s, ids[s]["stratum"]) for s in est.NOT_OBTAINED]
    return m + [(s, est.UNC_STRATUM) for s in est.NOT_OBTAINED_UNC]


def run(name, version, domain_label, outcome, sample, dom, ykey, cen_dom, cen_y, miss, extra=None):
    """One ratio estimate: dom(r) for sampled rows; census rows as (in domain, outcome) pairs."""
    cy = sum(1 for d, y in zip(cen_dom, cen_y) if d and y)
    ce = sum(cen_dom)
    P, V, E, n_dom, pf, vf, Ef = est.design_estimate(sample, cen_y=cy, cen_e=ce, ykey=ykey, dom=dom)
    lo, hi, neff = est.wilson_eff(P, V, n_dom + ce)
    flo, fhi, _ = est.wilson_eff(pf, vf, n_dom)
    blo, bhi = est.bootstrap(sample, cy, ce, ykey, dom)
    bnd = {}
    for tag, y in (("low", 0), ("high", 1)):
        filled = sample + [{"id": s, "stratum": h, "_fill": 1, ykey: y} for s, h in miss]
        Pb, Vb, _, nb, *_ = est.design_estimate(filled, cen_y=cy, cen_e=ce, ykey=ykey, dom=dom)
        l_, h_, _ = est.wilson_eff(Pb, Vb, nb + ce)
        bnd[tag] = (Pb, l_ if tag == "low" else h_)
    r1 = lambda x: round(100 * x, 1)  # noqa: E731
    row = {"output": name, "version": version, "domain": domain_label, "outcome": outcome,
           "field_pct": r1(P), "ci_low": r1(lo), "ci_high": r1(hi), "boot_low": r1(blo), "boot_high": r1(bhi),
           "bound_low_pct": r1(bnd["low"][0]), "bound_high_pct": r1(bnd["high"][0]),
           "bound_low_ci_low": r1(bnd["low"][1]), "bound_high_ci_high": r1(bnd["high"][1]),
           "domain_size_est": round(E, 1), "n_eff": round(neff, 1), "census_k": cy, "census_n": ce,
           "sample_k": sum(dom(r) * int(r[ykey]) for r in sample), "sample_n": n_dom,
           "sample_only_pct": r1(pf), "sample_only_ci_low": r1(flo), "sample_only_ci_high": r1(fhi),
           "sample_only_domain_size_est": round(Ef, 1)}
    row.update(extra or {})
    return row


def main():
    sample = sample_rows()
    all53, cen = census_rows()
    miss = missing()
    old53 = {r["key"]: r for r in rd("data/coded_studies/derived_selectivity_saturation_20261210.csv")}
    res = []
    fill = lambda f: (lambda r: 1 if r.get("_fill") else f(r))  # noqa: E731
    elig = fill(lambda r: r["eligible"])
    in_dom = fill(lambda r: r["eligible"] * r["dom"])
    in_dom_nocw = fill(lambda r: r["eligible"] * r["dom"] * (1 - r["cw"]))
    # output 1: share at or above 90, 95, 99 among studies whose headline is a parent or color removal
    new53 = {r["id"]: r for r in csv.DictReader(open(WD / "headline_derived_cal.csv", encoding="utf-8"))}
    assert set(new53) == set(old53) and len(new53) == 52  # 53 before 
    v53 = {"old": [float(r["headline_value"]) for r in old53.values() if r["headline_class"] == "parent_or_color"],
           "new": [float(r["value"]) for r in new53.values() if r["in_domain"] == "1"]}

    def the53(ver, t):
        v = v53[ver]
        k = sum(x >= t for x in v)
        lo_, hi_ = wilson(k, len(v))
        return {"the53_codes": ver, "the53_k": k, "the53_n": len(v), "the53_pct": round(100 * k / len(v), 1),
                "the53_ci_low": round(100 * lo_, 1), "the53_ci_high": round(100 * hi_, 1)}

    for t in (90, 95, 99):
        y = f"ge{t}"
        res.append(run("1 headline >= threshold", "main: census new codes", "eligible, headline parent or color", f">= {t}%",
                       sample, in_dom, y, [c["dom"] for c in cen], [c[y] for c in cen], miss, the53("new", t)))
        res.append(run("1 headline >= threshold", "side by side: census old codes", "eligible, headline parent or color",
                       f">= {t}%", sample, in_dom, y, [c["old_dom"] for c in cen], [c[f"old_{y}"] for c in cen], miss,
                       the53("old", t)))
        # section 11 C: headlines taken from words such as "complete removal" (no number) left out of both parts
        res.append(run("1 headline >= threshold", "sensitivity C: without complete-words headlines, census new codes",
                       "eligible, headline parent or color", f">= {t}%", sample, in_dom_nocw, y,
                       [c["dom"] * (1 - c["cw"]) for c in cen], [c[y] for c in cen], miss))
        res.append(run("1 headline >= threshold", "sensitivity C: without complete-words headlines, census old codes",
                       "eligible, headline parent or color", f">= {t}%", sample, in_dom_nocw, y,
                       [c["old_dom"] for c in cen], [c[f"old_{y}"] for c in cen], miss))
    # 12.13, post hoc (asked by a second check after it saw the results): ambiguous parent or color headlines counted
    in_dom_amb = fill(lambda r: r["eligible"] * r["dom_amb"])
    for t in (90, 95, 99):
        y = f"ge{t}_amb"
        res.append(run("1 headline >= threshold",
                       "sensitivity, post hoc: ambiguous parent or color headlines counted, census new codes",
                       "eligible, headline parent or color (ambiguous counted)", f">= {t}%", sample, in_dom_amb, y,
                       [c["dom_amb"] for c in cen], [c[y] for c in cen], miss))
    # share of eligible studies whose headline is a parent or color removal (domain size of output 1)
    for r in sample:
        r["y_dom"] = r["dom"]
    res.append(run("1 domain share", "main: census new codes", "eligible", "headline parent or color", sample, elig,
                   "y_dom", [1] * len(cen), [c["dom"] for c in cen], miss))
    res.append(run("1 domain share", "side by side: census old codes", "eligible", "headline parent or color", sample, elig,
                   "y_dom", [1] * len(cen), [c["old_dom"] for c in cen], miss))
    # output 2: headline metric (census: new codes)
    for cat in METRIC_CATS:
        for r in sample:
            r["y"] = int(r["metric_cat"] == cat)
        res.append(run("2 headline metric", "main (census new codes)", "eligible", cat, sample, elig, "y",
                       [1] * len(cen), [int(c["metric_cat"] == cat) for c in cen], miss))
    for r in sample:
        r["y"] = int(r["metric_cat"] not in METRIC5)
    res.append(run("2 headline metric", "main (census new codes)", "eligible",
                   "total: model score, cost, compiled, other, none, ambiguous (rate constant not included)",
                   sample, elig, "y", [1] * len(cen), [int(c["metric_cat"] not in METRIC5) for c in cen], miss))
    # 12.13: headline not a removal percentage (rate constant and ambiguous included)
    pct3 = {"parent", "color", "toc_cod"}
    for r in sample:
        r["y"] = int(r["metric_cat"] not in pct3)
    res.append(run("2 headline metric", "main (census new codes)", "eligible",
                   "total: headline not a removal percentage (rate constant and ambiguous included)",
                   sample, elig, "y", [1] * len(cen), [int(c["metric_cat"] not in pct3) for c in cen], miss))
    # output 3: initial concentration class (census: new codes), all eligible and within the output-1 domain (new codes)
    for cat in CONC_CATS:
        for r in sample:
            r["y"] = int(r["conc_cat"] == cat)
        res.append(run("3 concentration class", "main (census new codes)", "eligible", cat, sample, elig, "y",
                       [1] * len(cen), [int(c["conc_cat"] == cat) for c in cen], miss))
        res.append(run("3 concentration class", "main (census new codes)", "eligible, headline parent or color (new codes)",
                       cat, sample, in_dom, "y", [c["dom"] for c in cen], [int(c["conc_cat"] == cat) for c in cen], miss))
    # output 4: concentration class by the practical-application claim (claim: existing codes)
    groups = [("mg_per_L_or_more", {"mg_per_L_or_more"}), ("ug_per_L", {"ug_per_L"}), ("ng_per_L", {"ng_per_L"}),
              ("not_single_compound", {"not_single_compound"}), ("not known", {"not_found", "ambiguous", "not_applicable"})]
    for gname, gset in groups:
        for pv in (1, 0):
            for r in sample:
                r["y"] = int(r["conc_cat"] in gset and r["practical"] == pv)
            row = run("4 class x practical claim", "main (census new codes)", "eligible",
                      f"{gname} & {'claims' if pv else 'no claim'}", sample, elig, "y", [1] * len(cen),
                      [int(c["conc_cat"] in gset and c["practical"] == pv) for c in cen], miss)
            row["cell_count_est"] = round(row["field_pct"] * row["domain_size_est"] / 100, 1)
            res.append(row)
    for r in sample:
        r["y"] = int(r["conc_cat"] == "mg_per_L_or_more")
    claims = fill(lambda r: r["eligible"] * r["practical"])
    res.append(run("4 class x practical claim", "main (census new codes)", "eligible, claims practical application",
                   "initial concentration >= 1 mg/L", sample, claims, "y", [c["practical"] for c in cen],
                   [int(c["conc_cat"] == "mg_per_L_or_more") for c in cen], miss))
    for r in sample:
        r["y"] = r["practical"]
    mg = fill(lambda r: r["eligible"] * int(r["conc_cat"] == "mg_per_L_or_more"))
    res.append(run("4 class x practical claim", "main (census new codes)", "eligible, initial concentration >= 1 mg/L",
                   "claims practical application", sample, mg, "y", [int(c["conc_cat"] == "mg_per_L_or_more") for c in cen],
                   [c["practical"] for c in cen], miss))
    # output 5 (one line): selected headline value obtained in synthetic or pure water (new codes throughout)
    res.append(run("5 headline water", "main (census new codes)", "eligible, headline parent or color (new codes)",
                   "synthetic or pure water", sample, in_dom, "water_syn", [c["dom"] for c in cen],
                   [c["water_syn"] for c in cen], miss))
    # output 6 (section 11 B): TOC or COD removal printed in the same place as the headline (new codes throughout)
    res.append(run("6 TOC/COD in the same place", "main (census new codes)", "eligible, headline parent or color (new codes)",
                   "TOC or COD removal printed beside the headline", sample, in_dom, "tocod", [c["dom"] for c in cen],
                   [c["tocod"] for c in cen], miss))
    OUT.mkdir(exist_ok=True)
    keys = []
    for r in res:
        keys += [k for k in r if k not in keys]
    with open(OUT / "headline_estimates_20261213_v2.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys, lineterminator="\n")
        w.writeheader()
        w.writerows(res)
    # weights and outcomes of every row
    n_h = {}
    for r in sample:
        n_h[r["stratum"]] = n_h.get(r["stratum"], 0) + 1
    wrows = []
    for r in sorted(sample, key=lambda x: x["id"]):
        N = est.N_H[r["stratum"]]
        wrows.append({"id": r["id"], "part": "sample", "stratum": r["stratum"], "N_h": N, "n_h": n_h[r["stratum"]],
                      "weight": round(N / n_h[r["stratum"]], 6), "eligible": r["eligible"], "practical": r["practical"],
                      "dom_old": "", "dom": r["dom"], "ge90_old": "", "ge95_old": "", "ge99_old": "",
                      "ge90": r["ge90"], "ge95": r["ge95"], "ge99": r["ge99"], "complete_words": r["cw"],
                      "metric_cat": r["metric_cat"], "conc_cat": r["conc_cat"], "water_synthetic": r["water_syn"],
                      "tocod_same_place": r["tocod"], "value_old": "", "value": r["value"],
                      **{k: r[k] for k in AMBK}})
    for c in cen:
        wrows.append({"id": c["id"], "part": "census", "stratum": "census", "N_h": len(cen), "n_h": len(cen), "weight": 1,
                      "eligible": 1, "practical": c["practical"], "dom_old": c["old_dom"], "dom": c["dom"],
                      "ge90_old": c["old_ge90"], "ge95_old": c["old_ge95"], "ge99_old": c["old_ge99"],
                      "ge90": c["ge90"], "ge95": c["ge95"], "ge99": c["ge99"], "complete_words": c["cw"],
                      "metric_cat": c["metric_cat"], "conc_cat": c["conc_cat"], "water_synthetic": c["water_syn"],
                      "tocod_same_place": c["tocod"], "value_old": c["old_value"], "value": c["value"],
                      **{k: c[k] for k in AMBK}})
    for s, h in miss:
        wrows.append({"id": s, "part": "not obtained (bounds only)", "stratum": h, "N_h": est.N_H[h], "n_h": n_h[h],
                      "weight": round(est.N_H[h] / n_h[h], 6), **{k: "" for k in ("eligible", "practical", "dom_old", "dom",
                      "ge90_old", "ge95_old", "ge99_old", "ge90", "ge95", "ge99", "complete_words", "metric_cat",
                      "conc_cat", "water_synthetic", "tocod_same_place", "value_old", "value", *AMBK)}})
    with open(OUT / "headline_weights_20261213_v2.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(wrows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(wrows)
    # output 6 pairs, listed only
    prs = []
    for part, fn in (("sample", "headline_derived_sample.csv"), ("census", "headline_derived_cal.csv")):
        cen_ids = {c["id"] for c in cen}
        for r in csv.DictReader(open(WD / fn, encoding="utf-8")):
            if part == "census" and r["id"] not in cen_ids:
                continue
            if r["tocod_same_place"] == "1":
                prs.append({"id": r["id"], "part": part, "headline": f"{r['sel_printed']} ({r['value']})",
                            "headline_target": r["sel_target"], "tocod_same_place": r["tocod_pairs"],
                            "locator": r["sel_locator"]})
    with open(OUT / "headline_tocod_pairs_20261213.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["id", "part", "headline", "headline_target", "tocod_same_place", "locator"],
                           lineterminator="\n")
        w.writeheader()
        w.writerows(prs)
    # 12.1: the 53 by old and new domain; old values at or above 90 (counts only, no estimate)
    sh = []
    for label, od, nd in (("old in domain, new in domain", 1, 1), ("old in domain, new not", 1, 0),
                          ("old not, new in domain", 0, 1)):
        ids = [k for k in sorted(old53) if int(old53[k]["headline_class"] == "parent_or_color") == od
               and int(new53[k]["in_domain"] == "1") == nd]
        ov = [float(old53[k]["headline_value"]) for k in ids if old53[k]["headline_value"]]
        sh.append({"group": label, "n": len(ids), "old_value_ge90": sum(v >= 90 for v in ov) if od else "",
                   "new_value_ge90": sum(int(new53[k]["ge90"]) for k in ids) if nd else "", "ids": ";".join(ids)})
    with open(OUT / "headline_the53_old_new_20261213.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(sh[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(sh)
    for s in sh:
        print(f"the 53: {s['group']}: {s['n']} studies, old >= 90: {s['old_value_ge90']}, new >= 90: {s['new_value_ge90']}")
    for r in res:
        print(f"{r['output'][:26]:26s} | {r['version'][:42]:42s} | {r['outcome'][:40]:40s} {r['field_pct']:5.1f} "
              f"[{r['ci_low']}, {r['ci_high']}] sample-only {r['sample_only_pct']} bounds {r['bound_low_pct']}-{r['bound_high_pct']} "
              f"cen {r['census_k']}/{r['census_n']} smp {r['sample_k']}/{r['sample_n']}")


if __name__ == "__main__":
    main()
