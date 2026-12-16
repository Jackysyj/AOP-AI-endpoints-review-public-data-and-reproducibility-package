#!/usr/bin/env python3
"""Counts and the per-study table of the endpoint test in AI studies, for the manuscript and SI.

Reads the combined outcomes of step 1 and step 2a (data/tables/endpoint_swap_step1_2a_combined_outcomes_20261212_b2.csv,
written by analyze_20261211.py --combined), the step-1 triage and candidates, the step-2a frame, open-access candidates
and records (data/endpoint_comparison/), and the M005 record for the worked example. Writes
  data/tables/endpoint_swap_counts_20261212.csv     name,value,definition (token prefix "esw" in the builds)
  data/tables/endpoint_swap_table_s13_20261212.csv  one row per study: the set with the most conditions (Table S13)
Runs on the reading computer (the working/ records are not in the build computer build mirror); the two outputs are pushed with the build files.
Run from the project root: python3.11 scripts/endpoint_swap/build_counts_20261212.py
"""
import csv
import json
from pathlib import Path

T = Path("data/tables")
W = Path("data/endpoint_comparison")
COMBINED = T / "endpoint_swap_step1_2a_combined_outcomes_20261212_b2.csv"
OUT_COUNTS = T / "endpoint_swap_counts_20261212.csv"
OUT_TABLE = T / "endpoint_swap_table_s13_20261212.csv"
MINUS = "−"

# Short descriptions written from each study's title and reading record (process; target or water), with the
# conditions compared in the set with the most conditions; Chinese for the SI reading copy.
LABELS = {
    "M005": ("Catalytic wet air oxidation, Ru/TiZrO₄; isophorone", "Designed runs, five factors",
             "催化湿式空气氧化，Ru/TiZrO₄；异佛尔酮", "设计实验，五个因素"),
    "M013": ("UV-A photo-Fenton with ferrioxalate and persulfate; antipyrine", "Designed and added runs, four reagent doses",
             "UV-A 光芬顿，草酸铁和过硫酸盐强化；安替比林", "设计实验和补充实验，四种试剂的投加量"),
    "M026": ("Photo-Fenton; textile wastewater", "Fe²⁺ dose",
             "光芬顿；纺织废水", "Fe²⁺ 投加量"),
    "M064": ("Co₃O₄ or CoS with PMS; acetylphenothiazine", "Catalyst, with and without quenchers",
             "Co₃O₄ 或 CoS 加 PMS；乙酰吩噻嗪", "催化剂，加或不加淬灭剂"),
    "M065": ("Ozonation with a Mn-doped ceramic membrane; microcystin-LR in algal-rich water", "Ozone dose",
             "臭氧化加锰掺杂陶瓷膜；富藻水中的微囊藻毒素-LR", "臭氧投加量"),
    "M067": ("Fenton and photo-Fenton; textile wastewater", "Fe²⁺ dose, with and without UV",
             "芬顿和光芬顿；纺织废水", "Fe²⁺ 投加量，有无紫外"),
    "M068": ("Electro-Fenton; pharmaceutical wastewater", "Designed and added runs, four factors",
             "电芬顿；制药废水", "设计实验和补充实验，四个因素"),
    "M077": ("Fe single-atom carbon nitride, PMS, and visible light; tetracycline", "Catalyst",
             "铁单原子氮化碳、PMS 和可见光；四环素", "催化剂"),
    "M081": ("Black titania and H₂O₂ under visible light; phenolic compounds in industrial wastewater",
             "Designed runs, four factors",
             "黑色二氧化钛加 H₂O₂，可见光；工业废水中的酚类", "设计实验，四个因素"),
    "M086": ("AC/g-C₃N₄/Fe₂WO₆ photocatalysis; Congo red", "Catalyst",
             "AC/g-C₃N₄/Fe₂WO₆ 光催化；刚果红", "催化剂"),
    "S53_09321": ("Peroxi-electrocoagulation; pistachio-processing wastewater (total phenols)", "H₂O₂ dose",
                  "过氧电絮凝；开心果加工废水（总酚）", "H₂O₂ 投加量"),
    "A072": ("BiOI photocatalysis under visible light; reactive blue 248", "Initial dye concentration",
             "BiOI 可见光光催化；活性蓝 248", "染料初始浓度"),
    "A113": ("Fe-BiOCl photo-Fenton; rhodamine B", "Water matrix",
             "Fe-BiOCl 光芬顿；罗丹明 B", "水基质"),
    "A268": ("Fenton oxidation after struvite precipitation; slaughterhouse wastewater", "pH, H₂O₂, and Fe²⁺ doses",
             "鸟粪石沉淀后芬顿氧化；屠宰废水", "pH、H₂O₂ 和 Fe²⁺ 投加量"),
    "A275": ("Ozonation after coagulation; licorice-processing wastewater", "pH",
             "混凝后臭氧化；甘草加工废水", "pH"),
    "A315": ("Electrochemical oxidation, graphite electrodes; textile wastewater", "Designed runs, three factors",
             "电化学氧化，石墨电极；纺织废水", "设计实验，三个因素"),
    "A405": ("UV/TiO₂ photocatalysis; textile wastewater", "Designed and validation runs, three factors",
             "UV/TiO₂ 光催化；纺织废水", "设计实验和验证实验，三个因素"),
    "A427": ("Ozonation and PMS with TiO₂-modified fly ash; landfill leachate", "Catalyst dose",
             "臭氧加 PMS，TiO₂ 改性粉煤灰；垃圾渗滤液", "催化剂投加量"),
    "A550": ("Activated-carbon-assisted Fenton; textile wastewater", "Carbon type and dose",
             "活性炭辅助芬顿；纺织废水", "活性炭种类和投加量"),
    "A555": ("Indirect electro-oxidation; reactive dye RTB21 solution", "Designed runs, four factors",
             "间接电氧化；活性染料 RTB21 溶液", "设计实验，四个因素"),
}
PARENT = {"named_compound": ("Target", "目标物"), "color": ("Color", "颜色"), "lumped_class": ("Lumped class", "总量指标"),
          "rate_constant": ("Rate constant", "速率常数")}
