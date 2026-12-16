#!/usr/bin/env python3
"""Gap-fill package W1, part A (2026-12-13): field-level estimates of further coded indicators, with the estimator of
the published "none of the six" share (scripts/sample100_20261122/estimate.py: design_estimate, wilson_eff, bootstrap,
census_rows, N_H, NOT_OBTAINED*). No new reading; inputs are the existing coded tables:
  data/tables/sample100_coded_20261122.csv     95 sample studies (93 eligible), nine strata
  data/tables/uncertain15_coded_20261207.csv   13 uncertain records read (2 eligible), tenth stratum
  data/coded_studies/coded_studies.csv + env_studies.csv (via scripts/figures/env_common.load): the census studies (45; 46 before of 2026-12-15)
  data/tables/wos_screening_20261122.csv       year, journal and screening process family of every record
Step 0 reruns estimate.run() into the work folder and compares the files byte for byte with the published tables.
Every indicator is a pair of feature columns (domain, outcome) of the study-level table, so that any number can be
recomputed from fieldest_A_study_features.csv and fieldest_A_components_by_stratum.csv.

Runs on the build computer build mirror (numpy). One command, from the repository root:
  PY=<env python> $PY -I scripts/field_estimates/fieldest_part_a_field_estimates.py --out <dir>
Writes into --out (default data/field_estimates) and scripts/field_estimates/repro/.
"""
import argparse, ast, csv, math, re, sys, warnings
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts/sample100_20261122"))
sys.path.insert(0, str(ROOT / "scripts/figures"))
import estimate as E  # noqa: E402  (also imports numpy, env_common, ci)
import env_common as ec  # noqa: E402

T = ROOT / "data/tables"
K6 = ["toc_cod", "products", "bioassay", "real_water", "byproducts", "leaching"]
K6_LABEL = dict(zip(K6, [lab for lab, _ in ec.CHECKS]))
CLAIMS = ["practical_application", "environmentally_friendly", "safe_or_detoxified"]
PROSP = {"new_conditions_prospective", "new_material_tested", "real_water_challenge", "other_lab_or_scale"}
PERIODS = [("p_le2021", "2021 or earlier"), ("p_2022_2024", "2022-2024"), ("p_2025_2027", "2025-2027")]
GROUPS = [("g_persulfate", "persulfate"), ("g_photocatalysis", "photocatalysis"), ("g_other", "other")]
SRCGRP = [("s_own", "own experiments (with mixed)"), ("s_lit", "literature compiled"),
          ("s_other", "simulated or plant operation")]
FOURJ = [("j_four", "Water Res., ES&T, J. Hazard. Mater., Chem. Eng. J."), ("j_other", "other journals")]
DESIGN_FEATURES = {k for k, _ in PERIODS + GROUPS + FOURJ} | {"all"}
CENSUS_NOTE = {
    "A0": "published census part (env_common)",
    "A1": "C1 as coded for the 53 (coded_studies.csv, corrections_20261211.json applied); same value set as the sample",
    "A2": "D1 as coded for the 53; one census study coded 'other' falls under none of the three",
    "A3": "D3 only; the 53's separate field 'model-proposed material made' (A2) is not coded in the sample and is not used",
    "A4": "H2 any halide and the published by-product check; the main text's 13 deliberate-halide studies are a later grouping of the 53 only, not used",
    "A5": "H12 with status reported (rule 5) and the published six checks",
    "A6": "B1 as coded; exclusive categories by the exact value set",
    "A7": "year, journal and screening process family from the WoS record for every study; data source from B1",
    "A8": "rule S (fields coded in both layers) for the census as for the sample",
}
MIN_N = 10  # a cell with fewer studies read gives counts only (task brief, item 7; applied to every row)


def literal_from(path, name):
    """The literal assigned to `name` at module level of a script (read with ast, so the definition is the source's)."""
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise KeyError(name)


# Figure 2a endpoint groups (target loss TL, TOC/COD/bulk CB) and the four journals of SI Table S9, read from the scripts
TL = literal_from(ROOT / "scripts/figures/fig2_env_funnel.py", "TL")
CB = literal_from(ROOT / "scripts/figures/fig2_env_funnel.py", "CB")
FOUR = literal_from(ROOT / "scripts/build_si_counts_20261125.py", "FOUR")


