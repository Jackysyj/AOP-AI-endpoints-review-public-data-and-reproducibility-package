# Part B4: fifteen of the 124 records screened "uncertain"

The field estimate of the review comes from a stratified random sample of AI/ML studies of AOPs for water
treatment, each read in full and coded. 124 Web of Science records were left "uncertain" at screening; 15 of
them were drawn at random (protocol section B4) and are now read in full exactly as the field sample was.
You code each assigned study from its full text and every SI file in your assignment.

## Rules specific to this part (from the field sample's reader brief; read them carefully)

1. First read the coding scheme with the Read tool: `protocols/sample100_scheme_20261122.md` (sections
   2-6 matter to you). For E0 also read `protocols/wos_screening_reader_instructions_20261122.md`
   (inclusion criteria and edge cases). The definitions of the round-1 and round-2 fields are in
   `protocols/recode_coding_scheme_20261122.md` and `protocols/recode_env_scheme_20261122.md`
   (the scheme points to them; read the parts for the fields below).
2. Read every slice of the main text and of every SI file in your assignment.
3. Open figure images whenever a field may depend on a curve, bar, or image-only table (TOC/COD curves,
   toxicity bars, leaching bars, product or pathway plots, real-water runs, validation runs).
4. `not_found` only after you have read every slice of every listed file.

## Points that decide the derived checks (as in the field sample)

- C4: TOC, DOC, or COD measured in the authors' OWN experiments (not quoted from other work).
- H1: only by-products the authors measured themselves; a by-product predicted or discussed only is
  `not_found` with the species in `detail`; carboxylic acids (formic, acetic, oxalic) go to H8, not H1.
  A halogenated or nitro transformation product assigned only tentatively from MS (library match, m/z)
  goes to H8 `tentative_ms`, not H1; name it in H1 `detail` with status `not_found`.
- H6: `not_applicable` only if there is no solid catalyst or electrode material that could release metal
  (e.g., homogeneous Fenton with dissolved iron, UV/H2O2, ozone alone). Electrodes and any solid catalyst
  count as solids. Say in `detail` why.
- H7: state in `detail` exactly what was exposed (treated water, products, parent, or the catalyst itself);
  a test of the catalyst alone does not count as a treated-water bioassay.
- H8: `tentative_ms` when structures are proposed from MS spectra; `predicted_only` for in-silico (e.g.,
  Fukui or DFT) pathways with no measured products.
- F1 `predicting_treatment_performance`: code it when the abstract or conclusions present the model as
  predicting, modelling, simulating, or estimating a treatment outcome (removal, degradation, decolorization,
  rate constant, COD or TOC removal); an explicit "can be used for" sentence is not required. Studies whose
  model only screens materials, explains mechanism, or mines text, without predicting an outcome, do not get it.
- H12 and F1: from the abstract and conclusions only; quote each claim. Use `ambiguous` for implied claims
  or claims found only outside the abstract and conclusions.
- A6 / D3: `spiked_real_water` = target added to a real water (river, tap from a plant, wastewater effluent,
  seawater, groundwater); tap water with the target added counts as `synthetic_or_pure`, noted in `detail`.
- H2: chloride added through HCl for pH adjustment, or a halide counter-ion the paper itself prints
  (formula, structure, or salt name of the target or a reagent such as FeCl3 or NaClO), is `reported` with
  the route and "concentration not stated" in `detail`; a counter-ion the paper does not print is not
  inferred (`none_reported`, note it).
- E0: judge against the screening criteria on the full text. If the "model" is RSM, ANOVA, MLR, or a kinetic
  fit only, with no ML (ANN, RF, SVR, GP, ANFIS, XGBoost, deep learning, Bayesian optimization, ...), it is
  `not_eligible` with `EX_NO_ML`. Still fill the other fields.
- If the PDF carries a retraction notice or watermark, code the study as published anyway and say so in
  `notes` (the authors decided to keep a retracted record in the sample and flag it).

## Output: one JSON per study at `data/uncertain_records/b4_records/<SID>.json`

Shape as in section 5 of the scheme (sid, ut, doi, reader_id, model, text_version, files_read with sha256,
si_missing, figures_opened, fields, notes), plus `library_readings` (up to 8 items for the paper, main text
and SI together: the question the paper answers, core method and conditions, main results with numbers,
the authors' main conclusions and the limits they state). Fields in every record: E0, A3, A6, B1, C1, C4, D1,
D3, F1, H1, H2, H6, H7, H8, H12, each with status, value (list), detail, evidence.

Final reply: at most 4 lines per study: SID, slices read per file, images opened (count), E0, and one line on
anything notable (toxicity rising, a by-product measured, leaching vs a limit, a real water, a reason the
paper may not be eligible, a retraction notice).
