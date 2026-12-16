# -*- coding: utf-8 -*-
"""Endpoint-swap step 2b: outcomes and the outputs fixed before reading (protocol
protocols/2026-12-13_endpoint_swap_step2b_protocol.md, sections 5 and 7). Written and tested on the 20 earlier
studies before any step-2b record existed (2026-12-13).

Outcomes per set come from analyze_20261211.py unchanged: its main() is run on a temporary folder view (records of step 1,
the two-condition file, and the records of step 2a and of step 2b), the way --step2a and --combined run on the real
folders; its code is imported, not copied or changed. Study-specific entries for step 2b (baselines for remaining
concentrations, dropped rows, sets judged "other") are added to that module's own tables from the dictionaries below,
each with locator and reason, before it runs.

Groups, each study once, on its primary set: earlier (steps 1 and 2a, the 20 studies of Table S13), new (step 2b records
so far, or one batch with --batch), all. Outputs (protocol section 7): tier-1 studies and those with an all-printed tier-1
set; first choice yes / tied / no (Table S13 classes); carbon given up above 0 (count, range); Spearman (sets with four or
more conditions: number, range, counts at 0.5 or above and below); near-tie sets (count, carbon range, lowest best parent
removal, operating-choice sets); the same for studies whose primary set has no figure-read value; strata by parent
measure, carbon measure (TOC or DOC; COD) and water; earlier against new with one Fisher exact test (two-sided) on carbon
given up above 0; missing papers of the 166 and bounds on the share giving up no carbon and on the class "no".
Writes, into --out (default data/endpoint_comparison/working/):
  endswap_step1_2a_2b_outcomes_<tag>.csv   every set, analyze_20261211.py columns plus part (step1, step2a, step2b)
  endswap_step2b_summary_<tag>.csv         group,name,value
and prints the summary. <tag> = the batch name or "all", plus the date.
Two bases (protocol section 9.1): --basis main (main texts only: step-2a records as they are, step-2b main-text records)
or --basis si (default; after SI: step-2a re-judgements in step2b/records_2a_si/ replace their records, group
"earlier_si"; step-2b records as they are). Papers pointing to missing SI are listed; those still pending and not tier 1
are added to M in the si basis.
Usage: python3.11 -I scripts/endpoint_swap/analyze_step2b_20261213.py [--basis main|si] [--batch b1] [--out DIR] [--tag TEXT]
"""
import csv, datetime, importlib.util, io, contextlib, json, math, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
W = ROOT / "data/endpoint_comparison"
S2B = W / "step2b"
CORR = W / "figure_recheck_20261215/corrections.json"
BJ = datetime.timezone(datetime.timedelta(hours=8))
FRAME_N = 166

