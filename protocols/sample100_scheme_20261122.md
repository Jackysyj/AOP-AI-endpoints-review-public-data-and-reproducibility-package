# Coding scheme: full-text read of the stratified sample of 100 (2026-11-22)

Fixed on 2026-11-22 before any paper of the sample was read. Sampling and replacement follow
`protocols/sample100_protocol_20261122.md`, written before the draw. Field definitions are
copied word for word from the 53-study round 1 (`recode_coding_scheme_20261122.md`) and round 2
(`recode_env_scheme_20261122.md`), and the six checks are computed exactly as
`scripts/figures/env_common.py` (`CHECKS`, `treat`, `solid`, `claim`) with the round-2 adjudication
rules (`recode_env_adjudication_20261122.md`). Nothing below changes a definition; sections 2, 6 and 7
only fix how the sample is handled. Readers do not change a definition after seeing data; a case
that fits no value is `other` or `ambiguous` with a note.

## 1. Units and identifiers

- Main sample: 100 studies, `sid` M001–M100; reserves R01–R30. Mapping, stratum, and access route
  in `data/field_sample/ids.csv` (row order of `data/tables/sample100_20261122.csv`).
- A reserve that replaces a main-sample study takes that study's place in its stratum. Every
  replacement is logged with its reason in `data/field_sample/replacements.csv`.

## 2. Which text is read

- The version of record (publisher PDF) and every supplementary file offered on the publisher's
  page for the article.
- When only a preprint (SSRN, Research Square, figshare) or an accepted manuscript is free, the
  version of record is looked for first. If the version of record cannot be obtained, the free copy is
  read and the record says `text_version: preprint` or `accepted_manuscript`; it is not replaced
  (the protocol replaces only when no full text can be obtained).
- No full text at all can be obtained → replaced by the next
  reserve of the same stratum, reason logged. Not replaced for length, language, or content.
- An SI that the publisher page lists but that cannot be downloaded is recorded as `si_missing`
  in the record; fields are then coded from the files read, and a `not_found` says "not found in
  the main text or the SI files read (SI <name> not obtained)".

## 3. How a reader reads (a record that breaks these rules is discarded)

1. Read this scheme with the Read tool first.
2. Read papers only through the paper-reading tool:
   `READER_ID=<reader id> python3 read_paper.py slice "<FILE>" K`.
   Start with `slices "<FILE>"`, then print slices 1..N in order, ONE slice per tool call (no loops,
   no `slice FILE K L`), for the main text and every SI file. Never pdftotext, PyPDF, textutil,
   python-docx, and never the Read tool on `reading.md`.
3. Figures: open the image (Read tool) whenever a field may depend on a curve, bar, or image-only
   table (TOC curves, toxicity bars, leaching bars, product plots, real-water runs). OCR text
   alone cannot support a `not_found`. Record every image opened and what was seen.
4. Judge content by reading, never with grep, regex, or keyword rules.
5. Quotes: copied exactly from one printed block (MinerU LaTeX as printed), at most 50 words,
   with the block locator `[pN.K]` and the file label (`main`, `si1`, …). Do not stitch blocks or
   fix typos. Evidence seen only in a figure is marked `"figure_read": true` with the image path.
6. Neutral wording: "not found in the main text or the listed SI", never "the authors failed to".
7. `not_found` only after the whole main text and every SI file obtained were read.

## 4. Fields

Each field carries `status` (`reported`, `not_found`, `ambiguous`, `not_applicable`), `value`
(allowed values below; a list where "multi"), `detail`, and `evidence`
(`[{"file", "locator", "quote"}]`). Every `reported` or `ambiguous` field has at least one
evidence item.

### E0 eligibility (sample-specific; uses the screening criteria, not a new definition)

- **E0 eligibility**: `eligible` or `not_eligible`, judged on the full text against the four
  inclusion criteria and edge-case rules of `protocols/wos_screening_reader_instructions_20261122.md`
  (original research; an AOP; applied to pollutants in water; the authors themselves build or
  train an AI/ML model for degradation or removal, where RSM, ANOVA, MLR-only, kinetic models, or
  GA/PSO on an RSM polynomial alone are not ML). For `not_eligible`, `detail` gives the reason code
  from that file (`EX_REVIEW`, `EX_NO_ML`, `EX_NOT_AOP`, `EX_ML_NOT_DEGRADATION`, `UNC_SCOPE`, …)
  and evidence. A `not_eligible` study is a sampling-frame error: it is not replaced and is
  counted for screening accuracy. Its record still fills all fields if the paper allows, so that
  nothing depends on the reader's call alone.

### From round 1 (definitions as in `recode_coding_scheme_20261122.md`)

- **A3 aop_family** (multi): `fenton_like`, `photo_fenton`, `persulfate` (PMS or PDS; activation in
  detail), `ozone`, `uv_oxidant` (UV/H₂O₂, UV/chlorine), `photocatalysis`, `electrochemical`,
  `sonochemical`, `cavitation`, `plasma`, `other`.