def jnorm(j):  # as build_si_counts_20261125.py
    return re.sub(r"\s+", " ", j.strip().lower().replace("&amp;", "&"))


def period(y):  # as draw_sample100_20261122.yg
    y = int(y)
    return "p_le2021" if y <= 2021 else ("p_2022_2024" if y <= 2024 else "p_2025_2027")


def fam(s):  # as draw_sample100_20261122.fam (screening process family of the abstract)
    f = {x.strip() for x in s.split(";")}
    return "g_persulfate" if "persulfate" in f else ("g_photocatalysis" if "photocatalysis" in f else "g_other")


def V(r, f):
    return {x for x in (r.get(f + "_value") or "").split(";") if x}


def read(p):
    return list(csv.DictReader(open(p, encoding="utf-8")))


# ----------------------------------------------------------------------------------------------- evidence ladder
# Main text, section "An environmental evidence ladder", and Figure 1b (scripts/figures/fig1_framework.py STEPS).
# Rung 1 screening candidate: a model score within its stated domain. Rung 2 optimized setting: a measured run at the
# setting the model chose. Rung 3 cleaner water: TOC or COD (same reaction time; residual oxidant measured or removed
# without interfering), products, bioassay, real water, by-products where halides are present (products take the place
# of carbon where the target is too dilute or the matrix too rich in organic carbon). Rung 4 deployable treatment:
# dissolved metal against a named limit, energy and chemicals per volume, held-out groups or another laboratory.
# Each rung also needs the rungs before it. Item states: met, not_met, undetermined (a condition the coding does not
# record), na (does not apply; counts as met). Rule S uses only fields coded in both the sample and the 53 (it is the
# rule of the field estimate); rule F also uses the round-2 fields coded only for the 53 (H3, H4, H5, H10).
RUN_AT_CHOICE = {"confirmation_at_optimum", "new_material_tested", "real_water_challenge"}


def rung_state(items):
    s = list(items.values())
    if "not_met" in s:
        return "not_met"
    if "undetermined" in s:
        return "undetermined"
    return "met"


def ladder(r, ch, halide, rule, env=None):
    """ch: six checks (0/1); returns per-item states, rung states, level (1-4) and level category."""
    d3 = V(r, "D3") - {"none_found"}
    d1 = V(r, "D1")
    it = {}
    # rung 2
    it["r2_run_at_choice"] = "met" if d3 & RUN_AT_CHOICE else "not_met"
    # rung 3
    toc, prod = ch["toc_cod"], ch["products"]
    if rule == "S":
        it["r3_carbon"] = "undetermined" if (toc or prod) else "not_met"
        it["r3_oxidant"] = "undetermined"
    else:
        h10 = env["H10_value"]
        if toc and h10 == "same_time":
            it["r3_carbon"] = "met"
        elif toc and (h10 in ("unclear", "", "not_applicable") or env["H10_status"] == "ambiguous"):
            it["r3_carbon"] = "undetermined"
        elif prod:
            it["r3_carbon"] = "undetermined"
        else:
            it["r3_carbon"] = "not_met"
        if not ec.oxidant_added(env):
            it["r3_oxidant"] = "na"
        elif ec.resid(env):
            it["r3_oxidant"] = "met"
        elif env["H3_value"] in ("quenched_before_analysis", ""):
            it["r3_oxidant"] = "undetermined"
        else:
            it["r3_oxidant"] = "not_met"
    it["r3_products"] = "met" if prod else "not_met"
    it["r3_bioassay"] = "met" if ch["bioassay"] else "not_met"
    it["r3_real_water"] = "met" if ch["real_water"] else "not_met"
    it["r3_byproducts_if_halide"] = ("met" if ch["byproducts"] else "not_met") if halide else "na"
    # rung 4
    h6 = r.get("H6_value", "")
    it["r4_metal_limit"] = "na" if h6 == "not_applicable" else ("met" if h6 == "compared_to_limit" else "not_met")
    if rule == "S":
        it["r4_energy_chem_per_volume"] = "undetermined"
    else:
        h5 = V(env, "H5")
        it["r4_energy_chem_per_volume"] = "undetermined" if h5 & {"eeo", "energy_per_volume", "cost"} else "not_met"
    if "grouped_split" in d1 or "other_lab_or_scale" in d3:
        it["r4_heldout_or_other_lab"] = "met"
    elif "external_dataset" in d1:
        it["r4_heldout_or_other_lab"] = "undetermined"
    else:
        it["r4_heldout_or_other_lab"] = "not_met"
    rs = {k: rung_state({i: s for i, s in it.items() if i.startswith(f"r{k}_")}) for k in (2, 3, 4)}
    level, nxt = 1, ""
    for k in (2, 3, 4):
        if rs[k] == "met":
            level = k
            continue
        nxt = rs[k]
        break
    cat = f"L{level}" + ("_next_undetermined" if nxt == "undetermined" else "")
    return it, rs, level, nxt, cat


