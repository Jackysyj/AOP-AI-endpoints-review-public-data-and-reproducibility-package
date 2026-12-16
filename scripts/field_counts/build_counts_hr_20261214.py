#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Counts, Table S14 and the 53-study table of SI Section S11 (headline removal and initial concentration across the
field), token prefix "hr" in the builds. 

Reads (all tracked in git; the w2 files are the committed outputs of additional codings w2, second version):
  data/headline_removal/headline_estimates_20261213_v2.csv    field estimates (the rows used here equal v1's)
  data/headline_removal/headline_weights_20261213_v2.csv      every study behind the estimates: stratum, weight,
                                                                      eligibility, claim, domain and outcome codes
  data/headline_removal/headline_coded_cal_20261213.csv       new-rule codes of the 53, with the two values set
                                                                      to the measured ones (the comparison table below
                                                                      still holds the predicted ones)
  data/headline_removal/headline_calibration_compare_20261213.csv  old against new codes of the 53, cause notes
  data/headline_removal/headline_the53_old_new_20261213.csv   the package's own old/new tally of the 53
  data/headline_removal/headline_results_note_20261213_v2.md       section 4: check and quotation counts (the
                                                                      verbatim output of the package's note_numbers.py)
  protocols/2026-12-13_sample_headline_removal_protocol.md      section 3: reading limits (slices per study)
  data/coded_studies/derived_selectivity_saturation_20261210.csv  the rule of Section S3 for the 53
  data/tables/recode_counts_20261122.csv, data/tables/field_estimate_counts_20261123.csv   cross-checks only
Writes (--out DIR, default data/tables):
  headline_counts_20261214.csv     name,value,definition (prefix "hr" in TABLES of scripts/build_si_20261125.py)
  headline_table_s14_20261214.csv  Table S14, parts 1-3 ({{include:headline}}, {{include:headline_old}},
                                   {{include:headline_nocw}})
  headline_the53_20261214.csv      the 53 under the rule of Section S11 and of Section S3 (Figure 2b reads it)
Checks (the build stops on any failure): every estimate row of the package (point, Wilson 95% interval, frame only,
bounds, domain size, effective n, census and sample counts, the 53) is recomputed from the weights with a
standard-library port of scripts/sample100_20261122/estimate.py (design_estimate, wilson_eff; the bootstrap intervals
need numpy's generator and are taken as printed); the 53 are re-tallied from the two code files and must equal the
package's tally and the calibration report (33/27/16/7 against 24/21/12/7; census 29/23/12/4 against 20/17/8/4);
the counts shared with rc and fe tokens must equal them; and every value the integration draft v2 prints must come out.
Standard library only, Python 3.9 or later. Run from the project root:
  python3 scripts/field_counts/build_counts_hr_20261214.py [--out data/tables]
"""
import argparse
import ast
import csv
import math
import re
import statistics
import sys
from collections import OrderedDict
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT / "scripts/figures"))
from ci import Z95, wilson  # noqa: E402  (stdlib only; the same Z as the package's estimator)

W2 = Path("data/headline_removal")
EST = W2 / "headline_estimates_20261213_v2.csv"
WTS = W2 / "headline_weights_20261213_v2.csv"
CAL = W2 / "headline_coded_cal_20261213.csv"
CMP = W2 / "headline_calibration_compare_20261213.csv"
T53 = W2 / "headline_the53_old_new_20261213.csv"
NOTE = W2 / "headline_results_note_20261213_v2.md"
PROTO = Path("protocols/2026-12-13_sample_headline_removal_protocol.md")
OLD = Path("data/coded_studies/derived_selectivity_saturation_20261210.csv")
RC = Path("data/tables/recode_counts_20261122.csv")
FE = Path("data/tables/field_estimate_counts_20261123.csv")
OUT_COUNTS, OUT_TABLE, OUT_53 = "headline_counts_20261214.csv", "headline_table_s14_20261214.csv", "headline_the53_20261214.csv"
# (2): Sections S11 and S12 name the practical-application claim alike; change the label here only
CLAIM = "Practical-application claim"
NEW, OLDV, NOCW, AMB = ("main: census new codes", "side by side: census old codes",
                        "sensitivity C: without complete-words headlines, census new codes",
                        "sensitivity, post hoc: ambiguous parent or color headlines counted, census new codes")
DOM, DOM_AMB = "eligible, headline parent or color", "eligible, headline parent or color (ambiguous counted)"
DOMN, MAINC = "eligible, headline parent or color (new codes)", "main (census new codes)"
CONC = ["mg_per_L_or_more", "ug_per_L", "ng_per_L", "not_single_compound", "not_found", "ambiguous", "not_applicable"]
METRIC = ["parent", "color", "toc_cod", "rate_constant", "model_score", "cost_or_energy", "compiled_or_simulated",
          "other", "none", "ambiguous"]

# values the integration draft v2 prints (manuscript_sources/, approved);
# 2026-12-15: values that changed when the retracted census study was removed were set from the rerun of
# the package (domain share, old-code 95%, two concentration classes, practical claim at mg/L, the old/new tally of the
# coded studies, the census check items)
DRAFT = {
    "dom_pct": "48.2", "dom_ci_low": "39.4", "dom_ci_high": "57.1",
    "ge90_pct": "75.4", "ge90_ci_low": "62.6", "ge90_ci_high": "84.9",
    "ge95_pct": "48.5", "ge95_ci_low": "36.3", "ge95_ci_high": "60.9",
    "ge99_pct": "25.7", "ge99_ci_low": "16.1", "ge99_ci_high": "38.3",
    "old_ge90_pct": "75.2", "old_ge95_pct": "48.5", "old_ge99_pct": "25.1",
    "nocw_ge90_pct": "74.7", "nocw_ge95_pct": "46.8", "nocw_ge99_pct": "23.3",
    "conc_mg_all_pct": "64.3", "conc_mg_all_ci_low": "55.7", "conc_mg_all_ci_high": "72.1",
    "conc_ug_all_pct": "2.1", "conc_ug_all_ci_low": "0.7", "conc_ug_all_ci_high": "6.4",
    "conc_ng_all_pct": "1.0", "conc_ng_all_ci_low": "0.2", "conc_ng_all_ci_high": "4.7",
    "conc_mg_dom_pct": "83.6", "conc_mg_dom_ci_low": "72.3", "conc_mg_dom_ci_high": "90.9",
    "practical_mg_pct": "66.7", "practical_mg_ci_low": "54.6", "practical_mg_ci_high": "77.0",
    "tocod_beside_pct": "23.2", "tocod_beside_ci_low": "14.3", "tocod_beside_ci_high": "35.4",
    "amb_ge90_pct": "74.5", "amb_ge95_pct": "51.5", "amb_ge99_pct": "25.3",
    "t53_new_dom": "24", "t53_new_ge90": "21", "t53_new_ge95": "12", "t53_new_ge99": "7",
    "t53_both": "23", "t53_old_only": "9", "t53_old_only_ge90": "6", "t53_new_only": "1",
    "t53_cause_novalue": "6", "t53_cause_abstract_carbon": "1", "t53_cause_no_own": "1", "t53_cause_ambiguous": "1",
    "fix_measured_studies": "2", "fix_measured_1": "92.5", "fix_measured_2": "92.57",
    "sample_eligible_read": "95", "check_census_items": "123", "check_full_studies": "32", "check_full_items": "98",
    "check_selected": "30", "quote_fixed": "3", "max_main_slices": "6", "max_si_slices": "2",
}


def rd(p):
    return list(csv.DictReader(open(p, encoding="utf-8-sig")))


def r1(x):
    return str(round(100 * x, 1))


# ---------- standard-library port of scripts/sample100_20261122/estimate.py (design_estimate, wilson_eff) ----------
def design(sample, cen_y, cen_e, y, dom, n_h):
    by = OrderedDict()
    for r in sample:
        by.setdefault(r["stratum"], []).append(r)
    yf = ef = 0.0
    for h, rs in by.items():
        w = n_h[h] / len(rs)
        yf += w * sum(dom(r) * y(r) for r in rs)
        ef += w * sum(dom(r) for r in rs)
    e = cen_e + ef
    p = (cen_y + yf) / e if e else float("nan")
    pf = yf / ef if ef else float("nan")

    def var(ratio, denom):
        v = 0.0
        for h, rs in by.items():
            n, nn = len(rs), n_h[h]
            z = [dom(r) * (y(r) - ratio) for r in rs]
            if n > 1:
                v += nn * nn * (1 - n / nn) * statistics.variance(z) / n
        return v / denom ** 2 if denom else float("nan")

    return p, var(p, e), e, sum(dom(r) for r in sample), pf, var(pf, ef), ef


def wilson_eff(p, v, n_fallback):
    neff = p * (1 - p) / v if v > 0 else n_fallback
    if not neff or neff <= 0 or p != p:
        return float("nan"), float("nan"), neff
    den = 1 + Z95 * Z95 / neff
    mid = (p + Z95 * Z95 / (2 * neff)) / den
    half = Z95 * math.sqrt(p * (1 - p) / neff + Z95 * Z95 / (4 * neff * neff)) / den
    return max(0.0, mid - half), min(1.0, mid + half), neff


def estimate(sample, miss, n_h, dom, y, cen):
    """One ratio estimate as in the package's estimate_w2.run: dom(r), y(r) for sampled rows; census as (in domain,
    outcome) pairs; bounds add the studies not obtained as eligible and in the domain, all 0 or all 1."""
    fd = lambda r: 1 if "_fill" in r else dom(r)  # noqa: E731
    fy = lambda r: r["_fill"] if "_fill" in r else y(r)  # noqa: E731
    cy, ce = sum(1 for d, v in cen if d and v), sum(d for d, _ in cen)
    p, v, e, n_dom, pf, vf, ef = design(sample, cy, ce, fy, fd, n_h)
    lo, hi, neff = wilson_eff(p, v, n_dom + ce)
    flo, fhi, _ = wilson_eff(pf, vf, n_dom)
    bnd = {}
    for tag, fill in (("low", 0), ("high", 1)):
        filled = sample + [{"id": s, "stratum": h, "_fill": fill} for s, h in miss]
        pb, vb, _, nb, *_ = design(filled, cy, ce, fy, fd, n_h)
        lb, hb, _ = wilson_eff(pb, vb, nb + ce)
        bnd[tag] = (pb, lb if tag == "low" else hb)
    return {"field_pct": r1(p), "ci_low": r1(lo), "ci_high": r1(hi),
            "bound_low_pct": r1(bnd["low"][0]), "bound_high_pct": r1(bnd["high"][0]),
            "bound_low_ci_low": r1(bnd["low"][1]), "bound_high_ci_high": r1(bnd["high"][1]),
            "domain_size_est": str(round(e, 1)), "n_eff": str(round(neff, 1)), "census_k": str(cy), "census_n": str(ce),
            "sample_k": str(sum(dom(r) * y(r) for r in sample)), "sample_n": str(n_dom),
            "sample_only_pct": r1(pf), "sample_only_ci_low": r1(flo), "sample_only_ci_high": r1(fhi),
            "sample_only_domain_size_est": str(round(ef, 1))}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default="data/tables")
    out_dir = Path(ap.parse_args().out)
    out_dir.mkdir(parents=True, exist_ok=True)

    # ---------- the studies behind the estimates ----------
    wts = rd(WTS)
    i = lambda x: int(x) if x not in ("", None) else 0  # noqa: E731
    sample = [r for r in wts if r["part"] == "sample"]
    cen = [r for r in wts if r["part"] == "census"]
    miss = [(r["id"], r["stratum"]) for r in wts if r["part"].startswith("not obtained")]
    assert len(sample) + len(cen) + len(miss) == len(wts), "unknown part in the weights file"
    n_h = {}
    for r in sample + [r for r in wts if r["part"].startswith("not obtained")]:
        assert n_h.setdefault(r["stratum"], int(r["N_h"])) == int(r["N_h"]), r["id"]
    for r in sample:
        for k in ("eligible", "practical", "dom", "ge90", "ge95", "ge99", "complete_words", "water_synthetic",
                  "tocod_same_place", "dom_amb", "ge90_amb", "ge95_amb", "ge99_amb"):
            r[k] = i(r[k])
    for r in cen:
        for k in ("practical", "dom_old", "dom", "ge90_old", "ge95_old", "ge99_old", "ge90", "ge95", "ge99",
                  "complete_words", "water_synthetic", "tocod_same_place", "dom_amb", "ge90_amb", "ge95_amb", "ge99_amb"):
            r[k] = i(r[k])
    elig = [r for r in sample if r["eligible"]]
    assert len(cen) == 45 and len(miss) == 7 and len(elig) == 95, (len(cen), len(miss), len(elig))

    # ---------- recompute every estimate row of the package and compare ----------
    E = lambda r: r["eligible"]  # noqa: E731
    D = lambda r: r["eligible"] * r["dom"]  # noqa: E731
    est = {}
    for t in (90, 95, 99):
        g = f"ge{t}"
        y = lambda r, g=g: r[g]  # noqa: E731
        est[("1 headline >= threshold", NEW, DOM, f">= {t}%")] = estimate(
            sample, miss, n_h, D, y, [(c["dom"], c[g]) for c in cen])
        est[("1 headline >= threshold", OLDV, DOM, f">= {t}%")] = estimate(
            sample, miss, n_h, D, y, [(c["dom_old"], c[g + "_old"]) for c in cen])
        est[("1 headline >= threshold", NOCW, DOM, f">= {t}%")] = estimate(
            sample, miss, n_h, lambda r: r["eligible"] * r["dom"] * (1 - r["complete_words"]), y,
            [(c["dom"] * (1 - c["complete_words"]), c[g]) for c in cen])
        est[("1 headline >= threshold", NOCW.replace("new codes", "old codes"), DOM, f">= {t}%")] = estimate(
            sample, miss, n_h, lambda r: r["eligible"] * r["dom"] * (1 - r["complete_words"]), y,
            [(c["dom_old"], c[g + "_old"]) for c in cen])
        est[("1 headline >= threshold", AMB, DOM_AMB, f">= {t}%")] = estimate(
            sample, miss, n_h, lambda r: r["eligible"] * r["dom_amb"], lambda r, g=g: r[g + "_amb"],
            [(c["dom_amb"], c[g + "_amb"]) for c in cen])
    est[("1 domain share", NEW, "eligible", "headline parent or color")] = estimate(
        sample, miss, n_h, E, lambda r: r["dom"], [(1, c["dom"]) for c in cen])
    est[("1 domain share", OLDV, "eligible", "headline parent or color")] = estimate(
        sample, miss, n_h, E, lambda r: r["dom"], [(1, c["dom_old"]) for c in cen])
    for cat in METRIC:
        est[("2 headline metric", MAINC, "eligible", cat)] = estimate(
            sample, miss, n_h, E, lambda r, cat=cat: int(r["metric_cat"] == cat), [(1, int(c["metric_cat"] == cat)) for c in cen])
    pct5, pct3 = {"parent", "color", "toc_cod", "rate_constant"}, {"parent", "color", "toc_cod"}
    est[("2 headline metric", MAINC, "eligible",
         "total: model score, cost, compiled, other, none, ambiguous (rate constant not included)")] = estimate(
        sample, miss, n_h, E, lambda r: int(r["metric_cat"] not in pct5), [(1, int(c["metric_cat"] not in pct5)) for c in cen])
    est[("2 headline metric", MAINC, "eligible",
         "total: headline not a removal percentage (rate constant and ambiguous included)")] = estimate(
        sample, miss, n_h, E, lambda r: int(r["metric_cat"] not in pct3), [(1, int(c["metric_cat"] not in pct3)) for c in cen])
    for cat in CONC:
        yc = lambda r, cat=cat: int(r["conc_cat"] == cat)  # noqa: E731
        est[("3 concentration class", MAINC, "eligible", cat)] = estimate(
            sample, miss, n_h, E, yc, [(1, yc(c)) for c in cen])
        est[("3 concentration class", MAINC, DOMN, cat)] = estimate(
            sample, miss, n_h, D, yc, [(c["dom"], yc(c)) for c in cen])
    groups = [("mg_per_L_or_more", {"mg_per_L_or_more"}), ("ug_per_L", {"ug_per_L"}), ("ng_per_L", {"ng_per_L"}),
              ("not_single_compound", {"not_single_compound"}), ("not known", {"not_found", "ambiguous", "not_applicable"})]
    for gname, gset in groups:
        for pv in (1, 0):
            yc = lambda r, gset=gset, pv=pv: int(r["conc_cat"] in gset and r["practical"] == pv)  # noqa: E731
            row = estimate(sample, miss, n_h, E, yc, [(1, yc(c)) for c in cen])
            row["cell_count_est"] = str(round(float(row["field_pct"]) * float(row["domain_size_est"]) / 100, 1))
            est[("4 class x practical claim", MAINC, "eligible", f"{gname} & {'claims' if pv else 'no claim'}")] = row
    mg = lambda r: int(r["conc_cat"] == "mg_per_L_or_more")  # noqa: E731
    est[("4 class x practical claim", MAINC, "eligible, claims practical application", "initial concentration >= 1 mg/L")] = \
        estimate(sample, miss, n_h, lambda r: r["eligible"] * r["practical"], mg, [(c["practical"], mg(c)) for c in cen])
    est[("4 class x practical claim", MAINC, "eligible, initial concentration >= 1 mg/L", "claims practical application")] = \
        estimate(sample, miss, n_h, lambda r: r["eligible"] * mg(r), lambda r: r["practical"], [(mg(c), c["practical"]) for c in cen])
    est[("5 headline water", MAINC, DOMN, "synthetic or pure water")] = estimate(
        sample, miss, n_h, D, lambda r: r["water_synthetic"], [(c["dom"], c["water_synthetic"]) for c in cen])
    est[("6 TOC/COD in the same place", MAINC, DOMN, "TOC or COD removal printed beside the headline")] = estimate(
        sample, miss, n_h, D, lambda r: r["tocod_same_place"], [(c["dom"], c["tocod_same_place"]) for c in cen])

    pkg = {(r["output"], r["version"], r["domain"], r["outcome"]): r for r in rd(EST)}
    assert set(pkg) == set(est), (sorted(set(pkg) ^ set(est)))
    for k, mine in est.items():
        for col, v in mine.items():
            assert pkg[k][col] == v, (k, col, pkg[k][col], v)

    # ---------- the 53 under the two rules ----------
    cal = {r["id"]: r for r in rd(CAL)}
    cmpr = {r["key"]: r for r in rd(CMP)}
    old = {r["key"]: r for r in rd(OLD)}
    assert set(cal) == set(cmpr) == set(old) and len(cal) == 52
    new_in = {k for k, r in cal.items() if r["in_domain"] == "1"}
    old_in = {k for k, r in old.items() if r["headline_class"] == "parent_or_color"}
    nv = {k: float(cal[k]["value"]) for k in new_in}
    ov = {k: float(old[k]["headline_value"]) for k in old_in}
    ge = lambda vals, t: sum(v >= t for v in vals.values())  # noqa: E731
    both, old_only, new_only = sorted(new_in & old_in), sorted(old_in - new_in), sorted(new_in - old_in)
    # calibration report section 1 (the 53 and the census part), the package's tally, and the estimates' "the 53" columns
    assert (len(old_in), ge(ov, 90), ge(ov, 95), ge(ov, 99)) == (32, 26, 16, 7)
    assert (len(new_in), ge(nv, 90), ge(nv, 95), ge(nv, 99)) == (24, 21, 12, 7)
    cen_ids = {c["id"] for c in cen}
    assert cen_ids <= set(cal)
    assert (sum(c["dom_old"] for c in cen), *[sum(c[f"ge{t}_old"] for c in cen) for t in (90, 95, 99)]) == (28, 22, 12, 4)
    assert (sum(c["dom"] for c in cen), *[sum(c[f"ge{t}"] for c in cen) for t in (90, 95, 99)]) == (20, 17, 8, 4)
    for c in cen:  # the census rows of the weights are the codes of the two files
        k, d = c["id"], int(c["id"] in new_in)
        assert (c["dom"], c["value"]) == (d, cal[k]["value"]), k
        assert c["dom_old"] == int(k in old_in) and c["value_old"] == old[k]["headline_value"], k
        for t in (90, 95, 99):
            assert c[f"ge{t}"] == int(d and nv[k] >= t) and c[f"ge{t}_old"] == int(k in old_in and ov[k] >= t), (k, t)
    tally = {r["group"]: r for r in rd(T53)}
    mine = {"old in domain, new in domain": (both, ge({k: ov[k] for k in both}, 90), ge({k: nv[k] for k in both}, 90)),
            "old in domain, new not": (old_only, ge({k: ov[k] for k in old_only}, 90), ""),
            "old not, new in domain": (new_only, "", ge({k: nv[k] for k in new_only}, 90))}
    for g, (ids, o90, n90) in mine.items():
        r = tally[g]
        assert (r["n"], r["old_value_ge90"], r["new_value_ge90"], r["ids"]) == (str(len(ids)), str(o90), str(n90), ";".join(ids)), g
    assert all((ov[k] >= t) == (nv[k] >= t) for k in both for t in (90, 95, 99)), "both rules: a study changes side"
    for t in (90, 95, 99):
        for ver, vals in (("new", nv), (OLDV, ov)):
            r = pkg[("1 headline >= threshold", NEW if ver == "new" else OLDV, DOM, f">= {t}%")]
            k53, n53 = ge(vals, t), len(vals)
            lo, hi = wilson(k53, n53)
            assert (r["the53_k"], r["the53_n"], r["the53_pct"], r["the53_ci_low"], r["the53_ci_high"]) == (
                str(k53), str(n53), str(round(100 * k53 / n53, 1)), r1(lo), r1(hi)), (ver, t)
    # why the ten studies left the domain: from the new codes, and from the package's own cause notes
    def cause(k):
        c = cal[k]
        if c["hr_status"] == "not_applicable":
            return "no_own"
        if c["hr_status"] == "ambiguous":
            return "ambiguous"
        if c["hr_status"] == "reported" and c["metric_cat"] == "toc_cod" and c["sel_form"] != "complete_words":
            return "abstract_carbon"
        return "novalue"  # no removal percentage in abstract or conclusions (incl. "complete mineralization" in words)
    NOTE_CAUSE = (("scope:", "novalue"), ("abstract first", "abstract_carbon"), ("no own experiments", "no_own"),
                  ("same ", "ambiguous"))
    causes = {}
    for k in old_only:
        by_note = next(v for p, v in NOTE_CAUSE if cmpr[k]["cause_note"].startswith(p))
        assert cause(k) == by_note, (k, cause(k), by_note)
        causes[k] = by_note
    (nk,) = new_only
    assert cal[nk]["sel_form"] == "complete_words" and nv[nk] == 100.0, nk  # parent "declined to zero", in words
    # two of the 53: measured and predicted value under different system names; set to the measured value before
    # the sample was read (deviation row 1); neither crosses a threshold
    fixed = sorted(k for k in cal if k in new_in and cmpr[k]["new_value"] and cal[k]["value"] != cmpr[k]["new_value"])
    for k in fixed:
        assert cmpr[k]["new_sel_basis"] == "predicted" and cal[k]["sel_basis"] == "measured", k
        assert all((float(cmpr[k]["new_value"]) >= t) == (nv[k] >= t) for t in (90, 95, 99)), k
    assert [cal[k]["doi"] for k in fixed] == ["10.1002/jctb.7697", "10.1016/j.materresbull.2026.114379"], fixed

    # ---------- checks and reading limits (package note section 4; protocol section 3) ----------
    note = NOTE.read_text(encoding="utf-8")
    chk = {}
    for name in ("K1_w2k_K2", "K3_w2k_K5"):
        m = re.search(r"check_checkers_w2k_" + name + r"\.json: (\{.*?\}\})", note)
        chk[name] = ast.literal_eval(m.group(1))
    assert all(v["not_right"] == 0 for d in chk.values() for v in d.values()), "a checker judged a value wrong"
    # the note is the dated record of the check (125 items); the two items of the retracted study (HR.also_printed[0] and
    # HR in scripts/headline_removal/checks/items_w2k_K1.json) are left out, 
    check_census = sum(v["checked"] for v in chk["K1_w2k_K2"].values()) - 2
    check_full = sum(v["checked"] for k, v in chk["K3_w2k_K5"].items() if k.startswith("full:"))
    check_sel = chk["K3_w2k_K5"]["selected_only:HR"]["checked"]
    m = re.search(r"sample checks: full (\d+) \(in domain (\d+)\), selected_only (\d+), program only (\d+); "
                  r"in-domain studies with a checker (\d+) of (\d+)", note)
    full_n, full_dom, sel_n, prog_n, chk_dom, all_dom = map(int, m.groups())
    n_dom_sample = sum(r["eligible"] * r["dom"] for r in sample)
    assert sel_n == check_sel and full_dom + sel_n == chk_dom == all_dom == n_dom_sample, (full_dom, sel_n, n_dom_sample)
    assert full_n + sel_n + prog_n == len(elig)
    found = re.findall(r"(\d[\d,]*)\s*条找到、(\d+)\s*条找不到", note)
    assert len(found) == 2, found  # sample, then calibration (section 4, program check)
    quote_fixed = sum(int(b) for _, b in found)
    proto = PROTO.read_text(encoding="utf-8")
    lim = re.findall(r"每篇正文最多 (\d+) 片、SI 最多 (\d+) 片", proto)
    assert len(lim) == 1, lim

    # ---------- counts table ----------
    def ests(prefix, key, ci=True):
        r = pkg[key]
        rows = [(f"{prefix}_pct", r["field_pct"], f"{key[2]}: {key[3]} ({key[1]}), field estimate, %")]
        if ci:
            rows += [(f"{prefix}_ci_low", r["ci_low"], "lower limit of its Wilson 95% interval, %"),
                     (f"{prefix}_ci_high", r["ci_high"], "upper limit of its Wilson 95% interval, %")]
        return rows

    C = []
    C += ests("dom", ("1 domain share", NEW, "eligible", "headline parent or color"))
    for t in (90, 95, 99):
        C += ests(f"ge{t}", ("1 headline >= threshold", NEW, DOM, f">= {t}%"))
    for t in (90, 95, 99):
        C += ests(f"old_ge{t}", ("1 headline >= threshold", OLDV, DOM, f">= {t}%"), ci=False)
    for t in (90, 95, 99):
        C += ests(f"nocw_ge{t}", ("1 headline >= threshold", NOCW, DOM, f">= {t}%"), ci=False)
    C += ests("conc_mg_all", ("3 concentration class", MAINC, "eligible", "mg_per_L_or_more"))
    C += ests("conc_ug_all", ("3 concentration class", MAINC, "eligible", "ug_per_L"))
    C += ests("conc_ng_all", ("3 concentration class", MAINC, "eligible", "ng_per_L"))
    C += ests("conc_mg_dom", ("3 concentration class", MAINC, DOMN, "mg_per_L_or_more"))
    C += ests("practical_mg", ("4 class x practical claim", MAINC, "eligible, claims practical application",
                               "initial concentration >= 1 mg/L"))
    C += ests("tocod_beside", ("6 TOC/COD in the same place", MAINC, DOMN, "TOC or COD removal printed beside the headline"))
    for t in (90, 95, 99):  # deviation row 4 only: post hoc, not reported unless the authors approves
        C += [(n, v, d + "; POST HOC (decided after reading), not reported unless approved")
              for n, v, d in ests(f"amb_ge{t}", ("1 headline >= threshold", AMB, DOM_AMB, f">= {t}%"), ci=False)]
    C += [
        ("t53_new_dom", len(new_in), "the coded studies under the rule of Section S11: parent or color headline"),
        ("t53_new_ge90", ge(nv, 90), "of these, headline 90% or more (Figure 2b)"),
        ("t53_new_ge95", ge(nv, 95), "of these, headline 95% or more"),
        ("t53_new_ge99", ge(nv, 99), "of these, headline 99% or more"),
        ("t53_both", len(both), "the coded studies: parent or color headline under both rules (same side of 90, 95 and 99%)"),
        ("t53_old_only", len(old_only), "the coded studies: parent or color headline under the rule of Section S3 only"),
        ("t53_old_only_ge90", ge({k: ov[k] for k in old_only}, 90), "of these, headline 90% or more under that rule"),
        ("t53_new_only", len(new_only), "the coded studies: parent or color headline under the rule of Section S11 only (parent "
                                         "fell to zero, stated in words in the abstract)"),
        ("t53_cause_novalue", sum(v == "novalue" for v in causes.values()),
         "rule of S3 only, because abstract and conclusions print no target or color removal percentage"),
        ("t53_cause_abstract_carbon", sum(v == "abstract_carbon" for v in causes.values()),
         "rule of S3 only, because the abstract prints only COD and TOC removal"),
        ("t53_cause_no_own", sum(v == "no_own" for v in causes.values()),
         "rule of S3 only, because the study has no experiments of its own"),
        ("t53_cause_ambiguous", sum(v == "ambiguous" for v in causes.values()),
         "rule of S3 only, because the parts read conflict (removal given for different current densities)"),
        ("fix_measured_studies", len(fixed), "of the coded studies, studies whose measured and predicted value at one condition "
                                             "were put under one system name before the sample was read (deviation row 1)"),
        ("fix_measured_1", cal[fixed[0]]["value"], f"{cal[fixed[0]]['doi']}: measured value now used, %"),
        ("fix_measured_2", cal[fixed[1]]["value"], f"{cal[fixed[1]]['doi']}: measured value now used, %"),
        ("sample_eligible_read", len(elig), "eligible studies read from the sample (frame and uncertain records) "
                                            "and coded for the two fields"),
        ("check_census_items", check_census, "items checked in the census studies (every value), none judged wrong"),
        ("check_full_studies", full_n, "sampled studies drawn at random (a third) whose every value was checked"),
        ("check_full_items", check_full, "items checked in those studies, none judged wrong"),
        ("check_selected", check_sel, "other sampled studies with a parent or color headline: only the value taken checked"),
        ("quote_fixed", quote_fixed, "quotations set to the block's text after the program check (symbol or spacing)"),
        ("max_main_slices", int(lim[0][0]), "reading limit: slices of the main text per study (protocol section 3)"),
        ("max_si_slices", int(lim[0][1]), "reading limit: slices of an SI file per study (protocol section 3)"),
    ]
    C = [(n, str(v), d) for n, v, d in C]
    names = [n for n, _, _ in C]
    assert len(names) == len(set(names))
    vals = {n: v for n, v, _ in C}
    for n, v in DRAFT.items():
        assert vals[n] == v, (n, vals[n], v)
    # "about three quarters" in the abstract is this share rounded to a quarter
    assert abs(float(vals["ge90_pct"]) - 75) <= 2.5, vals["ge90_pct"]

    # counts shared with tokens of other tables must agree
    rc = {r["name"]: r["value"] for r in rd(RC)}
    fe = {r["name"]: r["value"] for r in rd(FE)}
    assert rc["studies_coded"] == str(len(cal))
    assert (rc["headline_parent"], rc["headline_parent_ge90"], rc["headline_parent_ge95"]) == (
        str(len(old_in)), str(ge(ov, 90)), str(ge(ov, 95)))
    if "headline_parent_ge99" in rc:  # proposed rc row (old rule, same code as the three above)
        assert rc["headline_parent_ge99"] == str(ge(ov, 99))
    assert fe["field_coded_in_eligible"] == str(len(cen)) and fe["field_bound_n_missing"] == str(len(miss))
    assert fe["field_sample_eligible"] == str(sum(1 for r in elig if r["stratum"] != "u_uncertain"))
    assert fe["unc_eligible"] == str(sum(1 for r in elig if r["stratum"] == "u_uncertain"))

    with open(out_dir / OUT_COUNTS, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["name", "value", "definition"])
        w.writerows(C)

    # ---------- Table S14 ----------
    S14 = [  # part, domain, outcome, estimate row, the 53 (k, n) or None
        ("1", "All eligible", "Parent or color headline", ("1 domain share", NEW, "eligible", "headline parent or color"),
         (len(new_in), len(cal))),
        ("1", "Parent or color headline", "90% or more", ("1 headline >= threshold", NEW, DOM, ">= 90%"), "est"),
        ("1", "Parent or color headline", "95% or more", ("1 headline >= threshold", NEW, DOM, ">= 95%"), "est"),
        ("1", "Parent or color headline", "99% or more", ("1 headline >= threshold", NEW, DOM, ">= 99%"), "est"),
        ("1", "All eligible", "Initial concentration 1 mg/L or more", ("3 concentration class", MAINC, "eligible", "mg_per_L_or_more"), None),
        ("1", "All eligible", "Initial concentration 1 µg/L to below 1 mg/L", ("3 concentration class", MAINC, "eligible", "ug_per_L"), None),
        ("1", "All eligible", "Initial concentration below 1 µg/L", ("3 concentration class", MAINC, "eligible", "ng_per_L"), None),
        ("1", "Parent or color headline", "Initial concentration 1 mg/L or more", ("3 concentration class", MAINC, DOMN, "mg_per_L_or_more"), None),
        ("1", CLAIM, "Initial concentration 1 mg/L or more",
         ("4 class x practical claim", MAINC, "eligible, claims practical application", "initial concentration >= 1 mg/L"), None),
        ("1", "Parent or color headline", "TOC or COD removal printed in the same place",
         ("6 TOC/COD in the same place", MAINC, DOMN, "TOC or COD removal printed beside the headline"), None),
        ("2", "All eligible", "Parent or color headline", ("1 domain share", OLDV, "eligible", "headline parent or color"),
         (len(old_in), len(old))),
        ("2", "Parent or color headline", "90% or more", ("1 headline >= threshold", OLDV, DOM, ">= 90%"), "est"),
        ("2", "Parent or color headline", "95% or more", ("1 headline >= threshold", OLDV, DOM, ">= 95%"), "est"),
        ("2", "Parent or color headline", "99% or more", ("1 headline >= threshold", OLDV, DOM, ">= 99%"), "est"),
        ("3", "Parent or color headline", "90% or more", ("1 headline >= threshold", NOCW, DOM, ">= 90%"), None),
        ("3", "Parent or color headline", "95% or more", ("1 headline >= threshold", NOCW, DOM, ">= 95%"), None),
        ("3", "Parent or color headline", "99% or more", ("1 headline >= threshold", NOCW, DOM, ">= 99%"), None),
    ]
    hdr = ["part", "row", "domain", "outcome", "field_pct", "ci_low", "ci_high", "boot_low", "boot_high", "bound_low",
           "bound_high", "frame_pct", "frame_ci_low", "frame_ci_high", "census_k", "census_n", "sample_k", "sample_n",
           "t53_k", "t53_n", "source_output", "source_version", "source_domain", "source_outcome"]
    rows, count = [], {}
    for part, dom, outc, key, t in S14:
        r = pkg[key]
        count[part] = count.get(part, 0) + 1
        k53, n53 = (r["the53_k"], r["the53_n"]) if t == "est" else (t if t else ("", ""))
        rows.append([part, count[part], dom, outc, r["field_pct"], r["ci_low"], r["ci_high"], r["boot_low"], r["boot_high"],
                     r["bound_low_pct"], r["bound_high_pct"], r["sample_only_pct"], r["sample_only_ci_low"],
                     r["sample_only_ci_high"], r["census_k"], r["census_n"], r["sample_k"], r["sample_n"], k53, n53, *key])
    assert count == {"1": 10, "2": 4, "3": 3}
    with open(out_dir / OUT_TABLE, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(hdr)
        w.writerows(rows)

    # ---------- the 53, one row per study (Figure 2b draws in_domain == 1 with value) ----------
    with open(out_dir / OUT_53, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["key", "doi", "census", "in_domain", "metric", "value", "ge90", "ge95", "ge99", "old_in_domain",
                    "old_value", "group", "old_only_cause"])
        for k in sorted(cal):
            d = k in new_in
            w.writerow([k, cal[k]["doi"], int(k in cen_ids), int(d), cal[k]["metric_cat"], cal[k]["value"] if d else "",
                        *[int(d and nv[k] >= t) for t in (90, 95, 99)], int(k in old_in),
                        old[k]["headline_value"] if k in old_in else "",
                        "both" if k in both else "old only" if k in old_only else "new only" if k in new_only else "neither",
                        causes.get(k, "")])
    for n, v, _ in C:
        print(f"hr:{n} = {v}")
    print(f"recomputed {len(est)} estimate rows (bootstrap as printed); wrote {out_dir / OUT_COUNTS} ({len(C)} rows), "
          f"{out_dir / OUT_TABLE} ({len(rows)} rows), {out_dir / OUT_53} ({len(cal)} rows)")


if __name__ == "__main__":
    main()
