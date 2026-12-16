#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Counts and Table S15 of the wet-check package ("what the wet checks tested", token prefix "wcs"), for the main text
and the SI.

Rules:
  -   the wet-check codes are not recoded: ambiguous wet checks count as reported; the package's own values are used
      (73 studies, 107 check sets); SI Section S6.5 adds the values without the ambiguous wet checks;
  -   three sentences in the wet-check paragraph of the main text (46.9%, 20.0% with the broader 23.0%, 7.1%; 73, 16,
      seven, five); everything else in SI Section S12 and Table S15;
  -   the new section is S12 and its table S15;
  -   one name for the coded practical-application claim in Sections S11 and S12 (CLAIM below);
      (3) the values without the ambiguous wet checks (35.3%, 27.0%; of the 53: 19, 11, 24) are computed here with
      the field-sample estimator (ratio estimator, Wilson interval at the effective sample size, same strata), after
      reproducing the package's 43.4% and 32.3% (fieldest_A_estimates.csv rows A3_wet_any and A3_wet_at_model_choice).
(91 and 94 concern the other two packages; 90 changes no count of this package.)

Reads (all tracked in git):
  data/wet_checks/wetcheck_estimates_20261213.csv        package estimates (ten strata, nine strata,
                                                                       broader reading = Change 3 other reading)
  data/wet_checks/wetcheck_estimate_inputs_20261213.csv  per-study outcomes, strata, weights, claims
  data/wet_checks/wetcheck_per_study_20261213.csv        73 re-read studies: outcomes, check level,
                                                                       original wet-check (D3) code and status
  data/wet_checks/wetcheck_per_check_20261213.csv        107 check sets (count only)
  data/wet_checks/wetcheck_gap_pairs_20261213.csv        predicted-measured pairs (difference summary)
  data/wet_checks/wetcheck_gap_summary_20261213.csv      package summary of the differences
  data/wet_checks/wetcheck_agreement_20261213.csv        checker verdicts
  data/wet_checks/wetcheck_reproduce_O1_20261213.txt     package reproduction of the wet-check counts
  data/field_estimates/fieldest_A_estimates.csv               43.4% and 32.3% ((3))
  data/tables/sample100_20261122.csv, data/uncertain_records/uncertain15_sample_20261201.csv
                                                                       strata of the seven studies not obtained (bounds)
  data/tables/sample100_coded_20261122.csv, data/tables/uncertain15_coded_20261207.csv
                                                                       wet_check_any of the sample (reproduction)
  data/tables/recode_counts_20261122.csv                           22, 12, 20 of Figure 5d (cross-check)
Nothing under working/ is read.
Writes (to --out, default data/tables):
  wet_check_scope_counts_20261214.csv     name,value,definition (token prefix "wcs" in the builds)
  wet_check_scope_table_s15_20261214.csv  one row per row of Table S15 ({{include:wetscope}})
