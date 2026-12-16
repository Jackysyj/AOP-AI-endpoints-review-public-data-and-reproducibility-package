# -*- coding: utf-8 -*-
"""Model-side refit: the authors' own polynomial equations as printed (protocol section 9), transcribed by hand from
paper-reading blocks (read on 12-13 and 12-14), with the block of each equation.
Writes endpoint_refit/fit_inputs_20261214/paper_equations_20261214.json for fit_refit_20261214.py.

Format per study: status used / not_used (+ reason); source; variables coded / actual; symbols: symbol -> factor name
(as in design_specs_20261214.json), centre and step, the equation's variable = (actual - centre) / step (actual-unit
equations: centre 0, step 1); parent / carbon: terms [coefficient, "A", "A*B" or "A^2"; "" for the intercept];
fit_runs_prefix: labels of the runs the authors fitted on (transcription check only).
Usage: python3.11 -B endpoint_refit/scripts/make_paper_equations_20261214.py
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "fit_inputs_20261214/paper_equations_20261214.json"


def T(s):
    """'87.6667 + 1.125 A - 1.5625 A*C ...' -> [[87.6667, ""], [1.125, "A"], [-1.5625, "A*C"], ...]"""
    out, toks = [], s.replace("+", " + ").replace("-", " - ").split()
    sign, i = 1.0, 0
    while i < len(toks):
        t = toks[i]
        if t in "+-":
            sign = 1.0 if t == "+" else -1.0
            i += 1
            continue
        coef = sign * float(t)
        term = ""
        if i + 1 < len(toks) and toks[i + 1] not in "+-":
            term = toks[i + 1]
            i += 1
        out.append([coef, term])
        sign = 1.0
        i += 1
    return out


def sym(**kw):
    return {k: {"factor": v[0], "centre": v[1], "step": v[2]} for k, v in kw.items()}


EQ = {
    "M068": {
        "status": "used", "variables": "coded",
        "source": "SI Table S8 [p1.22] (EF: Eq. 6 COD removal, Eq. 7 colour removal), coding SI Table S1 [p1.7] "
                  "(A pH, B current, C H2O2, D time; -2..+2 = 2-4, 0.2-1.0 A, 36-164 mM, 15-75 min); fitted on the 27 "
                  "CCD runs (Part A); decimal commas as printed",
        "symbols": sym(A=("Initial pH", 3.0, 0.5), B=("Current", 0.6, 0.2), C=("H2O2", 100.0, 32.0), D=("Time", 45.0, 15.0)),
        "fit_runs_prefix": ["Part A"],
        "parent": {"eq": "Eq. 7 colour removal (%)",
                   "terms": T("79.6667 + 0.708333 A - 1.70833 B + 1.79167 C + 3.375 D + 2.1875 A*B - 0.8125 A*C "
                              "- 3.0625 A*D + 1.8125 B*C - 5.1875 B*D + 2.8125 C*D - 8.96875 A^2 - 0.21875 B^2 "
                              "- 0.96875 C^2 - 8.59375 D^2")},
        "carbon": {"eq": "Eq. 6 COD removal (%)",
                   "terms": T("87.6667 + 1.125 A - 1.04167 B + 1.375 C + 3.54167 D + 0.8125 A*B - 1.5625 A*C "
                              "- 3.5625 A*D + 2.0625 B*C - 4.9375 B*D + 2.4375 C*D - 7.94792 A^2 + 0.177083 B^2 "
                              "- 1.07292 C^2 - 7.82292 D^2")},
    },
    "M081": {
        "status": "used", "variables": "coded",
        "source": "Eqs. 12 (Y1, phenolic compounds) and 13 (Y2, COD) [p12.3]-[p12.4], coded x1-x4 ([p5.9], [p11.12]); "
                  "linear and interaction terms only. Coding taken as Design-Expert's linear coding between the low and "
                  "high levels (x4: pH 4 -> -1, 11 -> +1, so the printed centre pH 7 codes as -0.143); the paper does not "
                  "state the coding of the unequally spaced pH levels 4/7/11",
        "symbols": sym(x1=("BTNs loading", 1.0, 0.5), x2=("H2O2", 0.09, 0.06), x3=("Initial phenolics", 40.0, 20.0),
                       x4=("pH", 7.5, 3.5)),
        "parent": {"eq": "Eq. 12 Y1 (%)",
                   "terms": T("86.85 + 3.14 x1 - 3.33 x2 - 3.90 x3 - 4.89 x4 - 3.82 x1*x2 - 3.82 x1*x3 + 2.88 x1*x4 "
                              "- 3.82 x2*x3 + 2.58 x2*x4 - 0.6 x3*x4")},
        "carbon": {"eq": "Eq. 13 Y2 (%)",
                   "terms": T("90 + 2.59 x1 - 3.35 x2 - 3.63 x3 - 3.92 x4 - 3.82 x1*x2 - 3.29 x1*x3 - 3.60 x1*x4 "
                              "- 4.24 x2*x3 - 0.52 x2*x4 + 2.91 x3*x4")},
    },
    "A315": {
        "status": "used", "variables": "actual",
        "source": "Eq. 2 colour removal [p4.7] (linear) and Eq. 3 COD removal [p5.6] (reduced quadratic), actual units "
                  "(current density as in Table 2, pH, time in min)",
        "symbols": sym(Cur=("Current density", 0.0, 1.0), pH=("Initial pH", 0.0, 1.0), Time=("Time", 0.0, 1.0)),
        "parent": {"eq": "Eq. 2 colour removal (%)", "terms": T("74.99 + 0.07 Cur - 0.17 pH + 0.09 Time")},
        "carbon": {"eq": "Eq. 3 COD removal (%)",
                   "terms": T("-3.482 + 1.068 Cur - 1.823 pH + 0.115 Time - 0.004 Cur^2")},
    },
    "A405": {
        "status": "used", "variables": "coded",
        "source": "Eq. 7 decolorization [p7.4]-[p7.5] and Eq. 6 degradation (COD section) [p6.12]-[p6.13], coded A dose, "
                  "B pH, C time (Box-Behnken levels 400/475/550 mg/L, 7/8/9, 3/4/5 h); fitted on the 17 BBD runs "
                  "(run 17, whose COD the endpoint-swap test drops, is not in our table)",
        "symbols": sym(A=("B-TiO2 dose", 475.0, 75.0), B=("pH", 8.0, 1.0), C=("Irradiation time", 4.0, 1.0)),
        "fit_runs_prefix": ["Run "],
        "parent": {"eq": "Eq. 7 decolorization (%)",
                   "terms": T("66.54 + 0.13 A + 7.63 B + 8.75 C - 10.5 A*B - 14.25 A*C + 6.25 B*C - 2.77 A^2 + 6.27 B^2 "
                              "- 4.98 C^2")},
        "carbon": {"eq": "Eq. 6 degradation (%)",
                   "terms": T("88.13 + 0.7 A + 1.21 B + 1.1 C - 1.13 A*B - 2.74 A*C + 0.063 B*C - 3.92 A^2 + 1.45 B^2 "
                              "- 1.47 C^2")},
    },
    "A015": {
        "status": "used", "variables": "actual",
        "source": "Eq. 8 COD removal [p7.4] and Eq. 9 colour removal [p7.7], actual units; letters from SI ANOVA [p1.26] "
                  "(A pH, B catalyst dosage, C temperature, D H2O2, E shaking speed, F reaction time). In the converted "
                  "text of Eq. 9 two signs print as a middle dot ('D . 0.0981677 E', 'DE . 0.0753616 DF'); read as "
                  "minus. '+ -' read as minus",
        "symbols": sym(A=("Initial pH", 0.0, 1.0), B=("Catalyst dose", 0.0, 1.0), C=("Temperature", 0.0, 1.0),
                       D=("H2O2", 0.0, 1.0), E=("Shaking speed", 0.0, 1.0), F=("Reaction time", 0.0, 1.0)),
        "parent": {"eq": "Eq. 9 colour removal (%)",
                   "terms": T("143.059 - 28.8643 A - 53.1503 B - 0.92736 C + 14.0286 D - 0.0981677 E + 0.848702 F "
                              "+ 0.692572 A*B + 0.010888 A*C + 0.0147165 A*D - 0.00451918 A*E - 0.0020021 A*F "
                              "+ 0.0437964 B*C - 0.165463 B*D - 0.0284994 B*E + 0.0165851 B*F + 0.0606805 C*D "
                              "+ 0.000745797 C*E + 0.00156934 C*F + 0.0148899 D*E - 0.0753616 D*F + 0.000190308 E*F "
                              "+ 2.157 A^2 + 47.4022 B^2 + 0.00771282 C^2 - 4.44854 D^2 + 0.000275485 E^2 "
                              "- 0.00683305 F^2")},
        "carbon": {"eq": "Eq. 8 COD removal (%)",
                   "terms": T("123.656 - 32.8845 A + 24.0711 B - 0.582118 C - 0.30158 D - 0.0343467 E + 0.249703 F "
                              "- 0.361732 A*B + 0.0316136 A*C + 0.531662 A*D - 0.00435619 A*E - 0.0103444 A*F "
                              "+ 0.0113711 B*C - 2.48903 B*D - 0.0418421 B*E + 0.0549871 B*F - 0.0447191 C*D "
                              "- 0.000324628 C*E + 0.00267801 C*F + 0.0105389 D*E - 0.0677891 D*F + 0.000791517 E*F "
                              "+ 2.43258 A^2 - 6.99353 B^2 + 0.00555686 C^2 + 3.62154 D^2 + 0.000158988 E^2 "
                              "- 0.00210007 F^2")},
    },
    "A375": {
        "status": "used", "variables": "coded",
        "source": "Eq. 9 %R_TP [p5.14] and Eq. 8 %R_COD [p5.13], coded x1 Qv, x2 j, x3 NaCl ([p5.12]; levels Table 1 "
                  "[p4.5]); linear and interaction terms",
        "symbols": sym(x1=("Volumetric flow rate Qv", 70.0, 15.0), x2=("Current density j", 10.0, 5.0),
                       x3=("NaCl", 2.5, 0.5)),
        "parent": {"eq": "Eq. 9 %R_TP",
                   "terms": T("75.09 - 3.62 x1 + 18.96 x2 + 12.37 x3 + 8.41 x1*x2 - 1.43 x1*x3 - 3.39 x2*x3")},
        "carbon": {"eq": "Eq. 8 %R_COD",
                   "terms": T("37.45 - 0.01 x1 + 12.88 x2 + 5.75 x3 + 2.68 x1*x2 - 1.54 x1*x3 + 3.92 x2*x3")},
    },
    "M005": {"status": "not_used", "source": "main [p5.19]-[p5.20]; factor symbols SI Table S1 [p1.9]",
             "reason": "both equations use symbols that are not among the CWAO factors (TOC: 'm'; isophorone: 'H'; the "
                       "factor table lists T, P, t, C and p), so the terms cannot be assigned"},
    "M013": {"status": "not_used", "source": "[p4.18]",
             "reason": "the printed model is a neural-network expression (and the table is garbled in conversion), not "
                       "a polynomial"},
    "A555": {"status": "not_used", "source": "12-13 full-text search",
             "reason": "the paper models the responses with an ANN only; no polynomial equation found in the text"},
    "A668": {"status": "not_used", "source": "Eq. 5 [p10.5] and Eq. 6 [p10.7]",
             "reason": "in both equations the term names do not form a four-factor quadratic (a, ac, CE, BCE in place of "
                       "AC, AD, BC), so two coefficients cannot be assigned (as converted; page layout not checked)"},
    "A731": {"status": "not_used", "source": "[p9.3]",
             "reason": "the text refers to Eqs. (7) and (8) in actual factors, but they are not in the converted text "
                       "(pattern search of all slices); page layout not checked"},
    "A354": {"status": "not_used", "source": "[p3.16]",
             "reason": "the paper models the 64 catalysts with an ANN only; no polynomial equation"},
}


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(EQ, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for sid, e in EQ.items():
        if e["status"] == "used":
            print(sid, len(e["parent"]["terms"]), len(e["carbon"]["terms"]))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