WATER = {"synthetic solution of the target": ("Target solution", "目标物溶液"),
         "real water or wastewater": ("Real water", "实际水体"), "spiked real water": ("Real water dosed with the target", "加入目标物的实际水体")}
# the record's category is the nearest of three; the table says what the water was (reading-record notes)
WATER_OF = {"M065": ("Laboratory algal culture", "实验室藻液"),
            "A113": ("Deionized and real waters dosed with the target", "加入目标物的去离子水和实际水体"),
            "M068": ("Real water dosed with diclofenac and carbamazepine", "加入双氯芬酸和卡马西平的实际水体")}


def num(x, nd=1):
    return f"{round(float(x), nd):.{nd}f}".replace("-", MINUS)


def whole_or_one(x):
    v = round(float(x), 1)
    return (str(int(v)) if v.is_integer() else f"{v:.1f}").replace("-", MINUS)


def main():
    rows = list(csv.DictReader(open(COMBINED, encoding="utf-8")))
    prim = [r for r in rows if r["role"] == "primary"]
    tier1 = [r for r in rows if r["tier"] == "tier1"]
    assert sorted(r["id"] for r in prim) == sorted(LABELS), "primary sets and labels differ"

    # frame of step 1: triage (excluded on existing records, two-condition sets recorded) and re-read candidates
    triage = list(csv.DictReader(open(W / "triage.csv", encoding="utf-8")))
    cands = json.load(open(W / "candidates.json", encoding="utf-8"))
    f1 = [r["id"] for r in triage] + list(cands)
    assert len(set(f1)) == len(f1)
    # frame of step 2a: eligible records not read in full with abstract code yes or unclear; open access; read
    frame2 = list(csv.DictReader(open(W / "step2/frame.csv", encoding="utf-8")))
    open2 = json.load(open(W / "step2/candidates_2a.json", encoding="utf-8"))
    read2 = sorted(p.stem for p in (W / "step2/records").glob("*.json"))
    assert set(read2) <= set(open2)

    given = [float(r["carbon_given_up_pp"]) for r in prim]
    sp = sorted(float(r["spearman"]) for r in prim if r["spearman"])
    hi = [v for v in sp if v >= 0.5]
    lo = [v for v in sp if v < 0.5]
    nt = [r for r in prim if int(r["near_tie_n"]) > 1]
    spread = [float(r["near_tie_carbon_max"]) - float(r["near_tie_carbon_min"]) for r in nt]
    printed_only = {r["id"] for r in tier1 if r["any_estimate"] == "False"}

    # SI files over 20 slices may be read in part (protocols of steps 1 and 2a): files with fewer slices read than slices
    part = []
    for d in (W / "records", W / "step2/records"):
        for p in sorted(d.glob("*.json")):
            rec = json.load(open(p, encoding="utf-8"))
            for fr in rec.get("files_read") or []:
                if fr.get("slices_total") and len(set(fr.get("slices_read") or [])) < fr["slices_total"]:
                    assert fr["label"] != "main" and fr["slices_total"] > 20, (rec["id"], fr["label"])
                    part.append((rec["id"], fr["label"]))

    import sys
    sys.path.insert(0, "scripts/endpoint_swap")
    import analyze_20261211 as A
    pbest = {}
    for d in (W / "records", W / "step2/records"):
        for p in sorted(d.glob("*.json")):
            rec = json.load(open(p, encoding="utf-8"))
            for s, conds, _ in A.sets_from(rec):
                if any(r["id"] == rec["id"] and r["set"] == s.get("set_label") for r in prim):
                    pbest[rec["id"]] = max(c["p"] for c in conds)
    assert all(r["id"] in pbest for r in nt)

    m = json.load(open(W / "records/M005.json", encoding="utf-8"))
    mset = [s for s in m["paired_sets"] if s["set_label"] == next(r["set"] for r in prim if r["id"] == "M005")][0]
    mc = [(float(c["parent_value"]), float(c["carbon_value"])) for c in mset["conditions"]]
    best = max(p for p, _ in mc)
    mnt = [(p, q) for p, q in mc if p >= best - 1]
    # centre-point replicates of the design: coded levels all 0 (runs 43-50 of the study's SI Table S2)
    mcen = [float(c["carbon_value"]) for c in mset["conditions"] if "= 0, 0, 0, 0, 0 " in c["settings"]]
    assert len(mcen) == 8, mcen
    mcenp = [float(c["parent_value"]) for c in mset["conditions"] if "= 0, 0, 0, 0, 0 " in c["settings"]]
    assert len(mcenp) == 8, mcenp

    # near-tie sets whose conditions are operating choices: two of the near-tie sets vary
    # something an optimizer does not choose (reading records and Table S13 conditions column)
    NOT_OPERATING = {"M064": "quencher added or not", "A113": "water matrix"}
    assert set(NOT_OPERATING) <= {r["id"] for r in nt}
    ntc = [r for r in nt if r["id"] not in NOT_OPERATING]
    # second example: Fenton and photo-Fenton of a textile wastewater (M067), its largest set
    m2 = json.load(open(W / "records/M067.json", encoding="utf-8"))
    m2set = next(r["set"] for r in prim if r["id"] == "M067")
    c2 = [conds for s, conds, _ in A.sets_from(m2) if s["set_label"] == m2set][0]
    p2 = max(c["p"] for c in c2)
    nt2 = [c for c in c2 if p2 - c["p"] <= 1.0]

    C = [
        ("frame1_studies", len(f1), "step 1: studies read in full (the 53 coded studies and the 93 eligible field-sample studies; 95 were read) that measured TOC, DOC, or COD in their own experiments"),
        ("frame1_coded", sum(i.startswith("S53") for i in f1), "step 1 frame: of the 53 coded studies"),
        ("frame1_sample", sum(i.startswith("M") for i in f1), "step 1 frame: of the field-sample studies"),
        ("frame1_excluded", sum(r["decision"] == "excluded" for r in triage), "step 1: excluded on the existing full-text record (data/endpoint_comparison/triage.csv)"),
        ("frame1_two_condition", sum(r["decision"] == "two_condition_from_record" for r in triage), "step 1: two-condition sets recorded from the existing record"),
        ("frame1_reread", len(cands), "step 1: studies read again in full"),
        ("frame2_records", len(frame2), "step 2a frame: eligible records not read in full whose abstract code for TOC or COD was yes or unclear"),
        ("frame2_open", len(open2), "step 2a: of these, publisher version free to read"),
        ("frame2_read", len(read2), "step 2a: open-access studies read in full (one file could not be converted)"),
        ("frame2_closed", len(frame2) - len(open2), "step 2a frame: records not open access, not read"),
        ("si_partial_files", len(part), "SI files over 20 slices read in the parts reporting carbon measures (protocol): " + ", ".join(f"{a} {b}" for a, b in part)),
        ("si_partial_studies", len({a for a, _ in part}), "studies with an SI file read in part"),
        ("tier1_studies", len(prim), "studies with a paired set of three or more conditions (tier 1), steps 1 and 2a"),
        ("tier1_from_coded", sum(r["id"].startswith("S53") for r in prim), "tier-1 studies among the 53 coded studies"),
        ("tier1_from_sample", sum(r["id"].startswith("M") for r in prim), "tier-1 studies among the field-sample studies"),
        ("tier1_from_step2", sum(r["id"].startswith("A") for r in prim), "tier-1 studies among the step-2a open-access studies"),
        ("tier1_printed_only", len(printed_only), "tier-1 studies with a tier-1 set whose values are all printed (no figure reading)"),
        ("primary_figure_read", sum(r["any_estimate"] == "True" for r in prim), "largest sets that include values read from a figure"),
        ("no_carbon_given_up", sum(g == 0 for g in given), "largest sets: the condition first by parent removal is the only one first and is first by carbon removal (carbon given up 0)"),
        ("carbon_given_up", sum(g > 0 for g in given), "largest sets with carbon given up above 0 (ties at the parent maximum averaged)"),
        ("given_up_min", num(min(g for g in given if g > 0)), "smallest carbon given up above 0, percentage points"),
        ("given_up_max", num(max(given)), "largest carbon given up, percentage points"),
        ("same_first_choice", sum(r["same_choice"] == "True" for r in prim), "largest sets in which a condition first by parent removal (alone or tied) is first by carbon removal"),
        ("spearman_sets", len(sp), "largest sets with four or more conditions (Spearman computed)"),
        ("spearman_high", len(hi), "of these, Spearman rho 0.5 or above"),
        ("spearman_high_min", num(min(hi), 2), "smallest rho of those 0.5 or above"),
        ("spearman_high_max", f"{max(hi):.1f}", "largest rho of those 0.5 or above"),
        ("spearman_low", len(lo), "sets with rho below 0.5"),
        ("spearman_low_min", num(min(lo), 2), "smallest rho below 0.5"),
        ("spearman_low_max", num(max(lo), 2), "largest rho below 0.5"),
        ("near_tie_best_min", f"{min(pbest[r['id']] for r in nt):.0f}", "lowest best parent removal among the near-tie sets, % (converted as in analyze_20261211.py)"),
        ("near_tie_sets", len(nt), "largest sets with two or more conditions within 1 percentage point of the best parent removal"),
        ("near_tie_spread_min", whole_or_one(min(spread)), "smallest range of carbon removal among those conditions, percentage points"),
        ("near_tie_spread_max", whole_or_one(max(spread)), "largest range of carbon removal among those conditions, percentage points"),
        ("example_runs", len(mc), "M005 (10.1016/j.eti.2021.101550): runs in the designed experiment (SI Table S2 of the study)"),
        ("example_near_tie", len(mnt), "M005: runs within 1 percentage point of the best isophorone conversion"),
        ("example_parent_min", f"{min(p for p, _ in mnt):.1f}", "M005: lowest isophorone conversion among those runs, %"),
        ("example_parent_max", f"{max(p for p, _ in mnt):.1f}", "M005: highest isophorone conversion, %"),
        ("example_toc_min", f"{min(q for _, q in mnt):.1f}", "M005: lowest TOC removal among those runs, %"),
        ("example_toc_max", f"{max(q for _, q in mnt):.1f}", "M005: highest TOC removal among those runs, %"),
        ("near_tie_choice_sets", len(ntc), "near-tie sets whose conditions are operating choices (not " + "; ".join(f"{k} {v}" for k, v in NOT_OPERATING.items()) + ")"),
        ("near_tie_other_sets", len(nt) - len(ntc), "near-tie sets varying quencher addition or water matrix"),
        ("near_tie_choice_best_min", f"{min(pbest[r['id']] for r in ntc):.1f}", "lowest best parent removal among the operating-choice near-tie sets, %"),
        ("example_center_n", len(mcen), "M005: replicate runs at the design centre (coded levels all 0)"),
        ("example_center_toc_min", f"{min(mcen):.1f}", "M005: lowest TOC removal among the centre replicates, %"),
        ("example_center_toc_max", f"{max(mcen):.1f}", "M005: highest TOC removal among the centre replicates, %"),
        ("example_center_parent_min", f"{min(mcenp):.1f}", "M005: lowest isophorone conversion among the centre replicates, %"),
        ("example_center_parent_max", f"{max(mcenp):.1f}", "M005: highest isophorone conversion among the centre replicates, %"),
        ("example2_near_tie", len(nt2), "M067 (10.1016/j.jenvman.2025.124873): conditions within 1 percentage point of the best color removal"),
        ("example2_parent_min", whole_or_one(min(c["p"] for c in nt2)), "M067: lowest color removal among those conditions, %"),
        ("example2_parent_max", whole_or_one(max(c["p"] for c in nt2)), "M067: highest color removal among those conditions, %"),
        ("example2_toc_min", whole_or_one(min(c["q"] for c in nt2)), "M067: lowest TOC removal among those conditions, % (read from the study's Fig. 3e,f)"),
        ("example2_toc_max", whole_or_one(max(c["q"] for c in nt2)), "M067: highest TOC removal among those conditions, % (read from the study's Fig. 3f)"),
    ]
    with open(OUT_COUNTS, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["name", "value", "definition"])
        w.writerows(C)

    dois = {}
    for d in (W / "records", W / "step2/records"):
        for p in d.glob("*.json"):
            dois[p.stem] = json.load(open(p, encoding="utf-8"))["doi"]
    order = sorted(prim, key=lambda r: (-int(r["n"]), r["id"]))
    with open(OUT_TABLE, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "doi", "process_target", "conditions", "process_target_zh", "conditions_zh", "n", "parent",
                    "parent_zh", "carbon", "water", "water_zh", "first_choice", "given_up_pp", "near_tie_n",
                    "near_tie_carbon_min", "near_tie_carbon_max", "spearman", "figure_read"])
        for r in order:
            lab = LABELS[r["id"]]
            first = "tied" if r["same_choice"] == "True" and int(r["parent_best_tied_n"]) > 1 else (
                "yes" if r["same_choice"] == "True" else "no")
            w.writerow([r["id"], dois[r["id"]], lab[0], lab[1], lab[2], lab[3], r["n"], PARENT[r["parent_type"]][0],
                        PARENT[r["parent_type"]][1], r["carbon_type"], WATER_OF.get(r["id"], WATER[r["solution"]])[0], WATER_OF.get(r["id"], WATER[r["solution"]])[1],
                        first, num(r["carbon_given_up_pp"]), r["near_tie_n"],
                        r["near_tie_carbon_min"], r["near_tie_carbon_max"],
                        num(r["spearman"], 2) if r["spearman"] else "", r["any_estimate"] == "True"])
    for n, v, _ in C:
        print(f"{n} = {v}")
    print(f"wrote {OUT_COUNTS} and {OUT_TABLE} ({len(order)} rows)")


if __name__ == "__main__":
    main()
