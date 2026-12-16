#!/usr/bin/env python3
"""Counts and Table S16 of the model-side refit: SI Section S13 and
one sentence of the main-text Results.

The refit itself was run by a second check under protocols/2026-12-13_endpoint_refit_protocol.md (sections 2-10
fixed before any fit) and checked by a second check with its own code. Its scripts, inputs and outputs are copied
unchanged to endpoint_refit/ (same layout as endpoint_refit/, so the scripts run there
with their default paths; the refit rerun there twice on the build computer gave the seven output files byte for byte).

This script only reads the refit outputs (standard library) and writes
  data/tables/endpoint_refit_counts_20261214.csv   tokens {{erf:...}} (name, value, definition)
  data/tables/endpoint_refit_table_s16_20261214.csv  rows of Table S16 (English and Chinese labels)
Every count is recomputed from results.csv and checked against the refit's own summary.csv (section 10) and, for the
post hoc count without the ciprofloxacin study, against fit_20261214_posthoc/summary_without_A731.csv.
Usage (the reading computer): python3.11 -B scripts/endpoint_swap/build_refit_20261214.py
"""
import csv
import io
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
T = ROOT / "data/tables"
P = Path("endpoint_refit")
EXCLUDE = "A731"  # TOC printed 5.00 points below ciprofloxacin removal in 20 of the 29 runs (note a, Table S13)

# design labels, short, from the design column of results.csv (number of runs with both measures is added from n_runs)
DESIGN = {
    "A015": ("Central composite, six factors", "中心复合，六因素"),
    "A315": ("Central composite, three factors", "中心复合，三因素"),
    "A354": ("Catalyst preparation set, five factors", "催化剂制备数据，五因素"),
    "A375": ("Two-level factorial with center runs, three factors", "两水平全因子加中心点，三因素"),
    "A405": ("Box–Behnken, three factors, with a validation run", "Box-Behnken，三因素，加一次验证运行"),
    "A555": ("Central composite, four factors", "中心复合，四因素"),
    "A668": ("Box–Behnken, four factors", "Box-Behnken，四因素"),
    "A731": ("Box–Behnken, four factors", "Box-Behnken，四因素"),
    "M005": ("Rotatable central composite, five factors", "旋转中心复合，五因素"),
    "M013": ("Central composite, four doses, with an added run", "中心复合，四种投加量，加一次补充运行"),
    "M068": ("Central composite, four factors, with added runs", "中心复合，四因素，加补充运行"),
    "M081": ("Face-centered central composite, four factors", "面心中心复合，四因素"),
}
MODEL_ZH = {"quadratic": "二次", "linear": "一次"}


def d(x, places):
    """Round half up on the printed value of the refit output (its 6 significant digits)."""
    q = Decimal(1).scaleb(-places)
    v = Decimal(str(x)).quantize(q, rounding=ROUND_HALF_UP)
    if v == 0:
        v = abs(v)
    return f"{v:.{places}f}"


def minus(s):
    return s.replace("-", "−")