# ------------------------------------------------------------------------------------------------ features
def features(r, layer, design, env=None):
    """0/1 features of one study. layer: 'frame' (sample or uncertain row) or 'census' (env_common row)."""
    if layer == "census":
        ch = {k: int(bool(fn(r))) for k, (_, fn) in zip(K6, ec.CHECKS)}
        treat, halide = int(bool(ec.treat(r))), int(bool(ec.halide(r)))
        cl = {c: int(bool(ec.claim(r, c))) for c in CLAIMS}
    else:
        ch = {k: int(r[k]) for k in K6}
        treat, halide = int(r["treat"]), int(r["halide_present"])
        cl = {c: int(r[f"claim_{c}"]) for c in CLAIMS}
    f = {"all": 1, **ch}
    six = sum(ch.values())
    f["none"], f["treat"] = int(six == 0), treat
    for k in range(7):
        f[f"six_eq_{k}"] = int(six == k)
    c1 = V(r, "C1")
    f["ep_target_loss"] = int(bool(c1 & TL))
    f["ep_tocod_bulk"] = int(bool(c1 & CB))
    f["ep_target_no_tocod"] = int(bool(c1 & TL) and not c1 & CB)
    f["ep_target_and_tocod"] = int(bool(c1 & TL) and bool(c1 & CB))
    f["ep_tocod_no_target"] = int(bool(c1 & CB) and not c1 & TL)
    f["ep_other_only"] = int(not c1 & (TL | CB))
    d1 = V(r, "D1")
    rcv, grp, ext = bool(d1 & {"random_split", "k_fold_cv"}), "grouped_split" in d1, "external_dataset" in d1
    f["val_random_cv_only"] = int(rcv and not grp and not ext)
    f["val_grouped"], f["val_external"] = int(grp), int(ext)
    f["val_grouped_or_external"] = int(grp or ext)
    f["val_none_of_three"] = int(not (rcv or grp or ext))
    f["val_status_ambiguous"] = int(r.get("D1_status") == "ambiguous")
    d3 = V(r, "D3") - {"none_found"}
    f["wet_any"] = int(bool(d3))
    f["wet_prospective"] = int(bool(d3 & PROSP))
    f["wet_optimum_only"] = int(d3 == {"confirmation_at_optimum"})
    f["wet_at_model_choice"] = int(bool(d3 & RUN_AT_CHOICE))
    f["wet_none"] = int(not d3)
    f["halide"] = halide
    for c in CLAIMS:
        f[f"claim_{c}"] = cl[c]
    f["claim_any"] = int(any(cl.values()))
    b1 = V(r, "B1")
    f["src_own_experiments"] = int(b1 == {"own_experiments"})
    f["src_mixed"] = int(b1 == {"mixed"})
    f["src_literature_compiled"] = int(b1 == {"literature_compiled"})
    f["src_simulated"] = int(b1 == {"simulated"})
    f["src_plant_operation"] = int(b1 == {"plant_operation"})
    f["src_more_than_one"] = int(len(b1) > 1)
    f["src_not_coded"] = int(not b1)
    sg = "s_own" if b1 & {"own_experiments", "mixed"} else ("s_lit" if "literature_compiled" in b1 else "s_other")
    for k, _ in SRCGRP:
        f[k] = int(sg == k)
    for k, _ in PERIODS:
        f[k] = int(design["period"] == k)
    for k, _ in GROUPS:
        f[k] = int(design["group"] == k)
    f["j_four"], f["j_other"] = int(design["four"]), int(not design["four"])
    it, rs, level, nxt, cat = ladder(r, ch, halide, "S", env)
    f["lad_L1"] = int(level == 1)
    f["lad_L2_rung3_not_met"] = int(level == 2 and nxt == "not_met")
    f["lad_L2_rung3_undetermined"] = int(level == 2 and nxt == "undetermined")
    f["lad_rung3_items_no_not_met"] = int(rs[3] != "not_met")
    assert level <= 2  # rule S cannot meet rung 3 (residual oxidant is not coded in the sample)
    return f, (it, rs, level, nxt, cat)