# ---- study-specific entries for step 2b (filled while settling the records; each with locator and reason) ----
BASELINE_2B = {   # (id, unit prefix): stated initial value
    # b1, 2026-12-14: SI Table S15 [p4.12] gives initial TOC 3.612 mg/L in the same row as the remaining value.
    ("A106", "mg/L TOC remaining"): 3.612,
    # b1, 2026-12-14: Ce/C0 is a remaining fraction (Fig. 2a axis); its initial value is 1 by definition.
    ("A386", "Ce/C0"): 1.0,
    # b2, 2026-12-14: [p6.5] gives the raw-water values in the same sentence as the UF-effluent values ("values dropping
    ("A239", "cm-1 UV254 remaining"): 0.046,
    ("A239", "mg/L DOC remaining"): 2.50,
    # b2, 2026-12-14: Table 2 [p3.12] gives each run's initial A274 and TOC in the first column of the same row.
    ("A572", "absorbance at 274 nm, remaining (initial 1.03"): 1.03,
    ("A572", "absorbance at 274 nm, remaining (initial 1.01"): 1.01,
    ("A572", "TOC, ppm, remaining (initial 47.12"): 47.12,
    ("A572", "TOC, ppm, remaining (initial 44.35"): 44.35,
    ("A572", "TOC, ppm, remaining (initial 55.99"): 55.99,
    # b2, 2026-12-14: Table 3 [p10.2] row "COD (mg L-1) | 163.7 | 43.4 | 46.7" (before, suspended, PET).
    ("A370", "mg/L COD remaining"): 163.7,
    # b2, 2026-12-14: remaining fractions (TOC/TOC0, A254/A254,0); initial value 1 by definition.
    ("A313", "TOC/TOC0"): 1.0,
    ("A578", "TOC/TOC0"): 1.0,
    ("A578", "A254/A254,0"): 1.0,
}
DROP_2B = {        # (id, condition label prefix): reason
    # b1, 2026-12-14: A668 prints COD of Table 6, Table 7 and Fig. 7f as remaining ppm (mg/L) and states no initial COD
    # anywhere (Eq. 2 [p4.14] has only the symbol CODi; Fig. 7b axis runs to 1400 mg/L); protocol 5 converts remaining
    # values with the study's own stated initial value, so these rows cannot be used. The BBD runs (Table 5) stay.
    ("A668", "energy input"): "COD printed as remaining ppm; initial COD not stated",
    ("A668", "KCl"): "COD printed as remaining ppm; initial COD not stated",
    ("A668", "MgSO4"): "COD printed as remaining ppm; initial COD not stated",
    ("A668", "Na2CO3"): "COD printed as remaining ppm; initial COD not stated",
    ("A668", "NaCl"): "COD printed as remaining ppm; initial COD not stated",
    ("A668", "NaHCO3"): "COD printed as remaining ppm; initial COD not stated",
    ("A668", "initial dye"): "COD read as remaining mg/L from Fig. 7f; initial COD not stated",
    # b1, 2026-12-14 (checker es2b_b1_C34, checked by the lead run): the 45-min TOC of 0.55 and 0.65 mM Fe3+ is only
    # in the Word chart data of the SI; the SI screenshot cuts the TOC panel off before 45 min and main Fig. 2b plots
    # only 0.15-0.45 mM, so these values are shown nowhere in the paper.
    ("A295", "Fe3+ 0.55 mM"): "45-min TOC not shown in the paper (only in embedded chart data)",
    ("A295", "Fe3+ 0.65 mM"): "45-min TOC not shown in the paper (only in embedded chart data)",
}
SET_OTHER_2B = {   # (id, set label prefix): reason
    # b1, 2026-12-14: activated carbon alone, no oxidant (Figs. 6 and 7, Section 3.4); four sets (dose and contact time,
    # each against COD and TOC). The single CAC/RAC-alone conditions of the process comparison (Fig. 8) stay as controls.
    ("A417", "Adsorption only (activated carbon"): "adsorption alone, no oxidation step",
    # b2, 2026-12-14: SI Table S9 (107 cases, 10 sets) holds CFD-simulated parent and TOC values, not measurements
    # (reader R11 and checker C11; the record's set labels say so).
    ("A032", "Table S9 cases"): "CFD simulation, not measured",
    # b2, 2026-12-14: same-reaction-time rule of the reader brief, as for A673 in step 1. A313 Table 2 gives MB colour
    # removal at 10 min (15 and 30 min in notes) and TOC only at 150 min; Figs. 2 and 3 give MB at 30 min and TOC at
    # 120 min (at the shared 30-min point TOC/TOC0 is about 0.97-1.02 for all six processes, checker C32's reading).
    # A135 colour is sampled only to 30 min and COD to 180 min; its 30-min set (both measures) stays.
    ("A313", "CCD design runs"): "parent (MB colour) at 10 min, TOC at 150 min: not the same time",
    # A313 Fig. 3 (page_5_chart_10.jpg) opened by the lead run: at 30 min all six markers sit at TOC/TOC0 0.97-1.02 and
    # overlap, inside the stated <5 % SD ([p6.5]); a 30-min pair would add A313 as one more "tied" study (parent best
    # tied at C/C0 0.07); kept as a sensitivity in data/endpoint_comparison/working/sensitivity_b2_20261214.py.
    ("A313", "Comparison of six processes"): "parent at 30 min, TOC at 120 min: not the same time (at 30 min TOC is 0.97-1.02 for all, within error)",
    ("A135", "Same CCD runs, end values"): "colour at 30 min, COD at 180 min: not the same time",
}
# Near-tie sets: operating choice or not (protocol section 5; for the earlier five). Every near-tie primary set
# must be listed here, or the script stops.
NEAR_TIE_CLASS = {
    "M005": ("operating", "designed runs of five operating factors"),
    "M067": ("operating", "Fe2+ dose with and without UV"),
    "A550": ("operating", "carbon type and dose"),
    "M064": ("not", "quencher added or not"),
    "A113": ("not", "water matrix"),
    # b1, 2026-12-14: classified from what differs between the near-tie conditions of the primary set.
    "A107": ("operating", "PMS dose (L-PMS vs H-PMS)"),
    "A141": ("not", "initial SMT concentration 10, 30, 50 mg/L"),
    "A267": ("not", "catalyst reuse cycle: all eight near-tie conditions are heterogeneous photo-Fenton, uses 1-9"),
    "A295": ("operating", "oxalate/Fe3+ molar ratio R 9.4-10.2 (GA optimum runs)"),
    "A345": ("operating", "electrode: Fe loading of the Fe-ZBC anode 100, 150, 200 mM"),
    "A354": ("operating", "catalyst preparation (SrFexZr1-xO3-d, SI Table S3 rows)"),
    "A375": ("operating", "CCD runs 7 and 8: flow, current density, NaCl"),
    "A417": ("operating", "reaction time and activated-carbon type"),
    "A446": ("not", "catalyst reuse cycles 1-4"),
    "A668": ("operating", "BBD runs Std 6 and Std 19 differ in pH (2 vs 7) and in initial dye concentration (52.5 vs 5 ppm): "
                          "mixed, counted as operating because pH is an operating choice"),
    "A718": ("operating", "nZVI dose 60-190 mg/L"),
    # b2, 2026-12-14: classified from what differs between the near-tie conditions of the primary set.
    "A041": ("operating", "H2O2 dose 200-700 mg/L"),
    "A135": ("operating", "current density 6.5 vs 12.38 mA cm-2 (CCD Tests 18 and 14)"),
    "A172": ("operating", "H2O2 dose 300 vs 400 mg/L"),
    "A239": ("operating", "pretreatment oxidant: VUV/chlorine vs VUV/PS before UF"),
    "A524": ("operating", "oxygen injection method N-O2 vs M-O2"),
}


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts/endpoint_swap" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def record_paths(batch=None, basis="si"):
    """(path, part) of every step-2a and step-2b record file of a basis (protocol section 9.1).
    main: step-2a records as they are; step-2b main-text records (records_main_only/<id> where an SI re-read replaced it).
    si: step-2a SI re-judgements (records_2a_si/<id>) in place of their records; step-2b records as they are now."""
    cand = json.load(open(S2B / "candidates_2b.json", encoding="utf-8")) if (S2B / "candidates_2b.json").exists() else {}
    def stems(d):
        return {p.stem: p for p in d.glob("*.json")} if d.exists() else {}
    s2a_si, main_only = stems(S2B / "records_2a_si"), stems(S2B / "records_main_only")
    out = []
    for stem, p in sorted(stems(W / "step2/records").items()):
        out.append((s2a_si[stem], "step2a_si") if basis == "si" and stem in s2a_si else (p, "step2a"))
    for stem, p in sorted(stems(S2B / "records").items()):
        c = cand.get(stem) or {}
        if batch and batch not in (c.get("batch"), c.get("si_batch")):
            continue
        out.append((main_only.get(stem, p) if basis == "main" else p, "step2b"))
    return out


