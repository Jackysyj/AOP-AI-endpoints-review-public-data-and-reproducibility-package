# -*- coding: utf-8 -*-
"""Model-side refit: design specifications for the longer endpoint-swap list (steps 1, 2a and 2b), written
2026-12-14 before any fitting (protocol protocols/2026-12-13_endpoint_refit_protocol.md, sections 2 and 6).

Reads endpoint_refit/design_specs_20261213.json (the 20 studies of 12-13, left unchanged) and writes
endpoint_refit/design_specs_20261214.json = the same 20 entries, byte-for-byte the same values, plus one entry
for each of the 32 new tier-1 studies of step 2b. Stops if an old entry would change.
Sources of each new entry: the step-2b record (primary set's 'varied', 'notes' and settings strings) and the paper blocks
the record cites, printed with paper-reading 'block'; the blocks are named per entry.
Usage: python3.11 -B endpoint_refit/scripts/extend_specs_20261214.py
"""
import json
from pathlib import Path

REFIT = Path(__file__).resolve().parents[1]
OLD = REFIT / "design_specs_20261213.json"
NEW = REFIT / "design_specs_20261214.json"


def f(name, unit, regex, lo, hi, operating=True):
    return {"name": name, "unit": unit, "regex": regex, "box_low": lo, "box_high": hi, "operating": operating}


