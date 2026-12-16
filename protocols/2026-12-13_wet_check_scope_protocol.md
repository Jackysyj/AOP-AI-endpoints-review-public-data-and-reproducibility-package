# What the wet checks tested: protocol (written 2026-12-13 22:02 Beijing time, before any paper is read for it)

Public version of the project's protocol; notes on work allocation, file handling, and token use are left out.

- Before this file was written, the writer saw the coded tables, the counts of the D3 values, and the D3 details of three sample records (M003, M005, M007). No paper was read for this task before the file was fixed.

## 1. Question

The review's fourth step says AI does not close the gap: test scores come mostly from random splits of one system's
data. The draft counts whether a study ran a wet check (an experiment run after modelling to test the model's output),
not what that check tested. This analysis classifies each wet check: did it test whether the model is right inside the
conditions it was fitted on, or did it test another water, another pollutant, another catalyst or material, or another
scale?

## 2. Studies in scope (counted by `scripts/wet_checks/build_frame_w3.py` from the coded tables)

| Part | Source | Eligible | With a wet check | Note |
| --- | --- | --- | --- | --- |
| Sample (nine frame strata) | `data/tables/sample100_coded_20261122.csv`, `eligible`=1 and `wet_check_any`=1 | 93 | 41 | D3 status 33 reported, 8 ambiguous |
| Uncertain stratum | `data/tables/uncertain15_coded_20261207.csv`, settled `eligible`=1 | 2 (U01, U02) | 0 | nothing to read |
| The 53 coded studies | `scripts/figures/env_common.load()`, D3 other than `none_found` | 53 | 32 | 29 reported, 3 ambiguous |
| of which census stratum | the 46 of the 53 among the eligible WoS records (definition of `estimate.census_rows`) | 46 | 29 | enter the field estimate |
| of which outside the census | | 7 | 3 | 10.1007/s11244-020-01320-0, 10.1016/j.fuel.2021.120967, 10.1021/acs.est.6c07546; for the 53 description only |

Studies read: 41 + 32 = 73. Original D3 values among them (a study can carry several): sample 27
`confirmation_at_optimum`, 17 `new_conditions_prospective`, 4 `real_water_challenge`, 4 `new_material_tested`, 1
`other_lab_or_scale`; the 53: 22, 12, 4, 6, 3. All 73 studies have every file of their original record converted in the
paper-reading cache (checked by sha256; none missing).

Fixed scope rules:
- The set of studies with a wet check is the original coding. No study is added or dropped on reading. A reader who
  thinks an original D3 code is wrong reports it (section 9); it is not changed.
- U03 (coded eligible by its readers, set not eligible at settlement, has a wet check) is not read; the sensitivity run
  with the readers' eligibility codes is not done for these outcomes, and the results note says so.
- The five sample studies and two uncertain records not obtained enter only the bounds (section 10), as in
  `scripts/sample100_20261122/estimate.py`.

## 3. The original D3 definition (copied word for word; the new items are built on it)

From `protocols/sample100_scheme_20261122.md` section 4 (itself copied from `protocols/recode_coding_scheme_20261122.md`):

> **D3 wet_check** (multi): `confirmation_at_optimum` (an experiment at the model-selected optimum in the same system),
> `new_conditions_prospective` (new experiments at conditions not used in training, run to test predictions),
> `new_material_tested` (a model-proposed material synthesized and tested), `real_water_challenge` (model-selected
> conditions or materials tested in a real water), `other_lab_or_scale` (data from another laboratory or a larger scale
> used to test the model), `none_found`.

SI `manuscript/si/supporting_information_20261125.md`, Table S2 (section S2), row "Validation | Wet check (several)":

> experiment at the model-selected optimum in the same system; new experiments at conditions not used in training, run
> to test predictions; model-proposed material synthesized and tested; model-selected conditions or materials tested in
> a real water; data from another laboratory or a larger scale used to test the model; none found

Derived (scheme section 6): "any wet check (D3 other than `none_found`)" = `wet_check_any`.

## 4. Unit and items

Unit: a **check set**, one group of wet experiments run to test a model's output under one design (for example three
replicate runs at the optimum; five held-out conditions; the optimum repeated in a real wastewater). Every original D3
value of the study is linked to at least one check set; one set can carry two original values (for example
`confirmation_at_optimum` and `real_water_challenge` when the optimum was run only in real water). A D3 value whose
experiment cannot be found in the parts read gets a set with all items `not_found` and a note (section 9).