def corrected(p):
    """A step-1, 2a or 2b record with the settled corrections of the figure re-check of 2026-12-15 applied;
    the record files stay as they were read (data/tables/endpoint_swap_figure_recheck_20261215.md)."""
    rec = json.loads(p.read_text(encoding="utf-8"))
    for c in json.loads(CORR.read_text(encoding="utf-8")) if CORR.exists() else []:
        if c["id"] == rec["id"]:
            hit = [x for x in rec["paired_sets"][c["set_index"]]["conditions"] if x["label"] == c["condition"]]
            assert len(hit) == 1 and hit[0][c["field"]] == c["old"], c
            hit[0][c["field"]] = c["new"]
    return rec


def run_outcomes(batch=None, basis="si"):
    """Run analyze_20261211.main('--combined') on a view holding steps 1, 2a and 2b records; return rows and parts."""
    A = load("analyze_20261211")
    A.BASELINE.update(BASELINE_2B)
    A.DROP.update(DROP_2B)
    A.SET_OTHER.update(SET_OTHER_2B)
    part = {}
    for p in (W / "records").glob("*.json"):
        part[p.stem] = "step1"
    ex = W / "existing_two_condition.json"
    for r in json.loads(ex.read_text(encoding="utf-8")) if ex.exists() else []:
        part[r["id"]] = "step1"
    paths = record_paths(batch, basis)
    for p, pt in paths:
        assert part.get(p.stem) in (None,), f"{p.stem} twice"
        part[p.stem] = pt
    with tempfile.TemporaryDirectory() as td:
        v = Path(td)
        (v / "records").mkdir()
        for p in (W / "records").glob("*.json"):
            (v / "records" / p.name).write_text(json.dumps(corrected(p), ensure_ascii=False), encoding="utf-8")
        if ex.exists():
            (v / "existing_two_condition.json").symlink_to(ex)
        (v / "step2/records").mkdir(parents=True)
        for p, _ in paths:
            (v / "step2/records" / p.name).write_text(json.dumps(corrected(p), ensure_ascii=False), encoding="utf-8")
        A.W = v
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            A.main("--combined")
        rows = list(csv.DictReader(open(v / "step2/outcomes_combined.csv", encoding="utf-8")))
        raw = (v / "step2/outcomes_combined.csv").read_text(encoding="utf-8")
    return rows, part, raw, A, paths