Standard library only (Python 3.9+). The package's estimator (scripts/sample100_20261122/estimate.py, numpy) is
re-implemented below and must reproduce every ten- and nine-stratum row of the package to the printed digit.
Run from the project root: python3.11 <this file> [--out data/tables]
"""
import argparse
import csv
import math
import re
import statistics
from collections import defaultdict
from pathlib import Path

W3 = Path("data/wet_checks")
EST = W3 / "wetcheck_estimates_20261213.csv"
INP = W3 / "wetcheck_estimate_inputs_20261213.csv"
PST = W3 / "wetcheck_per_study_20261213.csv"
PCH = W3 / "wetcheck_per_check_20261213.csv"
GAP = W3 / "wetcheck_gap_pairs_20261213.csv"
GSUM = W3 / "wetcheck_gap_summary_20261213.csv"
AGR = W3 / "wetcheck_agreement_20261213.csv"
REPRO = W3 / "wetcheck_reproduce_O1_20261213.txt"
W1EST = Path("data/field_estimates/fieldest_A_estimates.csv")
ROSTER = Path("data/tables/sample100_20261122.csv")
UNC_ROSTER = Path("data/uncertain_records/uncertain15_sample_20261201.csv")
CODED = Path("data/tables/sample100_coded_20261122.csv")
UNC_CODED = Path("data/tables/uncertain15_coded_20261207.csv")
RC = Path("data/tables/recode_counts_20261122.csv")
OUT_COUNTS = "wet_check_scope_counts_20261214.csv"
OUT_TABLE = "wet_check_scope_table_s15_20261214.csv"

TEN = "ten strata (census + 9 frame strata + uncertain)"
NINE = "nine strata (census + 9 frame strata)"
BROAD = "sensitivity: ten strata, Change 3 other reading"
MINUS = "−"
Z95 = 1.959964  # scripts/figures/ci.py
OKEYS = ["O1", "O2", "O2w", "O2p", "O2m", "O2s", "O3", "O4", "O5", "O6", "O7", "O7w", "O7p", "O7m", "O7s"]
UNC_STRATUM = "u_uncertain"
# model-chosen wet checks (fieldest_A_estimates.csv A3_wet_at_model_choice): optimum, proposed material, real-water test
CHOICE = ("confirmation_at_optimum", "new_material_tested", "real_water_challenge")
# (2): one name for the coded claim "promising or suitable for practical or real water treatment"
# (SI Table S2); named as "Claim: practical application" (说法：实际应用) of Tables S7 and S8, also in Section S11 and
# Table S14 (revised after the checks of this revision, which found the name too close to the treatment claim)
CLAIM, CLAIM_ZH = "practical-application claim", "实际应用说法"


# ---------- estimator (scripts/sample100_20261122/estimate.py and scripts/figures/ci.py, without numpy) ----------
def wilson(k, n, z=Z95):
    if n == 0:
        return 0.0, 0.0
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, mid - half), min(1.0, mid + half)


def design_estimate(sample, n_h, cen_y, cen_e, ykey, dom):
    by = defaultdict(list)
    for r in sample:
        by[r["stratum"]].append(r)
    yf = ef = 0.0
    for h, rs in by.items():
        w = n_h[h] / len(rs)
        yf += w * sum(dom(r) * r[ykey] for r in rs)
        ef += w * sum(dom(r) for r in rs)
    e = cen_e + ef
    p = (cen_y + yf) / e if e else float("nan")
    pf = yf / ef if ef else float("nan")

    def var(ratio, denom):
        v = 0.0
        for h, rs in by.items():
            n, big_n = len(rs), n_h[h]
            z = [dom(r) * (r[ykey] - ratio) for r in rs]
            if n > 1:
                v += big_n * big_n * (1 - n / big_n) * statistics.variance(z) / n
        return v / denom ** 2 if denom else float("nan")

    n_dom = sum(dom(r) for r in sample)
    return p, var(p, e), e, n_dom, pf, var(pf, ef), ef


def wilson_eff(p, v, n_fallback):
    neff = p * (1 - p) / v if v > 0 else n_fallback
    if not neff or neff <= 0 or p != p:
        return float("nan"), float("nan"), neff
    den = 1 + Z95 * Z95 / neff
    mid = (p + Z95 * Z95 / (2 * neff)) / den
    half = Z95 * math.sqrt(p * (1 - p) / neff + Z95 * Z95 / (4 * neff * neff)) / den
    return max(0.0, mid - half), min(1.0, mid + half), neff


def pct(x):
    return "" if x is None or x != x else f"{100 * x:.1f}"


def domains():
    """(package domain name, sample membership, census/53 filter, outcomes): estimate_w3.domain_fns."""
    el = lambda r: r["eligible"]
    wet = lambda r: r["eligible"] * r["O1"]
    cl = lambda r: r["eligible"] * r["claim"]
    ncl = lambda r: r["eligible"] * (1 - r["claim"])
    return [("all eligible", el, lambda r: True, OKEYS),
            ("with a wet check", wet, lambda r: r["O1"] == 1, OKEYS[1:]),
            ("claims practical application", cl, lambda r: r["claim"] == 1, ["O1", "O2", "O2w"]),
            ("no practical-application claim", ncl, lambda r: r["claim"] == 0, ["O1", "O2", "O2w"]),
            ("claims practical application, with a wet check", lambda r: cl(r) * r["O1"],
             lambda r: r["claim"] == 1 and r["O1"] == 1, ["O2", "O2w"]),
            ("no practical-application claim, with a wet check", lambda r: ncl(r) * r["O1"],
             lambda r: r["claim"] == 0 and r["O1"] == 1, ["O2", "O2w"])]


def estimate(sample, n_h, missing, cen, all53, dname, dom, cfilt, key):
    """One row in the package's column format (estimate_w3.estimate_rows), as strings."""
    cset = [r for r in cen if cfilt(r)]
    d53 = [r for r in all53 if cfilt(r)]
    cy, ce = sum(r[key] for r in cset), len(cset)
    sk, n_s = sum(dom(r) * r[key] for r in sample), sum(dom(r) for r in sample)
    k53 = sum(r[key] for r in d53)
    l53, h53 = wilson(k53, len(d53))
    row = {"studies_read_in_domain": str(n_s + ce), "sample_k": str(sk), "sample_n": str(n_s), "census_k": str(cy),
           "census_n": str(ce), "the53_k": str(k53), "the53_n": str(len(d53)), "the53_pct": pct(k53 / len(d53)),
           "the53_ci_low": pct(l53), "the53_ci_high": pct(h53)}
    p, v, e, n_dom, pf, vf, _ = design_estimate(sample, n_h, cy, ce, key, dom)
    lo, hi, neff = wilson_eff(p, v, n_dom + ce)
    flo, fhi, _ = wilson_eff(pf, vf, n_dom)
    row.update({"field_pct": pct(p), "field_ci_low": pct(lo), "field_ci_high": pct(hi), "n_eff": f"{neff:.1f}",
                "population_size_est": f"{e:.1f}", "frame_only_pct": pct(pf), "frame_ci_low": pct(flo),
                "frame_ci_high": pct(fhi)})
    if dname == "all eligible" and missing:
        for tag, y in (("low", 0), ("high", 1)):
            extra = [dict({k: y for k in KEYS_ALL}, stratum=h, eligible=1, claim=1) for h in missing]
            pb = design_estimate(sample + extra, n_h, cy, ce, key, dom)[0]
            row[f"bound_{tag}_pct"] = pct(pb)
        row["bound_n_missing"] = str(len(missing))
    return row


