#!/usr/bin/env python3
"""Two derived fields for the 2026-12-10 restructure.

(1) headline_class / headline_value: from the coded C2 headline_removal (status `reported` only). A headline is
    `parent_or_color` when it is a removal of the named target(s), a color, or a lumped parent class; `carbon` when it is
    TOC, COD, or a TOC-based "removal"; `compiled` when it is a mean over other papers. Value: the number coded in C2
    (abstract or conclusion first); several targets or catalysts: the highest; ">x%", "about x%", "x-y%": x;
    "x% remaining": 100 - x. Measured if the paper prints both a measured and a predicted value, else as printed.
(2) selective: `yes` when the study states that a selective oxidant (singlet oxygen, a high-valent metal-oxo species,
    the nonradical electron-transfer pathway of persulfate, or direct molecular ozone) dominates or contributes in its
    own system, or makes such a species the model's target; `no` otherwise (named only in the introduction, ruled out,
    radicals dominant, photocatalytic or anodic charge transfer); `unclear` when the text alternates without evidence.
    Read from the coded E1/E3 details and quotes and, where those were not enough, the paper's reading text.

Every row below was set by hand against the coded detail; the script only writes the table.
Output: data/coded_studies/derived_selectivity_saturation_20261210.csv (key, headline_class, headline_value,
headline_note, selective, selective_note).
2026-12-11: two headlines set to the measured confirmation value as the
rule above says (10.1016/j.envres.2020.109367 98.7 -> 98.5; 10.3390/reactions6020023 99.347 -> 98.5); the table is limited to
the 53 coded studies (a kinetics-context source had been written as a 54th row). No count changes.
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from lib.retracted_20261215 import is_retracted  # noqa: E402  (the retracted study is not a coded study)
OUT = ROOT / "data/coded_studies/derived_selectivity_saturation_20261210.csv"

H = {  # key: (class, value, note)
    "10_1002_jctb_7697": ("parent_or_color", 92.5, "dye decolorization, measured"),
    "10_1007_s11244_020_01320_0": ("parent_or_color", 99, "decolorization at the stated optimum"),
    "10_1007_s11270_026_09321_7": ("parent_or_color", 88.9, "total phenols (lumped parent class)"),
    "10_1007_s11356_020_09674_4": ("parent_or_color", 96.25, "AO7, measured (predicted 94.974)"),
    "10_1007_s11356_021_17285_w": ("parent_or_color", 90, "naproxen, about 90%"),
    "10_1007_s11356_022_19230_x": ("parent_or_color", 100, "almost 100% color"),
    "10_1016_j_cartre_2025_100571": ("parent_or_color", 91.01, "amoxicillin, measured"),
    "10_1016_j_cej_2024_152081": ("parent_or_color", 95, "SMX >95%"),
    "10_1016_j_cej_2026_178937": ("parent_or_color", 94, "metronidazole about 94%"),
    "10_1016_j_dwt_2024_100721": ("parent_or_color", 91.5, "caffeine"),
    "10_1016_j_envres_2020_109367": ("parent_or_color", 98.5, "AB113, measured in three confirmation runs (predicted maximum 98.7; corrected 12-11)"),
    "10_1016_j_envres_2021_112359": ("parent_or_color", 94.35, "AB113, ANN-predicted maximum"),
    "10_1016_j_fuel_2021_120967": ("parent_or_color", 99, "phenol >99% (TOC >30% printed beside it)"),
    "10_1016_j_jclepro_2018_05_267": ("parent_or_color", 84.45, "SMX at the ANN optimum, measured"),
    "10_1016_j_jece_2025_117332": ("parent_or_color", 95.3, "tetracycline"),
    "10_1016_j_jhazmat_2024_134309": ("parent_or_color", 97, "levofloxacin 94%, norfloxacin 97%: highest"),
    "10_1016_j_jphotochem_2025_116739": ("parent_or_color", 99, "RhB 99-100%"),
    "10_1016_j_jtice_2014_10_022": ("parent_or_color", 86.14, "fluoxetine"),
    "10_1016_j_jwpe_2022_102759": ("parent_or_color", 77, "decolorization, model-predicted, not tested"),
    "10_1016_j_jwpe_2025_107014": ("parent_or_color", 99, "acetaminophen"),
    "10_1016_j_materresbull_2026_114379": ("parent_or_color", 92.57, "methylene blue"),
    "10_1016_j_rineng_2026_109818": ("parent_or_color", 79.25, "tetracycline, measured (predicted 75.13)"),
    "10_1016_j_ultsonch_2023_106740": ("parent_or_color", 100, "methylene blue decolorization"),
    "10_1021_acsestwater_0c00192": ("carbon", None, "predicted TOC removal 57%"),
    "10_1038_s41467_025_65500_w": ("parent_or_color", 90, "SDZ >90% over 30 days, flow-through"),
    "10_1038_s41598_026_51108_7": ("parent_or_color", 98.34, "methylene blue"),
    "10_12913_22998624_215395": ("carbon", None, "COD 45%, 74%, 80%"),
    "10_1515_ijcre_2015_0220": ("parent_or_color", 99, "decolorization 98.4% and 99%: highest"),
    "10_3390_catal11101206": ("carbon", None, "100% TOC"),
    "10_3390_membranes12090849": ("parent_or_color", 91, "niflumic acid"),
    "10_3390_molecules28135119": ("carbon", None, "SMX 'removal efficiency' computed from TOC"),
    "10_3390_reactions6020023": ("parent_or_color", 98.5, "brilliant cresyl blue decolorization, measured in the confirmation run (predicted 99.347; corrected 12-11)"),
    "10_5004_dwt_2021_27340": ("parent_or_color", 90.4, "9.6% phenol remaining"),
    "10_1021_acs_est_6c04918": ("parent_or_color", 71, "naproxen >71% after five cycles (abstract)"),
    "10_1016_j_watres_2026_127086": ("parent_or_color", 96, "tetracycline, CBC/PMS"),
    "10_1016_j_jhazmat_2026_142422": ("compiled", None, "mean over compiled papers"),
    "10_1016_j_envres_2025_122811": ("parent_or_color", 97.49, "ciprofloxacin"),
    "10_1038_s44221_026_00634_9": ("parent_or_color", 90.5, "PFOA"),
}
S = {  # key: (selective, note)
    "10_1016_j_apcatb_2025_125322": ("yes", "model target: 1O2 contribution in carbon-catalysed persulfate systems"),
    "10_1016_j_cej_2026_178937": ("yes", "TEDA quenching cut degradation by 52% (1O2 contributing)"),
    "10_1016_j_jhazmat_2024_134309": ("yes", "CoO/PMS: TEMP-1O2 signal, NaN3 quenching"),
    "10_1038_s41467_025_65500_w": ("yes", "1O2 said to account for 95.82-98.21%; PMSO probe"),
    "10_3390_w18080945": ("yes", "HA-CuO/PMS: no DMPO adduct, interpreted as non-radical"),
    "10_1016_j_envres_2025_122811": ("yes", "Co-CuO and CoFe2O4/PMS: only 1O2 by EPR"),
    "10_1016_j_watres_2026_127126": ("yes", "rate ordering explained by interfacial electron transfer (interpretation only)"),
    "10_1021_acs_est_6c04918": ("no", "OH radical dominant (DMPO-OH, no TEMP-1O2 signal)"),
    "10_1016_j_watres_2026_127086": ("no", "sp2 carbon said to promote electron transfer and radical generation"),
    "10_1016_j_materresbull_2026_114379": ("no", "photocatalytic charge transfer; OH, O2-, h+ scavenged"),
    "10_1016_j_cartre_2025_100571": ("no", "photocatalytic charge transfer"),
    "10_1021_acs_est_2c08771": ("no", "anodic oxidation; electron transfer used to explain SHAP only"),
    "10_1038_s44221_026_00634_9": ("no", "1O2 named in the introduction only; EPR lists SO4-, HO, 1O2 without a stated role"),
    "10_1016_j_jhazmat_2026_142422": ("no", "field-level mechanism labels of other papers (cited separately)"),
    "10_3390_w17091364": ("unclear", "alternates radical and non-radical attributions, argued from literature"),
}


def main():
    k53 = set(json.load(open(ROOT / "data/coded_studies/study_keys_53.json", encoding="utf-8")))  # the coded studies only (12-11)
    k53 = {k for k in k53 if not is_retracted(k)}
    for k in [k for k in H if is_retracted(k)]:
        del H[k]
    keys = [r["key"] for r in csv.DictReader(open(ROOT / "data/coded_studies/coded_studies.csv", encoding="utf-8")) if r["key"] in k53]
    st = {r["key"]: r for r in csv.DictReader(open(ROOT / "data/coded_studies/coded_studies.csv", encoding="utf-8")) if r["key"]}
    rep = {k for k in keys if st[k]["C2_status"] == "reported"}  # keys: the coded studies
    assert set(H) == rep, (sorted(rep - set(H)), sorted(set(H) - rep))
    assert set(S) <= set(keys)
    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["key", "headline_class", "headline_value", "headline_note", "selective", "selective_note"])
        for k in keys:
            c, v, n = H.get(k, ("none", None, f"C2 {st[k]['C2_status']}"))
            s, sn = S.get(k, ("no", "no selective oxidant named in the coded mechanism fields"))
            w.writerow([k, c, "" if v is None else v, n, s, sn])
    vals = [v for c, v, _ in H.values() if c == "parent_or_color"]
    print(len(keys), "studies;", len(vals), "parent/color headlines;", sum(v >= 90 for v in vals), ">=90;",
          sum(v >= 95 for v in vals), ">=95; selective yes", sum(s == "yes" for s, _ in S.values()))


if __name__ == "__main__":
    main()