def fisher_two_sided(a, b, c, d):
    """Fisher's exact test, two-sided (sum of tables no more probable than the observed), for [[a, b], [c, d]]."""
    r1, r2, c1, n = a + b, c + d, a + c, a + b + c + d
    def p(x):
        return math.comb(r1, x) * math.comb(r2, c1 - x) / math.comb(n, c1)
    obs = p(a)
    lo, hi = max(0, c1 - r2), min(r1, c1)
    return min(1.0, sum(p(x) for x in range(lo, hi + 1) if p(x) <= obs * (1 + 1e-9)))


def first_class(r):
    if r["same_choice"] == "True":
        return "tied" if int(r["parent_best_tied_n"]) > 1 else "yes"
    return "no"


def fmt(x, nd=1):
    return f"{x:.{nd}f}"


def summarize(prim, tier1_ids_printed, pbest):
    """Outputs 1-4 for a list of primary rows."""
    out = {}
    out["tier1_studies"] = len(prim)
    out["tier1_with_all_printed_set"] = sum(r["id"] in tier1_ids_printed for r in prim)
    cls = [first_class(r) for r in prim]
    for k in ("yes", "tied", "no"):
        out[f"first_choice_{k}"] = cls.count(k)
    g = [float(r["carbon_given_up_pp"]) for r in prim]
    gp = [x for x in g if x > 0]
    out["given_up_none"] = sum(x == 0 for x in g)
    out["given_up_above0"] = len(gp)
    out["given_up_min"] = fmt(min(gp)) if gp else ""
    out["given_up_max"] = fmt(max(gp)) if gp else ""
    sp = sorted(float(r["spearman"]) for r in prim if r["spearman"])
    out["spearman_sets"] = len(sp)
    out["spearman_min"] = fmt(min(sp), 2) if sp else ""
    out["spearman_max"] = fmt(max(sp), 2) if sp else ""
    out["spearman_0.5_or_above"] = sum(x >= 0.5 for x in sp)
    out["spearman_below_0.5"] = sum(x < 0.5 for x in sp)
    nt = [r for r in prim if int(r["near_tie_n"]) > 1]
    spread = [float(r["near_tie_carbon_max"]) - float(r["near_tie_carbon_min"]) for r in nt]
    out["near_tie_sets"] = len(nt)
    out["near_tie_ids"] = " ".join(sorted(r["id"] for r in nt))
    out["near_tie_carbon_range_min"] = fmt(min(spread)) if spread else ""
    out["near_tie_carbon_range_max"] = fmt(max(spread)) if spread else ""
    out["near_tie_best_parent_min"] = fmt(min(pbest[r["id"]] for r in nt)) if nt else ""
    missing = [r["id"] for r in nt if r["id"] not in NEAR_TIE_CLASS]
    if missing:
        raise SystemExit(f"near-tie sets not classified as operating choice or not (NEAR_TIE_CLASS): {missing}")
    out["near_tie_operating_sets"] = sum(NEAR_TIE_CLASS[r["id"]][0] == "operating" for r in nt)
    return out