KEYS_ALL = OKEYS + ["choice", "O1_na", "choice_na"]


def load_inputs():
    """Rows of wetcheck_estimate_inputs with integer fields, plus the original wet-check code of each re-read study."""
    per = {r["doi"].lower(): r for r in csv.DictReader(open(PST, encoding="utf-8"))}
    rows = []
    for r in csv.DictReader(open(INP, encoding="utf-8")):
        x = {"part": r["part"], "id": r["id"], "doi": r["doi"].lower(), "stratum": r["stratum"],
             "eligible": int(r["eligible"]), "claim": int(r["claim_practical_application"]),
             "N_h": r["N_h"], "n_h": r["n_h"], "weight": r["weight"]}
        x.update({k: int(r[k]) for k in OKEYS})
        p = per.get(x["doi"])
        assert (p is not None) == (x["O1"] == 1), x["id"]  # the 73 re-read studies are those with a wet check
        if p is not None:
            assert all(int(p[k]) == x[k] for k in OKEYS), x["id"]
        d3 = p["original_D3_value"].split(";") if p else []
        amb = int(p is not None and p["original_D3_status"] == "ambiguous")
        x.update({"d3": d3, "amb": amb, "choice": int(any(v in CHOICE for v in d3)),
                  "O1_na": x["O1"] * (1 - amb)})
        x["choice_na"] = x["choice"] * (1 - amb)
        rows.append(x)
    return rows