def load(p):
    with open(p, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def summ(rows):
    return {(r["group"], r["name"]): r["value"] for r in rows}


def main():
    res = load(P / "fit_20261214/results.csv")
    s_all = summ(load(P / "fit_20261214/summary.csv"))
    s_ex = summ(load(P / "fit_20261214_posthoc/summary_without_A731.csv"))
    opt = load(P / "fit_20261214/optima.csv")
    s13 = {r["id"]: r for r in load(T / "endpoint_swap_table_s13_20261214.csv")}
    run_info = (P / "fit_20261214/run_info.txt").read_text(encoding="utf-8").splitlines()
    assert set(DESIGN) == {r["id"] for r in res} and len(res) == 12, sorted(r["id"] for r in res)
    t = lambda s: s == "True"

    # largest difference of any searched factor, as a fraction of its range (optima.csv, protocol section 7 item 2)
    largest = {}
    for r in opt:
        largest[r["id"]] = max(largest.get(r["id"], 0.0), float(r["fraction_of_range"]))

    same = [r for r in res if t(r["same_optimum"])]
    diff = [r for r in res if not t(r["same_optimum"])]
    assert len(res) == int(s_all[("all", "studies")]) and len(same) == int(s_all[("all", "same optimum")])
    assert len(diff) == int(s_all[("all", "different optimum")])
    # every study has printed values only (protocol section 14), so the printed-only group is the whole set
    assert s_all[("printed values only", "studies")] == "12" and not any("figure-read" in r["flags"] for r in res)
    cg = {r["id"]: float(r["carbon_given_up_pp"]) for r in res}
    assert min(cg.values()) == float(s_all[("all", "carbon_given_up_pp min")])
    assert max(cg.values()) == float(s_all[("all", "carbon_given_up_pp max")])
    span = {r["id"]: float(r["near_max_C_span"]) for r in res if r["near_max_C_span"] != ""}
    assert len(span) == 11 and all(r["parent_measure"] == "rate_constant" for r in res if r["id"] not in span)
    assert min(span.values()) == float(s_all[("all", "near_max_C_span min")])
    assert max(span.values()) == float(s_all[("all", "near_max_C_span max")])
    small_cut, span_cut = 1, 10
    lt1 = [i for i, v in cg.items() if v < small_cut]
    ge1 = sorted(v for i, v in cg.items() if v >= small_cut)
    close = sorted(largest[r["id"]] for r in diff if largest[r["id"]] < 0.10)
    far = sorted(largest[r["id"]] for r in diff if largest[r["id"]] >= 0.10)
    above = sorted(float(r["P_at_parent_opt"]) for r in res if "parent prediction at its optimum above 100" in r["flags"])
    assert len(above) == 4 and all(r["parent_given_up_unit"] == "pp" for r in res if "above 100" in r["flags"])
    fixed = [r["id"] for r in res if r["k_factors"] != r["k_operating"]]
    poor = [r["id"] for r in res if t(r["poor_fit"])]
    assert len(poor) == int(s_all[("poor fit", "studies")])
    poor_same = sum(t(r["same_optimum"]) for r in res if r["id"] in poor)
    assert poor_same == int(s_all[("poor fit", "same optimum")])
    assert len(poor) - poor_same == int(s_all[("poor fit", "different optimum")])
    # poor fit: leave-one-out Q2 below 0.5 for either measure (protocol section 4), recomputed from fit_stats.csv
    q2 = load(P / "fit_20261214/fit_stats.csv")
    assert sorted(poor) == sorted({r["id"] for r in q2 if float(r["Q2"]) < 0.5}), poor

    # post hoc, without the ciprofloxacin study: recomputed here and checked against the refit's file
    ex = [r for r in res if r["id"] != EXCLUDE]
    ex_same = sum(t(r["same_optimum"]) for r in ex)
    assert len(ex) == int(s_ex[("all", "studies")]) and ex_same == int(s_ex[("all", "same optimum")])
    assert len(ex) - ex_same == int(s_ex[("all", "different optimum")])
    for k in ("carbon_given_up_pp", "near_max_C_span"):  # the ranges are unchanged without it
        for e in ("min", "max"):
            assert s_ex[("all", f"{k} {e}")] == s_all[("all", f"{k} {e}")]

    ci_lo = {r["id"]: float(r["boot_carbon_given_up_lo"]) for r in res}
    ci_up = sorted(i for i, v in cg.items() if v >= small_cut and round(ci_lo[i], 1) > 0)
    boot_B = int(next(x.split()[-1] for x in run_info if x.startswith("bootstrap B")))
    tok = [
        ("studies", len(res), "studies whose analyzed set of the endpoint test qualified for the refit (protocol section 2; "
                              "section 14 recount on the 52 studies): planned design, printed settings, enough runs"),
        ("same", len(same), "studies whose two optima (parent model, TOC or COD model) are the same (protocol section 7 item 2)"),
        ("different", len(diff), "studies whose two optima differ"),
        ("same_cut_pct", 5, "same optimum: no operating factor differs by more than 5% of its searched range (protocol section 7, "
                            "fixed before any fit)"),
        ("margin_runs", 5, "eligibility: runs minus model coefficients at least 5 (protocol section 2 item 4)"),
        ("margin_settings", 3, "eligibility: distinct settings minus model coefficients at least 3 (protocol section 2 item 4)"),
        ("near_top_pp", 1, "near the parent top: predicted parent removal within 1 percentage point of min(maximum, 100) "
                           "(protocol section 7 item 4)"),
        ("cap", 100, "near the parent top: the maximum is capped at 100% (protocol section 7 item 4)"),
        ("boot_B", f"{boot_B:,}", "residual bootstrap refits (protocol section 8; run_info.txt)"),
        ("fixed_conc", len(fixed), "studies with the initial target concentration among the design factors, fixed at the center "
                                   "of its range (protocol section 6): " + ", ".join(fixed)),
        ("small_cut", small_cut, "threshold used to describe the TOC or COD removal given up (less than 1 percentage point); "
                                 "the same 1 point as the near-tie threshold"),
        ("given_up_lt1", len(lt1), "studies giving up less than 1 percentage point of predicted TOC or COD removal at the "
                                   "parent optimum"),
        ("given_up_ge1", len(ge1), "studies giving up 1 percentage point or more"),
        ("given_up_ge1_min", d(ge1[0], 1), "smallest TOC or COD removal given up among those, percentage points"),
        ("given_up_max", d(ge1[-1], 1), "largest TOC or COD removal given up, percentage points"),
        ("ge1_ci_above0", len(ci_up), "of the studies giving up 1 percentage point or more, those whose 95% bootstrap interval "
                                      "printed in Table S16 starts above 0: " + ", ".join(ci_up)),
        ("ge1_ci_lo_min", d(min(ci_lo[i] for i in ci_up), 1), "lowest lower limit among those intervals, percentage points"),
        ("ge1_ci_reach0", len(ge1) - len(ci_up), "of the same studies, those whose interval reaches 0"),
        ("span_studies", len(span), "studies with a removal (not a rate constant) as the parent measure"),
        ("span_min", d(min(span.values()), 1), "smallest span of predicted TOC or COD removal near the parent top, points"),
        ("span_max", d(max(span.values()), 1), "largest span near the parent top, percentage points"),
        ("span_cut", span_cut, "threshold used to describe the span (more than 10 percentage points)"),
        ("span_gt10", sum(v > span_cut for v in span.values()), "studies whose span near the parent top exceeds 10 points"),
        ("diff_close", len(close), "studies with different optima whose largest factor difference is below 10% of its range"),
        ("diff_close_min", d(close[0] * 100, 1), "smallest of those largest factor differences, % of range"),
        ("diff_close_max", d(close[-1] * 100, 1), "largest of those largest factor differences, % of range"),
        ("diff_far", len(far), "the other studies with different optima"),
        ("diff_far_min", d(far[0] * 100, 1), "smallest largest factor difference among them, % of range"),
        ("diff_far_max", d(far[-1] * 100, 0), "largest factor difference among them, % of range"),
        ("above100_n", len(above), "studies whose parent model predicts more than 100% at its optimum (flag of results.csv)"),
        ("above100_min", d(above[0], 1), "smallest such prediction, %"),
        ("above100_max", d(above[-1], 1), "largest such prediction, %"),
        ("excl_studies", len(ex), "post hoc: studies without the ciprofloxacin study"),
        ("excl_same", ex_same, "post hoc: same optima without it"),
        ("excl_different", len(ex) - ex_same, "post hoc: different optima without it"),
        ("table_rows", len(res), "rows of Table S16"),
        # protocol section 10: the counts name how many of the studies fit poorly (added after the check of 12-14)
        ("poor_q2", "0.5", "poor fit: leave-one-out Q2 below 0.5 for either measure (protocol section 4, fixed before any fit)"),
        ("poor_fit", len(poor), "studies with a poor fit for either measure: " + ", ".join(sorted(poor))),
        ("poor_same", poor_same, "of those, studies with the same optima"),
        ("poor_diff", len(poor) - poor_same, "of those, studies with different optima"),
    ]
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["name", "value", "definition"])
    for n, v, df in tok:
        w.writerow([n, v, df])
    (T / "endpoint_refit_counts_20261214.csv").write_text(out.getvalue(), encoding="utf-8")

    # Table S16: same optima last, then by TOC or COD removal given up, largest first (as in the refit's own result note)
    order = sorted(res, key=lambda r: (t(r["same_optimum"]), -float(r["carbon_given_up_pp"])))
    cols = ["id", "doi", "process_target", "process_target_zh", "design", "design_zh", "runs", "model", "model_zh",
            "q2_parent", "q2_carbon", "same", "distance", "carbon_given_up", "carbon_lo", "carbon_hi", "parent_given_up",
            "parent_unit", "span", "boot_same_pct", "note_a", "note_b"]
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(cols)
    for r in order:
        s = s13[r["id"]]
        pg = d(r["parent_given_up"], 1)
        w.writerow([r["id"], s["doi"], s["process_target"], s["process_target_zh"], DESIGN[r["id"]][0], DESIGN[r["id"]][1],
                    r["n_runs"], r["model"], MODEL_ZH[r["model"]], minus(d(r["Q2_parent"], 3)), minus(d(r["Q2_carbon"], 3)),
                    "same" if t(r["same_optimum"]) else "different", d(r["distance"], 2),
                    d(r["carbon_given_up_pp"], 1), d(r["boot_carbon_given_up_lo"], 1), d(r["boot_carbon_given_up_hi"], 1),
                    pg, "pp" if r["parent_given_up_unit"] == "pp" else "% of rate",
                    d(r["near_max_C_span"], 1) if r["near_max_C_span"] != "" else "",
                    d(float(r["boot_share_same"]) * 100, 0),
                    "a" if r["id"] == EXCLUDE else "", "b" if "above 100" in r["flags"] else ""])
    (T / "endpoint_refit_table_s16_20261214.csv").write_text(out.getvalue(), encoding="utf-8")
    for n, v, _ in tok:
        print(f"{n} = {v}")
    print("REFIT_COUNTS_DONE")


if __name__ == "__main__":
    main()
