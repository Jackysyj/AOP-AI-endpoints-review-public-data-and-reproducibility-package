#!/usr/bin/env python3
"""Build the Supporting Information (2026-11-25) from its source and the project's tables, with a numbers check.

Source: manuscript_sources/si_src.md. In it a number is written either
  (1) as a token {{prefix:name}} that names a row of a counts table (optional |word, |Word, |raw, |pct0), or
  (2) as a literal in a sentence that cites a source [doi:...], where it must be found in that source's facts
      (scripts/lib/fact_sources.py, the same facts as the numbers registry of the main text), or
  (3) as a literal on the short list LITERAL below, each with its reason.
Tables are generated here from data files ({{include:name}}). Anything else stops the build.
Citations: a DOI cited in the main text keeps its main-text number; other DOIs get S-numbers and an SI reference list.
Outputs: manuscript/si/supporting_information_20261125.md (and _src.md with DOI tags),
         data/tables/si_numbers_registry_20261125.csv.
Run from the project root after the main-text build chain: python3 scripts/build_si_20261125.py
"""
import csv
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.fact_sources import load_facts  # noqa: E402
from build_review_references import fix_line, lib_refs, old_refs  # noqa: E402
from lib.retracted_20261215 import is_retracted  # noqa: E402

SRC = Path("manuscript_sources/si_src.md")
OUT_SRC = Path("manuscript/si/supporting_information_20261125_src.md")
OUT = Path("manuscript/si/supporting_information_20261125.md")
REG = Path("data/tables/si_numbers_registry_20261125.csv")
MAIN = Path("manuscript/critical_review_draft_20261122.md")
T = Path("data/tables")
F = Path("figures/supporting/data")
TABLES = {"rc": T / "recode_counts_20261122.csv", "env": T / "env_counts_20261122.csv", "ci": T / "ci_wilson_20261122.csv",
          "fe": T / "field_estimate_counts_20261123.csv", "pilot": T / "pms531_pilot30_counts_20261122.csv",
          "si": T / "si_counts_20261125.csv", "src": F / "figS_source_map.csv",
          "sr": T / "second_reader_counts_20261126.csv",  # second reading of the 23 values
          "sb": T / "si_pass_before_20261207.csv",  # counts before the SI reading of 2026-12
          "esw": T / "endpoint_swap_counts_20261214.csv",  # endpoint test in AI studies
          "erf": T / "endpoint_refit_counts_20261214.csv",  # model-side refit (Section S13, Table S16)
          "esr": T / "endpoint_swap_replicate_counts_20261215.csv",  # replicate runs in the endpoint test (Section S10)
          # the three additional codings, tables written by scripts/field_counts/
          "fw": T / "field_wide_counts_20261214.csv",  # field estimates of the other coded fields (Section S6.5)
          "hr": T / "headline_counts_20261214.csv",  # headline removal and initial concentration (Section S11)
          "wcs": T / "wet_check_scope_counts_20261214.csv",  # what the wet checks tested (Section S12)
          # the search checked against the studies tabulated by Farooq 2026 (Section S6.1)
          "rec": T / "search_recall_counts_20261214.csv",
          "ft": T / "fulltext_counts_20261215.csv",  # full texts examined (Abstract, Methods, Figure 1)
          # blind human check of the six checks and the treatment claim (Methods, SI S6.8)
          "hc": T / "blind_check_counts_20261218.csv", "hcs": T / "blind_check_sensitivity_counts_20261218.csv"}
WORDS = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
         "seventeen eighteen nineteen").split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