def main(batch=None, outdir=None, tag=None, basis="si"):
    rows, part, raw, A, paths = run_outcomes(batch, basis)
    for r in rows:
        r["part"] = part[r["id"]]
    prim = [r for r in rows if r["role"] == "primary"]
    printed = {r["id"] for r in rows if r["tier"] == "tier1" and r["any_estimate"] == "False"}
    # best parent removal of each primary set (converted as in analyze_20261211.py), for the near-tie output
    pbest = {}
    recs = [corrected(p) for p in list((W / "records").glob("*.json")) + [q for q, _ in paths]]
    ex = W / "existing_two_condition.json"
    recs += json.loads(ex.read_text(encoding="utf-8")) if ex.exists() else []
    pset = {(r["id"], r["set"]) for r in prim}
    for rec in recs:
        for s, conds, _ in A.sets_from(rec):
            if (rec["id"], s.get("set_label", "")) in pset and conds:
                pbest[rec["id"]] = max(c["p"] for c in conds)

    groups = {"earlier": [r for r in prim if r["part"] in ("step1", "step2a")],
              "earlier_si": [r for r in prim if r["part"] == "step2a_si"],
              "new": [r for r in prim if r["part"] == "step2b"], "all": prim}
    S = [("basis", "basis", basis)]
    # pending SI (protocol 9.1): step-2a papers of si_needed_2a and step-2b papers with an SI side file
    tier1_ids = {r["id"] for r in prim}
    a2 = json.load(open(S2B / "si_needed_2a_20261213.json", encoding="utf-8"))["affected"]
    side = {q.stem for q in (S2B / "si_needed").glob("*.json")} if (S2B / "si_needed").exists() else set()
    used = {q.stem: (q, pt) for q, pt in paths}
    def resolved(i):
        q, pt = used.get(i, (None, None))
        if pt == "step2a_si":
            return True
        if pt == "step2b" and basis == "si":
            r = json.loads(q.read_text(encoding="utf-8"))
            return any(str(f.get("label", "")).startswith("si") for f in r.get("files_read", []))
        return False
    need = sorted({x["id"] for x in a2} | (side & {i for i, (_, pt) in used.items() if pt == "step2b"}))
    pending = [i for i in need if i not in tier1_ids and not resolved(i)]
    S += [("si", "papers_pointing_to_missing_si", f"{len(need)}: {' '.join(need)}"),
          ("si", "of_these_resolved_by_si_reread", sum(resolved(i) for i in need)),
          ("si", "pending_si_not_tier1", f"{len(pending)}: {' '.join(pending)}"),
          ("si", "tier1_on_main_text_with_si_pointer", " ".join(i for i in need if i in tier1_ids and not resolved(i)))]
    kw = ("design", "ccd", "bbd", "box", "central composite", "factorial", "taguchi", "doehlert", "rsm", "orthogonal")
    sets = {(rec["id"], s.get("set_label", "")): s for rec in recs for s in rec.get("paired_sets", [])}
    S.append(("refit", "design_run_table_candidates_new",
              " ".join(r["id"] for r in groups["new"]
                       if any(k in (r["set"] + " " + str((sets.get((r["id"], r["set"])) or {}).get("varied", ""))).lower()
                              for k in kw))))
    for gname, pr in groups.items():
        for k, v in summarize(pr, printed, pbest).items():
            S.append((gname, k, v))
        po = [r for r in pr if r["any_estimate"] == "False"]
        for k, v in summarize(po, printed, pbest).items():
            S.append((gname, "printed_primary_" + k, v))
        # strata (counts and first-choice classes only)
        strata = {"parent": lambda r: r["parent_type"],
                  "carbon": lambda r: "TOC_or_DOC" if r["carbon_type"] in ("TOC", "DOC") else r["carbon_type"],
                  "water": lambda r: r["solution"]}
        for sname, f in strata.items():
            for val in sorted({f(r) for r in pr}):
                sub = [r for r in pr if f(r) == val]
                cls = [first_class(r) for r in sub]
                gu = [float(r["carbon_given_up_pp"]) for r in sub]
                S.append((gname, f"stratum_{sname}={val}",
                          f"n {len(sub)}; yes {cls.count('yes')}, tied {cls.count('tied')}, no {cls.count('no')}; "
                          f"given up >0: {sum(x > 0 for x in gu)}"))
    # earlier against new: Fisher exact test on carbon given up above 0 against none
    e, n = groups["earlier"], groups["new"]
    a, b = sum(float(r["carbon_given_up_pp"]) > 0 for r in e), sum(float(r["carbon_given_up_pp"]) == 0 for r in e)
    c, d = sum(float(r["carbon_given_up_pp"]) > 0 for r in n), sum(float(r["carbon_given_up_pp"]) == 0 for r in n)
    S.append(("compare", "given_up_above0_earlier", f"{a} of {a + b}"))
    S.append(("compare", "given_up_above0_new", f"{c} of {c + d}"))
    S.append(("compare", "fisher_two_sided_p", f"{fisher_two_sided(a, b, c, d):.3f}" if (c + d) else ""))
    # missing papers of the 166 and bounds (protocol 7.8); only for all step-2b records so far (no --batch)
    if batch:
        S.append(("bounds", "note", "bounds are given by the run without --batch (all step-2b records so far)"))
    else:
        read2a = {p.stem for p in (W / "step2/records").glob("*.json")}
        read2b = {r_id for r_id, pt in part.items() if pt == "step2b"}
        lst = json.load(open(S2B / "list_step2b_20261213.json", encoding="utf-8"))
        assert read2b <= {i["aid"] for i in lst}, "a step-2b record is not on the step-2b list"
        cand2a = json.load(open(W / "step2/candidates_2a.json", encoding="utf-8"))
        unread2a = sorted(set(cand2a) - read2a)
        unread2b = sorted(i["aid"] for i in lst if i["aid"] not in read2b)
        M = len(unread2a) + len(unread2b) + (len(pending) if basis == "si" else 0)
        assert len(read2a) + len(unread2a) + len(read2b) + len(unread2b) == FRAME_N
        T = len(prim)
        Y = sum(float(r["carbon_given_up_pp"]) == 0 for r in prim)
        NO = sum(first_class(r) == "no" for r in prim)
        S += [("bounds", "frame", FRAME_N), ("bounds", "read_step2a", len(read2a)), ("bounds", "read_step2b", len(read2b)),
              ("bounds", "missing_M", f"{M} (not read {len(unread2a) + len(unread2b)}"
                                     + (f", pending SI {len(pending)})" if basis == "si" else ")")),
              ("bounds", "missing_ids", " ".join(unread2a + unread2b) if M <= 40 else
               " ".join(unread2a) + f" + {len(unread2b)} step-2b papers not read"),
              ("bounds", "tier1_T", T), ("bounds", "given_up_none_Y", Y),
              ("bounds", "share_given_up_none_observed", f"{Y}/{T} = {Y / T:.3f}"),
              ("bounds", "share_given_up_none_lower", f"{Y}/{T + M} = {Y / (T + M):.3f}"),
              ("bounds", "share_given_up_none_upper", f"{Y + M}/{T + M} = {(Y + M) / (T + M):.3f}"),
              ("bounds", "share_first_choice_no_observed", f"{NO}/{T} = {NO / T:.3f}"),
              ("bounds", "share_first_choice_no_lower", f"{NO}/{T + M} = {NO / (T + M):.3f}"),
              ("bounds", "share_first_choice_no_upper", f"{NO + M}/{T + M} = {(NO + M) / (T + M):.3f}")]
        t2a = sum(1 for r in prim if r["part"] == "step2a")
        t2b = sum(1 for r in prim if r["part"] == "step2b")
        S += [("bounds", "tier1_rate_read_step2a", f"{t2a}/{len(read2a)}"),
              ("bounds", "tier1_rate_read_step2b", f"{t2b}/{len(read2b)}" if read2b else "")]

    outdir = Path(outdir) if outdir else ROOT / "data/endpoint_comparison/working"
    outdir.mkdir(parents=True, exist_ok=True)
    tag = tag or f"{basis}_{batch or 'all'}_{datetime.datetime.now(BJ).strftime('%Y%m%d')}"
    keys = list(rows[0].keys()) if rows else []
    with open(outdir / f"endswap_step1_2a_2b_outcomes_{tag}.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    with open(outdir / f"endswap_step2b_summary_{tag}.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["group", "name", "value"])
        w.writerows(S)
    for g, k, v in S:
        print(f"{g:8} {k} = {v}")
    print("written", outdir / f"endswap_step1_2a_2b_outcomes_{tag}.csv", "and", outdir / f"endswap_step2b_summary_{tag}.csv")
    return rows, raw


if __name__ == "__main__":
    a = sys.argv
    main(a[a.index("--batch") + 1] if "--batch" in a else None, a[a.index("--out") + 1] if "--out" in a else None,
         a[a.index("--tag") + 1] if "--tag" in a else None, a[a.index("--basis") + 1] if "--basis" in a else "si")
