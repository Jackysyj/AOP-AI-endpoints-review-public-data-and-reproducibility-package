#!/usr/bin/env python3
"""Numbers registry of the main text, with check mode (rewritten 2026-12-01).

The registry used to match every printed number to any table row or fact with the same value, so a number could be
"verified" against a row that means something else. It now binds by name, as the SI build does:
  (1) a number of the project's own counts is written in the sections as a token {{prefix:name}} that names a row of a
      counts table (scripts/build_si_20261125.py TABLES), filled when the manuscript is assembled;
  (2) a literal number must sit in a sentence that cites a source [doi:...] and occur in that source's facts
      (scripts/lib/fact_sources.py, the cited DOIs only), or be on the LITERAL list below with its reason;
  (3) a number written as a word (one ... ninety-nine) must come from a token, or its phrase must be on the WORD_OK list
      below with its reason (a word that is not a count of studies, papers, records, or values).
Input: manuscript/critical_review_draft_20261122_tokens.md (written by scripts/assemble_review_20261122.py).
Output: data/tables/review_numbers_registry_20261122.csv. Exits non-zero if anything is untraced.
"""
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.fact_sources import EXTRA, EXTRA_DOI, load_facts  # noqa: E402
from build_si_20261125 import TENS, WORDS, load_tables, resolve_tokens  # noqa: E402

