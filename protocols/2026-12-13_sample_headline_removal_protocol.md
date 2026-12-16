# Two more fields for the field sample: headline removal and initial concentration of the target (rules fixed on 13 December 2026, about 22:00 Beijing time, before any paper was read for them)

English version of the project's protocol. Work allocation, token use, and the verbatim definitions repeated from the coding schemes are left out (see `protocols/recode_coding_scheme_20261122.md`, field C2, and `protocols/recode_env_scheme_20261122.md`, field H4).

Aim: the statement that parent removal is already near its ceiling rested on the studies coded in detail, which are not a random sample. The stratified random sample gives the figure for all eligible studies.

## 1. How the headline was set in the detailed coding

Field C2 records the removal percentage a paper presents as its main result (abstract or conclusions first), with its endpoint and time. The derived class (`data/coded_studies/derived_selectivity_saturation_20261210.csv`, rules in the header of `scripts/recode_20261122/derive_selectivity_saturation_20261210.py`) counts a headline as `parent_or_color` when it is a removal of named targets, of color, or of a lumped parent class; TOC, COD, TOC-based removals, and means over other papers are not counted. The value is the one coded in C2; with several targets or catalysts the highest; for ">x%", "about x%", and "x-y%" it is x; for "x% remaining" 100 - x; the measured value where both measured and predicted are printed. Thresholds 90% and 95%. The detailed coding had no structured field for the initial concentration.

## 2. The two fields

Each field has a `status` (`reported`, `not_found`, `ambiguous`, `not_applicable`), values, and evidence (file, locator, quotation). `not_found` means not found in the parts read.

### 2.1 HR, headline result

Recorded by the reader:

- `source`: `abstract`, `conclusions` (only if the abstract gives no removal), or `none`. Highlights do not count.
- `metric` of the main result: `parent`, `lumped_parent_class` (such as total phenols), `color`, `toc_cod` (TOC, DOC, COD, or a removal computed from TOC), `rate_constant`, `model_score`, `cost_or_energy`, `compiled_or_simulated` (no experiments of the authors' own), `other`, `none`.
- `values`: one entry for each removal given in the abstract (or conclusions): `target`, `system`, `printed`, `form` (`exact`, `greater_than`, `about`, `range`, `remaining`, `complete_words`, `up_to`), `number` (lower end of a range, with `number_high`), `basis` (`measured`, `predicted`, `unclear`), `metric`, `time`, `conditions`, `water`, `figure_read`, evidence. If the abstract gives a predicted optimum, the reader looks for the confirmation run in the results and records its measured value as a further entry.
- `water`: `synthetic_or_pure`, `spiked_real_water`, `real_wastewater`, `not_stated`, defined as in field A6.
- `also_printed`: other endpoints given in the same place (such as a TOC removal beside the parent removal).

Status: `reported` when the abstract or conclusions give a removal for the study's own system; `not_found` when they give none (the metric then says what the main result is); `ambiguous` when the parts read contradict each other in a way the rules do not settle; `not_applicable` without experiments of the authors' own.

The headline value is computed by a program, not by the reader (`scripts/headline_removal/headline_rules.py`):

1. Only studies with status `reported`.
2. If any value is `parent`, `lumped_parent_class`, or `color`, the headline is of this kind; if all are `toc_cod`, it is `toc_cod` (new rule, tested in the calibration).
3. For each target and system, measured before predicted.
4. `greater_than`, `about`, `range`, and `up_to` give x; `remaining` gives 100 - x; `complete_words` ("complete degradation" without a number) gives 100 (new).
5. The highest over targets and catalysts; also over times, conditions, or waters of the same target and system (new), with the water and time of the chosen value kept.
6. Domain "headline is a parent or color removal": metric `parent`, `lumped_parent_class`, or `color`, status `reported`.
7. Thresholds 90, 95, and 99.

### 2.2 CONC, initial concentration of the target

The initial concentration of the target of the chosen headline value under the condition of the headline; if the status of HR is not `reported` or the headline is `toc_cod`, the first named target treated in the abstract. If the parts read give only a baseline concentration it is recorded with `basis = baseline`; if only a design range, as a range.

Recorded: `printed`, `number` (and `number_high`), `unit`, for molar units the molar mass and its source, `basis` (`headline_condition`, `baseline`, `range`), `figure_read`, evidence.

Classes, set by the program: `mg_per_L_or_more` (1 mg/L or more), `ug_per_L` (1 ug/L to below 1 mg/L), `ng_per_L` (below 1 ug/L), `not_single_compound` (a real wastewater or mixture given only as COD, TOC, BOD, or color). A range over two classes is `spans_classes` and counted as ambiguous.

## 3. What is read

- The publisher's version in the same conversion as in the earlier readings, identified by SHA-256.
- The first slice (title, abstract), then the slices with the conclusions, with the experimental section on target and water, and with the results behind the number in the abstract; the SI only where the main text points to it. At most six slices of the main text and two of the SI for each study. A list of section headings by slice was used to choose slices; it is not evidence.
- A figure is opened as an image when the value is only there; such values are marked `figure_read` and are estimates.

## 4. Evidence and program checks

One record for each study. A quotation is copied from one block, at most 50 words, with its locator. `scripts/headline_removal/check_w2.py` checks the structure, that every quotation is found word for word in its block, that every number occurs in its quotation, that every cited block lies in a slice read, and that every slice listed was in fact displayed to the reader. A record that fails goes back to the same reader for that place only, or is read again. Settled changes are made in copies; the readers' records stay as read.

## 5. Calibration on the studies coded in detail

Six readers re-coded the 53 studies in random groups (seed 20261213), without being told that they had been coded. The program compared domain membership, values (equal, within 1 percentage point, more), the three threshold classes, status, and the count of headlines of 90% or more. Every difference was listed with its cause (part not read, rule understood differently, reading error, or a problem of the earlier code). `data/headline_removal/headline_calibration_compare_20261213.csv`.

## 6. Reading the sample

The 95 studies eligible on their full texts (93 of the sample and two of the uncertain stratum), in random groups (seed 20261213), ten readers. Checkers received only the values and their block locators, opened only the slices with these blocks, and judged each value as right, wrong, or not in the block.

## 7. Estimate

- Method: the ten-stratum estimate of `scripts/sample100_20261122/estimate.py` (ratio estimate, weight = stratum size / studies read, linearized variance with finite population correction, Wilson interval with the effective sample size, and a stratified bootstrap of 2,000 samples, seed 20261122).
- Two versions: census stratum plus sample (main), and sample only.
- The seven studies that could not be obtained are taken as eligible and in the domain, all "yes" or all "no", for the bounds.
- The claim of practical use is taken from the existing codes.

Outputs fixed in advance: (1) among eligible studies whose headline is a parent or color removal, the shares with a value of at least 90%, 95%, and 99%, and the share of this domain among all eligible studies; (2) the kinds of main result over all eligible studies; (3) the classes of initial concentration, over all eligible studies and within the domain; (4) the concentration class against the claim of practical use; (5) the share of chosen headline values obtained in synthetic or pure water; (6) within the domain, the share of studies that print a TOC or COD removal in the same place, with the pairs listed.

## 8. Additions made before any paper was read (13 December 2026, 21:58)

- For a range, the reader records `range_scope`: `across` (over several targets, catalysts, or conditions: the upper end is taken, as the highest), `within` (one target, system, and condition: the lower end), or `unclear` (the status becomes `ambiguous`).
- The form `up_to` ("up to x%") gives x.
- Sensitivity: shares without the studies whose value comes from `complete_words`.
- The new codes of the census stratum go through the same check by a second reader of the cited blocks.

## 9. Changes made after the calibration was seen (13 December 2026, from 22:22)

- Main and comparison versions exchanged. The calibration showed that the two codings have different denominators (census studies in the domain: 29 of 46 under the earlier coding, 20 of 46 under the new rule; all 53: 33 and 24), almost wholly by definition, because the new rule accepts only removals printed in the abstract or conclusions. The main estimate therefore uses the new rule for both the census stratum and the sample, and the version with the earlier codes of the census stratum is given beside it.
- Measured and predicted values of one condition recorded under two names of the system (10.1002/jctb.7697 and 10.1016/j.materresbull.2026.114379) were given one name, so that rule 3 applies; no threshold class changed. A program check lists every chosen value that is predicted or unclear together with the other entries for the same target.
- Readers of the sample were told to use one name of the system for measured and predicted values of one condition, and to quote the sentence on the water.
- Check of the sample, changed before the sample was read: of the 95 studies, a random third (32; seed 20261213) was checked in full; of the others, those in the domain were checked for the chosen value only (value, metric, measured or predicted); the rest had the program checks only. If more than 10% of the checked items of a kind had been wrong, that kind would have been checked in all. None of the 98 items checked in full and none of the 30 chosen values was wrong. In the census stratum all 125 items were right.
- Water and time of the chosen value were often the reader's judgement: in the census stratum the cited block did not state the water for four studies and the time for three.
- After the estimates were seen: one summary row was renamed to match its definition, a row "main result is not a removal percentage" was added, and one sensitivity was added that takes studies with an ambiguous headline into the domain by the same rule for the value. No other number changed.
- 15 December 2026: one study of the census stratum retracted on 7 December 2026 was removed from all counts (`scripts/lib/retracted_20261215.py`).