"Training data" means the data the model was fitted on (the original B1 data basis): the authors' design runs, or the
compiled literature records, or both. "AI model" follows the eligibility rule (`protocols/wos_screening_reader_instructions_20261122.md`):
a response-surface polynomial, ANOVA, multiple linear regression alone, a kinetic model, or GA/PSO run on a
response-surface polynomial alone is not an AI model.

Items per check set (each item has `status`, `value`, `detail`, `evidence`; values fixed here):

- **W1 what_tested**
  - `recommended_optimum`: the condition or the material that a model, or an optimizer run on a model, selected as best
    (a model-proposed material that was made and tested is here).
  - `heldout_conditions`: conditions or data not used to fit the model and not selected as the optimum, compared with
    the model's predictions (runs kept back from fitting, new runs after fitting, data from another laboratory or scale).
  - `other`: anything else, described in `detail` (for example the optimum settings applied to another dye with no
    prediction printed).
  - Sub-item **W1b model_tested**: `ai_model` (the condition, material or prediction came from the AI model or an
    optimizer run on it), `non_ai_model_only` (only from a non-AI model such as a response-surface polynomial),
    `both_separately` (each model has its own condition or prediction), `not_stated`.
- **W2 conditions_and_replicates**: `n_conditions` (integer: distinct condition settings or materials in the set);
  `replicates`: `yes` (replicate runs stated; `n_replicates` if printed), `no` (single run stated), `not_stated`.