ADD = {
    "A015": {
        "status": "design",
        "design": "Central composite design, 6 factors: 64 factorial (2^6), 12 axial (alpha about 1.05), 7 centre runs; "
                  "83 runs (SI Table S5)",
        "settings_source": "printed",
        "factors": [
            f("Initial pH", "", r"pH ([\d.]+);", 2.5, 9.0),
            f("Catalyst dose", "g/L", r"catalyst dosage ([\d.]+) g/L", 0.2, 1.0),
            f("Temperature", "degC", r"temperature ([\d.]+) ", 20.0, 60.0),
            f("H2O2", "g/L", r"H2O2 conc\. ([\d.]+) g/L", 0.2, 2.0),
            f("Shaking speed", "rpm", r"shaking speed ([\d.]+) rpm", 75.0, 245.0),
            f("Reaction time", "min", r"reaction time ([\d.]+) min", 10.0, 100.0),
        ],
        "levels_note": "SI Table S2 [p1.15] prints -alpha/-1/0/+1/+alpha: pH 2.3349/2.5/5.75/9.0/9.1651; catalyst "
                       "0.1796/0.20/0.6/1.0/1.02032 g/L; temperature 18.984/20/40/60/61.016 C; H2O2 "
                       "0.15428/0.20/1.1/2.0/2.04572 g/L; shaking 70.682/75/160/245/249.318 rpm; time "
                       "7.714/10/55/100/102.286 min (the runs of Table S5 print the low catalyst axial level as 0.17968, "
                       "per the record). Real textile wastewater; all six are operating choices. Initial COD "
                       "and colour of each run are not printed (record notes).",
    },
    "A375": {
        "status": "design",
        "design": "Two-level factorial 2^3 plus 4 centre repeats, 12 runs, called a CCD by the authors; no axial runs "
                  "(Table 1 [p4.5]; [p4.1]: 'factorial scheme with two levels (2^3) + 4 repetitions at the central point')",
        "settings_source": "printed",
        "factors": [
            f("Volumetric flow rate Qv", "L/h", r"Qv ([\d.]+) L h-1", 55.0, 85.0),
            f("Current density j", "mA/cm2", r"j ([\d.]+) mA cm-2", 5.0, 15.0),
            f("NaCl", "g/L", r"NaCl ([\d.]+) g L-1", 2.0, 3.0),
        ],
        "levels_note": "Levels 55/70/85 L/h, 5/10/15 mA/cm2, 2.0/2.5/3.0 g/L; with only factorial and centre runs the "
                       "square terms cannot be told apart, so the ladder of protocol section 3 decides the model.",
    },
    "A668": {
        "status": "design",
        "design": "Box-Behnken design, 4 factors, 29 runs (Table 5 [p6.1]); [p5.6] says 5 centre points, [p5.10] says 3; "
                  "Table 5 has 5 centre rows",
        "settings_source": "printed",
        "factors": [
            f("Initial dye concentration", "ppm", r"initial dye conc ([\d.]+) ppm", 5.0, 100.0, operating=False),
            f("Catalyst dose", "mg/L", r"catalyst dosage ([\d.]+) mg/L", 50.0, 1500.0),
            f("Reaction time", "min", r"reaction time ([\d.]+) min", 60.0, 300.0),
            f("pH", "", r"pH ([\d.]+)", 2.0, 12.0),
        ],
        "levels_note": "Levels 5/52.5/100 ppm, 50/775/1500 mg/L, 60/180/300 min, pH 2/7/12. Initial Eosin Y "
                       "concentration is set when the solution is made: not an operating choice, held at the box centre "
                       "(52.5 ppm). Table 5 header prints the COD response as 'COD Removal PPM' while Eq. 6 [p10.7] calls "
                       "it percentage COD removal; values 37.95-91.1 are used as % removal, as in the endpoint-swap test "
                       "(source inconsistency, reported).",
    },
    "A731": {
        "status": "design",
        "design": "Box-Behnken design, 4 factors at 3 levels, 29 runs (Table 2 [p4.2]; [p3.8])",
        "settings_source": "printed",
        "factors": [
            f("Solution pH", "", r"solution pH ([\d.]+)", 2.0, 10.0),
            f("Irradiation time", "min", r"irradiation time ([\d.]+) min", 60.0, 120.0),
            f("Catalyst dose", "g/L", r"catalyst dose ([\d.]+) g/L", 1.0, 3.0),
            f("Initial CIP concentration", "mg/L", r"initial CIP ([\d.]+) mg/L", 5.0, 15.0, operating=False),
        ],
        "levels_note": "Levels pH 2/6/10, 60/90/120 min, 1/2/3 g/L, 5/10/15 mg/L. Initial ciprofloxacin concentration "
                       "is set when the solution is made: not an operating choice, held at the box centre (10 mg/L). "
                       "In 20 of the 29 printed runs TOC removal is exactly CIP degradation minus 5.00 percentage points "
                       "(counted from out_20261214_b1b2b3/designs/A731.csv; reported, not judged).",
    },
    "A354": {
        "status": "design",
        "design": "Catalyst-preparation data set of 64 rows (SI Table S3 [p4.2]); rows 1-43 have the layout of a "
                  "five-factor central composite design (32 factorial, 10 axial at about +/-2.38, 1 centre; the paper "
                  "does not name a design); row 44 nearly repeats row 16; rows 45-64 are four repeats each of five "
                  "formulations outside that layout (Fe 0.09-0.17, NH3 4.95-5.35, PEG 0.19, t 1.25, T 26.5)",
        "settings_source": "printed",
        "factors": [
            f("PEG addition", "% (main text [p3.16])", r"PEG ([\d.]+)", 0.06, 0.14),
            f("t (calcination time, reader's reading of the head)", "h", r"\bt ([\d.]+)", 4.0, 8.0),
            f("T (aging time, reader's reading of the head)", "h", r"\bT ([\d.]+)", 20.0, 28.0),
            f("Ammonia addition", "mL", r"NH3 ([\d.]+)", 7.406, 9.522),
            f("Iron doping", "% (main text [p3.16])", r"Fe ([\d.]+)", 0.02, 0.04),
        ],
        "levels_note": "Factors are catalyst-preparation variables, not reaction conditions; ozonation conditions are "
                       "fixed. Counted as operating choices: section 6 of the protocol names only the initial pollutant "
                       "concentration set by dilution or spiking and the water matrix as non-operating, and the "
                       "endpoint-swap test classes this study's near-tie set as an operating choice (catalyst "
                       "preparation). Box = factorial levels of rows 1-32. The paper says 64 catalysts were made, seven "
                       "duplicate sets were discarded and 57 used ([p3.16]); Table S3 prints 64 rows and does not say "
                       "which were discarded. Rows 46 and 47, and 62 and 63, are identical. Eight rows (45, 55, 56, "
                       "60-64) print parent conversion 100.0. Reaction time is not printed in Table S3 (20-min test, main [p3.6]).",
    },
    "A082": {
        "status": "design",
        "design": "Taguchi L9 orthogonal array, 4 factors at 3 levels, 9 runs (Table 2 [p3.7]; Table 1 [p3.2])",
        "settings_source": "printed",
        "factors": [
            f("pH", "", r"pH ([\d.]+),", 3.0, 4.0),
            f("Reaction time", "min", r"reaction time ([\d.]+) min", 10.0, 60.0),
            f("H2O2/COD", "ratio", r"H2O2/COD ([\d.]+)", 0.5, 1.5),
            f("H2O2/Fe2+", "ratio", r"H2O2/Fe2\+ ([\d.]+)", 1.5, 2.5),
        ],
        "levels_note": "Levels pH 3.0/3.5/4.0, 10/30/60 min, 0.5/1.0/1.5, 1.5/2.0/2.5 (ratios printed with unit "
                       "'mg L-1'). Nine runs for four three-level factors: the margins of protocol section 2 decide.",
    },
    "A135": {
        "status": "design",
        "design": "Ten runs of a 2^3 rotatable central composite design with axial and centre points (Table 1 [p4.9] "
                  "gives levels only, no run table; [p4.5]); the primary set holds the Tests plotted in Figs. 10-12",
        "settings_source": "not printed for every run",
        "factors": [
            f("RB5 concentration", "ppm", r"RB5 ([\d.]+) ppm", 40.0, 80.0, operating=False),
            f("NaCl", "M", r"NaCl ([\d.]+) M", 0.03, 0.1),
            f("Current density", "mA/cm2", r"([\d.]+) mA cm-2", 3.0, 10.0),
        ],
        "levels_note": "Levels -1.68/-1/0/+1/+1.68: 26.4/40/60/80/93.6 ppm, 0.0062/0.03/0.065/0.1/0.1238 M, "
                       "0.62/3.0/6.5/10.0/12.38 mA/cm2 ([p4.9]). The paper prints no run table. Settings are printed in "
                       "the text for Tests 2, 4, 11, 18 ([p11.6], [p11.7]) and 13, 14 ([p12.3]); Tests 3, 7 and 12 have "
                       "their full settings only in the figure legends (Figs. 11, 12, OCR text), with one factor in the "
                       "caption; Test 9 has only its dye concentration in the Fig. 10 caption ([p10.8]), the other two "
                       "factors are inferred and Fig. 10 has no legend (record notes). All ten 30-min COD values and four "
                       "colour values are read from figures. Protocol section 2 item 2 (settings printed in a table or the "
                       "text, not read from a figure) is not met.",
    },
}