- **A6 water_matrix** (multi): `synthetic_or_pure` (deionized, distilled, ultrapure, or tap water
  with the target added), `spiked_real_water` (target added to a natural or real water),
  `real_wastewater` (an actual effluent with its own constituents), `compiled_mixed` (from
  literature; matrices vary).
- **B1 data_basis** (data source): `own_experiments`, `literature_compiled`, `mixed`, `simulated`,
  `plant_operation`.
- **C1 modeled_endpoint** (multi; the dependent variable(s) the model predicts or optimizes):
  `parent_removal` (concentration or removal percent of the named compound), `decolorization`
  (colour or absorbance at the dye band), `rate_constant`, `toc_doc_mineralization`, `cod`,
  `other_bulk` (BOD, UV254, total phenols, and so on), `energy_or_cost`, `toxicity`,
  `product_or_pathway`, `material_property`, `other`. `detail` states how the endpoint is computed
  if the paper prints the equation.
- **C4 mineralization_measured**: TOC, DOC, or COD measured in the paper's own experiments.
  `value` (multi): `toc_doc`, `cod`; `detail` gives the numbers, times, and whether the
  measurement is on `same_solution` as the parent or modelled endpoint, `different_conditions`,
  `different_matrix`, or `unclear`.
- **D1 validation_scheme** (multi): `random_split` (train/test or train/validation/test drawn at
  random or not stated as grouped), `k_fold_cv`, `grouped_split` (whole publications, pollutants,
  catalysts, sites, or periods held out; name the group in `detail`), `external_dataset`
  (independent data not used in training, from another source), `none_found`. If the paper says
  it split the data but not how, code `random_split` with status `ambiguous` and say so.
- **D3 wet_check** (multi): `confirmation_at_optimum` (an experiment at the model-selected optimum
  in the same system), `new_conditions_prospective` (new experiments at conditions not used in
  training, run to test predictions), `new_material_tested` (a model-proposed material synthesized
  and tested), `real_water_challenge` (model-selected conditions or materials tested in a real
  water), `other_lab_or_scale` (data from another laboratory or a larger scale used to test the
  model), `none_found`.
- **F1 claim_level** (multi; what the paper says its result can be used for, from the abstract and
  conclusions): `screening_candidates`, `optimizing_conditions`, `predicting_treatment_performance`,
  `process_control_or_operation`, `mechanism_insight`, `design_guidance`.

### From round 2 (definitions as in `recode_env_scheme_20261122.md`)

- **H1 byproducts_measured** (multi): `halogenated_organic` (THMs, HAAs, AOX or TOX, other
  halogenated organics), `bromate`, `chlorate_or_perchlorate`, `nitrogenous` (nitrosamines, nitro
  or nitroso products, nitrate or nitrite formed from the target), `other`, `none_found`.
  `detail`: species, values with units, and the water in which they were measured. A by-product
  only predicted or discussed is not measured; record it in `detail` with status `not_found`.
- **H2 halides_in_test_water** (multi): `chloride`, `bromide`, `iodide`, `none_reported`. Whether
  any water in which the AOP was run contained the halide, added or native (state which and the
  concentration in `detail`).
- **H6 leaching_vs_limit**: `compared_to_limit` (measured dissolved metal concentration compared
  with a named guideline or standard), `measured_no_limit`, `not_measured`, `not_applicable` (no
  solid catalyst or electrode material that could release metal). `detail`: metal, concentration
  and unit, conditions, and the limit and its source as printed.
- **H7 toxicity_detail** (multi): `bacteria` (e.g., Vibrio fischeri, E. coli growth or
  inhibition), `invertebrate` (e.g., Daphnia), `algae_or_plant` (including seed germination),
  `cell_or_in_vitro`, `in_silico` (ECOSAR, T.E.S.T., or similar), `none_found`. `detail`: the
  test, the samples tested (parent solution, treated effluent, time series), and whether the
  paper reports toxicity increasing at any time point.
- **H8 product_identification**: `quantified` (products quantified with standards),
  `confirmed_standards` (identity confirmed with authentic standards), `tentative_ms` (structures
  proposed from mass spectra), `predicted_only`, `none_found`. `detail`: number of products
  reported and the instrument.
- **H12 environmental_claims** (multi; from the abstract and conclusions):
  `practical_application` (the result is said to be promising or suitable for real or practical
  water treatment), `environmentally_friendly` (green, sustainable, eco-friendly, or
  environmentally benign), `safe_or_detoxified` (treated water or products said to be safe, less
  toxic, or detoxified), `none_found`. Quote each claim.

Round-2 fields H3, H4, H5, H9, H10, H11 and round-1 fields not listed are not coded in this read.

## 5. Record

One JSON file per study at `data/field_sample/records/<sid>.json` (re-reads at
`data/field_sample/records_r2/<sid>.json`):

