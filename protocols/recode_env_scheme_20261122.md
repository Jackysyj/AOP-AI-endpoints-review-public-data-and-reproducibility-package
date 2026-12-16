# Coding scheme, round 2: environmental outcome fields (2026-11-22)

Fixed on 2026-11-22 before any paper was read for this round (in
. It extends the round-1
scheme (`protocols/recode_coding_scheme_20261122.md`) for the same 53 AI studies of AOPs.
Status, value, detail, and evidence work exactly as in round 1: every `reported` or `ambiguous`
field has at least one evidence item `{file, locator, quote}` copied verbatim from one block;
`not_found` only after the full main text and every listed SI file were read. Readers do not
change a definition after seeing data; a case that fits no value is `other` or `ambiguous` with
a note. These fields describe what each paper reports; they do not judge the paper.

## Fields

- **H1 byproducts_measured** (multi): `halogenated_organic` (THMs, HAAs, AOX or TOX, other
  halogenated organics), `bromate`, `chlorate_or_perchlorate`, `nitrogenous` (nitrosamines,
  nitro or nitroso products, nitrate or nitrite formed from the target), `other`, `none_found`.
  `detail`: species, values with units, and the water in which they were measured. A by-product
  only predicted or discussed is not measured; record it in `detail` with status `not_found`.
- **H2 halides_in_test_water** (multi): `chloride`, `bromide`, `iodide`, `none_reported`.
  Whether any water in which the AOP was run contained the halide, added or native (state which
  and the concentration in `detail`).
- **H3 residual_oxidant**: `measured` (residual H₂O₂, PMS, PDS, ozone, or chlorine determined),
  `quenched_before_analysis` (a quencher was added to samples before analysis; name it),
  `both`, `not_stated`. `detail`: for which analyses (parent, TOC, COD, toxicity).
- **H4 oxidant_dose**: the oxidant dose at the condition the paper presents as its optimum or
  main result, and the target concentration, both as printed with units (`detail`), so that a
  molar ratio can be computed later. `value`: `printed`, `range_only` (only the design range),
  `not_applicable` (no added oxidant, e.g., photocatalysis without oxidant, or ozone given only
  as a gas flow; say which), `not_found`.
- **H5 energy_or_cost_metric** (multi): `eeo` (electrical energy per order), `energy_per_volume`
  (kWh/m³), `energy_per_mass` (kWh/kg), `cost` (currency per volume or mass), `power_only`
  (lamp, ultrasound, or current settings without an energy metric), `none_found`. `detail`:
  values with units and the condition.
- **H6 leaching_vs_limit**: `compared_to_limit` (measured dissolved metal concentration compared
  with a named guideline or standard), `measured_no_limit`, `not_measured`, `not_applicable`
  (no solid catalyst or electrode material that could release metal). `detail`: metal,
  concentration and unit, conditions, and the limit and its source as printed.
- **H7 toxicity_detail** (multi): `bacteria` (e.g., Vibrio fischeri, E. coli growth or
  inhibition), `invertebrate` (e.g., Daphnia), `algae_or_plant` (including seed germination),
  `cell_or_in_vitro`, `in_silico` (ECOSAR, T.E.S.T., or similar), `none_found`. `detail`: the
  test, the samples tested (parent solution, treated effluent, time series), and whether the
  paper reports toxicity increasing at any time point.
- **H8 product_identification**: `quantified` (products quantified with standards),
  `confirmed_standards` (identity confirmed with authentic standards), `tentative_ms`
  (structures proposed from mass spectra), `predicted_only`, `none_found`. `detail`: number of
  products reported and the instrument.
- **H9 matrix_constituents_tested** (multi): `organic_matter` (humic or fulvic acid, natural
  organic matter), `carbonate`, `chloride`, `other_anions`, `real_matrix_compared` (the same
  process run in a real water and compared with pure water), `none_found`.
- **H10 toc_timing**: `same_time` (TOC or COD reported at the same time as the parent or color
  endpoint it is compared with), `longer_time` (only at a longer time), `shorter_time`,
  `unclear`, `not_applicable` (no TOC or COD). `detail`: both times.
- **H11 catalyst_recovery_and_waste** (multi): `recovery_reported` (magnetic separation,
  filtration, immobilization, or reuse after recovery), `waste_or_sludge_addressed` (sludge,
  spent catalyst, or residual iron discussed with data or a handling route), `none_found`,
  `not_applicable` (homogeneous process without a solid phase).
- **H12 environmental_claims** (multi; from the abstract and conclusions): `practical_application`
  (the result is said to be promising or suitable for real or practical water treatment),
  `environmentally_friendly` (green, sustainable, eco-friendly, or environmentally benign),
  `safe_or_detoxified` (treated water or products said to be safe, less toxic, or detoxified),
  `none_found`. Quote each claim.

## Derived (computed after coding)

- Environmental evidence per study: round-1 C4 (TOC or COD), C5 (products measured), C6
  (bioassay), real water (A6 or D3), plus H1 (any by-product measured) and H6 (leaching measured).
- Claim against evidence: H12 claims set against the evidence a claim of that kind needs
  (`safe_or_detoxified` against H7 bioassay and H8; `practical_application` against real water,
  H1, and H6; `environmentally_friendly` against H5 and H6).