NOT_ELIGIBLE = {
    "A041": "single-factor series: H2O2 dose 100-700 mg/L, other conditions fixed",
    "A094": "single-factor series: applied current 0.2-2.0 A, other conditions at the Fenton optimum",
    "A107": "single-factor series: PMS dose 0.5, 1.0, 2.0 mM",
    "A141": "single-factor series: initial SMT concentration 10-90 mg/L",
    "A172": "single-factor series: H2O2 dose 0-400 mg/L at pH 3",
    "A239": "category comparison only: pretreatment before UF (none, VUV, VUV/H2O2, VUV/chlorine, VUV/PS)",
    "A267": "catalyst reuse cycles 1-10 x process (Fenton, photo-Fenton): no numeric operating factor varied by design",
    "A274": "single-factor series: pH 3-11",
    "A295": "validation runs of GA-proposed conditions: only the oxalate/Fe3+ ratio R varies (9.4-10.2), Fe3+ fixed",
    "A308": "one-factor-at-a-time groups within four oxidant systems (category factor: UV/H2O2 or UV/PS, with or "
            "without Fe(II)); values are heatmap cell labels",
    "A345": "electrode configuration comparison (category) with Fe loading of the anode preparation as the only number",
    "A368": "three optimised conditions (RSM optimum and two cost-reduced optima), not a design table; three runs "
            "cannot support even the linear model",
    "A417": "reaction-time series x activated-carbon type (category): one numeric factor only",
    "A446": "catalyst reuse cycles 1-5, operating settings the same",
    "A477": "three different real wastewaters under the same conditions (water matrix only)",
    "A478": "applied current (0.35, 0.55, 0.75 A) x process (EF alone or with sepiolite, category): one numeric factor only",
    "A524": "category comparison only: oxygen injection method",
    "A525": "single-factor series: initial dye concentration 50-100 mg/L",
    "A530": "category comparison only: catalyst",
    "A564": "category comparison only: added metal ion",
    "A572": "catalyst use cycles (fresh, first and second reuse), nominal settings the same",
    "A578": "four leachate streams (water matrix) x two oxidant conditions: no design over numeric operating factors",
    "A663": "category comparison only: eleven oxidant/activation systems and season",
    "A683": "category comparison only: catalyst",
    "A718": "single-factor series: nZVI dose 40-250 mg/L, H2O2 tied to it at five times the nZVI dose",
}


def main():
    old = json.loads(OLD.read_text(encoding="utf-8"))
    new = dict(old)
    new["_about_20261214"] = ("Entries added 2026-12-14 for the 32 new tier-1 studies of endpoint-swap step 2b (outcomes "
                              "file data/endpoint_comparison/working/endswap_step1_2a_2b_outcomes_si_all_b1b2b3_20261214.csv), "
                              "before any fitting, by endpoint_refit/scripts/extend_specs_20261214.py; the 12-13 "
                              "entries are copied unchanged.")
    for sid, e in ADD.items():
        assert sid not in old, sid
        new[sid] = e
    for sid, why in NOT_ELIGIBLE.items():
        assert sid not in old, sid
        new[sid] = {"status": "not_eligible", "reason": why}
    for k, v in old.items():
        assert new[k] == v, k
    NEW.write_text(json.dumps(new, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{NEW.name}: {len(old) - 1} old entries unchanged, {len(ADD)} design and {len(NOT_ELIGIBLE)} not-eligible "
          f"entries added")


if __name__ == "__main__":
    main()