- **W3 vs_training**, four sub-items, each `same`, `different` or `not_stated`, with what the check used and what the
  training data used in `detail`:
  - `water`: `different` when the check water is a kind of water not in the training data (a real or spiked real
    water when training used pure or synthetic water; another real water source; ions added to the matrix only when
    they were not a training input).
  - `pollutant`: `different` when the check target (compound or mixture) is not in the training data.
  - `material`: `different` when the check catalyst, electrode, activator or oxidant is not in the training data
    (including a newly made model-proposed material); a different dose of the same material is not `different`.
  - `scale`: `different` when the check used a reactor of other size or type, or another laboratory's apparatus.
  - `same` needs text read that places the check in the training system: an explicit statement ("under the same
    conditions", "in the same reactor"), or one experimental procedure stated for all runs together with the check
    described as a run of it at chosen settings. Otherwise `not_stated`.
  - For training data compiled from the literature: `same` when the paper states the item is represented in the
    training data, `different` when it states or shows it is not; `scale` is `not_stated` unless the paper states it.
- **W4 range**: `within` (every numeric model input at the check condition lies within the minimum to maximum of that
  input in the training or design data, both printed in the parts read; a value equal to a limit is within), `outside`
  (at least one numeric input outside that range, by printed values), `not_stated` (status `not_found`: ranges or check
  settings not printed in the parts read), `not_applicable` (the model has no numeric operating inputs, for example a
  material model on descriptors only). Categorical changes (water, pollutant, material) are coded in W3, not here.
- **W5 predicted_vs_measured**: a list of pairs, each with `condition` (label as printed), `metric` (as printed),
  `unit`, `predicted`, `measured` (the mean if the paper prints one; otherwise the replicate values in
  `measured_replicates`), `predicting_model` (`ai_model` or `non_ai_model`), `source` (`text`, `table`, `figure_read`)
  and evidence. Status `not_found` when no predicted value for the check is printed in the parts read. Differences are
  computed by script, never by the reader (section 10).
- **W6 endpoint_and_checks**: `endpoint` (multi) of the check measurement: `parent` (concentration or removal of the
  named compound), `color` (decolorization or absorbance at the dye band), `toc_cod` (TOC, DOC or COD), `other`
  (detail). `six_at_check` (multi): which of the six checks was measured at the check condition (the same runs, or
  stated as measured at the optimum or selected condition): `toc_cod`, `products` (transformation products identified
  by LC-MS, GC-MS, IC or similar), `bioassay` (organisms or cells exposed to treated water), `real_water` (the check
  ran in a real or spiked real water), `byproducts` (halogenated organics, bromate, chlorate or perchlorate, or
  nitrogenous by-products measured), `leaching` (dissolved metal measured), or `none_found` (none found in the parts
  read). Definitions as in scheme section 6, limited to the check condition.

Per study, additionally: **d3_original_note**: `consistent`, `value_questionable` (which value and why), or
`no_model_check_found` (the D3 blocks describe no experiment that tests a model's output), with quotes (section 9).

## 5. Study-level outcomes (computed by script from the check sets; no score is formed)

For each eligible study (outcomes are 0 for a study without a wet check):
- O1 `wet_any`: original `wet_check_any` (census: D3 other than `none_found`).
- O2 `transfer_any`: some check set has at least one W3 sub-item `different`; also O2w, O2p, O2m, O2s for water,
  pollutant, material and scale separately.
- O3 `same_system_only`: a wet check, and every check set has all four W3 sub-items `same`.
- O4 `transfer_unclear`: a wet check, no W3 sub-item `different`, at least one `not_stated`. O2 + O3 + O4 = O1.
- O5 `outside_range_any`: some check set has W4 `outside`.
- O6 `ai_prediction_checked`: some W5 pair has `predicting_model` = `ai_model`.

Counted but not estimated: W1 classes, W1b, the distribution of `n_conditions`, replicates, W4 `within` /
`not_stated` / `not_applicable`, W6 endpoints, `six_at_check`, and `d3_original_note`.

## 6. What is read

- Default set per study, computed before reading and listed in `scripts/wet_checks/frame_w3.json`
  (`default_slices`): slice 1 of the main text (structure, as the paper-reading skill requires for a partial read);
  every slice holding a block cited by the original D3 evidence, plus the slice before (after) when that block is the
  first (last) block of its slice; every slice holding a block cited by the original B1 evidence (for the 53, B1 and
  B2), where the training design is usually described; for D3 evidence read only from a figure, the slice holding that
  figure's block. Measured: 325 slices for the 73 studies (mean 4.5; sample 165, the 53 160), out of 2,500 slices in
  their files.
- Extensions, each logged in the record with its reason, at most six slices per study:
  (i) the following slices to the end of the section that holds a D3 block, when the check description continues;
  (ii) an SI part, when the text read points to a named SI table, figure or section for the check or the design
  ranges: SI slice 1, then the slice holding the item;
  (iii) a slice holding an original six-check evidence block (sample: C4, H1, H6, H7, H8; the 53: C4, C5, C6 and the
  round-2 fields) when the original detail places that measurement at the optimum or the check condition;
  (iv) a slice holding an original A3 or A6 evidence block (the 53: also A4, A5, A7), when the training-side water,
  pollutant, material or scale is not stated in the slices read;
  (v) a figure image (Read tool on the image path), when the check values appear only in a figure; values read are
  estimates and flagged `figure_read`.
  A study that would need more than six extension slices keeps `not_found` on the open items with the note "needs
  further reading"; it is listed in the results note.
- Readers get, as pointers only, the original record's D3, B1, A3, A6, C1 fields (the 53 also A4, A5, A7, B2) and the
  six-check fields with detail, locators and quotes. An original code is never evidence for a new item; a new item is
  supported only by a block the reader printed in this pass.
- Never: the Read tool on `reading.md`, grep, regex or keyword search of paper text, pdftotext or similar; never judge
  by keyword. A study whose cached text cannot be found is recorded and reported, not read another way.

## 7. Statuses, evidence, figures

- `reported`: the item is stated in the parts read; at least one evidence item.
- `not_found`: not found in the parts read; `detail` says "not found in the parts read (main slices …; SI …)". Because
  the read is partial, `not_found` never means the paper lacks it, and the text never says the authors did not do it.
- `ambiguous`: the parts read give conflicting or unclear information; `detail` says what conflicts; evidence required.
- `not_applicable`: the item does not fit the check (for example W4 for a material model on descriptors).
- Evidence: `{"file": "main" | "si1" | …, "locator": "[pN.K]", "quote": "…"}`, the quote copied exactly from one block
  of a slice printed in this pass (MinerU LaTeX as printed), at most 50 words, no stitching across blocks, no typo
  fixes. `same` and `different` in W3 need a quote for the check side and one for the training side, unless one quote
  states both. Values seen only in a figure: `"figure_read": true` with the image path; the number is an estimate.
- Reader's own judgement in `detail` is marked "(reader's judgement)"; hedges in the paper are kept.

## 8. Readers, program checks, checkers, settlement

- Readers: six separate model instances (claude-opus-5-5), about twelve studies each. Each writes one record per study with the check sets (W1-W6, each with status, value, and evidence), the files and slices read, and the figures opened.
- Program check `scripts/wet_checks/check_w3.py` (reuses `norm`, `blocks`, `found` from
  `scripts/sample100_20261122/check_records.py`; no change to that file): JSON shape and allowed values; evidence on
  every `reported` and `ambiguous` item; every quote verbatim in the block it names, in the file whose sha256 the frame
  lists; every number in a W5 pair present in that pair's quotes (digits compared with spaces removed) unless
  `figure_read`; every cited block inside a slice listed in `slices_read`; every original D3 value linked to a set.
  Coverage is measured from what was displayed to the reader, not from its report. A failure goes back once to the same
  reader; if it still fails, the item is fixed at the source or set `ambiguous`.
- Checkers: separate model instances, never for a study they read. They get the reader's values,
  numbers, locators and quotes, not the reader's detail or reasoning; they print only the slices that hold the cited
  blocks; for each item they answer `agree`, `disagree` (with the value they find and a quote) or
  `cannot_verify_from_cited_blocks`. They check the numbers (`n_conditions`, replicates, predicted, measured, unit) and
  the classes (W1, W1b, the four W3 sub-items, W4, W6).
- Settlement: each `disagree` and `cannot_verify` is settled at the cited slices; the tables use the settled values. Agreement
  before settlement is reported per item as counts and percent.

## 9. Problems in the original codes

Readers note any original D3 value that the parts read do not support, any wet check that tests no model output, and
any check described in the parts read that the original D3 missed. These are reported in the results note with quotes
and are not changed in any coded table. If any study is noted `no_model_check_found`, a sensitivity run sets that
study's O1–O6 to 0 and is reported beside the main estimate.

## 10. Outputs and estimation (fixed before reading)

- Estimator: `scripts/wet_checks/estimate_w3.py` imports `N_H`, `NOT_OBTAINED`, `NOT_OBTAINED_UNC`, `UNC_STRATUM`,
  `UNC_N`, `census_rows`, `design_estimate`, `wilson_eff` and `bootstrap` from `scripts/sample100_20261122/estimate.py`
  (unchanged), with the same weights `N_h/n_h`, census stratum and uncertain stratum. Census values come from the new
  codes of the 29 census studies with a wet check; census studies without one have all outcomes 0.
- Two denominators for O1–O6: all eligible studies (domain `eligible`; census part 46), and eligible studies with a
  wet check (domain `eligible × wet_any`; census part 29). O1 is reported for the first only.
- Reported for each: the ten-strata estimate with census (the reported design of the review) with the Wilson interval
  from the effective sample size and the bootstrap interval (2,000 replicates, seed 20261122); the frame-only estimate
  (sampled strata, no census); the nine-strata estimate (CSV only); the census part k/46 or k/29; the 53 as k/53 or
  k/32 with Wilson intervals (`scripts/figures/ci.py`). For the all-eligible denominator, bounds with the seven studies
  not obtained taken as eligible with all or none having the outcome, as in `estimate.py`; no bounds for the
  wet-check denominator.
- Must reproduce: O1 sample 41/93, uncertain 0/2, census 29/46, the 53 32/53; the O1 field estimate is compared with
  the any-wet-check estimate of the W1 package when that exists, and any difference is reported.
- Difference between predicted and measured, description only: per pair d = measured − predicted (percentage points
  when the metric is a percentage), and for other units r = d/predicted × 100%. One primary pair per study: the
  `ai_model` pair at the first condition of a `recommended_optimum` set; else the first `ai_model` pair; else the first
  pair. Reported for the sample and for the 53 separately: n, median, quartiles, minimum, maximum of d and of |d|,
  printed values apart from figure-read ones. Unweighted; no test, no correlation or regression with any study feature,
  no composite score.
- Files: `data/wet_checks/` `wetcheck_per_check_20261213.csv` (one row per check set with all items,
  locators and quotes), `wetcheck_per_study_20261213.csv` (outcomes per study), `wetcheck_estimate_inputs_20261213.csv` (per study:
  part, stratum, N_h, n_h, weight, eligible, wet_any, O2–O6; enough to recompute every estimate by hand),
  `wetcheck_estimates_20261213.csv`, `wetcheck_gap_pairs_20261213.csv`, `wetcheck_item_counts_20261213.csv`, `wetcheck_agreement_20261213.csv`,
  Quotations are not published.
- Run twice, all outputs byte-identical.

## Additions and changes

### Before any paper was read (13 December 2026, 22:10)

1. Added output, no extra reading: the estimates of O1, O2, and O2w split by the claim of practical application (sample and uncertain stratum: `claim_practical_application` = 1; census: H12 `practical_application` with status `reported`), each with the estimator of Section 10; also among studies of the group with a wet check for O2 and O2w. A cell with fewer than 10 studies read gets counts only.
2. "Not stated" and "not found" refer to the parts read, because this pass read selected slices located by the evidence of field D3.
3. The scripts reproduce O1 = 41/93 (sample), 0/2 (uncertain), 29/46 (census), and 32/53 (all coded studies).

### After all 73 records were read, before any check (22:33)

The check by a second reader was reduced, because the cited blocks sit in 335 slices: (1) a random third, 24 studies (Python `random.Random(20261213)`, 13 of the 41 sample studies and 11 of the 32 others), is checked on every item, and agreement is reported for these; (2) in the other 49 studies every W3 item coded `different` and every W4 item coded `outside` is checked; (3) studies whose D3 code suggests a transfer test but that have no W3 item `different` are listed by program and settled at the source; (4) if `disagree` had exceeded 10% of the checked entries of an item, that item would have been checked in all studies.

### After both checkers had returned, before the settled estimates were run, following a trial run on the readers' values (22:45)

Readers and checkers had read one part of Section 4 in two ways for models trained on data compiled from the literature. One reading was fixed for all studies:

1. Training data compiled from the literature: `different` only when the paper states or shows that the material, water, or pollutant of the check is absent from the compiled data; otherwise `not_stated`. This changed 8 items in 5 studies.
2. Training data from the authors' own runs, or computed values without a water matrix or pollutant: the examples of Section 4 apply as written.
3. The other reading, with the examples applied to compiled data too, is computed as a sensitivity and shown beside the main values.

### Later (22:48 to 23:07)

- The summary of differences between predicted and measured values keeps kinds of metric apart: percentages in percentage points, log-scale metrics in log units, other units as relative percent. The pairs of M066 (an assay call of 0 or 1 against a probability) are listed but not summarized.
- One measured value printed as "76..3" is left empty, with its item set to `ambiguous`. One record read seven extension slices instead of at most six.
- One item (10.1038/s44221-026-00634-9, check set S5, material) was changed from `different` to `not_stated`; no outcome of a study changed.
- Added after the results were seen, from the existing records: O7, whether a check set with a W3 item `different` also has a pair of predicted and measured values from the AI model, and the same by kind of change.
- 15 December 2026: one study retracted on 7 December 2026 was removed from all counts (`scripts/lib/retracted_20261215.py`).
