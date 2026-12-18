#!/usr/bin/env python3
"""Counts and Table S13 of the endpoint test in AI studies with the 52 qualifying studies of steps 1, 2a and 2b, and the
post hoc split by operating choice.

Runs scripts/endpoint_swap/analyze_step2b_20261213.py on the SI basis (its outcomes come unchanged from analyze_20261211.py)
into a temporary folder and reads its outcomes and summary; reads the frames of steps 1, 2a and 2b and the records under
data/endpoint_comparison/; classifies each analyzed set as an operating choice, not, or mixed under the rule fixed in
protocols/2026-12-14_endpoint_test_operating_split.md (table SPLIT below). Writes
  data/tables/endpoint_swap_step1_2a_2b_combined_outcomes_20261214.csv  every set (analyze_20261211.py columns + part)
  data/tables/endpoint_swap_counts_20261214.csv     name,value,definition (token prefix "esw" in the builds)
  data/tables/endpoint_swap_table_s13_20261214.csv  one row per study: the set with the most conditions (Table S13)
  data/tables/endpoint_swap_operating_split_20261214.csv  class of each analyzed set, with factors and reason
Runs on the reading computer (the working/ records are not in the build computer build mirror); the outputs are pushed with the build files.
Run from the project root: python3.11 -I scripts/endpoint_swap/build_counts_20261214.py
"""
import contextlib
import csv
import importlib.util
import io
import json
import shutil
import statistics
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
T = ROOT / "data/tables"
W = ROOT / "data/endpoint_comparison"
OUT_OUTCOMES = T / "endpoint_swap_step1_2a_2b_combined_outcomes_20261214.csv"
OUT_COUNTS = T / "endpoint_swap_counts_20261214.csv"
OUT_TABLE = T / "endpoint_swap_table_s13_20261214.csv"
OUT_SPLIT = T / "endpoint_swap_operating_split_20261214.csv"


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts/endpoint_swap" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


OLD = load("build_counts_20261212")  # labels of the 20 earlier studies, the M005 and M067 examples, number formats
num, whole_or_one = OLD.num, OLD.whole_or_one

# Short descriptions of the 32 step-2b studies, written from each study's title and reading record (process; target or
# water), with the conditions compared in the analyzed set; Chinese for the SI reading copy. Optical surrogates of bulk
# organic matter (UV254, A254) are named, since they are the parent measure of those studies.
LABELS = dict(OLD.LABELS)
LABELS.update({
    "A015": ("Heterogeneous Fenton, Mn-doped Fe₃O₄/zeolite; textile wastewater", "Designed runs, six factors",
             "非均相芬顿，Mn 掺杂 Fe₃O₄/沸石；纺织废水", "设计实验，六个因素"),
    "A041": ("Peroxi-electrocoagulation; reactive red 45", "H₂O₂ dose",
             "过氧电絮凝；活性红 45", "H₂O₂ 投加量"),
    "A082": ("Fenton; anaerobically treated piggery wastewater", "Designed runs, four factors",
             "芬顿；厌氧处理后的养猪废水", "设计实验，四个因素"),
    "A094": ("Electro-Fenton; PAHs in hazardous-waste landfill leachate", "Current",
             "电芬顿；危险废物填埋场渗滤液中的多环芳烃", "电流"),
    "A107": ("Biochar-supported catalyst and PMS; four micropollutants", "PMS dose",
             "生物炭负载催化剂加 PMS；四种微污染物", "PMS 投加量"),
    "A135": ("Electrochemical oxidation, Ti/(RuO₂)₀.₈(Sb₂O₃)₀.₂ anode; reactive black 5", "Designed runs, three factors",
             "电化学氧化，Ti/(RuO₂)₀.₈(Sb₂O₃)₀.₂ 阳极；活性黑 5", "设计实验，三个因素"),
    "A141": ("Electrocatalytic oxidation, IrO₂–RuO₂ electrode; sulfamethazine", "Initial sulfamethazine concentration",
             "电催化氧化，IrO₂-RuO₂ 电极；磺胺二甲嘧啶", "磺胺二甲嘧啶初始浓度"),
    "A172": ("UV/H₂O₂; textile wastewater", "H₂O₂ dose, and UV alone",
             "UV/H₂O₂；纺织废水", "H₂O₂ 投加量，及单独紫外"),
    "A239": ("VUV-based oxidation before ultrafiltration; organic matter (UV254)", "Pretreatment before ultrafiltration",
             "真空紫外氧化后超滤；有机物（UV254）", "超滤前预处理"),
    "A267": ("Heterogeneous Fenton and photo-Fenton, Fe₂O₃–sepiolite; textile wastewater", "Catalyst reuse, with and without light",
             "非均相芬顿和光芬顿，Fe₂O₃-海泡石；纺织废水", "催化剂重复使用次数，有无光照"),
    "A274": ("Catalytic ozonation, Bi–Ce catalyst; p-nitrophenol", "pH",
             "催化臭氧化，Bi-Ce 催化剂；对硝基苯酚", "pH"),
    "A295": ("Ferrioxalate photo-Fenton; amoxicillin", "Oxalate to Fe³⁺ ratio",
             "草酸铁光芬顿；阿莫西林", "草酸与 Fe³⁺ 的比例"),
    "A308": ("UV/H₂O₂ and UV/persulfate with Fe(II); effluent organic matter (UV254)", "Oxidant, Fe(II), doses, and pH",
             "UV/H₂O₂ 和 UV/过硫酸盐，加 Fe(II)；出水有机物（UV254）", "氧化剂、Fe(II)、投加量和 pH"),
    "A345": ("Electro-Fenton-like treatment, graphite and biochar electrodes; methyl orange", "Electrode",
             "类电芬顿，石墨和生物炭电极；甲基橙", "电极"),
    "A354": ("Catalytic ozonation, SrFeₓZr₁₋ₓO₃ perovskites; m-cresol", "Catalyst preparation, five factors",
             "催化臭氧化，SrFeₓZr₁₋ₓO₃ 钙钛矿；间甲酚", "催化剂制备，五个因素"),
    "A368": ("Nano-Fe₃O₄ under UV in a baffled plug-flow reactor; direct red 23", "Three optimized settings",
             "纳米 Fe₃O₄ 加紫外，挡板推流反应器；直接红 23", "三组优化条件"),
    "A375": ("Electrochemical oxidation; phenolic agro-industrial effluent (total phenols)", "Designed runs, three factors",
             "电化学氧化；含酚农产品加工废水（总酚）", "设计实验，三个因素"),
    "A417": ("Fe²⁺/PMS with activated carbon; textile wastewater", "Reaction time and carbon type",
             "Fe²⁺/PMS 加活性炭；纺织废水", "反应时间和活性炭种类"),
    "A446": ("Catalytic ozonation, TiO₂/activated carbon; bromamine acid", "Catalyst reuse",
             "催化臭氧化，TiO₂/活性炭；溴氨酸", "催化剂重复使用"),
    "A477": ("Catalytic ozonation, Cu@Al₂O₃; organic matter of secondary effluents (UV254)", "Wastewater",
             "催化臭氧化，Cu@Al₂O₃；二级出水有机物（UV254）", "废水"),
    "A478": ("Electro-Fenton with and without sepiolite; textile wastewater", "Current, with and without adsorbent",
             "电芬顿，加或不加海泡石；纺织废水", "电流，加或不加吸附剂"),
    "A524": ("Liquid glow discharge plasma with oxygen; basic violet 16", "Oxygen injection",
             "液相辉光放电等离子体加氧；碱性紫 16", "氧气注入方式"),
    "A525": ("Electrochemical oxidation, mixed-metal-oxide anode; direct blue 86", "Initial dye concentration",
             "电化学氧化，混合金属氧化物阳极；直接蓝 86", "染料初始浓度"),
    "A530": ("Sunlight photocatalysis, AgIO₃/MIL-53(Fe); an organophosphorus pesticide", "Catalyst",
             "太阳光光催化，AgIO₃/MIL-53(Fe)；一种有机磷农药", "催化剂"),
    "A564": ("Solar PMS activation by dissolved organic matter with metal ions; organic matter (UV254)", "Metal ion",
             "溶解性有机物在太阳光下活化 PMS，加金属离子；有机物（UV254）", "金属离子"),
    "A572": ("CoFe₂O₄, H₂O₂, and UVC; diclofenac", "Catalyst reuse",
             "CoFe₂O₄、H₂O₂ 和 UVC；双氯芬酸", "催化剂重复使用"),
    "A578": ("Ozonation with and without a radical scavenger; concentrated landfill leachates (A254)",
             "Leachate and oxidant condition",
             "臭氧氧化，加或不加自由基淬灭剂；浓缩垃圾渗滤液（A254）", "渗滤液和氧化条件"),
    "A663": ("Persulfate, Fe(II), and solar light; hypersaline petrochemical wastewater (total phenols)",
             "Process, in summer and winter",
             "过硫酸盐、Fe(II) 和太阳光；高盐石化废水（总酚）", "工艺，夏季和冬季"),
    "A668": ("Sonocatalysis, ZnO@SiO₂; eosin Y", "Designed runs, four factors",
             "声催化，ZnO@SiO₂；曙红 Y", "设计实验，四个因素"),
    "A683": ("Visible-light photocatalysis, N-doped biochar and β-FeOOH; carbamazepine", "Catalyst",
             "可见光光催化，氮掺杂生物炭与 β-FeOOH；卡马西平", "催化剂"),
    "A718": ("Heterogeneous Fenton, nanoscale zero-valent iron; reactive black B", "Iron and H₂O₂ dose",
             "非均相芬顿，纳米零价铁；活性黑 B", "铁和 H₂O₂ 投加量"),
    "A731": ("Photocatalysis, N-doped TiO₂–SiO₂; ciprofloxacin", "Designed runs, four factors",
             "光催化，N 掺杂 TiO₂-SiO₂；环丙沙星", "设计实验，四个因素"),
})
WATER = OLD.WATER
WATER_OF = dict(OLD.WATER_OF)
WATER_OF.update({  # the record's category is the nearest of three; the table says what the water was (records)
    "A107": ("Real water dosed with the targets", "加入目标物的实际水体"),
    "A375": ("Synthetic effluent", "模拟废水"),
    "A564": ("Solution of natural organic matter", "天然有机物溶液"),
    "A718": ("Synthetic textile wastewater", "模拟纺织废水"),
})