SRC = Path("manuscript/critical_review_draft_20261122_tokens.md")
OUT = Path("data/tables/review_numbers_registry_20261122.csv")
norm = lambda s: s.replace(",", "").rstrip(".")
NUM = re.compile(r"(?<![\w.])\d[\d,]*\.?\d*(?![\w])")
LABEL = re.compile(r"\b(?:Tables?|Figures?|Sections?)\s+S?\d+(?:\.\d+)?[a-z]?(?:,?[a-z])*(?:(?:,\s*|,?\s+and\s+|\s*[–-]\s*)S?\d+(?:\.\d+)?[a-z]?(?:,[a-z])*)*")
# literals allowed without a token or a cited source: (exact text, reason)
LITERAL = [
    # title page and Acknowledgments, identifiers and a postcode, not quantities
    ("Lanzhou, 730000", "postcode in the authors' affiliation"),
    ("China Postdoctoral Science Foundation (2026M791330)", "grant number"),
    ("Fund Project (26JRRA223)", "grant number"),
    ("Central Universities (lzujbky-2025-pd09)", "grant number"),
    ("2-point bins", "bin width of Figure 2b (scripts/figures_20261215/fig2_endpoint_gap.py)"),
    ("95% confidence interval", "interval level used throughout (Methods)"), ("95% CI", "interval level used throughout"),
    ("Wilson 95%", "interval level used throughout"), ("95% intervals", "interval level used throughout"),
    ("the 95% interval", "interval level used throughout"), ("a 95% interval", "interval level used throughout"),
    ("30 September 2026", "end date of the original search (Methods)"),
    ("22 November 2026", "date of the rerun search (si_counts field_rerun_day)"),
    ("2014 to", "first publication year of the original search (Methods)"), ("published from 2014", "first year of the rerun search"),
    ("published online in 2025 and 2026", "online publication years of the added AI studies (journal volumes up to 2027)"),
    ("Claude Opus 5.5", "model name"), ("claude-opus-5-5", "model identifier"), ("MinerU 4.0.9", "software version"),
    ("GPT-6-sol", "model name"), ("acs.est.XXXXXXX", "placeholder of the SI link"),
    ("80/20", "split ratio as printed by the cited study"), ("about 190 mg/L sulfate", "stoichiometry: 2 mol sulfate (96.06 g/mol) per mol PDS, or per mol PMS supplied as the triple salt"),
    ("these sum to 3,790", "sum of the oxidant counts printed by the cited study (2,309 + 1,373 + 108)"),
    ("0.8% NaCl (about 8 g/L)", "8 g/L is 0.8% NaCl, as printed by the cited study, expressed per liter"),
    ("by 2045", "date in the cited directive"),
    ("90% or more", "threshold of the headline-removal count"), ("95% or more", "threshold of the headline-removal count"),
    ("12 environmental fields", "fields H1-H12 of the round-2 scheme, fixed before reading (protocols/recode_env_scheme_20261122.md)"),
    ("SHA-256", "name of the hash algorithm"),
    # 
    ("only from 2024", "publication-year boundary of the selective-study counts (recode_counts studies_since2024, selective_since2024)"),
    # 
    ("within 1 percentage point of the best", "near-tie threshold of the endpoint test in AI studies (protocol, SI Section S10)"),
    ("within 1 percentage point of a best parent removal", "near-tie threshold of the endpoint test in AI studies (protocol, SI Section S10; wording)"),
    # initial-concentration class of the headline-removal protocol (SI Section S11)
    ("from 1 mg/L or more of the target", "lower bound of the highest initial-concentration class, fixed in the "
                                          "headline-removal protocol section 2.2 (SI Section S11)"),
    ("even 99% removal would leave 10 µg/L or more", "arithmetic on the 1 mg/L class bound: 1% of 1 mg/L is 10 µg/L"),
]
# literal numbers of a cited source in a sentence whose citation sits in a neighbouring sentence or table:
# (exact phrase, DOIs whose facts must contain every number in the phrase, where the citation is)
CITED = [
    ("parent removal of 95.7% to about 100%", ["10.12913/22998624/215395", "10.1007/s11356-022-19230-x"],
     "abstract; Table 2 rows of the atrazine and reactive red 120 studies"),
    ("ranges only from 95.7% to about 100%", ["10.12913/22998624/215395", "10.1007/s11356-022-19230-x"],
     "Table 2 rows of the atrazine and reactive red 120 studies"),
    ("from over 30% to about 92%", ["10.1016/j.fuel.2021.120967", "10.1515/ijcre-2015-0220"],
     "Table 2 rows of the phenol and binary-dye studies, cited in the next sentence"),
    ("after 10 minutes of treatment", ["10.1016/j.cej.2026.178937"], "plasma and peroxydisulfate study, cited in the preceding sentence"),
    ("24.33 mg/L", ["10.1016/j.cej.2026.178937"], "plasma and peroxydisulfate study, cited in the preceding sentence"),
    ("a pH of about 2.7", ["10.1016/j.cej.2026.178937"], "plasma and peroxydisulfate study, cited in the preceding sentence"),
]
# number words that are not counts of studies, papers, records, or values: (exact phrase, reason)
WORD_OK = [
    ("grades mechanistic evidence in three levels", "as given by the cited review, same sentence (Figure 2 [p7.2])"),
    ("is the chosen one also the best", "pronoun (the condition chosen by parent removal)"),
    # captions of the redrawn figures
    ("one treated water seen by two endpoints", "description of the schematic of Figure 3a"),
    ("or modeling one", "pronoun, a selective oxidant (Figure 3c)"),
    ("No check among six", "the six checks defined in Methods (Figure 4b)"),
    ("as printed in three AI studies", "the three studies of Figure 5a, cited in the caption"),
    ("one-third", "fraction"), ("one step later", "figure of speech"), ("one column called removal", "description"),
    ("one best setting", "description"), ("one target defined as", "description"),
    ("one representative", "quoted description of a cited database"), ("from two directions", "figure of speech"),
    ("One of them notes", "pronoun (one of the reviews cited in the sentence before)"),
    ("four orders of magnitude", "as stated by the cited review, same sentence"), ("nine phthalates", "as reported by the cited review, same sentence"),
    ("for one model and", "pronoun (one of the two models of the cited study)"),
    # the model-side refit sentence of the Results
    ("one model for each measure", "description: a model for the parent measure and one for TOC or COD (SI Section S13)"),
    ("The two optima", "the optimum of the parent model and that of the TOC or COD model"),
    # the introduction, positive examples and outlook drafted from the positioning papers
    ("this review adds three things", "the three contributions listed in the next sentence"),
    ("strict top-five accuracy", "name of the metric as defined by the cited study"),
    ("than under the parent-disjoint one", "pronoun (the parent-disjoint split)"),
    ("Four research needs follow", "the needs listed in the paragraphs that follow (the first to the fourth)"),
    ("may thus be the one that", "pronoun (the process)"), ("in the recent one", "pronoun (the recent period)"), ("or model one", "pronoun (a selective oxidant)"),
    ("Two kinds of work", "the two proposals of the Outlook, listed after it"), ("One is a prospective", "first of the two proposals"),
    ("The other is a literature-compiled", "second of the two proposals"), ("one design choice", "definition of the pilot"),
    ("two or more catalysts", "definition of the pilot"), ("at least two catalysts", "definition of the pilot"),
    ("one thermochemical oxidation run", "the single run of the cited study"), ("its two catalysts", "as printed by the cited study"),
    ("for its two catalysts", "as printed by the cited study"), ("two catalysts", "as printed by the cited study"),
    ("five questions", "the five headings of Table 1"), ("six environmental checks", "the six checks defined in Methods"),
    ("Six checks", "the six checks defined in Methods (Figure 1 caption)"), ("six checks", "the six checks defined in Methods"), ("bromide in one of them", "one of the compiled-only halide studies (SI S9.1); counted in Figure 4a"), ("of the six", "the six checks defined in Methods"),
    ("of six", "the six checks defined in Methods"), ("six kinds of environmental evidence", "the kinds graded in Figure 4a"),
    ("three publication periods by three process groups", "strata fixed in the sampling protocol"),
    ("three hours", "reaction time as printed"), ("five reuse cycles", "as printed by the cited study"),
    ("two weeks", "as printed by the cited study"), ("the two orderings", "parent and carbon orderings"),
    ("the two endpoints", "parent and carbon endpoints"),
    # phrases left after the own counts of the main text became tokens
    ("refitted three AOP datasets", "as printed by the cited tutorial, same sentence"),
    ("one of four states", "the four states of every coded field, defined in the coding scheme"),
    ("to make two rows comparable", "figure of speech"), ("is the one fixed in advance", "pronoun"),
    ("if at least four studies reported both endpoints", "presentation threshold fixed before the endpoint search (Methods)"),
    ("the two readings agreed", "the first and the second reading"),
    ("None of Six Environmental Checks", "heading; the six checks defined in Methods"),
    ("at least one check", "threshold of the bounds (all missing studies with at least one check)"),
    ("the two shares", "the two estimates of the preceding sentence"),
    ("four high-impact journals", "the journal group of Table S9 (Water Research, ES&T, J. Hazard. Mater., Chem. Eng. J.)"),
    ("at most one, and none more than", "threshold in the definition of env_treat_at_most_one"),
    ("marks one half", "fraction"), ("one marker per study", "description of the plot"),
    ("more than one row", "description of the plot"),
    ("Three kinds of claim", "the three claim types of Figure 4d (practical, green, safe), defined by H12"),
    ("merge these meanings in one column", "figure of speech"),
    ("for one dye", "one of the two dyes of the cited study, same sentence"),
    ("one of them, the atrazine study", "identifies a study"),
    ("three compounds come from one pesticide study", "the three targets of the cited pesticide study (Table 2)"),
    ("from one design study", "the design study whose two catalysts are in Table 2"),
    ("each of the four processes", "the four processes listed in the same sentence, as printed by the cited study"),
    ("none for one sample of its degradation products", "as printed by the cited study, same sentence"),
    ("flagged two predicted products", "as printed by the cited study (P8 and P12), same sentence"),
    ("for three further micropollutants", "as printed by the cited study, same sentence"),
    ("Three cases show what this means", "the three examples that follow"),
    ("compiled from seven published studies", "as printed by the cited study, same sentence"),
    ("more than one split", "definition"), ("for three that were not", "as printed by the cited study, same sentence"),
    ("Two of these studies report the contrast", "two of the three studies just described (Figure 5a)"),
    # definitions of the endpoint test in AI studies, fixed in its protocol (SI Section S10)
    ("for the same three or more conditions", "inclusion threshold of the endpoint test (protocol, Section S10)"),
    ("for each of three or more conditions", "inclusion threshold of the endpoint test (protocol, Section S10)"),
    ("studies comparing three or more conditions", "inclusion threshold of the endpoint test (protocol, Section S10); abstract"),
    ("at three iron doses", "design of the cited Fenton/photo-Fenton study: Fe2+ at 2, 3 and 4 mM (reading record M067, [p5.10])"),
    ("time points of one run", "definition of a condition (protocol, Section S10)"),
    ("sets with four or more conditions", "threshold for the Spearman correlation (protocol, Section S10)"),
    ("The two endpoints diverge", "parent removal and carbon removal, the two endpoints of the paragraph"),
    ("two or more conditions, the best included,", "definition of a near tie (protocol, Section S10)"),
    ("the two pairs cannot be merged", "the two predicted-measured pairs of the cited study, given in the same sentence"),
    ("a narrower one than", "pronoun"),
    ("two of them while also cautioning", "two of the three studies cited in the same sentence"),
    ("the two tables our group released", "the two released tables cited in the same sentence"),
    ("Our group's two released tables", "the two released tables cited in the same sentence"),
    ("a broader one", "pronoun"),
    ("one factor that can widen the gap", "description (Figure 3b shows three of the factors named in the text)"),
    ("the two kinds of oxidant", "radicals and nonradical species, named in the preceding paragraph"),
    ("at least six of 12 indicator substances", "as printed by the cited directive, same sentence"),
    ("Whether two percentages can be compared", "description"),
    ("from the one water treatment asks", "pronoun"),
    # 
    ("where one is printed", "pronoun (a target or color removal), not a count (methods)"),
    ("one at a condition or material chosen by the model", "pronoun (a wet check), not a count"),
    ("changed at least one of these four", "threshold of the definition: at least one of the four items water, pollutant, "
                                           "material, and scale, named in the same sentence (SI Section S12)"), ("the measurements linking the two", "pronoun (the two questions)"),
    ("should not be used as one", "pronoun"),
    # 
    ("The two are not the same", "pronoun (cleaner water and target loss, named in the sentence before)"),
    ("answers in four steps", "the four steps of the argument, stated in the sentences that follow"),
    # fixes after the three independent checks (12-11)
    ("between the two was detectable", "pronoun (the studies read in full and the eligible records, same sentence)"),
    ("not equally for the two kinds", "pronoun (radicals and selective oxidants, named in the paragraphs before)"),
    ("more than one score", "comparative phrase"),
    ("mostly for one condition", "description (a single condition), with the count in the same sentence"),
]
WORD_RE = re.compile(r"\b(" + "|".join(sorted({w for w in WORDS[1:]} | set(TENS[2:]), key=len, reverse=True)) + r")\b", re.I)