# numbers up to 99 can be spelled out (e.g. Forty-six at the start of a sentence)
WORDS += [TENS[n // 10] + ("" if n % 10 == 0 else "-" + WORDS[n % 10]) for n in range(20, 100)]
# literals allowed without a token or a cited source: (exact text in the source, reason)
# phrases whose numbers come from one of several sources cited in a long sentence
SI_CITED = [("about 0.5% of an ozone dose", "10.1016/j.watres.2024.121148"),
            ("beyond 100% degradation", "10.1016/j.jwpe.2022.102759")]
LITERAL = [
    ("Lanzhou, 730000", "postcode in the authors' affiliation"),
    ("GB 3838-2002", "name of the Chinese surface-water quality standard"),
    # checks of this revision: the 95% threshold of the headline-removal counts is not the interval level
    ("90%, 95%, and 99% or more", "thresholds of the headline-removal count (Section S11)"),
    ("95% or more", "threshold of the headline-removal count (Sections S3 and S11)"),
    ("95%", "interval level used throughout (Methods)"),
    ("90% or more", "threshold of the headline-removal count (Sections S3 and S11)"),  # a bare 90% is a cited value
    ("GPT-6-sol", "name of the model the second reader used to translate the full texts"),
    ("30 September 2026", "end date of the original search (Methods)"),
    ("22 November 2026", "date of the rerun search (Methods; field_rerun_day)"),
    ("PY=(2014-2027)", "search string as run"),
    ("2014", "first publication year of both searches (Methods)"),
    ("2025 and 2026", "publication years of the added AI studies (Methods)"),
    ("4.0.9", "software version"),
    ("5.5", "model version"),
    ("*e*~i~ = 1", "indicator in the estimator"), ("*y*~i~ = 1", "indicator in the estimator"), ("(1 −", "formula constant"),
    ("a 2027 volume", "upper year limit of the search string"),
    ("(2021 or earlier, 2022–2024, and 2025–2027)", "publication periods of the strata, fixed in the sampling protocol"),
    ("published from 2025", "latest publication period of the strata"),
    ("(17 and 26)", "study numbers in Table S11 (renumbered)"),
    ("studies 42 and 44", "study numbers in Table S11 (43 and 45 before )"), ("Study 5 was tested", "study number in Table S11"),
    ("within 1 percentage point of the best parent removal", "near-tie threshold of the endpoint test, fixed in its protocol"),
    # , Section S13: coding and scale ends fixed in the refit protocol (sections 3 and 7)
    ("coded from −1 to +1", "linear coding of each factor over its searched range (refit protocol section 3)"),
    ("(0, the same point; 1, opposite corners)", "ends of the distance scale (refit protocol section 7 item 2)"),
    # , Section S11: date and classes fixed in the headline-removal protocol
    ("14 December 2026", "date of the retraction check in Crossref (data/human_second_reader/reference_status_20261214/)"),
    ("13 December 2026", "date the headline-removal protocol was fixed, before any study was read for it "
                         "(protocols/2026-12-13_sample_headline_removal_protocol.md); also the protocols of step 2b, the wet "
                         "checks, and the refit (protocols/2026-12-13_*_protocol.md)"),
    ("11 December 2026", "date of the endpoint-test protocols of step 1 and step 2a (protocols/2026-12-11_endpoint_swap_*.md)"),
    ("1 December 2026", "date the protocol of the uncertain records was fixed (protocols/groupB_reading_20261201.md, part B4)"),
    ("1 µg/L to below 1 mg/L", "initial-concentration class fixed in the headline-removal protocol, section 2.2"),
    ("below 1 µg/L", "initial-concentration class fixed in the headline-removal protocol, section 2.2"),
    ("1 mg/L or more", "initial-concentration class fixed in the headline-removal protocol, section 2.2"),
    ("counts as 100%", "coding rule of the headline-removal protocol, section 2.1: complete removal stated without a number"),
    ("99% or more", "threshold of the headline-removal count (Sections S3 and S11)"),
    # , Section S6.1: publication years in the check of the search against Farooq 2026; the counts
    # are tokens, and build_counts_recall_20261214.py asserts the year of the study and the zero from that year on
    ("published in Chemosphere in 2024", "online publication year of the missed study with all three blocks in its "
                                         "title (farooq_not_retrieved_20261214.csv; asserted in build_counts_recall)"),
    ("published from 2024 on (", "year of that study; no Chemosphere record from it on (search_recall_counts chem_from_2024)"),
    ("in 2022 and", "publication year of the Chemosphere records counted in search_recall_counts chem_2022"),
    ("in 2023)", "publication year of the Chemosphere records counted in search_recall_counts chem_2023"),
]
NUM = re.compile(r"(?<![\w.])\d[\d,]*\.?\d*(?![\w])")
LABEL = re.compile(r"\b(?:Tables?|Figures?|Sections?|Equations?)\s+S?\d+(?:\.\d+)?[a-z]?(?:(?:,\s*|,?\s+and\s+|\s*[–-]\s*)S?\d+(?:\.\d+)?[a-z]?)*")
norm = lambda s: s.replace(",", "").rstrip(".")


def load_tables():
    vals = {}
    for p, path in TABLES.items():
        for r in csv.DictReader(open(path, encoding="utf-8-sig")):
            vals[f"{p}:{r['name']}"] = (r["value"], str(path), r.get("definition", ""))
    return vals


def fmt(value, flt):
    v = str(value).strip()
    if flt in ("word", "Word"):
        w = WORDS[int(float(v))]
        return w.capitalize() if flt == "Word" else w
    if flt == "raw":
        return v
    if flt == "pct0":
        return f"{float(v):.0f}"
    if flt == "quarters":  # a share printed as a fraction ("about three quarters"), within 2.5 points of it
        q = round(float(v) / 25)
        if not 1 <= q <= 3 or abs(float(v) - 25 * q) > 2.5:
            sys.exit(f"{v}% is not within 2.5 percentage points of a quarter; reword the sentence")
        return ("one quarter", "half", "three quarters")[q - 1]
    if re.fullmatch(r"\d{4,}", v):
        return f"{int(v):,}"
    return v


def resolve_tokens(text, vals, reg):
    def sub(m):
        key, _, flt = m.group(1).partition("|")
        if key.startswith("include:"):
            return INCLUDES[key[8:]](vals, reg)
        if key not in vals:
            sys.exit(f"unknown token {key}")
        v, src, d = vals[key]
        out = fmt(v, flt)
        reg.append({"printed": out, "kind": "token", "source": f"{src}: {key.split(':', 1)[1]}", "definition": d,
                    "context": text[max(0, m.start() - 80):m.start()].replace("\n", " ")[-80:]})
        return out
    return re.sub(r"\{\{([^}]+)\}\}", sub, text)


# ---------- generated tables ----------
def main_refs():
    refs = {}
    body = MAIN.read_text(encoding="utf-8").split("\n## References", 1)[1]
    for line in body.splitlines():
        m = re.match(r"(\d+)\.\s+.*https://doi\.org/(\S+)\s*$", line.strip())
        if m:
            refs[m.group(2).lower().rstrip(".")] = int(m.group(1))
    return refs


def md_table(header, rows):
    out = ["| " + " | ".join(header) + " |", "| " + " | ".join("---" for _ in header) + " |"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def tab_reg(reg, name, src):
    reg.append({"printed": "(table)", "kind": "generated table", "source": src, "definition": name, "context": ""})


def inc_roster(vals, reg):
    t = Path("manuscript_sources/si_table_S8_source_roster_20261122.md").read_text(encoding="utf-8")
    t = "\n".join(l for l in t.splitlines() if l.startswith("|"))  # table only; caption and note are in the SI source
    tab_reg(reg, "Table S1 source roster", "scripts/build_source_roster_20261122.py")
    return t


FAM = {"fenton_like": "Fenton-like", "photo_fenton": "photo-Fenton", "persulfate": "persulfate", "ozone": "ozone",
       "uv_oxidant": "UV/oxidant", "photocatalysis": "photocatalysis", "electrochemical": "electrochemical",
       "sonochemical": "sonochemical", "cavitation": "cavitation", "plasma": "plasma", "other": "other"}
BASIS = {"held_out": "test set", "cv": "cross-validation", "grouped_or_external": "grouped or external",
         "pooled_or_unstated": "pooled or not stated", "none": "no held-out score"}
# flag the studies that may print R in place of R² (fig2_study_key r_reported_as_r2)
RFLAG = {"yes": "printed as *R*²", "r_only": "*R* only", "unclear": "unclear"}


def inc_study_key(vals, reg):
    refs = main_refs()
    recs = {}
    for k in json.load(open("data/coded_studies/study_keys_53.json", encoding="utf-8")):
        if is_retracted(k):  # 
            continue
        d = json.load(open(f"data/coded_studies/records/{k}.json", encoding="utf-8"))
        recs[d["doi"].lower()] = d
    rows = []
    for r in csv.DictReader(open(F / "fig2_study_key.csv", encoding="utf-8")):
        a3 = recs[r["doi"].lower()]["fields"]["A3"]["value"]
        a3 = a3 if isinstance(a3, list) else [a3]
        # studies coded "mixed" are grouped with own experiments and marked
        grp = r["group"] + (", with literature records" if recs[r["doi"].lower()]["fields"]["B1"]["value"] == "mixed" else "")
        rows.append([r["study_no"], refs.get(r["doi"].lower(), ""), r["doi"], r["label"], ", ".join(FAM[x] for x in a3),
                     grp, r["records"], BASIS.get(r["score_basis"], r["score_basis"].replace("_", " ")),
                     r["heldout_r2"], RFLAG.get(r["r_reported_as_r2"], "")])
    assert len(rows) == len(recs) == int(vals["rc:studies_coded"][0])
    tab_reg(reg, "study key", f"{F}/fig2_study_key.csv; record A3 (process family)")
    return md_table(["Study", "Ref.", "DOI", "Short description", "Process family", "Data origin", "Data points",
                     "Score basis", "Held-out *R*²", "*R* for *R*²"], rows)


def inc_design_chains(vals, reg):
    t = Path("manuscript_sources/si_table_S10_design_chains_20261122.md").read_text(encoding="utf-8")
    body = t.split("\n", 1)[1].strip()
    body = "\n".join(l for l in body.splitlines() if l.startswith("|"))
    body = body.replace("| Made and tested by designers |", "| Proposed or predicted object tested by the authors |")
    tab_reg(reg, "design chains", "figures/supporting/data/fig5_evidence_cells.csv")
    return body


def si_rows(prefix):
    return {r["name"]: r["value"] for r in csv.DictReader(open(T / "si_counts_20261125.csv", encoding="utf-8"))
            if r["name"].startswith(prefix)}


SCREEN = [("Included", "INC", "eligible: original research, an AOP, pollutants in water, an AI or ML model built by the authors"),
          ("Excluded", "EX_AIR", "atmospheric or gas-phase oxidation, air quality"),
          ("Excluded", "EX_REVIEW", "review, perspective, bibliometric analysis"),
          ("Excluded", "EX_NOT_AOP", "no AOP (adsorption, biological, membrane treatment, or no treatment process)"),
          ("Excluded", "EX_ENERGY", "energy or chemical production (H₂ evolution, CO₂ reduction, and similar)"),
          ("Excluded", "EX_ML_NOT_DEGRADATION", "machine learning not applied to degradation or removal"),
          ("Excluded", "EX_SCOPE_OTHER", "AOP chemistry not aimed at pollutants in water"),
          ("Excluded", "EX_NO_ML", "no machine learning (response surface, kinetic, or regression models only)"),
          ("Excluded", "EX_NONRESEARCH", "erratum, editorial, or meeting summary"),
          ("Excluded", "EX_OTHER", "other reason, stated in a note"),
          ("Excluded", "EX_RETRACTED", "retracted (eligible when screened)"),  # 
          ("Uncertain", "UNC_ML", "abstract does not show whether the model is machine learning"),
          ("Uncertain", "UNC_SCOPE", "boundary case (disinfection only, reduction only, treatment train, oxidant without activation)"),
          ("Uncertain", "UNC_AOP", "abstract does not show whether the process is an AOP"),
          ("Uncertain", "UNC_WATER", "abstract does not show whether pollutants in water are treated"),
          ("Uncertain", "UNC_TYPE", "abstract does not show whether the record is original research")]


def inc_screening(vals, reg):
    s = si_rows("screen_")
    rows = [[d, why, f"{int(s['screen_' + c]):,}"] for d, c, why in SCREEN]
    assert sum(int(s["screen_" + c]) for _, c, _ in SCREEN) == 3908
    tab_reg(reg, "screening decisions", "data/tables/si_counts_20261125.csv (screen_*)")
    return md_table(["Decision", "Reason", "Records"], rows)


ORDER = [(p, g) for p in ("<=2021", "2022-2024", "2025-2027") for g in ("persulfate", "photocatalysis", "other")]
PLAB = {"<=2021": "2021 or earlier", "2022-2024": "2022–2024", "2025-2027": "2025–2027"}


def inc_strata(vals, reg):
    s = si_rows("stratum_")
    rows, tot = [], [0] * 5
    for p, g in ORDER:
        k = f"{p}|{g}"
        v = [int(s[f"stratum_{x}[{k}]"]) for x in ("N", "main", "reserve", "read", "eligible")]
        tot = [a + b for a, b in zip(tot, v)]
        rows.append([PLAB[p], g] + v)
    rows.append(["All screened eligible", "", *tot])
    # the uncertain records as a tenth stratum (no reserves drawn)
    u = {k: vals[f"fe:{k}"][0] for k in ("field_wos_uncertain", "unc_drawn", "unc_read", "unc_eligible")}
    rows.append(["All", "screened uncertain", u["field_wos_uncertain"], u["unc_drawn"], "none", u["unc_read"], u["unc_eligible"]])
    tab_reg(reg, "strata", "data/tables/si_counts_20261125.csv (stratum_*); data/tables/field_estimate_counts_20261123.csv (unc_*)")
    return md_table(["Publication period", "Process group", "Records in frame", "Drawn (main)", "Reserves drawn",
                     "Obtained and read", "Eligible on full text"], rows)


# full-text decision of the uncertain records drawn (scripts/checks/aggregate_uncertain15_20261207.py, column reason)
FT_REASON = {"INC": "eligible", "UNC_SCOPE disinfection": "not eligible: disinfection or oxidant dosing, no pollutant removal modeled",
             "UNC_SCOPE reduction": "not eligible: advanced reduction, not oxidation", "EX_NOT_AOP": "not eligible: no AOP",
             "EX_NO_ML": "not eligible: no machine learning",
             "EX_ML_NOT_DEGRADATION": "not eligible: machine learning not applied to degradation or removal"}


def inc_uncertain(vals, reg):
    """Table S6, part (b): the uncertain records drawn (part B4; no quotes, no internal codes)."""
    lab = {c: why for _, c, why in SCREEN}
    coded = {r["sid"]: r for r in csv.DictReader(open(T / "uncertain15_coded_20261207.csv", encoding="utf-8"))}
    rows = []
    for d in csv.DictReader(open(Path("data/uncertain_records/uncertain15_sample_20261201.csv"), encoding="utf-8")):
        sid = f"U{int(d['order']):02d}"
        r = coded.get(sid)
        if r is None:
            why = "file obtained was another paper; not coded" if sid == "U14" else "not obtained"
            rows.append([d["order"], d["doi"], d["year"], lab[d["screening_reason"]], why, "", "", ""])
            continue
        code, border = r["reason"].replace(" (borderline)", ""), " (borderline)" in r["reason"]
        assert (FT_REASON[code] == "eligible") == (r["eligible"] == "1"), sid
        reader = "eligible" if r["eligible_reader"] == "1" else "not eligible"
        rows.append([d["order"], d["doi"], d["year"], lab[d["screening_reason"]], FT_REASON[code] + (" (borderline)" if border else ""),
                     r["six"] if r["eligible"] == "1" else "", ("yes" if r["treat"] == "1" else "no") if r["eligible"] == "1" else "",
                     reader + (", changed at settlement" if r["eligible_reader"] != r["eligible"] else "")
                     + ("; retraction notice on every page" if r["retracted"] == "1" else "")])
    tab_reg(reg, "uncertain records", "data/tables/uncertain15_coded_20261207.csv; data/uncertain_records/uncertain15_sample_20261201.csv")
    return md_table(["Drawn", "DOI", "Year", "Uncertain from the abstract because", "On full text", "Checks met (of six)",
                     "Claims treatment", "Reader's eligibility; note"], rows)


def inc_estimates(vals, reg, fn="sample100_estimates_10strata_20261207.csv"):
    """Table S7: the reported estimate, with the uncertain records as a tenth stratum; the nine-stratum
    estimate over the screened-eligible frame alone is include:estimates9."""
    rows = []
    for r in csv.DictReader(open(T / fn, encoding="utf-8")):
        dom = "All eligible" if r["domain"] == "all" else "Claimants"
        rows.append([dom, r["outcome"], f"{r['population_pct']} ({r['pop_ci_low']}–{r['pop_ci_high']})",
                     f"{r['pop_boot_low']}–{r['pop_boot_high']}", f"{r['bound_low_pct']}–{r['bound_high_pct']}",
                     f"{r['frame_pct']} ({r['frame_ci_low']}–{r['frame_ci_high']})", f"{r['census_k']}/{r['census_n']}",
                     f"{r['sample_k_domain']}/{r['sample_n_domain']}",
                     f"{r['coded53_k']}/{r['coded53_n']}, {r['coded53_pct']} ({r['coded53_ci_low']}–{r['coded53_ci_high']})",
                     f"{r['frame_minus_53_pp']} ({r['diff_ci_low']} to {r['diff_ci_high']})".replace("-", "−")])
    tab_reg(reg, "field estimates", f"data/tables/{fn}")
    return md_table(["Domain", "Check", "Field estimate, % (95% CI)", "Bootstrap 95% interval", "Bounds, %",
                     "Frame only, % (95% CI)", "Census part", "Sample (eligible)", "Coded studies, %", "Frame minus coded studies, points (95% CI)"],
                    rows)


AGREE = {"eligible": "Eligible on full text", "toc_cod": "TOC or COD", "products": "Products identified",
         "bioassay": "Toxicity bioassay", "real_water": "Real water", "byproducts": "By-products of concern",
         "leaching": "Metal leaching", "none": "None of the six", "treat": "Claims treatment",
         "claim_practical_application": "Claim: practical application", "claim_environmentally_friendly": "Claim: green or sustainable",
         "claim_safe_or_detoxified": "Claim: safe or detoxified", "val_random_or_cv": "Random split or cross-validation",
         "val_grouped": "Grouped split", "val_external": "External data", "wet_check_any": "Any wet check",
         "halide_present": "Halide in test water", "B1": "Data basis"}


def inc_agreement(vals, reg):
    rows = []
    for r in csv.DictReader(open(T / "sample100_agreement_20261122.csv", encoding="utf-8")):
        k = "not defined" if r["kappa"] == "undefined" else r["kappa"]  # ; B1 shown since (kappa over its categories)
        rows.append([AGREE[r["item"]], f"{r['agree']}/{r['n']}", r["pct_agree"], k, r["prevalence_a"]])
    tab_reg(reg, "sample re-read agreement", "data/tables/sample100_agreement_20261122.csv")
    return md_table(["Item", "Agreeing studies", "Agreement, %", "Cohen's κ", "Coded yes by the first reading"], rows)


def inc_composition(vals, reg):
    s = si_rows("comp_")
    lab = [("<=2021", "Published 2021 or earlier"), ("2022-2024", "Published 2022–2024"), ("2025-2027", "Published 2025–2027"),
           ("persulfate", "Persulfate process"), ("photocatalysis", "Photocatalysis (no persulfate)"),
           ("other", "Other AOPs"), ("four_journals", "In Water Res., Environ. Sci. Technol., J. Hazard. Mater., or Chem. Eng. J.")]
    rows = [[t, f"{s[f'comp_eligible[{k}]']} ({s[f'comp_eligible_pct[{k}]']}%)",
             f"{s[f'comp_coded53[{k}]']} ({s[f'comp_coded53_pct[{k}]']}%)"] for k, t in lab]
    tab_reg(reg, "composition", "data/tables/si_counts_20261125.csv (comp_*)")
    return md_table(["", f"Eligible records ({vals['fe:field_wos_eligible'][0]})", f"Coded studies ({vals['rc:studies_coded'][0]})"], rows)


ABS = [("toc_cod", "TOC or COD", "TOC or COD"), ("products", "Products identified", "Products identified"),
       ("toxicity_bioassay", "Toxicity bioassay", "Toxicity bioassay"), ("real_water", "Real water", "Real water"),
       ("byproducts_concern", "By-products of concern", "By-products of concern"),
       ("metal_leaching", "Metal leaching", "Metal leaching")]


def inc_abstract(vals, reg):
    s = si_rows("abstract_")
    full = {r["check"]: r for r in csv.DictReader(open(T / "sample100_vs_abstract_20261122.csv", encoding="utf-8"))}
    rows = []
    for col, lab, fk in ABS:
        f = full[fk]
        rows.append([lab, s.get(f"abstract_{col}[yes]", "0"), s.get(f"abstract_{col}[unclear]", "0"), s.get(f"abstract_{col}[no]", "0"),
                     s.get(f"abstract_{col}[not_applicable]", "0"),
                     f["full_yes"], f["full_yes_abs_yes"], f["full_yes_abs_unclear"], f["full_yes_abs_no"], f["full_no_abs_yes"],
                     f["abstract_sensitivity_pct"]])
    tab_reg(reg, "abstract coding", "data/tables/si_counts_20261125.csv (abstract_*); data/tables/sample100_vs_abstract_20261122.csv")
    return md_table(["Check", "Abstracts: yes", "Unclear", "No", "Not applicable", "Sample: found in full text", "Abstract yes", "Abstract unclear",
                     "Abstract no", "Not in full text, abstract yes", "Abstract reports the check, % of full-text yes"], rows)


def inc_pilot(vals, reg):
    p = {r["name"]: r["value"] for r in csv.DictReader(open(T / "pms531_pilot30_counts_20261122.csv", encoding="utf-8"))}
    s = si_rows("pilot_")
    rows = [["Papers in the sampling frame", p["pilot_frame_papers"]],
            ["Papers in the analysis set (one replaced by the first reserve)", p["pilot_sample_papers"]],
            ["Reporting TOC, DOC, COD, or an unspecified mineralization for any condition", p["pilot_any_mineralization"]],
            ["Reporting TOC itself", s["pilot_toc_only"]],
            ["Reporting bulk organic removal for one condition only", p["pilot_single_condition"]],
            ["Reporting bulk organic removal for two or more conditions", s["pilot_two_or_more"]],
            ["With a choice set (Wilson 95% CI of the share)",
             f"{p['pilot_choice_set']} ({p['ci_pilot_choice_set_low']}–{p['ci_pilot_choice_set_high']}%)"],
            ["With a choice set, system controls not counted", s["pilot_choice_excl_control"]],
            ["With a choice set, system controls and water-matrix changes not counted", s["pilot_choice_excl_control_matrix"]],
            ["With a choice set if the borderline batch-and-flow paper were counted", s["pilot_borderline_if_counted"]],
            ["Choice-set papers whose first choice by parent removal was not first by carbon removal", p["pilot_top_choice_changed"]],
            ["Second reading, protocol set: agreeing coded items",
             f"{p['pilot_second_reader_agree']}/{p['pilot_second_reader_items']} ({p['pilot_second_reader_papers']} papers)"],
            ["Second reading including the borderline paper",
             f"{s['pilot_reread_all_agree']}/{s['pilot_reread_all_items']} ({s['pilot_reread_all_papers']} papers)"]]
    tab_reg(reg, "pilot", "data/tables/pms531_pilot30_counts_20261122.csv; si_counts (pilot_*)")
    return md_table(["", "Papers"], rows)


def inc_endswap(vals, reg):
    """Table S13: the set with the most conditions in each counting study of the endpoint test,
    with the post hoc operating-choice class and note a."""
    rows = []
    for r in csv.DictReader(open(T / "endpoint_swap_table_s13_20261214.csv", encoding="utf-8")):
        nt = "none" if r["near_tie_n"] == "1" else f"{r['near_tie_n']} ({r['near_tie_carbon_min']}–{r['near_tie_carbon_max']}%)"
        proc = r["process_target"] + (" \u1d43" if r["note"] == "a" else "")
        rows.append([f"[doi:{r['doi']}]", proc, f"{r['conditions']} ({r['n']})",
                     f"{r['parent']} / {r['carbon']}", r["water"], r["first_choice"], r["given_up_pp"], nt,
                     r["spearman"].replace("-", "\u2212") or "n/a", "yes" if r["figure_read"] == "True" else "no",
                     r["operating"]])
    assert len(rows) == int(vals["esw:tier1_studies"][0])
    tab_reg(reg, "Table S13 endpoint test", "data/tables/endpoint_swap_table_s13_20261214.csv (scripts/endpoint_swap/build_counts_20261214.py)")
    return md_table(["Ref.", "Process; target or water", "Conditions compared (number)", "Parent / bulk organic measure", "Water",
                     "First choice", "TOC or COD removal given up", "Near ties (TOC or COD removal)", "ρ", "Figure",
                     "Operating"], rows)



def inc_refit(vals, reg):
    """Table S16: the model-side refit, one row per study, from the refit outputs copied unchanged to
    endpoint_refit/ (scripts/endpoint_swap/build_refit_20261214.py). Note a as in Table S13
   ; note b, parent model above 100% at its optimum."""
    rows = []
    for r in csv.DictReader(open(T / "endpoint_refit_table_s16_20261214.csv", encoding="utf-8")):
        proc = r["process_target"] + (" \u1d43" if r["note_a"] == "a" else "")
        pg = r["parent_given_up"] + ("%" if r["parent_unit"] == "% of rate" else "") + (" \u1d47" if r["note_b"] == "b" else "")
        rows.append([f"[doi:{r['doi']}]", proc, f"{r['design']} ({r['runs']})", r["model"],
                     f"{r['q2_parent']} / {r['q2_carbon']}", r["same"], r["distance"],
                     f"{r['carbon_given_up']} ({r['carbon_lo']}–{r['carbon_hi']})", pg, r["span"] or "n/a",
                     r["boot_same_pct"]])
    assert len(rows) == int(vals["erf:table_rows"][0])
    tab_reg(reg, "Table S16 model-side refit", "data/tables/endpoint_refit_table_s16_20261214.csv "
                                               "(scripts/endpoint_swap/build_refit_20261214.py)")
    return md_table(["Ref.", "Process; target or water", "Design (runs)", "Model", "Q² parent / TOC or COD", "Optima",
                     "Distance", "TOC or COD removal given up (95% interval)", "Parent removal given up",
                     "TOC or COD span near the parent top", "Same in bootstrap refits, %"], rows)


def inc_estimates_fw(vals, reg):
    """Table S7, third part: field-level estimates of the other fields coded in the sample, over
    the census and ten strata, from package w1 (scripts/field_counts/build_counts_fw_20261214.py). Wet checks
    coded ambiguous count as reported; the values without them are tokens in Section S6.5."""
    rows = []
    for r in csv.DictReader(open(T / "field_wide_table_s7c_20261214.csv", encoding="utf-8")):
        rows.append([r["domain"], r["field"], f"{r['pct']} ({r['ci_low']}–{r['ci_high']})", f"{r['boot_low']}–{r['boot_high']}",
                     f"{r['bound_low']}–{r['bound_high']}", f"{r['frame_pct']} ({r['frame_ci_low']}–{r['frame_ci_high']})",
                     f"{r['census_k']}/{r['census_n']}", f"{r['sample_k']}/{r['sample_n']}"])
    assert len(rows) == int(vals["fw:s7c_rows"][0])
    tab_reg(reg, "field estimates, other coded fields (Table S7, third part)",
            "data/tables/field_wide_table_s7c_20261214.csv (scripts/field_counts/build_counts_fw_20261214.py)")
    return md_table(["Domain", "Field", "Field estimate, % (95% CI)", "Bootstrap 95% interval", "Bounds, %",
                     "Frame only, % (95% CI)", "Census part", "Sample (eligible)"], rows)


S14_PARTS = {"1": 10, "2": 4, "3": 3}


def inc_headline(vals, reg, part="1"):
    """Table S14: headline removal and initial concentration across the field. Part 1 under the rule
    of Section S11, part 2 with the census part on the codes of Section S3, part 3 without headlines that state complete
    removal only in words. Rows and values from data/tables/headline_table_s14_20261214.csv."""
    rows = []
    for r in csv.DictReader(open(T / "headline_table_s14_20261214.csv", encoding="utf-8")):
        if r["part"] != part:
            continue
        rows.append([r["domain"], r["outcome"], f"{r['field_pct']} ({r['ci_low']}–{r['ci_high']})",
                     f"{r['boot_low']}–{r['boot_high']}", f"{r['bound_low']}–{r['bound_high']}",
                     f"{r['frame_pct']} ({r['frame_ci_low']}–{r['frame_ci_high']})",
                     f"{r['census_k']}/{r['census_n']}", f"{r['sample_k']}/{r['sample_n']}",
                     f"{r['t53_k']}/{r['t53_n']}" if r["t53_n"] else ""])
    assert len(rows) == S14_PARTS[part], (part, len(rows))
    # the table and the text of Section S11 print the same estimates (hr tokens)
    key = {"1": "ge90_pct", "2": "old_ge90_pct", "3": "nocw_ge90_pct"}[part]
    ge90 = next(x for x in rows if x[1] == "90% or more")
    assert ge90[2].startswith(vals[f"hr:{key}"][0] + " ("), (part, ge90[2], vals[f"hr:{key}"][0])
    if part == "1":
        assert rows[0][2] == f"{vals['hr:dom_pct'][0]} ({vals['hr:dom_ci_low'][0]}–{vals['hr:dom_ci_high'][0]})", rows[0]
        assert rows[0][8] == f"{vals['hr:t53_new_dom'][0]}/{vals['rc:studies_coded'][0]}", rows[0]
        assert ge90[8] == f"{vals['hr:t53_new_ge90'][0]}/{vals['hr:t53_new_dom'][0]}", ge90
    if part == "2":
        assert rows[0][8] == f"{vals['rc:headline_parent'][0]}/{vals['rc:studies_coded'][0]}", rows[0]
        assert ge90[8] == f"{vals['rc:headline_parent_ge90'][0]}/{vals['rc:headline_parent'][0]}", ge90
    tab_reg(reg, f"Table S14 part {part} headline removal and initial concentration",
            "data/tables/headline_table_s14_20261214.csv (scripts/field_counts/build_counts_hr_20261214.py)")
    return md_table(["Domain", "Outcome", "Field estimate, % (95% CI)", "Bootstrap 95% interval", "Bounds, %",
                     "Frame only, % (95% CI)", "Census part", "Sample (eligible)", "Coded studies"], rows)


def inc_wetscope(vals, reg):
    """Table S15: what the wet checks tested, ten strata, with broader-reading rows where that
    reading changes the row. Rows in which no sampled study has the outcome print the field estimate without its
    interval (the caption points to the frame-only interval)."""
    rows = []
    for r in csv.DictReader(open(T / "wet_check_scope_table_s15_20261214.csv", encoding="utf-8")):
        fe = (f"{r['field_pct']} ({r['field_ci_low']}–{r['field_ci_high']})" if r["show_field_ci"] == "1"
              else r["field_pct"])
        bounds = f"{r['bound_low_pct']}–{r['bound_high_pct']}" if r["bound_low_pct"] else ""
        rows.append([r["domain_label"], r["outcome_label"], fe, bounds,
                     f"{r['frame_only_pct']} ({r['frame_ci_low']}–{r['frame_ci_high']})",
                     f"{r['census_k']}/{r['census_n']}", f"{r['sample_k']}/{r['sample_n']}",
                     f"{r['the53_k']}/{r['the53_n']}, {r['the53_pct']} ({r['the53_ci_low']}–{r['the53_ci_high']})"])
    assert len(rows) == int(vals["wcs:table_s15_rows"][0])
    tab_reg(reg, "Table S15 what the wet checks tested",
            "data/tables/wet_check_scope_table_s15_20261214.csv (scripts/field_counts/build_counts_wcs_20261214.py)")
    return md_table(["Domain", "Outcome", "Field estimate, % (95% CI)", "Bounds, %", "Frame only, % (95% CI)",
                     "Census part", "Sample", "Coded studies, %"], rows)


INCLUDES = {"roster": inc_roster, "study_key": inc_study_key, "design_chains": inc_design_chains, "screening": inc_screening,
            "strata": inc_strata, "estimates": inc_estimates, "uncertain": inc_uncertain,
            "estimates9": lambda v, r: inc_estimates(v, r, "sample100_estimates_20261122.csv"), "agreement": inc_agreement, "composition": inc_composition,
            "abstract": inc_abstract, "pilot": inc_pilot, "endswap": inc_endswap, "refit": inc_refit,
            # Table S7 third part, Table S14 (three parts), Table S15
            "estimates_fw": inc_estimates_fw, "headline": lambda v, r: inc_headline(v, r, "1"),
            "headline_old": lambda v, r: inc_headline(v, r, "2"), "headline_nocw": lambda v, r: inc_headline(v, r, "3"),
            "wetscope": inc_wetscope}


# ---------- literal-number check ----------
def check_literals(src, reg):
    facts = load_facts()
    text = re.sub(r"\{\{[^}]+\}\}", " ", src)
    bad = []
    for para in text.split("\n\n"):
        for sent in re.split(r"(?<=[.])\s+(?=[A-Z(\[])", para.replace("; doi:", "|doi:")):  # a number takes the DOIs of its sentence
            dois = [d.strip()[4:].strip().lower() for m in re.finditer(r"\[(doi:[^\]]+)\]", sent) for d in m.group(1).split("|")]
            plain = re.sub(r"\[doi:[^\]]+\]", " ", sent)
            plain = re.sub(r"^#+ S\d+(\.\d+)?", " ", plain.strip())
            plain = LABEL.sub(" ", plain)
            for lit, why in LITERAL:
                if lit in plain:
                    reg.append({"printed": lit, "kind": "literal", "source": why, "definition": "", "context": plain[:120]})
                    plain = plain.replace(lit, " ")
            for phrase, doi in SI_CITED:  # a number bound to the one source it comes from
                if phrase in plain:
                    assert doi in dois, (phrase, doi)
                    for n in NUM.findall(phrase):
                        hit = next(((d, loc) for d, loc, t in facts if d == doi and norm(n) in norm(t)), None)
                        assert hit, (phrase, doi, n)
                        reg.append({"printed": n, "kind": "cited source", "source": f"{hit[0]} {hit[1]}", "definition": "",
                                    "context": plain[:120]})
                    plain = plain.replace(phrase, " ")
            for n in NUM.findall(plain):
                k = norm(n)
                if len(k) < 2 and not dois:
                    bad.append((n, plain[:160]))
                    continue
                hit = next(((d, loc) for d, loc, t in facts if k in norm(t) and d in dois), None) if dois else None
                if hit:
                    reg.append({"printed": n, "kind": "cited source", "source": f"{hit[0]} {hit[1]}", "definition": "",
                                "context": plain[:120]})
                else:
                    bad.append((n, plain[:160]))
    return bad


def number_citations(text):
    main = main_refs()
    old, lib = old_refs(Path("manuscript/critical_review_draft_20261022.md")), lib_refs()
    extra = {k.lower(): v for k, v in json.load(open("manuscript_sources/extra_refs.json", encoding="utf-8")).items()}
    lib = {**extra, **lib}
    si_order = []

    def num(m):
        out = []
        for d in [x.strip()[4:].strip().lower().rstrip(".") for x in m.group(1).split(";")]:
            if d in main:
                out.append(str(main[d]))
            else:
                if d not in si_order:
                    si_order.append(d)
                out.append(f"S{si_order.index(d) + 1}")
        return "[" + ", ".join(out) + "]"

    body = re.sub(r"\[(doi:[^\]]+)\]", num, text)
    missing = [d for d in si_order if d not in old and d not in lib]
    if missing:
        sys.exit(f"SI-only DOIs without a reference line: {missing}")
    refs = [f"S{i}. {fix_line(d, old.get(d) or lib[d])}" for i, d in enumerate(si_order, 1)]
    return body, refs


def main():
    src = SRC.read_text(encoding="utf-8")
    reg = []
    bad = check_literals(src, reg)
    if bad:
        print("UNTRACED numbers:")
        for n, s in bad:
            print(f"  {n}  in: {s}")
    vals = load_tables()
    text = resolve_tokens(src, vals, reg)
    OUT_SRC.parent.mkdir(parents=True, exist_ok=True)
    OUT_SRC.write_text(text, encoding="utf-8")
    body, refs = number_citations(text)
    if refs:
        body = body.rstrip() + "\n\n## References Cited Only in the Supporting Information\n\n" + "\n".join(refs) + "\n"
    OUT.write_text(body, encoding="utf-8")
    with open(REG, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["printed", "kind", "source", "definition", "context"])
        w.writeheader()
        w.writerows(reg)
    words = len(re.sub(r"^\|.*$", "", body, flags=re.M).split())
    print(f"{len(reg)} registry rows; untraced: {len(bad)}; SI-only references: {len(refs)}; prose words ~{words}; wrote {OUT}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