# Operating choice or not, for each analyzed set (rule: protocols/2026-12-14_endpoint_test_operating_split.md).
# Classified by Claude from the records; BLIND = the class a model instance gave without seeing these (2026-12-14 ~21:55).
OP, NOT, MIX = "operating", "not", "mixed"
SPLIT = {
    "M005": (OP, "temperature, O2 pressure, time, catalyst dose, pH (designed runs)", ""),
    "M013": (OP, "H2O2, Fe(II), oxalic acid and persulfate doses (designed runs)", ""),
    "M026": (OP, "Fe2+ dose", ""),
    "M064": (MIX, "catalyst", "quencher added or not"),
    "M065": (OP, "ozone dose", ""),
    "M067": (OP, "Fe2+ dose, with and without UV", ""),
    "M068": (OP, "pH, current, H2O2 dose, time (designed runs)", ""),
    "M077": (OP, "catalyst", ""),
    "M081": (MIX, "catalyst loading, H2O2 dose, pH (designed runs)", "initial concentration, set by dilution"),
    "M086": (OP, "catalyst", ""),
    "S53_09321": (OP, "H2O2 dose", ""),
    "A072": (NOT, "", "initial dye concentration"),
    "A113": (NOT, "", "water matrix"),
    "A268": (OP, "pH, H2O2 and Fe2+ doses", ""),
    "A275": (OP, "pH of the ozonation step", ""),
    "A315": (OP, "current density, pH, time (designed runs)", ""),
    "A405": (OP, "catalyst dose, pH, irradiation time (designed runs)", ""),
    "A427": (OP, "catalyst dose", ""),
    "A550": (OP, "activated-carbon type and dose", ""),
    "A555": (OP, "pH, current density, retention time, NaCl dose (designed runs)", ""),
    "A015": (OP, "pH, catalyst dose, temperature, H2O2 dose, shaking speed, time (designed runs)", ""),
    "A041": (OP, "H2O2 dose", ""),
    "A082": (OP, "pH, time, H2O2/COD and H2O2/Fe2+ ratios (designed runs)", ""),
    "A094": (OP, "current", ""),
    "A107": (OP, "PMS dose", ""),
    "A135": (MIX, "NaCl dose, current density (designed runs)", "initial dye concentration"),
    "A141": (NOT, "", "initial sulfamethazine concentration"),
    "A172": (OP, "H2O2 dose (UV alone at 0)", ""),
    "A239": (OP, "pretreatment before ultrafiltration (none, VUV, VUV with H2O2, chlorine or persulfate)", ""),
    "A267": (MIX, "with and without light", "catalyst reuse cycle"),
    "A274": (OP, "pH", ""),
    "A295": (OP, "oxalate to Fe3+ ratio", ""),
    "A308": (OP, "oxidant system, Fe(II) and its dose, oxidant dose, pH", ""),
    "A345": (OP, "electrode, including the Fe loading of the anode", ""),
    "A354": (OP, "catalyst preparation (five factors)", ""),
    "A368": (OP, "retention time, Fe3O4 dose, baffle angle", ""),
    "A375": (OP, "flow, current density, NaCl dose (designed runs)", ""),
    "A417": (OP, "reaction time, activated-carbon type", ""),
    "A446": (NOT, "", "catalyst reuse cycle"),
    "A477": (NOT, "", "wastewater (three effluents treated alike)"),
    "A478": (OP, "current, with and without sepiolite", ""),
    "A524": (OP, "oxygen injection", ""),
    "A525": (NOT, "", "initial dye concentration"),
    "A530": (OP, "catalyst", ""),
    # Settled 2026-12-14 against the record: the six metal ions (15 uM) are screened as activators in the DOM/PMS/solar
    # system and the chosen Fe3+ becomes part of the system in the next set ("Fe3+/DOM/PMS/solar system"), so they are a
    # catalyst choice, not ions of the water tested as interferents (rule section 2: "catalyst"; "added ions" there means
    # constituents of the water). The blind reading gave the same class.
    "A564": (OP, "metal ion added as activator", ""),
    "A572": (NOT, "", "catalyst reuse cycle"),
    "A578": (MIX, "ozonation pH", "leachate; radical scavenger added or not"),
    "A663": (MIX, "process (persulfate, Fe(II), solar light, combined)", "season of the solar runs"),
    "A668": (MIX, "catalyst dose, time, pH (designed runs)", "initial dye concentration"),
    "A683": (OP, "catalyst", ""),
    "A718": (OP, "nZVI dose with H2O2 at five times the nZVI dose", ""),
    "A731": (MIX, "pH, irradiation time, catalyst dose (designed runs)", "initial ciprofloxacin concentration"),
}
# Reasons listed in the classification file (rule file 2026-12-14, sections 3 and 4): the case settled after the blind reading,
# and the near-tie sets whose class here differs from their near-tie label in analyze_step2b_20261213.py (NEAR_TIE_CLASS).
REASON = {
    "A564": "metal ions (15 uM) added as PMS activators; the chosen Fe3+ is part of the treatment system in the next set "
            "(Fe3+/DOM/PMS/solar) and is dosed into the real effluent, so a catalyst choice (rule section 2); 'added ions' among "
            "the factors that are not operating choices read as constituents of the water. Claude's first reading was undecided; "
            "settled from the record after the blind class (operating) was seen",
    "A668": "whole set classed: the designed factors include the initial dye concentration, so mixed; the near-tie label counted "
            "the two near-tied runs as operating because they also differ in pH",
    "A135": "whole set classed: the designed factors include the initial dye concentration, so mixed; the near-tie label looked at "
            "the current density of the two near-tied runs only",
    "A267": "whole set classed: it varies light (with and without) as well as catalyst reuse, so mixed; the near-tie label looked at "
            "the near-tied conditions, which differ in reuse cycle only",
    "M064": "whole set classed: it varies the catalyst as well as whether a quencher is added, so mixed; the near-tie label "
            " looked at the quencher",
}