# ------------------------------------------------------------------------------------------------ indicators
def indicators():
    """(id, item, domain feature, outcome feature, short label)."""
    I = [("A0_none_all", "A0", "all", "none", "none of the six (published)"),
         ("A0_none_treat", "A0", "treat", "none", "none of the six among treatment claimants (published)")]
    for o, lab in [("ep_target_loss", "models a target loss (parent, colour or rate constant)"),
                   ("ep_tocod_bulk", "models TOC, COD or another bulk measure"),
                   ("ep_target_no_tocod", "models a target loss and no TOC/COD/bulk measure"),
                   ("ep_target_and_tocod", "models a target loss and a TOC/COD/bulk measure"),
                   ("ep_tocod_no_target", "models TOC/COD/bulk and no target loss"),
                   ("ep_other_only", "models neither (other quantity only)")]:
        I.append((f"A1_{o}", "A1", "all", o, lab))
    for o, lab in [("val_random_cv_only", "random split or CV only"), ("val_grouped", "grouped split"),
                   ("val_external", "external data"), ("val_grouped_or_external", "grouped split or external data"),
                   ("val_none_of_three", "none of random/CV, grouped, external"),
                   ("val_status_ambiguous", "validation coded ambiguous (split stated without how it was drawn, or conflicting)")]:
        I.append((f"A2_{o}", "A2", "all", o, lab))
    for o, lab in [("wet_any", "any wet check (D3 other than none_found)"),
                   ("wet_prospective", "prospective wet check (new conditions, new material, real-water test, other lab or scale)"),
                   ("wet_optimum_only", "wet check only a run at the model-selected optimum"),
                   ("wet_at_model_choice", "a run at the condition or material the model chose (optimum, proposed material, real-water test)")]:
        I.append((f"A3_{o}", "A3", "all", o, lab))
    I.append(("A4_halide", "A4", "all", "halide", "halide in the test water (H2)"))
    I.append(("A4_byproducts_in_halide", "A4", "halide", "byproducts", "by-products of concern measured, among studies with a halide"))
    for c in CLAIMS:
        I.append((f"A5_claim_{c}", "A5", "all", f"claim_{c}", f"claims {c}"))
    I.append(("A5_claim_any", "A5", "all", "claim_any", "any of the three claims"))
    for c in CLAIMS:
        for k in range(7):
            I.append((f"A5_{c}_six_eq_{k}", "A5", f"claim_{c}", f"six_eq_{k}", f"claims {c}: {k} of six checks"))
    I.append(("A5_safe_bioassay", "A5", "claim_safe_or_detoxified", "bioassay", "claims safe or detoxified: toxicity bioassay"))
    for o, lab in [("src_own_experiments", "own experiments"), ("src_mixed", "mixed (own plus literature)"),
                   ("src_literature_compiled", "literature compiled"), ("src_simulated", "simulated"),
                   ("src_plant_operation", "plant operation"), ("src_more_than_one", "more than one value coded")]:
        I.append((f"A6_{o}", "A6", "all", o, lab))
    for grouping in (PERIODS, GROUPS, SRCGRP, FOURJ):
        for d, dlab in grouping:
            for o in K6 + ["none"]:
                I.append((f"A7_{d}_{o}", "A7", d, o, f"{dlab}: {K6_LABEL.get(o, 'None of the six')}"))
    for o, lab in [("lad_L1", "rung 1 only (no measured run at the chosen setting)"),
                   ("lad_L2_rung3_not_met", "rung 2; a rung-3 item not met"),
                   ("lad_L2_rung3_undetermined", "rung 2; rung 3 undetermined (no rung-3 item not met)"),
                   ("lad_rung3_items_no_not_met", "no rung-3 item not met, whatever rung 2 (information)"),
                   ("wet_none", "wider reading of rung 2 (any wet check counts): studies left at rung 1")]:
        I.append((f"A8_{o}", "A8", "all", o, lab))
    return I