```json
{"sid": "M001", "ut": "WOS:...", "doi": "...", "reader_id": "...", "model": "claude-opus-5-5",
 "text_version": "version_of_record | accepted_manuscript | preprint",
 "files_read": [{"label": "main", "path": "...", "sha256": "...", "slices_total": 12, "slices_read": [1, 2, 12]}],
 "si_missing": [], "figures_opened": [{"image": "<full path>", "what_seen": "..."}],
 "fields": {"E0": {"status": "...", "value": ["..."], "detail": "...", "evidence": []}, "...": {}},
 "notes": "..."}
```

Fields in every record: E0, A3, A6, B1, C1, C4, D1, D3, F1, H1, H2, H6, H7, H8, H12.

## 6. Derived per study (computed by script; identical to `env_common`)

- TOC or COD = C4 value has `toc_doc` or `cod`.
- Products identified = H8 value in {`quantified`, `confirmed_standards`, `tentative_ms`}.
- Toxicity bioassay = H7 has `bacteria`, `invertebrate`, `algae_or_plant`, or `cell_or_in_vitro`,
  for treated water or transformation products; a test of the catalyst alone is not counted
  (adjudication rule 3; the reader states in `detail` what was exposed).
- Real water = A6 has `real_wastewater` or `spiked_real_water`, or D3 has `real_water_challenge`.
- By-products of concern = H1 has `halogenated_organic`, `bromate`, `chlorate_or_perchlorate`, or
  `nitrogenous`, H1 status `reported`, measured in the authors' own experiments (rule 1; values
  compiled from other studies and carboxylic acids do not count; carboxylic acids go to H8).
- Metal leaching = solid (H6 not `not_applicable`) and H6 in {`compared_to_limit`,
  `measured_no_limit`}; for a study without a solid this check is not met, as in `env_common`.
- six = number of the six checks met; none = (six == 0).
- Claims treatment = F1 has `predicting_treatment_performance` (`treat`).
- H12 claims are counted only with status `reported` (rule 5).
- Validation columns: random split or CV (D1 `random_split` or `k_fold_cv`); grouped split;
  external data; any wet check (D3 other than `none_found`); halide present (H2 has `chloride`,
  `bromide`, or `iodide`).

## 7. Reliability

- 15 studies re-read by an independent reader who does not see the first record:
  M001, M008, M013, M015, M017, M018, M031, M032, M044, M052, M066, M081, M094, M098, M100
  (`numpy.random.default_rng(2026112215).choice` of M001–M100, 15 without replacement, drawn
  before reading). A selected study that is replaced is re-read through its replacement.
- Agreement per item (E0, each of the six checks, none, treat, each H12 category, B1, the D1 and
  D3 columns, H2): percent agreement and Cohen's κ. Disagreements are adjudicated
  against the quoted blocks; the coded table uses the adjudicated value and the results
  note reports agreement before adjudication.

## 8. Estimation (fixed before reading)

- Population: census stratum C (the 46 studies in `data/tables/wos_screening_20261122.csv`
  with `decision=include` and `known_coded53=yes`; codes from `env_common`, matched by DOI) plus
  the frame F (688 studies in 9 strata; N_h = 81, 18, 79, 74, 26, 95, 126, 54, 135 for
  ≤2021 other, persulfate, photocatalysis; 2022–2024 same; 2025–2027 same).
- Sampled study i in stratum h has weight N_h / n_h, n_h = studies read in that stratum (main plus
  replacements; equal to the allocation unless a stratum runs out of reserves, which is reported).
- e_i = 1 if E0 `eligible`; y_i = the outcome. Ratio estimator over the whole population:
  P = (Σ_C y + Σ_i w_i e_i y_i) / (46 + Σ_i w_i e_i). For the domain "claims treatment", e_i is
  replaced by e_i · treat_i and the census part by the census studies that claim treatment.
- Variance by linearization with finite-population correction, from the frame only (the census
  has none): z_i = e_i (y_i − P); V = (Σ_h N_h² (1 − n_h/N_h) s²_{z,h} / n_h) / E², with E the
  estimated population (domain) size.
- 95% interval: Wilson interval with effective sample size n_eff = P(1 − P)/V; when V = 0, n_eff
  is the number of eligible sampled studies in the domain. Check: stratified bootstrap (resample
  within strata, 2,000 replicates, seed 20261122), percentile interval, reported beside it.
- Reported: each of the six checks, none of the six, none among studies claiming treatment; the
  frame-only estimate (688) and the census part separately; the 53 (from `env_common`, Wilson as
  in `scripts/figures/ci.py`); the difference frame − 53 with a Wald interval from the design
  variance plus the binomial variance of the 53.
- Abstract comparison: for the sampled studies, each check as coded from the full text against the
  code of the abstract reading for the same study: how many full-text
  "yes" the abstract coding misses, and the reverse.
- Limitations stated with the result: the 124 `uncertain` records are outside the frame; one
  model read every paper (no human coding); preprint reads, missing SI, and replacements as logged.
