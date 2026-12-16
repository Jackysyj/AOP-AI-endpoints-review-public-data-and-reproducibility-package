# Coding scheme for the 2026-11-22 Claude re-read of AI–AOP application studies

Fixed on 2026-11-22 before any paper in this pass was read (in
. Readers do not change a
definition after seeing data; a case that fits no value is coded `other` or `ambiguous`
with a note. The record describes these sources only; no count from it is a prevalence
estimate for the field.

## What is read

Every reader reads the whole main text and every supplementary file listed for the paper,
slice by slice with the paper-reading skill (one slice per tool call, no skipped slices),
and opens a figure image whenever the evidence for a field may sit in a curve, a bar, or a
table rendered as an image. A field is coded `not_found` only after the full main text and
all listed SI files were read; the record then says "not found in the main text or the
listed SI". Model-generated parser descriptions are never evidence.

## Status and evidence for every field

Each field carries `status` (one of `reported`, `not_found`, `ambiguous`, `not_applicable`),
`value` (from the allowed values below; a list where "multi" is stated), `detail` (short
free text: names, numbers with units, conditions), and `evidence` (a list of
`{"file": "main" | "si1" | "si2" ..., "locator": "[pN.K]", "quote": "..."}`). Every
`reported` or `ambiguous` field has at least one evidence item. A quote is copied exactly
from the slice text of that block (MinerU LaTeX kept as printed), at most 50 words; a
shorter exact fragment is better than a paraphrase. Evidence seen only in a figure image is
marked `"figure_read": true` with the image path, and its numbers are estimates.

`ambiguous` means the paper gives more than one definition or condition and they cannot be
reconciled from the text; say what conflicts in `detail`.

## Fields

### A. Study and system

- **A1 study_design** (multi): `own_experiment_model` (the authors ran the experiments that
  form the modelling data), `literature_compiled_model` (training data compiled from
  published papers or databases), `mixed_data_model`, `operational_data_model` (plant or
  pilot monitoring data), `design_and_synthesis` (a model proposes materials or catalysts
  that are then made and tested), `text_mining_or_llm` (language-model extraction, agents,
  or text mining over literature), `meta_analysis`, `other`.
- **A2 model_proposed_material_made**: `yes` (a material or catalyst proposed by the
  model was synthesized and tested in the paper), `no`, `not_applicable`.
- **A3 aop_family** (multi): `fenton_like` (homogeneous or heterogeneous Fenton and
  Fenton-like, without light), `photo_fenton`, `persulfate` (PMS or PDS; give the
  activation in detail), `ozone`, `uv_oxidant` (UV/H₂O₂, UV/chlorine), `photocatalysis`,
  `electrochemical`, `sonochemical`, `cavitation`, `plasma`, `other`.
- **A4 target**: names in `detail`; `value` (multi): `dye`, `pharmaceutical_or_pcp`,
  `phenolic`, `pesticide`, `pfas`, `other_micropollutant`, `bulk_wastewater` (COD, TOC,
  or other lumped measures of a real effluent), `multiple_heterogeneous` (many compounds,
  as in compiled data).
- **A5 catalyst_or_electrode**: name(s) in `detail`; `value`: `named_material`,
  `homogeneous_no_catalyst`, `many_materials` (compiled data), `not_found`.
- **A6 water_matrix** (multi): `synthetic_or_pure` (deionized, distilled, ultrapure, or
  tap water with the target added), `spiked_real_water` (target added to a natural or
  real water), `real_wastewater` (an actual effluent with its own constituents),
  `compiled_mixed` (from literature; matrices vary).
- **A7 scale**: `bench`, `pilot` (stated pilot or semi-pilot), `full_scale`,
  `not_applicable` (compiled data, text mining).

### B. Data and model

- **B1 data_basis**: `own_experiments`, `literature_compiled`, `mixed`, `simulated`,
  `plant_operation`.
- **B2 n_records**: the number of data points or samples used for modelling, as printed
  (`detail` gives the number and what a record is); for compiled data also the number of
  source papers if printed. `value`: the integer, or `null` if not found.
- **B3 model_family** (multi): `rsm_polynomial`, `ann_mlp`, `tree_ensemble` (random
  forest, gradient boosting, XGBoost, LightGBM, CatBoost), `kernel_or_gp` (SVR, GPR,
  kernel ridge), `linear_or_regularized`, `deep_network` (CNN, GNN, RNN, transformer
  other than a language model), `llm_or_agent`, `reinforcement_learning`, `optimizer`
  (GA, PSO, Bayesian optimization, desirability), `kinetic_hybrid` (a mechanistic or
  kinetic model combined with machine learning), `other`.
- **B4 model_task** (multi): `predict`, `optimize_conditions`, `design_or_screen`,
  `control`, `interpret`, `extract_or_generate_data`.

### C. Endpoints

- **C1 modeled_endpoint** (multi; the dependent variable(s) the model predicts or
  optimizes): `parent_removal` (concentration or removal percent of the named compound),
  `decolorization` (colour or absorbance at the dye band), `rate_constant`,
  `toc_doc_mineralization`, `cod`, `other_bulk` (BOD, UV254, total phenols, and so on),
  `energy_or_cost`, `toxicity`, `product_or_pathway`, `material_property`, `other`.
  `detail` states how the endpoint is computed if the paper prints the equation.
- **C2 headline_removal**: the removal percentage the paper presents as its main result
  (abstract or conclusion first): value, endpoint it refers to, and time.
- **C3 rate_constant**: an apparent rate constant reported from the paper's own
  experiments: value and unit.
- **C4 mineralization_measured**: TOC, DOC, or COD measured in the paper's own
  experiments. `value` (multi): `toc_doc`, `cod`; `detail` gives the numbers, times, and
  whether the measurement is on `same_solution` as the parent or modelled endpoint,
  `different_conditions`, `different_matrix`, or `unclear`.
- **C5 products_measured**: `measured` (transformation products identified with LC-MS,
  GC-MS, IC, or similar), `predicted_only` (in silico only), `not_found`.
- **C6 toxicity**: `measured_bioassay`, `predicted_in_silico` (ECOSAR, T.E.S.T., or
  similar), `not_found`.

### D. Validation

- **D1 validation_scheme** (multi): `random_split` (train/test or train/validation/test
  drawn at random or not stated as grouped), `k_fold_cv`, `grouped_split` (whole
  publications, pollutants, catalysts, sites, or periods held out; name the group in
  `detail`), `external_dataset` (independent data not used in training, from another
  source), `none_found`. If the paper says it split the data but not how, code
  `random_split` with status `ambiguous` and say so.
- **D2 test_metric**: the primary held-out score as printed (R², RMSE, accuracy...),
  which split it belongs to, and the training score if printed. `value`: the held-out R²
  as a number if one is printed, else `null`.
- **D3 wet_check** (multi): `confirmation_at_optimum` (an experiment at the
  model-selected optimum in the same system), `new_conditions_prospective` (new
  experiments at conditions not used in training, run to test predictions),
  `new_material_tested` (a model-proposed material synthesized and tested),
  `real_water_challenge` (model-selected conditions or materials tested in a real water),
  `other_lab_or_scale` (data from another laboratory or a larger scale used to test the
  model), `none_found`.
- **D4 preprocessing_before_split**: `stated_before_split` (scaling, imputation, or
  feature selection on the whole data before splitting), `stated_within_training`,
  `not_stated`, `not_applicable`.

### E. Mechanism and practical evidence

- **E1 wet_mechanism_evidence** (multi): `quenching`, `chemical_probe`, `epr`,
  `spectroscopy` (XPS, FTIR, Raman, in situ spectroscopy used for mechanism),
  `electrochemical_analysis`, `dft_or_computation`, `none_found`.
- **E2 model_attribution** (multi): `shap`, `feature_importance`,
  `sensitivity_or_anova` (including RSM ANOVA and Garson-type weights),
  `partial_dependence`, `none_found`.
- **E3 attribution_used_as_mechanism**: `yes` (the text states that the model
  attribution reveals, identifies, or confirms a reaction mechanism or reactive species),
  `no`, `not_applicable` (no attribution).
- **E4 reuse_or_leaching** (multi): `reuse_cycles`, `metal_leaching`, `none_found`,
  `not_applicable` (homogeneous process or no solid catalyst).

### F. Claims and reporting

- **F1 claim_level** (multi; what the paper says its result can be used for, from the
  abstract and conclusions): `screening_candidates`, `optimizing_conditions`,
  `predicting_treatment_performance`, `process_control_or_operation`,
  `mechanism_insight`, `design_guidance`.
- **F2 data_availability**: `public_repository`, `full_dataset_in_paper_or_si`,
  `on_request`, `not_found`.
- **F3 code_availability**: `public_repository`, `on_request`, `not_found`.

## Checks on the manuscript

Each reader also receives the sentences of the 2026-11-22 draft that cite the paper. For
each sentence: `verdict` (`supported`, `partly_supported`, `not_supported`,
`cannot_locate`), the part of the sentence that concerns this paper, every number in it
that concerns this paper with its source locator, evidence quotes, and for anything not
fully supported a corrected wording limited to what the paper reports. Statements that a
paper does not report something are checked against the full main text and listed SI.

## Derived sets (computed after coding, not coded directly)

- October field ledger (13 papers): A3 aop_type, A4 pollutant_name, A5
  catalyst_or_electrode, A6 water_matrix, B1 data_basis, B3 model_family, B4 model_task,
  C2 removal_percent, C3 apparent_rate_constant, D1 validation_scheme, D3
  external_or_experimental_validation, E1 reported_ros_or_mechanism; statuses map
  reported → reported, not_found → not_reported_in_checked_text, ambiguous → ambiguous,
  not_applicable → not_applicable.
- October diagnostic (20 papers): internal partition or cross-validation = D1 has
  `random_split`, `k_fold_cv`, or `grouped_split`; same-system experimental check = D3 has
  `confirmation_at_optimum` or `new_conditions_prospective`; new-condition, reserved-set,
  or added wet check = D3 has `new_conditions_prospective`, `new_material_tested`,
  `real_water_challenge`, or `other_lab_or_scale`.