def main():
    raw = SRC.read_text(encoding="utf-8").split("\n## References")[0]
    vals = load_tables()
    facts = load_facts()
    reg, bad = [], []
    resolve_tokens(raw, vals, reg)  # registers every token with its table, row name and definition
    text = re.sub(r"\{\{[^}]+\}\}", " ", raw)
    for para in text.split("\n\n"):
        for sent in re.split(r"(?<=[.;])(?<!U\.S\.)\s+(?=[A-Z(\[*])|\n", para.replace("; doi:", "|doi:")):
            dois = [d.strip()[4:].strip().lower() for m in re.finditer(r"\[(doi:[^\]]+)\]", sent) for d in m.group(1).split("|")]
            # a number is checked first against the citation that follows it in the sentence (number check 12-11: in
            # sentences citing several sources, the first source whose facts merely contained the digits was taken)
            pref, last = {}, 0
            for m in re.finditer(r"\[(doi:[^\]]+)\]", sent):
                seg_dois = [d.strip()[4:].strip().lower() for d in m.group(1).split("|")]
                for n_ in NUM.findall(re.sub(r"\[doi:[^\]]+\]", " ", sent[last:m.start()])):
                    pref.setdefault(norm(n_), seg_dois)
                last = m.end()
            plain = re.sub(r"\[doi:[^\]]+\]", " ", sent)
            plain = re.sub(r"https?://\S+", " ", plain)
            plain = re.sub(r"^#+ ", " ", plain.strip())
            plain = LABEL.sub(" ", plain)
            for lit, why in LITERAL:
                if lit in plain:
                    reg.append({"printed": lit, "kind": "literal", "source": why, "definition": "", "context": plain[:120]})
                    plain = plain.replace(lit, " ")
            for ph, cds, why in CITED:
                if ph in plain:
                    for n in NUM.findall(ph):
                        h = next(((dd, loc) for dd, loc, t in facts if dd in cds and norm(n) in norm(t)), None)
                        if h:
                            reg.append({"printed": n, "kind": "cited source (neighbouring citation)", "source": f"{h[0]} {h[1]}",
                                        "definition": why, "context": plain[:120]})
                        else:
                            bad.append(("number", n, plain[:200]))
                    plain = plain.replace(ph, " ")
            for n in NUM.findall(plain):
                k = norm(n)
                hit = next(((d, loc) for dd in pref.get(k, []) + dois for d, loc, t in facts if d == dd and k in norm(t)), None)
                if not hit and k in EXTRA and EXTRA[k][0] in dois:
                    hit = EXTRA[k]
                if not hit:
                    hit = next(((d, loc) for (n2, d), loc in EXTRA_DOI.items() if n2 == k and d in dois), None)
                if hit:
                    reg.append({"printed": n, "kind": "cited source", "source": f"{hit[0]} {hit[1]}", "definition": "",
                                "context": plain[:120]})
                else:
                    bad.append(("number", n, plain[:200]))
            wplain = plain
            for ph, why in WORD_OK:
                if ph in wplain:
                    wplain = wplain.replace(ph, " ")
            for w in WORD_RE.findall(wplain):
                bad.append(("word", w, plain[:200]))
    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=["printed", "kind", "source", "definition", "context"])
        wr.writeheader()
        wr.writerows(reg)
        for kind, n, ctx in bad:
            wr.writerow({"printed": n, "kind": f"NOT TRACED ({kind})", "source": "", "definition": "", "context": ctx})
    kinds = {}
    for r in reg:
        kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
    print(f"{len(reg)} registered {kinds}; untraced: {len(bad)} "
          f"({sum(b[0] == 'number' for b in bad)} numbers, {sum(b[0] == 'word' for b in bad)} words); wrote {OUT}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