def missing_ids():
    """Rosters of the main sample (sids M001-M100 in roster order) and of the uncertain records drawn (U01-U15)."""
    main = [r for r in csv.DictReader(open(ROSTER, encoding="utf-8")) if r["role"] == "main"]
    unc = list(csv.DictReader(open(UNC_ROSTER, encoding="utf-8")))
    return main, unc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/tables")
    out = Path(ap.parse_args().out)
    out.mkdir(parents=True, exist_ok=True)

    est = list(csv.DictReader(open(EST, encoding="utf-8")))
    rows = load_inputs()
    smp = [r for r in rows if r["part"] == "sample"]
    unc = [r for r in rows if r["part"] == "uncertain"]
    cen = [r for r in rows if r["part"] == "census"]
    all53 = cen + [r for r in rows if r["part"] == "the53_not_census"]
    assert (len(smp), len(unc), len(cen), len(all53)) == (95, 13, 45, 52)  # 46 and 53 before 
    n_h = {}
    for r in smp + unc:
        n_h.setdefault(r["stratum"], int(r["N_h"]))
        assert int(r["N_h"]) == n_h[r["stratum"]]
        assert int(r["n_h"]) == sum(x["stratum"] == r["stratum"] for x in smp + unc), r["id"]
        assert abs(float(r["weight"]) - n_h[r["stratum"]] / int(r["n_h"])) < 1e-6, r["id"]

    # studies drawn and not obtained: sample ids M001-M100 follow the main roster; uncertain U01-U15 its order
    main_roster, unc_roster = missing_ids()
    sid = {r["id"]: r for r in smp}
    for i, r in enumerate(main_roster, 1):
        if f"M{i:03d}" in sid:
            assert sid[f"M{i:03d}"]["doi"] == r["DOI"].lower() and sid[f"M{i:03d}"]["stratum"] == r["stratum"]
    miss9 = [r["stratum"] for i, r in enumerate(main_roster, 1) if f"M{i:03d}" not in sid]
    uid = {r["id"] for r in unc}
    miss10 = miss9 + [UNC_STRATUM for r in unc_roster if f"U{int(r['order']):02d}" not in uid]
    assert (len(miss9), len(miss10)) == (5, 7)

    # ---- 1. reproduce every ten- and nine-stratum row of the package estimates ----
    n_h9 = {h: v for h, v in n_h.items() if h != UNC_STRATUM}
    cols = ["studies_read_in_domain", "sample_k", "sample_n", "census_k", "census_n", "the53_k", "the53_n", "the53_pct",
            "the53_ci_low", "the53_ci_high", "field_pct", "field_ci_low", "field_ci_high", "n_eff",
            "population_size_est", "frame_only_pct", "frame_ci_low", "frame_ci_high", "bound_low_pct",
            "bound_high_pct", "bound_n_missing"]
    pkg = {(r["strata"], r["domain"], r["outcome"]): r for r in est}
    checked = 0
    for strata, sample, nh, miss in ((TEN, smp + unc, n_h, miss10), (NINE, smp, n_h9, miss9)):
        for dname, dom, cfilt, outs in domains():
            for key in outs:
                mine = estimate(sample, nh, miss, cen, all53, dname, dom, cfilt, key)
                ref = pkg[(strata, dname, key)]
                bad = {c: (mine.get(c, ""), ref[c]) for c in cols if mine.get(c, "") != ref[c]}
                assert not bad, (strata, dname, key, bad)
                checked += 1
    assert checked == 78 == sum(r["strata"] in (TEN, NINE) for r in est)
    ten = {(r["domain"], r["outcome"]): r for r in est if r["strata"] == TEN}
    broad_rows = [r for r in est if r["strata"].startswith(BROAD)]
    assert len(broad_rows) == 39
    broad = {(r["domain"], r["outcome"]): r for r in broad_rows}
    # the broader reading changes material and water codes only (protocol Change 3): other outcomes are unchanged
    same_cols = ["sample_k", "census_k", "the53_k", "field_pct", "field_ci_low", "field_ci_high"]
    for k, r in broad.items():
        if k[1] in ("O1", "O2p", "O2s", "O3", "O5", "O6", "O7w", "O7p", "O7s"):
            assert all(r[c] == ten[k][c] for c in same_cols), k
    m = re.fullmatch(re.escape(BROAD) + r": .*\((\d+) studies\)", broad_rows[0]["strata"])
    assert m and len({r["strata"] for r in broad_rows}) == 1
    broad_studies = int(m.group(1))

    # ---- 2. the package's reproduction file and the coded sample table ----
    def kn(rs, key="O1"):
        return f"{sum(r[key] * r['eligible'] for r in rs)}/{sum(r['eligible'] for r in rs)}"
    lines = [f"sample (eligible): {kn(smp)}", f"uncertain stratum (eligible, settled): {kn(unc)}",
             f"census stratum: {kn(cen)}", f"the 53: {kn(all53)}"]
    coded = {r["sid"]: r for r in csv.DictReader(open(CODED, encoding="utf-8"))}
    coded.update({r["sid"]: r for r in csv.DictReader(open(UNC_CODED, encoding="utf-8"))})
    assert set(coded) == {r["id"] for r in smp + unc}
    agree = all(r["O1"] == (int(coded[r["id"]]["wet_check_any"]) if r["eligible"] else 0) for r in smp + unc)
    lines.append(f"O1 agrees with the coded tables' wet_check_any for every sampled study: {agree}")
    assert REPRO.read_text(encoding="utf-8").strip().splitlines() == lines, lines

    # ---- 3. per-study and per-check counts ----
    per = list(csv.DictReader(open(PST, encoding="utf-8")))
    ps = [r for r in per if r["part"] == "sample"]
    p53 = [r for r in per if r["part"] == "coded53"]
    n_sets = len(list(csv.DictReader(open(PCH, encoding="utf-8"))))
    assert n_sets == sum(int(r["n_check_sets"]) for r in per)
    s = lambda rs, k: sum(int(r[k]) for r in rs)
    lvl = lambda v: sum(r["check_level"] == v for r in per)
    agr = list(csv.DictReader(open(AGR, encoding="utf-8")))
    full_studies = {int(r["studies"]) for r in agr if r["check"] == "full" and r["item"] in ("W1", "W2", "W6")}
    assert full_studies == {lvl("full")}
    rc = {r["name"]: r["value"] for r in csv.DictReader(open(RC, encoding="utf-8"))}
    d3_53 = [r["original_D3_value"].split(";") for r in p53]
    na53 = [r["original_D3_value"].split(";") for r in p53 if r["original_D3_status"] != "ambiguous"]
    count = lambda vs, v: sum(v in x for x in vs)
    # Figure 5d counts of the coded studies (no recoding) from the same original codes
    assert (count(d3_53, "confirmation_at_optimum"), count(d3_53, "new_conditions_prospective"),
            len(all53) - len(d3_53)) == (int(rc["at_optimum"]), int(rc["new_conditions"]), int(rc["no_wet_check"]))
    assert int(rc["studies_coded"]) == len(all53)

    # ---- 4. difference between predicted and measured values (one primary pair per study, printed values) ----
    gaps = list(csv.DictReader(open(GAP, encoding="utf-8")))
    gsum = {(r["group"], r["values"], r["measure"]): r for r in csv.DictReader(open(GSUM, encoding="utf-8"))}

    def describe(vals):
        vals = sorted(vals)
        q = statistics.quantiles(vals, n=4, method="inclusive")
        return {"n": str(len(vals)), "median": str(round(statistics.median(vals), 2)), "q1": str(round(q[0], 2)),
                "q3": str(round(q[2], 2)), "min": str(round(vals[0], 2)), "max": str(round(vals[-1], 2))}
    gd = {}
    for grp, part in (("sample", "sample"), ("the 53", "coded53")):
        d = [float(r["d_measured_minus_predicted"]) for r in gaps if r["part"] == part and r["primary"] == "1"
             and r["percent_metric"] == "1" and r["source"] in ("text", "table") and r["d_measured_minus_predicted"]]
        for meas, vals in (("d", d), ("|d|", [abs(x) for x in d])):
            ref = gsum[(grp, "printed values (text or table)", f"percent or fraction metric: {meas} in percentage points")]
            mine = describe(vals)
            assert all(mine[c] == ref[c] for c in mine), (grp, meas, mine, ref)
            gd[(grp, meas)] = ref

    def below(v):  # a negative median printed as "x points below"
        assert v.startswith("-"), v
        return v[1:]

    # ---- 5. (3): wet checks coded ambiguous left out ----
    w1 = {r["id"]: r for r in csv.DictReader(open(W1EST, encoding="utf-8"))}
    el = lambda r: r["eligible"]
    ten_sample = smp + unc
    amb = {}
    for key, w1id in (("O1", "A3_wet_any"), ("choice", "A3_wet_at_model_choice"), ("O1_na", None), ("choice_na", None)):
        amb[key] = estimate(ten_sample, n_h, miss10, cen, all53, "all eligible", el, lambda r: True, key)
        if w1id:  # reproduce the package values first (43.4% and 32.3%)
            ref = w1[w1id]
            got = amb[key]
            assert (got["field_pct"], got["field_ci_low"], got["field_ci_high"], got["census_k"], got["sample_k"],
                    got["bound_low_pct"], got["bound_high_pct"]) == (
                ref["combined_pct"], ref["combined_ci_low"], ref["combined_ci_high"], ref["census_k"], ref["sample_k"],
                ref["bound_low_pct"], ref["bound_high_pct"]), (key, got, ref)

    # ---- counts table ----
    def trio(stem, domain, outcome, reading, what):
        r = (broad if reading == "broader" else ten)[(domain, outcome)]
        note = "" if reading == "main" else "; broader reading (protocol Change 3 other reading)"
        return [(f"{stem}_pct", r["field_pct"], f"{what}, % ({domain}; ten strata{note})"),
                (f"{stem}_lo", r["field_ci_low"], f"{what}, lower 95% limit"),
                (f"{stem}_hi", r["field_ci_high"], f"{what}, upper 95% limit")]
    W, A = "with a wet check", "all eligible"
    CW, NW = "claims practical application, with a wet check", "no practical-application claim, with a wet check"
    C = [
        ("studies", len(per), "studies with a wet check (original coding, not recoded: ) re-read for what their checks tested"),
        ("studies_sample", len(ps), "of these, eligible sampled studies (uncertain stratum included; none there had a wet check)"),
        ("studies_53", len(p53), "of these, studies among the coded studies"),
        ("studies_census", s(p53, "census46"), "of the coded studies, studies in the census stratum (enter the field estimate)"),
        ("check_sets", n_sets, "check sets coded in the re-read studies"),
        ("check_full", lvl("full"), "studies with every item checked by a second instance (random draw, protocol Change 2)"),
        ("check_targeted", lvl("targeted"), "studies with targeted checks of items coded another or outside the range"),
        ("check_program", lvl("program_only"), "studies with program checks only"),
        ("disagree", sum(int(r["disagree"]) for r in agr), "checked items the checkers disagreed with"),
        ("cannot_verify", sum(int(r["cannot_verify"]) for r in agr), "checked items the checkers could not verify from the cited blocks (settled against the source text: five by reopening the slices, one already coded ambiguous kept on its program-verified quotations)"),
        ("broader_studies", broad_studies, "studies whose items change under the broader reading (all trained on compiled data; label of the sensitivity rows)"),
        ("changed", s(per, "O2"), "re-read studies with a check set using another water, pollutant, material, or scale"),
        ("changed_sample", s(ps, "O2"), "of these, sampled studies"),
        ("changed_53", s(p53, "O2"), "of these, studies among the coded studies"),
        ("changed_ai", s(per, "O7"), "studies in which such a set printed an AI model's prediction beside the measurement (counted after the estimates were seen)"),
        ("changed_ai_sample", s(ps, "O7"), "of these, sampled studies"),
        ("changed_ai_53", s(p53, "O7"), "of these, studies among the coded studies"),
        ("water", s(per, "O2w"), "re-read studies with a check set in another water"),
        ("water_coded", s(p53, "O2w"), "of these, coded studies"),
        ("water_sample", s(ps, "O2w"), "of these, sampled studies"),
        ("water_ai", s(per, "O7w"), "of these, studies whose other-water set printed an AI model's prediction beside the measurement"),
        ("scale_sample", int(ten[(W, "O2s")]["sample_k"]), "sampled studies with a wet check that ran a check at another scale"),
        ("scale_sample_n", int(ten[(W, "O2s")]["sample_n"]), "sampled studies with a wet check (denominator of the scale count)"),
        ("scale_53", int(ten[(W, "O2s")]["the53_k"]), "studies among the coded studies that ran a check at another scale"),
        ("noclaim_wet_read", int(ten[(NW, "O2w")]["studies_read_in_domain"]), "eligible studies with a wet check and without the practical-application claim that were read (census part and sample)"),
        ("noclaim_wet_water", int(ten[(NW, "O2w")]["sample_k"]) + int(ten[(NW, "O2w")]["census_k"]), "of these, studies with a check in another water"),
    ]
    C += trio("wet_same", W, "O3", "main", "stayed in the training system (every set with all four items the same)")
    C += trio("wet_chg", W, "O2", "main", "changed an item (another water, pollutant, material, or scale in a set)")
    C += trio("wet_chg_b", W, "O2", "broader", "changed an item")
    C += trio("wet_unst", W, "O4", "main", "an item not stated and none changed")
    C += trio("wet_poll", W, "O2p", "main", "changed the pollutant")
    C += trio("wet_mat", W, "O2m", "main", "changed the material")
    C += trio("wet_mat_b", W, "O2m", "broader", "changed the material")
    C += trio("wet_water", W, "O2w", "main", "changed the water")
    C += trio("wet_water_b", W, "O2w", "broader", "changed the water")
    C += trio("wet_out", W, "O5", "main", "a numeric input at a check outside the training or design range")
    C += trio("wet_aipair", W, "O6", "main", "printed an AI model's prediction beside the measured value")
    C += trio("wet_chg_ai", W, "O7", "main", "changed an item in a set that printed an AI prediction beside the measurement")
    C += trio("wet_chg_ai_b", W, "O7", "broader", "changed an item in a set that printed an AI prediction beside the measurement")
    C += trio("all_chg", A, "O2", "main", "changed an item")
    C += trio("all_chg_b", A, "O2", "broader", "changed an item")
    C += trio("all_water", A, "O2w", "main", "changed the water")
    C += trio("all_water_b", A, "O2w", "broader", "changed the water")
    C += trio("all_chg_ai", A, "O7", "main", "changed an item in a set that printed an AI prediction beside the measurement")
    C += trio("all_chg_ai_b", A, "O7", "broader", "changed an item in a set that printed an AI prediction beside the measurement")
    C += trio("cl_wet_chg", CW, "O2", "main", "changed an item")
    C += trio("cl_wet_chg_b", CW, "O2", "broader", "changed an item")
    C += trio("ncl_wet_chg", NW, "O2", "main", "changed an item")
    C += trio("ncl_wet_chg_b", NW, "O2", "broader", "changed an item")
    C += trio("cl_wet_water", CW, "O2w", "main", "changed the water")
    sd, sa, cd, ca = gd[("sample", "d")], gd[("sample", "|d|")], gd[("the 53", "d")], gd[("the 53", "|d|")]
    C += [
        ("gap_n_sample", sd["n"], "sampled studies whose primary predicted-measured pair is printed as a percentage or fraction (text or table)"),
        ("gap_med_sample", below(sd["median"]), "median of measured minus predicted, percentage points below the prediction (sample)"),
        ("gap_q1_sample", sd["q1"].replace("-", MINUS), "lower quartile of measured minus predicted, percentage points (sample)"),
        ("gap_q3_sample", sd["q3"].replace("-", MINUS), "upper quartile of measured minus predicted, percentage points (sample)"),
        ("gap_absmed_sample", sa["median"], "median absolute difference, percentage points (sample)"),
        ("gap_absmax_sample", sa["max"], "largest absolute difference, percentage points (sample)"),
        ("gap_n_53", cd["n"], "studies among the coded studies with such a pair"),
        ("gap_med_53", below(cd["median"]), "median of measured minus predicted, percentage points below the prediction (the coded studies)"),
        ("gap_absmed_53", ca["median"], "median absolute difference, percentage points (the coded studies)"),
        # (3): wet checks coded ambiguous count as reported; the values without them
        ("amb_sample", sum(r["amb"] for r in smp + unc), "eligible sampled studies whose wet check was coded ambiguous"),
        ("amb_53", sum(r["amb"] for r in all53), "studies among the coded studies whose wet check was coded ambiguous"),
        ("noamb_any_pct", amb["O1_na"]["field_pct"], "eligible studies with a wet check of any kind if those coded ambiguous are left out, % (ten strata)"),
        ("noamb_any_lo", amb["O1_na"]["field_ci_low"], "lower 95% limit"),
        ("noamb_any_hi", amb["O1_na"]["field_ci_high"], "upper 95% limit"),
        ("noamb_choice_pct", amb["choice_na"]["field_pct"], "eligible studies with a check at a condition or material chosen by the model (optimum, proposed material, real-water test) if ambiguous ones are left out, % (ten strata)"),
        ("noamb_choice_lo", amb["choice_na"]["field_ci_low"], "lower 95% limit"),
        ("noamb_choice_hi", amb["choice_na"]["field_ci_high"], "upper 95% limit"),
        ("noamb_optimum_53", count(na53, "confirmation_at_optimum"), "of the coded studies, studies that re-ran the optimum if ambiguous wet checks are left out (Figure 5d: rc:at_optimum)"),
        ("noamb_newcond_53", count(na53, "new_conditions_prospective"), "of the coded studies, studies that tested new conditions if ambiguous wet checks are left out (rc:new_conditions)"),
        ("noamb_none_53", len(all53) - len(na53), "of the coded studies, studies with no wet check if ambiguous ones are left out (rc:no_wet_check)"),
    ]

    # ---- Table S15 ----
    order = [W, A, "claims practical application", "no practical-application claim", CW, NW]
    dlab = {W: ("With a wet check", "有湿实验检验"), A: ("All eligible", "全部符合条件"),
            "claims practical application": (CLAIM[0].upper() + CLAIM[1:], CLAIM_ZH),
            "no practical-application claim": ("No " + CLAIM, "无" + CLAIM_ZH),
            CW: (CLAIM[0].upper() + CLAIM[1:] + ", with a wet check", CLAIM_ZH + "，有湿实验检验"),
            NW: ("No " + CLAIM + ", with a wet check", "无" + CLAIM_ZH + "，有湿实验检验")}
    olab = {"O1": ("Any wet check", "任一湿实验检验"), "O2": ("Changed: any of the four", "换用：四项中任一"),
            "O2w": ("Changed: water", "换用：水"), "O2p": ("Changed: pollutant", "换用：污染物"),
            "O2m": ("Changed: material", "换用：材料"), "O2s": ("Changed: scale", "换用：规模"),
            "O3": ("Training system", "训练体系内"), "O4": ("Not stated", "未说明"),
            "O5": ("Outside the range", "超出范围"), "O6": ("AI prediction and measurement", "AI 预测与实测"),
            "O7": ("Changed, with AI prediction and measurement in that set (counted after the estimates)",
                   "换用，且换用的那一组有 AI 预测与实测（看过估计后加的计数）")}
    tcols = ["field_pct", "field_ci_low", "field_ci_high", "bound_low_pct", "bound_high_pct", "frame_only_pct",
             "frame_ci_low", "frame_ci_high", "census_k", "census_n", "sample_k", "sample_n", "the53_k", "the53_n",
             "the53_pct", "the53_ci_low", "the53_ci_high"]
    trows = []
    for dn in order:
        for reading, src in (("main", ten), ("broader", broad)):
            for oc in [o for o in OKEYS if o in olab]:
                r = src.get((dn, oc))
                if r is None:
                    continue
                if reading == "broader" and all(r[c] == ten[(dn, oc)][c] for c in tcols):
                    continue  # the broader reading is shown only where it changes the row
                lab, lab_zh = dlab[dn]
                if reading == "broader":
                    lab, lab_zh = lab + "; broader reading", lab_zh + "；较宽读法"
                show = int(r["sample_k"] != "0" and r["sample_k"] != r["sample_n"])
                assert show == int(not r["note"].startswith("sample has")), (dn, oc)
                trows.append(dict({"reading": reading, "domain": dn, "outcome": oc, "domain_label": lab,
                                   "domain_label_zh": lab_zh, "outcome_label": olab[oc][0],
                                   "outcome_label_zh": olab[oc][1], "show_field_ci": show},
                                  **{c: r[c] for c in tcols}))
    # rows where no sampled study has the outcome (caption: another scale; another water without the claim)
    hidden = [(t["domain"], t["outcome"]) for t in trows if not t["show_field_ci"]]
    assert sorted(hidden) == sorted([(A, "O2s"), (W, "O2s"), ("no practical-application claim", "O2w"), (NW, "O2w")]), hidden
    C.append(("table_s15_rows", len(trows), "rows of Table S15 (ten strata; broader-reading rows only where the reading changes the row)"))

    # ---- values printed in the integration draft v2 (main text "wet", SI S12, SI S6.5 sentence): must reproduce ----
    # (noamb_choice_pct 27.0 -> 27.1 and noamb_none_53 24 -> 23 since )
    EXPECT = {"studies": "73", "studies_sample": "41", "studies_53": "32", "studies_census": "29", "check_sets": "107",
              "check_full": "24", "check_targeted": "19", "check_program": "30", "disagree": "0", "cannot_verify": "6",
              "broader_studies": "6", "changed": "16", "changed_sample": "8", "changed_53": "8", "changed_ai": "7",
              "changed_ai_sample": "4", "changed_ai_53": "3", "water": "5", "water_coded": "2", "water_sample": "3", "water_ai": "0", "scale_sample": "0",
              "scale_sample_n": "41", "scale_53": "2", "noclaim_wet_read": "28", "noclaim_wet_water": "0",
              "wet_same_pct": "46.9", "wet_same_lo": "34.5", "wet_same_hi": "59.7",
              "wet_chg_pct": "20.0", "wet_chg_lo": "11.7", "wet_chg_hi": "32.1",
              "wet_chg_b_pct": "23.0", "wet_chg_b_lo": "14.3", "wet_chg_b_hi": "34.8",
              "wet_unst_pct": "33.1", "wet_unst_lo": "22.5", "wet_unst_hi": "45.8",
              "wet_poll_pct": "9.6", "wet_poll_lo": "4.4", "wet_poll_hi": "19.9",
              "wet_mat_pct": "7.7", "wet_mat_lo": "3.3", "wet_mat_hi": "17.2",
              "wet_mat_b_pct": "11.0", "wet_mat_b_lo": "5.5", "wet_mat_b_hi": "20.8",
              "wet_water_pct": "7.1", "wet_water_lo": "2.8", "wet_water_hi": "16.8",
              "wet_water_b_pct": "7.5", "wet_water_b_lo": "3.1", "wet_water_b_hi": "17.0",
              "wet_out_pct": "12.4", "wet_out_lo": "6.2", "wet_out_hi": "23.2",
              "wet_aipair_pct": "65.5", "wet_aipair_lo": "52.3", "wet_aipair_hi": "76.6",
              "wet_chg_ai_pct": "9.6", "wet_chg_ai_lo": "4.3", "wet_chg_ai_hi": "20.1",
              "wet_chg_ai_b_pct": "12.9", "wet_chg_ai_b_lo": "6.6", "wet_chg_ai_b_hi": "23.6",
              "all_chg_pct": "8.7", "all_chg_lo": "5.0", "all_chg_hi": "14.7",
              "all_chg_b_pct": "10.0", "all_chg_b_lo": "6.1", "all_chg_b_hi": "15.9",
              "all_water_pct": "3.1", "all_water_lo": "1.2", "all_water_hi": "7.7",
              "all_water_b_pct": "3.2", "all_water_b_lo": "1.3", "all_water_b_hi": "7.7",
              "all_chg_ai_pct": "4.2", "all_chg_ai_lo": "1.9", "all_chg_ai_hi": "9.1",
              "all_chg_ai_b_pct": "5.6", "all_chg_ai_b_lo": "2.9", "all_chg_ai_b_hi": "10.7",
              "cl_wet_chg_pct": "19.7", "cl_wet_chg_lo": "9.7", "cl_wet_chg_hi": "36.0", "cl_wet_chg_b_pct": "24.6",
              "ncl_wet_chg_pct": "20.3", "ncl_wet_chg_lo": "8.9", "ncl_wet_chg_hi": "40.0", "ncl_wet_chg_b_pct": "21.0",
              "cl_wet_water_pct": "13.0", "cl_wet_water_lo": "5.2", "cl_wet_water_hi": "29.0",
              "gap_n_sample": "23", "gap_med_sample": "0.63", "gap_q1_sample": MINUS + "2.08",
              "gap_q3_sample": MINUS + "0.06", "gap_absmed_sample": "1.08", "gap_absmax_sample": "8.0",
              "gap_n_53": "17", "gap_med_53": "0.58", "gap_absmed_53": "1.2",
              "amb_sample": "8", "amb_53": "3", "noamb_any_pct": "35.3", "noamb_any_lo": "27.5", "noamb_any_hi": "44.0",
              "noamb_choice_pct": "27.1", "noamb_choice_lo": "20.0", "noamb_choice_hi": "35.5",
              "noamb_optimum_53": "19", "noamb_newcond_53": "11", "noamb_none_53": "23"}
    got = {n: str(v) for n, v, _ in C}
    assert len(got) == len(C), "duplicate token names"
    bad = {k: (got.get(k), v) for k, v in EXPECT.items() if got.get(k) != v}
    assert not bad, bad

    with open(out / OUT_COUNTS, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["name", "value", "definition"])
        w.writerows(C)
    with open(out / OUT_TABLE, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(trows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(trows)
    print(f"reproduced {checked} package estimate rows (ten and nine strata) and the package reproduction file; "
          f"{len(EXPECT)} printed values match")
    print(f"wrote {out / OUT_COUNTS} ({len(C)} rows) and {out / OUT_TABLE} ({len(trows)} rows)")


if __name__ == "__main__":
    main()