BLIND = {  # model instance's blind classes (2026-12-14), for the agreement count only
    **{k: OP for k in ("A015 A041 A082 A094 A107 A172 A239 A268 A274 A275 A295 A308 A315 A345 A354 A368 A375 A405 A417 "
                        "A427 A478 A524 A530 A550 A555 A564 A683 A718 M005 M013 M026 M065 M067 M068 M077 M086 S53_09321").split()},
    **{k: NOT for k in "A072 A113 A141 A446 A477 A525 A572".split()},
    **{k: MIX for k in "A135 A267 A578 A663 A668 A731 M064 M081".split()},
}


# Analyzed sets with figure values that had no separate checker when they were read; a separate run of the model opened the
# figures and checked the values on 2026-12-15. The other sets with figure values had one at the time.
RECHECKED = {"M026", "M064", "M065", "M067", "A113", "A550", "S53_09321"}


def main():
    M = load("analyze_step2b_20261213")
    with tempfile.TemporaryDirectory() as td, contextlib.redirect_stdout(io.StringIO()):
        M.main(None, td, "si_build", "si")
        shutil.copyfile(Path(td) / "endswap_step1_2a_2b_outcomes_si_build.csv", OUT_OUTCOMES)
        summ = {(g, k): v for g, k, v in csv.reader(open(Path(td) / "endswap_step2b_summary_si_build.csv", encoding="utf-8"))}
        _, part, _, A, paths = M.run_outcomes(None, "si")
    rows = list(csv.DictReader(open(OUT_OUTCOMES, encoding="utf-8")))
    prim = [r for r in rows if r["role"] == "primary"]
    tier1 = [r for r in rows if r["tier"] == "tier1"]
    assert sorted(r["id"] for r in prim) == sorted(LABELS) == sorted(SPLIT) == sorted(BLIND), "primary sets, labels, classes differ"
    assert len(prim) == int(summ[("all", "tier1_studies")])

    # frames: step 1 (triage and re-read candidates), step 2a (open access), step 2b (the others, authors downloads)
    triage = list(csv.DictReader(open(W / "triage.csv", encoding="utf-8")))
    cands = json.load(open(W / "candidates.json", encoding="utf-8"))
    f1 = [r["id"] for r in triage] + list(cands)
    assert len(set(f1)) == len(f1)
    frame2 = list(csv.DictReader(open(W / "step2/frame.csv", encoding="utf-8")))
    open2 = json.load(open(W / "step2/candidates_2a.json", encoding="utf-8"))
    read2 = sorted(p.stem for p in (W / "step2/records").glob("*.json"))
    assert set(read2) <= set(open2)
    list2b = json.load(open(W / "step2b/list_step2b_20261213.json", encoding="utf-8"))
    got2b = json.load(open(W / "step2b/candidates_2b.json", encoding="utf-8"))
    read2b = sorted(p.stem for p in (W / "step2b/records").glob("*.json"))
    assert set(read2b) == set(got2b) <= {i["aid"] for i in list2b}
    assert len(open2) + len(list2b) == len(frame2) == int(summ[("bounds", "frame")])
    pending = summ[("si", "pending_si_not_tier1")]
    n_pending = int(pending.split(":")[0])
    missing_m = int(summ[("bounds", "missing_M")].split()[0])
    assert missing_m == (len(open2) - len(read2)) + (len(list2b) - len(read2b)) + n_pending

    def g(r):
        return float(r["carbon_given_up_pp"])

    given = [g(r) for r in prim]
    gp = sorted(x for x in given if x > 0)
    cls = {r["id"]: M.first_class(r) for r in prim}
    sp = sorted(float(r["spearman"]) for r in prim if r["spearman"])
    hi = [v for v in sp if v >= 0.5]
    lo = [v for v in sp if v < 0.5]
    # Values taken from a figure (Claude, 2026-12-14): a set has a figure value when any value it uses is flagged
    # figure_read or estimate in the record. The reader brief (rule 4) sets both flags for a value taken from a figure, and the
    # step-2b protocol (section 7, item 5) groups studies whose primary set has "no figure-read value"; the analysis column
    # any_estimate reads the estimate flag only. Readers flagged data labels printed in figures figure_read true and estimate
    # false in several studies; the flag changes a set only in A274 and A524 (sets other than the analyzed one) and A564 (the
    # analyzed one), because the sets of the others (A308, A268) also hold values flagged estimate. A345's printed bar labels
    # carry both flags. The column figure_value is added to the outcomes table and used for every count of values
    # read from a figure; the checks below stop the build if any other set changes.
    recs = [json.loads(p.read_text(encoding="utf-8")) for p in (W / "records").glob("*.json")] + \
           [json.loads(q.read_text(encoding="utf-8")) for q, _ in paths]
    figset = {}
    for rec in recs:
        for s, conds, _ in A.sets_from(rec):
            raw = {c.get("label"): c for c in s.get("conditions", [])}
            used = [raw[c["label"]] for c in conds if c["label"] in raw]
            assert len(used) == len(conds), (rec["id"], s.get("set_label"))
            figset[(rec["id"], s.get("set_label", ""))] = any(
                (c.get(k) or {}).get("figure_read") or (c.get(k) or {}).get("estimate")
                for c in used for k in ("parent_source", "carbon_source"))
    for r in rows:
        r["figure_value"] = str(figset[(r["id"], r["set"])]) if r["tier"] == "tier1" else ""
    flipped_t1 = sorted({r["id"] for r in tier1 if r["figure_value"] != r["any_estimate"]})
    assert flipped_t1 == ["A274", "A524", "A564"], flipped_t1
    flipped = sorted({r["id"] for r in prim if r["figure_value"] != r["any_estimate"]})
    assert flipped == ["A564"], flipped
    with open(OUT_OUTCOMES, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    printed_only = {r["id"] for r in tier1 if r["figure_value"] == "False"}
    assert RECHECKED <= {r["id"] for r in prim if r["figure_value"] == "True"}
    label = {r["id"]: r["set"] for r in prim}
    raw = lambda i: next(d / f"{i}.json" for d in (W / "records", W / "step2/records", W / "step2b/records") if (d / f"{i}.json").exists())
    corr = [(c["id"], round(c["old"] - c["new"], 6)) for c in json.load(open(W / "figure_recheck_20261215/corrections.json", encoding="utf-8"))
            if json.load(open(raw(c["id"]), encoding="utf-8"))["paired_sets"][c["set_index"]]["set_label"] == label.get(c["id"])]
    assert corr and all(d > 0 for _, d in corr)
    pp = [r for r in prim if r["figure_value"] == "False"]
    ppg = [g(r) for r in pp if g(r) > 0]

    # SI files over 20 slices may be read in part (protocols of steps 1, 2a and 2b, and its section 10.10)
    part_files = []
    for d in (W / "records", W / "step2/records", W / "step2b/records"):
        for p in sorted(d.glob("*.json")):
            rec = json.load(open(p, encoding="utf-8"))
            for fr in rec.get("files_read") or []:
                if fr.get("slices_total") and len(set(fr.get("slices_read") or [])) < fr["slices_total"]:
                    assert fr["label"] != "main" and fr["slices_total"] > 20, (rec["id"], fr["label"])
                    part_files.append((rec["id"], fr["label"]))

    # best parent removal and near-tie conditions of each primary set (converted as in analyze_20261211.py)
    pset = {(r["id"], r["set"]) for r in prim}
    pbest = {}
    for rec in recs:
        for s, conds, _ in A.sets_from(rec):
            if (rec["id"], s.get("set_label", "")) in pset and conds:
                pbest[rec["id"]] = max(c["p"] for c in conds)
    nt = [r for r in prim if int(r["near_tie_n"]) > 1]
    assert all(r["id"] in pbest for r in nt)
    spread = {r["id"]: float(r["near_tie_carbon_max"]) - float(r["near_tie_carbon_min"]) for r in nt}
    ntc = [r for r in nt if SPLIT[r["id"]][0] == OP]
    nto = [r for r in nt if SPLIT[r["id"]][0] != OP]
    assert sorted(r["id"] for r in nt) == summ[("all", "near_tie_ids")].split()

    # operating-choice split (post hoc)
    op = [r for r in prim if SPLIT[r["id"]][0] == OP]
    opg = sorted(g(r) for r in op if g(r) > 0)
    agree = sum(SPLIT[k][0] == BLIND[k] for k in SPLIT)

    # examples (unchanged from build_counts_20261212.py: M005 and M067)
    m = json.load(open(W / "records/M005.json", encoding="utf-8"))
    mset = [s for s in m["paired_sets"] if s["set_label"] == next(r["set"] for r in prim if r["id"] == "M005")][0]
    mc = [(float(c["parent_value"]), float(c["carbon_value"])) for c in mset["conditions"]]
    best = max(p for p, _ in mc)
    mnt = [(p, q) for p, q in mc if p >= best - 1]
    mcen = [float(c["carbon_value"]) for c in mset["conditions"] if "= 0, 0, 0, 0, 0 " in c["settings"]]
    mcenp = [float(c["parent_value"]) for c in mset["conditions"] if "= 0, 0, 0, 0, 0 " in c["settings"]]
    assert len(mcen) == len(mcenp) == 8
    m2 = json.load(open(W / "records/M067.json", encoding="utf-8"))
    # the sentence is about TOC: since the TOC set has four conditions with values and the COD set of the
    # same figure (six) is the study's primary set, so the TOC set is named here
    m2set = "Fe2+ dose series x process (Fenton / photo-Fenton), Fig. 3, colour vs TOC"
    # the text's values replace the figure readings; two conditions have no TOC value (their
    # figure readings exceed the maxima the text gives) and stay in the color range; their bounds lie in the TOC range
    c2 = [c for s in m2["paired_sets"] if s["set_label"] == m2set for c in s["conditions"]]
    p2 = max(float(c["parent_value"]) for c in c2)
    nt2 = [c for c in c2 if p2 - float(c["parent_value"]) <= 1.0]
    q2 = [float(c["carbon_value"]) for c in nt2 if c["carbon_value"] is not None]
    assert all(min(q2) <= c["carbon_upper_bound"] <= max(q2) for c in nt2 if c["carbon_value"] is None)

    # A731: the printed TOC and ciprofloxacin removals of its design table; the study
    # stays in the counts (rule fixed before reading); the SI notes the fact and gives the counts without it (post hoc)
    a7 = json.load(open(W / "step2b/records/A731.json", encoding="utf-8"))
    a7set = [s for s in a7["paired_sets"] if s["set_label"] == next(r["set"] for r in prim if r["id"] == "A731")][0]
    a7d = [round(float(c["parent_value"]) - float(c["carbon_value"]), 2) for c in a7set["conditions"]]
    ex = [r for r in prim if r["id"] != "A731"]
    exp_ = [r for r in ex if r["figure_value"] == "False"]

    def share(key):
        return summ[("bounds", key)].split("=")[-1].strip()

    strata = {}
    for key, f in (("parent", lambda r: r["parent_type"]),
                   ("carbon", lambda r: "TOC_or_DOC" if r["carbon_type"] in ("TOC", "DOC") else r["carbon_type"]),
                   ("water", lambda r: r["solution"].split()[0])):
        for val in sorted({f(r) for r in prim}):
            sub = [r for r in prim if f(r) == val]
            strata[f"{key}_{val}"] = (len(sub), sum(cls[r["id"]] == "no" for r in sub))
    # what the 52 sets are made of, with the first choice and the carbon given up in each group
    comp = {}
    for val in ("color", "named_compound", "lumped_class", "rate_constant"):
        sub = [r for r in prim if r["parent_type"] == val]
        comp[val] = dict(yes=sum(cls[r["id"]] == "yes" for r in sub), tied=sum(cls[r["id"]] == "tied" for r in sub),
                         up=sorted(g(r) for r in sub if g(r) > 0))
    ctype = Counter(r["carbon_type"] for r in prim)
    assert sum(len(x["up"]) for x in comp.values()) == sum(g(r) > 0 for r in prim)

    C = [
        ("frame1_studies", len(f1), "step 1: studies read in full (the coded studies and the 93 eligible field-sample studies; 95 were read) that measured TOC, DOC, or COD in their own experiments"),
        ("frame1_coded", sum(i.startswith("S53") for i in f1), "step 1 frame: of the coded studies"),
        ("frame1_sample", sum(i.startswith("M") for i in f1), "step 1 frame: of the field-sample studies"),
        ("frame1_excluded", sum(r["decision"] == "excluded" for r in triage), "step 1: excluded on the existing full-text record (data/endpoint_comparison/triage.csv)"),
        ("frame1_two_condition", sum(r["decision"] == "two_condition_from_record" for r in triage), "step 1: two-condition sets recorded from the existing record"),
        ("frame1_reread", len(cands), "step 1: studies read again in full"),
        ("frame2_records", len(frame2), "step 2 frame: eligible records not read in full whose abstract code for TOC or COD was yes or unclear"),
        ("frame2_open", len(open2), "step 2: of these, publisher version free to read (step 2a)"),
        ("frame2_read", len(read2), "step 2a: open-access studies read in full (one file could not be converted)"),
        ("frame2_closed", len(frame2) - len(open2), "step 2 frame: records not open access (step 2b)"),
        ("frame2b_read", len(read2b), "step 2b: of the records not open access, obtained and read in full"),
        ("frame2b_not_obtained", len(list2b) - len(read2b), "step 2b: records not obtained"),
        ("frame2_read_all", len(read2) + len(read2b), "step 2: records read in full (steps 2a and 2b)"),
        ("frame2_not_read", len(frame2) - len(read2) - len(read2b), "step 2: records not read (not obtained, or not convertible)"),
        ("si_pending", n_pending, "step-2a studies, not counting on their main text, whose text points to an SI file with the measures that could not be obtained: " + pending.split(":")[1].strip()),
        ("missing_studies", missing_m, "records of the step-2 frame not read, plus studies read without the SI file they point to (bounds, protocol 7.8)"),
        ("si_partial_files", len(part_files), "SI files over 20 slices read in the parts reporting carbon measures (protocols): " + ", ".join(f"{a} {b}" for a, b in part_files)),
        ("si_partial_studies", len({a for a, _ in part_files}), "studies with an SI file read in part"),
        ("tier1_studies", len(prim), "studies with a paired set of three or more conditions (tier 1), steps 1, 2a and 2b"),
        ("tier1_from_coded", sum(r["id"].startswith("S53") for r in prim), "tier-1 studies among the coded studies"),
        ("tier1_from_sample", sum(r["id"].startswith("M") for r in prim), "tier-1 studies among the field-sample studies"),
        ("tier1_from_step2", sum(r["part"] == "step2a" for r in prim), "tier-1 studies among the step-2a open-access studies"),
        ("tier1_from_step2b", sum(r["part"] == "step2b" for r in prim), "tier-1 studies among the step-2b studies"),
        ("tier1_earlier", sum(r["part"] in ("step1", "step2a") for r in prim), "tier-1 studies of steps 1 and 2a"),
        ("tier1_printed_only", len(printed_only), "tier-1 studies with a tier-1 set whose values are all printed (no figure reading; flags as)"),
        ("primary_figure_read", sum(r["figure_value"] == "True" for r in prim), "largest sets that include values read from a figure (flag figure_read or estimate)"),
        ("figure_rechecked", len(RECHECKED), "of these, sets whose figure values a separate run of the model first checked on 15 December 2026 "
         "(data/tables/endpoint_swap_figure_recheck_20261215.md): " + " ".join(sorted(RECHECKED))),
        ("figure_corrected", len({i for i, _ in corr}), "of these, analyzed sets in which values were corrected: " + " ".join(sorted({i for i, _ in corr}))),
        ("figure_corrected_min", num(min(d for _, d in corr)), "smallest amount by which those values were lowered, percentage points"),
        ("figure_corrected_max", num(max(d for _, d in corr)), "largest amount by which those values were lowered, percentage points"),
        ("primary_figure_read_changed", len(flipped), "analyzed sets counted as read from a figure here but not by the analysis column any_estimate: " + " ".join(flipped)
         + "; tier-1 sets of any study: " + " ".join(flipped_t1)),
        ("first_choice_yes", sum(c == "yes" for c in cls.values()), "largest sets: first choice yes (Table S13)"),
        ("first_choice_tied", sum(c == "tied" for c in cls.values()), "largest sets: first choice tied (Table S13)"),
        ("first_choice_no", sum(c == "no" for c in cls.values()), "largest sets: first choice no (Table S13)"),
        ("no_carbon_given_up", sum(x == 0 for x in given), "largest sets: the condition first by parent removal is the only one first and is first by carbon removal (carbon given up 0)"),
        ("carbon_given_up", len(gp), "largest sets with carbon given up above 0 (ties at the parent maximum averaged)"),
        ("given_up_min", num(min(gp)), "smallest carbon given up above 0, percentage points"),
        ("given_up_max", num(max(given)), "largest carbon given up, percentage points"),
        ("given_up_median", num(statistics.median(gp)), "median carbon given up among the sets giving up some, percentage points"),
        ("given_up_lt10", sum(x < 10 for x in gp), "sets giving up some carbon, less than 10 percentage points"),
        ("given_up_ge10", sum(x >= 10 for x in gp), "sets giving up 10 percentage points or more"),
        ("same_first_choice", sum(r["same_choice"] == "True" for r in prim), "largest sets in which a condition first by parent removal (alone or tied) is first by carbon removal"),
        ("printed_sets", len(pp), "largest sets with no value read from a figure"),
        ("printed_no_carbon_given_up", sum(g(r) == 0 for r in pp), "of these, carbon given up 0"),
        ("printed_carbon_given_up", len(ppg), "of these, carbon given up above 0"),
        ("printed_given_up_min", num(min(ppg)), "of these, smallest carbon given up above 0, percentage points"),
        ("printed_given_up_max", num(max(ppg)), "of these, largest carbon given up, percentage points"),
        ("printed_first_choice_tied", sum(cls[r["id"]] == "tied" for r in pp), "of these, first choice tied"),
        ("printed_first_choice_no", sum(cls[r["id"]] == "no" for r in pp), "of these, first choice no"),
        ("spearman_sets", len(sp), "largest sets with four or more conditions (Spearman computed)"),
        ("spearman_high", len(hi), "of these, Spearman rho 0.5 or above"),
        ("spearman_high_min", num(min(hi), 2), "smallest rho of those 0.5 or above"),
        ("spearman_high_max", f"{max(hi):.1f}", "largest rho of those 0.5 or above"),
        ("spearman_low", len(lo), "sets with rho below 0.5"),
        ("spearman_low_min", num(min(lo), 2), "smallest rho below 0.5"),
        ("spearman_low_max", num(max(lo), 2), "largest rho below 0.5"),
        ("near_tie_sets", len(nt), "largest sets with two or more conditions within 1 percentage point of the best parent removal"),
        ("near_tie_best_min", f"{min(pbest[r['id']] for r in nt):.0f}", "lowest best parent removal among the near-tie sets, % (converted as in analyze_20261211.py)"),
        ("near_tie_spread_min", whole_or_one(min(spread.values())), "smallest range of carbon removal among those conditions, percentage points"),
        ("near_tie_spread_max", whole_or_one(max(spread.values())), "largest range of carbon removal among those conditions, percentage points"),
        ("near_tie_choice_sets", len(ntc), "near-tie sets whose whole set is of operating choices (rule file 2026-12-14): " + " ".join(sorted(r["id"] for r in ntc))),
        ("near_tie_other_sets", len(nto), "near-tie sets that also or only vary something not an operating choice: " + " ".join(sorted(r["id"] for r in nto))),
        ("near_tie_other_not", sum(SPLIT[r["id"]][0] == NOT for r in nto), "of these, only factors that are not operating choices"),
        ("near_tie_other_mixed", sum(SPLIT[r["id"]][0] == MIX for r in nto), "of these, mixed"),
        ("near_tie_choice_best_min", whole_or_one(min(pbest[r['id']] for r in ntc)), "lowest best parent removal among the operating-choice near-tie sets, %"),
        ("near_tie_choice_best_max", f"{max(pbest[r['id']] for r in ntc):.0f}", "highest best parent removal among the operating-choice near-tie sets, %"),
        ("near_tie_choice_best_ge90", sum(pbest[r["id"]] >= 90 for r in ntc), "operating-choice near-tie sets with a best parent removal of 90% or more (the ceiling measure of the abstract)"),
        ("near_tie_choice_spread_min", whole_or_one(min(spread[r["id"]] for r in ntc)), "smallest range of carbon removal among the near-tie conditions of the operating-choice sets, percentage points"),
        ("near_tie_choice_spread_max", whole_or_one(max(spread[r["id"]] for r in ntc)), "largest range of carbon removal among the near-tie conditions of the operating-choice sets, percentage points"),
        ("op_sets", len(op), "analyzed sets of operating choices only (post hoc split, rule file 2026-12-14)"),
        ("op_not_sets", sum(v[0] == NOT for v in SPLIT.values()), "analyzed sets varying only what is not an operating choice"),
        ("op_mixed_sets", sum(v[0] == MIX for v in SPLIT.values()), "analyzed sets varying both"),
        ("op_no_carbon_given_up", sum(g(r) == 0 for r in op), "operating-choice sets: carbon given up 0"),
        ("op_carbon_given_up", len(opg), "operating-choice sets: carbon given up above 0"),
        ("op_given_up_min", num(min(opg)), "operating-choice sets: smallest carbon given up above 0, percentage points"),
        ("op_given_up_max", num(max(opg)), "operating-choice sets: largest carbon given up, percentage points"),
        ("op_first_choice_tied", sum(cls[r["id"]] == "tied" for r in op), "operating-choice sets: first choice tied"),
        ("op_first_choice_no", sum(cls[r["id"]] == "no" for r in op), "operating-choice sets: first choice no"),
        ("op_blind_agree", agree, "sets classified alike by Claude and by a model instance reading blind (of all analyzed sets); Claude's first reading of A564 was undecided and was settled from the record after the blind class was seen"),
        ("earlier_given_up", sum(g(r) > 0 for r in prim if r["part"] in ("step1", "step2a")), "steps 1 and 2a: largest sets with carbon given up above 0"),
        ("later_given_up", sum(g(r) > 0 for r in prim if r["part"] == "step2b"), "step 2b: largest sets with carbon given up above 0"),
        ("fisher_p", summ[("compare", "fisher_two_sided_p")], "Fisher's exact test, two-sided, carbon given up above 0 against none, steps 1 and 2a against step 2b (protocol 7.7)"),
        ("share_none", share("share_given_up_none_observed"), "share of tier-1 studies giving up no carbon"),
        ("share_none_low", share("share_given_up_none_lower"), "lower bound, every missing study tier 1 and giving up carbon (protocol 7.8)"),
        ("share_none_high", share("share_given_up_none_upper"), "upper bound, every missing study tier 1 and giving up none"),
        ("share_no", share("share_first_choice_no_observed"), "share of tier-1 studies with first choice no"),
        ("share_no_low", share("share_first_choice_no_lower"), "lower bound for first choice no"),
        ("share_no_high", share("share_first_choice_no_upper"), "upper bound for first choice no"),
        ("stratum_color", strata["parent_color"][0], "analyzed sets with color as the parent measure"),
        ("stratum_color_no", strata["parent_color"][1], "of these, first choice no"),
        ("stratum_named", strata["parent_named_compound"][0], "analyzed sets with a named compound as the parent measure"),
        ("stratum_named_no", strata["parent_named_compound"][1], "of these, first choice no"),
        ("stratum_lumped", strata["parent_lumped_class"][0], "analyzed sets with a lumped class (total phenols, UV254, A254, total PAHs, a mixture) as the parent measure"),
        ("stratum_lumped_no", strata["parent_lumped_class"][1], "of these, first choice no"),
        ("stratum_rate", strata["parent_rate_constant"][0], "analyzed sets with a rate constant as the parent measure"),
        ("stratum_rate_no", strata["parent_rate_constant"][1], "of these, first choice no"),
        ("stratum_color_yes", comp["color"]["yes"], "analyzed sets with color as the parent measure: first choice yes"),
        ("stratum_color_tied", comp["color"]["tied"], "color: first choice tied"),
        ("stratum_named_yes", comp["named_compound"]["yes"], "analyzed sets with a named compound as the parent measure: first choice yes"),
        ("stratum_named_tied", comp["named_compound"]["tied"], "named compound: first choice tied"),
        ("stratum_named_given_up", len(comp["named_compound"]["up"]), "named compound: sets giving up some TOC or COD removal"),
        ("stratum_named_given_up_min", num(min(comp["named_compound"]["up"])), "named compound: smallest removal given up above 0, percentage points"),
        ("stratum_named_given_up_max", num(max(comp["named_compound"]["up"])), "named compound: largest removal given up, percentage points"),
        ("stratum_lumped_yes", comp["lumped_class"]["yes"], "analyzed sets with a lumped class as the parent measure: first choice yes"),
        ("stratum_lumped_tied", comp["lumped_class"]["tied"], "lumped class: first choice tied"),
        ("stratum_rate_yes", comp["rate_constant"]["yes"], "analyzed sets with a rate constant as the parent measure: first choice yes"),
        ("stratum_rate_tied", comp["rate_constant"]["tied"], "rate constant: first choice tied"),
        ("stratum_toc_itself", ctype["TOC"], "analyzed sets with TOC itself as the bulk organic measure"),
        ("stratum_doc", ctype["DOC"], "analyzed sets with DOC as the bulk organic measure"),
        ("stratum_real", strata["water_real"][0], "analyzed sets in real water or wastewater"),
        ("stratum_real_no", strata["water_real"][1], "of these, first choice no"),
        ("stratum_spiked", strata["water_spiked"][0], "analyzed sets in real water dosed with the target"),
        ("stratum_spiked_no", strata["water_spiked"][1], "of these, first choice no"),
        ("stratum_synthetic", strata["water_synthetic"][0], "analyzed sets in a synthetic solution of the target"),
        ("stratum_synthetic_no", strata["water_synthetic"][1], "of these, first choice no"),
        ("tier1_rate_2a", summ[("bounds", "tier1_rate_read_step2a")].split("/")[0], "tier-1 studies among the step-2a studies read"),
        ("tier1_rate_2b", summ[("bounds", "tier1_rate_read_step2b")].split("/")[0], "tier-1 studies among the step-2b studies read"),
        ("stratum_cod", strata["carbon_COD"][0], "analyzed sets with COD as the bulk organic measure"),
        ("stratum_cod_no", strata["carbon_COD"][1], "of these, first choice no"),
        ("stratum_toc", strata["carbon_TOC_or_DOC"][0], "analyzed sets with TOC or DOC as the bulk organic measure"),
        ("stratum_toc_no", strata["carbon_TOC_or_DOC"][1], "of these, first choice no"),
        ("a731_runs", len(a7d), "A731 (10.1016/j.eti.2021.101761): runs of its Box-Behnken table (Table 2 of the study)"),
        ("a731_diff", f"{statistics.mode(a7d):.2f}", "A731: the most common difference between the printed ciprofloxacin and TOC removals, percentage points"),
        ("a731_diff5", sum(x == 5.0 for x in a7d), "A731: runs whose printed TOC removal is 5.00 percentage points below the printed ciprofloxacin removal"),
        ("excl_sets", len(ex), "analyzed sets without A731 (post hoc)"),
        ("excl_no_carbon_given_up", sum(g(r) == 0 for r in ex), "without A731: carbon given up 0"),
        ("excl_first_choice_tied", sum(cls[r["id"]] == "tied" for r in ex), "without A731: first choice tied"),
        ("excl_first_choice_no", sum(cls[r["id"]] == "no" for r in ex), "without A731: first choice no"),
        ("excl_printed_sets", len(exp_), "without A731: sets with no value read from a figure"),
        ("excl_printed_no_carbon_given_up", sum(g(r) == 0 for r in exp_), "without A731, printed values only: carbon given up 0"),
        ("excl_printed_first_choice_tied", sum(cls[r["id"]] == "tied" for r in exp_), "without A731, printed values only: first choice tied"),
        ("excl_printed_first_choice_no", sum(cls[r["id"]] == "no" for r in exp_), "without A731, printed values only: first choice no"),
        ("example_runs", len(mc), "M005 (10.1016/j.eti.2021.101550): runs in the designed experiment (SI Table S2 of the study)"),
        ("example_near_tie", len(mnt), "M005: runs within 1 percentage point of the best isophorone conversion"),
        ("example_parent_min", f"{min(p for p, _ in mnt):.1f}", "M005: lowest isophorone conversion among those runs, %"),
        ("example_parent_max", f"{max(p for p, _ in mnt):.1f}", "M005: highest isophorone conversion, %"),
        ("example_toc_min", f"{min(q for _, q in mnt):.1f}", "M005: lowest TOC removal among those runs, %"),
        ("example_toc_max", f"{max(q for _, q in mnt):.1f}", "M005: highest TOC removal among those runs, %"),
        ("example_center_n", len(mcen), "M005: replicate runs at the design centre (coded levels all 0)"),
        ("example_center_toc_min", f"{min(mcen):.1f}", "M005: lowest TOC removal among the centre replicates, %"),
        ("example_center_toc_max", f"{max(mcen):.1f}", "M005: highest TOC removal among the centre replicates, %"),
        ("example_center_parent_min", f"{min(mcenp):.1f}", "M005: lowest isophorone conversion among the centre replicates, %"),
        ("example_center_parent_max", f"{max(mcenp):.1f}", "M005: highest isophorone conversion among the centre replicates, %"),
        ("example2_near_tie", len(nt2), "M067 (10.1016/j.jenvman.2025.124873): conditions within 1 percentage point of the best color removal"),
        ("example2_parent_min", whole_or_one(min(float(c["parent_value"]) for c in nt2)), "M067: lowest color removal among those conditions, % (the study's text)"),
        ("example2_parent_max", whole_or_one(max(float(c["parent_value"]) for c in nt2)), "M067: highest color removal among those conditions, % (the study's text)"),
        ("example2_toc_min", whole_or_one(min(q2)), "M067: lowest TOC removal among those conditions, % (read from the study's Fig. 3e)"),
        ("example2_toc_max", whole_or_one(max(q2)), "M067: highest TOC removal among those conditions, % (the study's text, the maximum of photo-Fenton)"),
    ]
    # the counts a second check recomputed on its own (message of 2026-12-14): checked here
    v = {n: x for n, x, _ in C}
    expect = {"tier1_studies": 52, "first_choice_yes": 25, "first_choice_tied": 7, "first_choice_no": 20,
              "carbon_given_up": 27, "given_up_min": "1.0", "given_up_max": "31.6", "given_up_median": "5.5",
              "given_up_ge10": 4, "printed_sets": 24, "printed_no_carbon_given_up": 12, "printed_first_choice_tied": 2,
              "printed_first_choice_no": 10, "printed_carbon_given_up": 12, "printed_given_up_min": "1.9",
              "printed_given_up_max": "13.7", "spearman_sets": 46, "spearman_high": 36, "spearman_low": 10,
              "near_tie_sets": 21, "near_tie_spread_min": "2", "near_tie_spread_max": "46", "fisher_p": "0.255",
              "share_none": "0.481", "share_none_low": "0.403", "share_none_high": "0.565", "share_no": "0.385",
              "share_no_low": "0.323", "share_no_high": "0.484", "earlier_given_up": 8, "later_given_up": 19,
              "a731_runs": 29, "a731_diff5": 20, "a731_diff": "5.00", "excl_sets": 51, "excl_no_carbon_given_up": 24, "excl_first_choice_tied": 7,
              "excl_first_choice_no": 20, "excl_printed_sets": 23, "excl_printed_no_carbon_given_up": 11,
              "excl_printed_first_choice_tied": 2, "excl_printed_first_choice_no": 10, "primary_figure_read": 28, "stratum_real": 23, "stratum_real_no": 7, "stratum_spiked": 3, "stratum_spiked_no": 1,
              "stratum_synthetic": 26, "stratum_synthetic_no": 12, "tier1_rate_2a": "9", "tier1_rate_2b": "32",
              # recounted by hand from the outcomes table on 12-15, and by a second check on its own
              "stratum_color": 24, "stratum_color_yes": 9, "stratum_color_tied": 3, "stratum_color_no": 12,
              "stratum_named": 15, "stratum_named_yes": 9, "stratum_named_tied": 2, "stratum_named_no": 4,
              "stratum_named_given_up": 6, "stratum_named_given_up_min": "1.0", "stratum_named_given_up_max": "9.6",
              "stratum_lumped": 11, "stratum_lumped_yes": 6, "stratum_lumped_tied": 2, "stratum_lumped_no": 3,
              "stratum_rate": 2, "stratum_rate_yes": 1, "stratum_rate_tied": 0, "stratum_rate_no": 1,
              "stratum_cod": 29, "stratum_toc_itself": 19, "stratum_doc": 4}  # M067 primary set now COD
    bad = {k: (v[k], e) for k, e in expect.items() if str(v[k]) != str(e)}
    assert not bad, bad

    with open(OUT_COUNTS, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["name", "value", "definition"])
        w.writerows(C)

    dois = {}
    for d in (W / "records", W / "step2/records", W / "step2b/records"):
        for p in d.glob("*.json"):
            dois[p.stem] = json.load(open(p, encoding="utf-8"))["doi"]
    choice = {OP: ("yes", "是"), NOT: ("no", "否"), MIX: ("mixed", "混合")}
    order = sorted(prim, key=lambda r: (-int(r["n"]), r["id"]))
    with open(OUT_TABLE, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "doi", "process_target", "conditions", "process_target_zh", "conditions_zh", "n", "parent",
                    "parent_zh", "carbon", "water", "water_zh", "first_choice", "given_up_pp", "near_tie_n",
                    "near_tie_carbon_min", "near_tie_carbon_max", "spearman", "figure_read", "operating", "note"])
        for r in order:
            lab = LABELS[r["id"]]
            wat = WATER_OF.get(r["id"], WATER[r["solution"]])
            w.writerow([r["id"], dois[r["id"]], lab[0], lab[1], lab[2], lab[3], r["n"], OLD.PARENT[r["parent_type"]][0],
                        OLD.PARENT[r["parent_type"]][1], r["carbon_type"], wat[0], wat[1], cls[r["id"]],
                        num(r["carbon_given_up_pp"]), r["near_tie_n"], r["near_tie_carbon_min"], r["near_tie_carbon_max"],
                        num(r["spearman"], 2) if r["spearman"] else "", r["figure_value"] == "True",
                        choice[SPLIT[r["id"]][0]][0], "a" if r["id"] == "A731" else ""])
    with open(OUT_SPLIT, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "class", "operating_factors", "other_factors", "reason", "blind_class", "near_tie_label",
                    "first_choice", "given_up_pp"])
        ntl = M.NEAR_TIE_CLASS
        for r in order:
            c, fo, fn = SPLIT[r["id"]]
            lab = f"{ntl[r['id']][0]}: {ntl[r['id']][1]}" if r["id"] in ntl else ""
            if r["id"] in ntl and ntl[r["id"]][0] != c:
                assert r["id"] in REASON, r["id"]
            w.writerow([r["id"], c, fo, fn, REASON.get(r["id"], ""), BLIND[r["id"]], lab, cls[r["id"]],
                        num(r["carbon_given_up_pp"])])
    for n, x, _ in C:
        print(f"{n} = {x}")
    print(f"wrote {OUT_OUTCOMES.name}, {OUT_COUNTS.name}, {OUT_TABLE.name} ({len(order)} rows), {OUT_SPLIT.name}")


if __name__ == "__main__":
    main()