def pct(x):
    return "" if x != x else f"{100 * x:.1f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "data/field_estimates"))
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rep = HERE / "repro"
    rep.mkdir(exist_ok=True)
    warnings.filterwarnings("ignore", category=RuntimeWarning)

    sample = read(T / "sample100_coded_20261122.csv")
    unc = read(T / "uncertain15_coded_20261207.csv")
    ids = {r["sid"]: r for r in read(ROOT / "data/field_sample/ids.csv")}
    scr = read(T / "wos_screening_20261122.csv")
    sdoi = {r["DOI"].lower(): r for r in scr if r["DOI"]}
    usamp = {f"U{int(r['order']):02d}": r for r in read(ROOT / "data/uncertain_records/uncertain15_sample_20261201.csv")}

    # ---- step 0: reproduce the published tables with estimate.run (same inputs, same code)
    coded = {r["sid"] for r in sample}
    missing9 = [(s, ids[s]["stratum"]) for s in E.NOT_OBTAINED if s not in coded]
    E.run(sample, missing9, rep / "repro_sample100_estimates_20261122.csv", "nine strata (reproduction)")
    E.N_H[E.UNC_STRATUM] = E.UNC_N
    missing10 = missing9 + [(s, E.UNC_STRATUM) for s in E.NOT_OBTAINED_UNC if s not in {r["sid"] for r in unc}]
    E.run(sample + unc, missing10, rep / "repro_sample100_estimates_10strata_20261207.csv", "ten strata (reproduction)")
    repro = []
    for mine, pub in [("repro_sample100_estimates_20261122.csv", "sample100_estimates_20261122.csv"),
                      ("repro_sample100_estimates_10strata_20261207.csv", "sample100_estimates_10strata_20261207.csv")]:
        same = (rep / mine).read_bytes() == (T / pub).read_bytes()
        repro.append({"check": "rerun of estimate.run() against the published table", "published": f"data/tables/{pub}",
                      "recomputed": f"scripts/field_estimates/repro/{mine}", "match": same})

    # ---- design variables; frame strata as drawn
    NH = Counter((period(r["year"]), fam(r["aop_family"])) for r in scr if r["decision"] == "include" and r["known_coded53"] == "no")
    for h, n in E.N_H.items():
        if h != E.UNC_STRATUM:
            p, g = h.split("|")
            key = ({"a_<=2021": "p_le2021", "b_2022-2024": "p_2022_2024", "c_2025-2027": "p_2025_2027"}[p], "g_" + g)
            assert NH[key] == n, (h, NH[key], n)

    def design_of_doi(doi, year=None, journal=None):
        s = sdoi[doi.lower()]
        return {"period": period(year or s["year"]), "group": fam(s["aop_family"]),
                "four": jnorm(journal or s["journal"]) in FOUR}

    units = []  # frame units (sample + uncertain)
    for r in sample:
        p, g = r["stratum"].split("|")
        dz = {"period": {"a_<=2021": "p_le2021", "b_2022-2024": "p_2022_2024", "c_2025-2027": "p_2025_2027"}[p],
              "group": "g_" + g, "four": jnorm(r["journal"]) in FOUR}
        assert dz == design_of_doi(r["DOI"], r["year"], r["journal"]), r["sid"]
        units.append(("sample", r, dz))
    for r in unc:
        units.append(("uncertain", r, design_of_doi(r["DOI"], r["year"], r["journal"])))
    all53, cen = E.census_rows()
    assert len(cen) == 45  # 46 before (one census study retracted)

    frows, fdetail = [], []
    for layer, r, dz in units:
        f, lad = features(r, "frame", dz)
        # the recomputed columns equal the derived columns of the coded table (scripts/sample100_20261122/aggregate.py)
        assert all(f[f"claim_{c}"] == int(r[f"claim_{c}"]) for c in CLAIMS), r["sid"]
        assert int(bool(V(r, "D1") & {"random_split", "k_fold_cv"})) == int(r["val_random_or_cv"]), r["sid"]
        assert f["val_grouped"] == int(r["val_grouped"]) and f["val_external"] == int(r["val_external"]), r["sid"]
        assert f["wet_any"] == int(r["wet_check_any"]) and f["halide"] == int(r["halide_present"]), r["sid"]
        assert f["none"] == int(r["none"]), r["sid"]
        row = {"layer": layer, "id": r["sid"], "doi": r["DOI"], "stratum": r["stratum"], "eligible": int(r["eligible"]),
               "N_h": E.N_H[r["stratum"]], **f}
        frows.append(row)
        fdetail.append((row, r, lad))
    nh = Counter(r["stratum"] for r in frows)
    for r in frows:
        r["n_h_read"] = nh[r["stratum"]]
        r["weight"] = E.N_H[r["stratum"]] / nh[r["stratum"]]
    crows, cdetail = [], []
    for r in cen:
        dz = design_of_doi(r["doi"])
        f, lad = features(r, "census", dz, env=r)
        row = {"layer": "census", "id": r["key"], "doi": r["doi"], "stratum": "census", "eligible": 1, "N_h": "",
               "n_h_read": "", "weight": 1.0, **f}
        crows.append(row)
        cdetail.append((row, r, lad))
    # census six checks equal the published census part (Table S7: 27/45 none, 25/39 among claimants; 28/46 and 26/40
    # before )
    assert sum(r["none"] for r in crows) == 27 and sum(r["treat"] for r in crows) == 39
    assert sum(r["none"] for r in crows if r["treat"]) == 25

    # missing studies (not obtained): stratum and design variables
    mrows = []
    for s, h in missing10:
        if s.startswith("U"):
            u = usamp[s]
            dz = design_of_doi(u["doi"], u["year"], u["journal"])
        else:
            dz = design_of_doi(ids[s]["DOI"], ids[s]["year"], ids[s]["journal"])
        mrows.append({"id": s, "stratum": h, "design": dz})

    def dz_member(dz, d):
        if d == "all":
            return 1
        if d.startswith("p_"):
            return int(dz["period"] == d)
        if d.startswith("g_"):
            return int(dz["group"] == d)
        return int(dz["four"]) if d == "j_four" else int(not dz["four"])

    res, comp = [], []
    for iid, item, d, o, lab in indicators():
        rows = [{"stratum": r["stratum"], "eligible": r["eligible"], "_d": r[d], "_y": r[o]} for r in frows]
        dom = lambda r: int(r["eligible"]) * int(r["_d"])
        cy = sum(r[d] * r[o] for r in crows)
        ce = sum(r[d] for r in crows)
        P, Vv, Est, n_dom, pf, vf, Ef = E.design_estimate(rows, cy, ce, "_y", dom)
        lo, hi, neff = E.wilson_eff(P, Vv, n_dom + ce)
        flo, fhi, fneff = E.wilson_eff(pf, vf, n_dom)
        blo, bhi = E.bootstrap(rows, cy, ce, "_y", dom)
        rule = "design variable" if d in DESIGN_FEATURES else "taken as in the domain (full-text code unknown)"
        bnd = {}
        for tag, y in (("low", 0), ("high", 1)):
            extra = [{"stratum": m["stratum"], "eligible": 1, "_d": dz_member(m["design"], d) if d in DESIGN_FEATURES else 1,
                      "_y": y} for m in mrows]
            Pb, Vb, _, nb, *_ = E.design_estimate(rows + extra, cy, ce, "_y", dom)
            bl, bh, _ = E.wilson_eff(Pb, Vb, nb + ce)
            bnd[tag] = (Pb, bl if tag == "low" else bh, sum(x["_d"] for x in extra))
        sk = sum(dom(r) * r["_y"] for r in rows)
        n_comb, n_frame = n_dom + ce, n_dom
        sup_c, sup_f = n_comb < MIN_N, n_frame < MIN_N
        res.append({
            "id": iid, "item": item, "domain_feature": d, "outcome_feature": o, "label": lab,
            "combined_pct": "" if sup_c else pct(P), "combined_ci_low": "" if sup_c else pct(lo),
            "combined_ci_high": "" if sup_c else pct(hi), "boot_low": "" if sup_c else pct(blo),
            "boot_high": "" if sup_c else pct(bhi),
            "bound_low_pct": "" if sup_c else pct(bnd["low"][0]), "bound_high_pct": "" if sup_c else pct(bnd["high"][0]),
            "bound_low_ci_low": "" if sup_c else pct(bnd["low"][1]), "bound_high_ci_high": "" if sup_c else pct(bnd["high"][1]),
            "bound_missing_in_domain": bnd["low"][2], "bound_membership_rule": rule,
            "n_eff": "" if sup_c else f"{neff:.1f}", "population_domain_size_est": f"{Est:.1f}",
            "frame_pct": "" if sup_f else pct(pf), "frame_ci_low": "" if sup_f else pct(flo),
            "frame_ci_high": "" if sup_f else pct(fhi), "frame_domain_size_est": f"{Ef:.1f}",
            "census_k": cy, "census_n": ce, "sample_k": sk, "sample_n": n_dom,
            "studies_read_combined": n_comb, "studies_read_frame": n_frame,
            "combined_counts_only": sup_c, "frame_counts_only": sup_f,
            "census_definition": CENSUS_NOTE[item],
            "interval_note": ("frame studies in the domain all agree on the outcome while the census part differs; the "
                              "census part has no variance, so the interval is too narrow (property of the estimator)")
            if (n_dom and sk in (0, n_dom) and ce and (cy / ce) != (sk / n_dom)) else "",
        })
        for h in sorted(nh):
            rs = [r for r in rows if r["stratum"] == h]
            w = E.N_H[h] / len(rs)
            nd = sum(dom(r) for r in rs)
            ny = sum(dom(r) * r["_y"] for r in rs)
            comp.append({"id": iid, "part": "frame", "stratum": h, "N_h": E.N_H[h], "n_h_read": len(rs),
                         "weight": f"{w:.6f}", "domain_n": nd, "outcome_k": ny,
                         "weighted_domain": f"{w * nd:.6f}", "weighted_outcome": f"{w * ny:.6f}"})
        comp.append({"id": iid, "part": "census", "stratum": "census", "N_h": len(crows), "n_h_read": len(crows), "weight": "1.000000",
                     "domain_n": ce, "outcome_k": cy, "weighted_domain": f"{ce:.6f}", "weighted_outcome": f"{cy:.6f}"})

    def dump(name, rows):
        with open(out / name, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)

    # the generic loop of this script against the published row, field by field
    pub10 = {(r["domain"], r["outcome"]): r for r in read(T / "sample100_estimates_10strata_20261207.csv")}
    pairs = [("population_pct", "combined_pct"), ("pop_ci_low", "combined_ci_low"), ("pop_ci_high", "combined_ci_high"),
             ("pop_boot_low", "boot_low"), ("pop_boot_high", "boot_high"), ("bound_low_pct", "bound_low_pct"),
             ("bound_high_pct", "bound_high_pct"), ("bound_low_ci_low", "bound_low_ci_low"),
             ("bound_high_ci_high", "bound_high_ci_high"), ("frame_pct", "frame_pct"), ("frame_ci_low", "frame_ci_low"),
             ("frame_ci_high", "frame_ci_high"), ("census_k", "census_k"), ("census_n", "census_n"),
             ("sample_k_domain", "sample_k"), ("sample_n_domain", "sample_n")]
    for r in res:
        if r["item"] != "A0":
            continue
        p = pub10[("all" if r["domain_feature"] == "all" else "claims treatment", "None of the six")]
        for pc, mc in pairs:
            repro.append({"check": f"{r['id']} {mc}", "published": p[pc], "recomputed": r[mc],
                          "match": float(p[pc]) == float(r[mc])})
    dump("fieldest_A0_reproduction.csv", repro)
    assert all(x["match"] for x in repro), [x for x in repro if not x["match"]]
    dump("fieldest_A_estimates.csv", res)
    dump("fieldest_A_components_by_stratum.csv", comp)
    feat_cols = [k for k in frows[0] if k not in ("layer", "id", "doi", "stratum", "eligible", "N_h", "n_h_read", "weight")]
    srows = [{k: (f"{r[k]:.6f}" if k == "weight" else r[k]) for k in
              ["layer", "id", "doi", "stratum", "eligible", "N_h", "n_h_read", "weight"] + feat_cols} for r in frows + crows]
    dump("fieldest_A_study_features.csv", srows)

    # coding statuses of the fields used (eligible studies), D1 'other', and studies not obtained, per layer
    st = Counter()
    for row, r, _ in fdetail + cdetail:
        if not row["eligible"]:
            continue
        for fld in ("B1", "C1", "D1", "D3", "H1", "H2", "H12"):
            st[(row["layer"], fld, "status", r.get(f"{fld}_status", "") or "(blank)")] += 1
        if "other" in V(r, "D1"):
            st[(row["layer"], "D1", "value", "other")] += 1
    for m in mrows:
        st[("uncertain" if m["id"].startswith("U") else "sample", "full text", "not obtained", "taken as eligible")] += 1
    dump("fieldest_A_status_counts.csv", [{"layer": l, "field": f, "kind": k, "value": v, "studies": n}
                                    for (l, f, k, v), n in sorted(st.items())])

    # ---- evidence ladder, per study: rule S for every study (the field estimate), rule F for the 53 coded studies
    lrows = []
    env53 = {r["key"]: r for r in all53}
    for row, r, (it, rs, level, nxt, cat) in fdetail + cdetail:
        if not row["eligible"]:
            continue
        lrows.append({"layer": row["layer"], "id": row["id"], "doi": row["doi"], "rule": "S", "level": level,
                      "next_rung": nxt, "level_category": cat, **{f"rung{k}": rs[k] for k in (2, 3, 4)}, **it,
                      "D3": r.get("D3_value", ""), "D1": r.get("D1_value", ""), "H6": r.get("H6_value", ""),
                      "H2_halide": row["halide"], "six_checks": "".join(str(row[k]) for k in K6),
                      "H3": "", "H4": "", "H5": "", "H10": ""})
    for r in all53:
        ch = {k: int(bool(fn(r))) for k, (_, fn) in zip(K6, ec.CHECKS)}
        it, rs, level, nxt, cat = ladder(r, ch, int(bool(ec.halide(r))), "F", env=r)
        lrows.append({"layer": "coded53", "id": r["key"], "doi": r["doi"], "rule": "F", "level": level,
                      "next_rung": nxt, "level_category": cat, **{f"rung{k}": rs[k] for k in (2, 3, 4)}, **it,
                      "D3": r.get("D3_value", ""), "D1": r.get("D1_value", ""), "H6": r.get("H6_value", ""),
                      "H2_halide": int(bool(ec.halide(r))), "six_checks": "".join(str(ch[k]) for k in K6),
                      "H3": r.get("H3_value", ""), "H4": r.get("H4_value", ""), "H5": r.get("H5_value", ""),
                      "H10": r.get("H10_value", "")})
    # rule S for all 53 (not only the 46 census studies), for the side-by-side count
    for r in all53:
        ch = {k: int(bool(fn(r))) for k, (_, fn) in zip(K6, ec.CHECKS)}
        it, rs, level, nxt, cat = ladder(r, ch, int(bool(ec.halide(r))), "S", env=r)
        lrows.append({"layer": "coded53", "id": r["key"], "doi": r["doi"], "rule": "S", "level": level,
                      "next_rung": nxt, "level_category": cat, **{f"rung{k}": rs[k] for k in (2, 3, 4)}, **it,
                      "D3": r.get("D3_value", ""), "D1": r.get("D1_value", ""), "H6": r.get("H6_value", ""),
                      "H2_halide": int(bool(ec.halide(r))), "six_checks": "".join(str(ch[k]) for k in K6),
                      "H3": "", "H4": "", "H5": "", "H10": ""})
    dump("fieldest_A8_ladder_by_study.csv", lrows)
    cnt = Counter((x["layer"], x["rule"], x["level_category"]) for x in lrows)
    dump("fieldest_A8_ladder_counts.csv", [{"layer": l, "rule": ru, "level_category": c, "studies": n}
                                     for (l, ru, c), n in sorted(cnt.items())])
    # items: how many studies meet / fail each item, per layer and rule
    icnt = Counter()
    for x in lrows:
        for k, v in x.items():
            if k.startswith(("r2_", "r3_", "r4_")):
                icnt[(x["layer"], x["rule"], k, v)] += 1
    dump("fieldest_A8_ladder_item_counts.csv", [{"layer": l, "rule": ru, "item": k, "state": v, "studies": n}
                                          for (l, ru, k, v), n in sorted(icnt.items())])
    print("A0 reproduction:", repro)
    for r in res:
        if r["item"] in ("A0",):
            print(r["id"], r["combined_pct"], r["combined_ci_low"], r["combined_ci_high"], "frame", r["frame_pct"])
    print(f"{len(res)} indicators -> {out}")
    print("PART_A_DONE")


if __name__ == "__main__":
    main()
