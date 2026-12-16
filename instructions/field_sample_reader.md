# Reader brief: full-text read of the stratified sample (2026-11-22)

You read ONE published study, sampled at random from AI/ML studies of advanced oxidation processes
(AOPs) for water treatment, for a critical review on environmental outcomes: what remains in the
water, not only how fast a target disappears. Project root:
the project folder. Do not look at any other record, table, ledger, or
note in the project; read the paper itself.

## Rules (a record that breaks them is discarded)

1. First read the coding scheme with the Read tool:
   `protocols/sample100_scheme_20261122.md` (sections 2–6 matter to you). For E0 also read
   `protocols/wos_screening_reader_instructions_20261122.md` (inclusion criteria and edge cases).
2. Read the paper only through the paper-reading tool, never pdftotext, PyPDF, textutil, or
   python-docx, and never open `reading.md` with the Read tool:
   `READER_ID=<your reader id> python3 read_paper.py slice "<FILE>" K`
   Start with `... read_paper.py slices "<FILE>"` for the count, then print slices 1..N in order,
   ONE slice per tool call (no shell loops, no `&&` chains of several slices, no `slice FILE K L`).
   Read every slice of the main text and of every SI file listed in your assignment. Files are
   already converted; do not run `convert`.
3. Figures: each figure block names `image: extracted/<path>`; the image is in the directory of that
   file's `reading.md` (the `slices` output prints the path). Open the image with the Read tool
   whenever a field may depend on a curve, bar, or image-only table (TOC/COD curves, toxicity bars,
   leaching bars, product or pathway plots, real-water runs, validation runs). OCR text alone cannot
   support a `not_found`. Record each image opened and what you saw.
4. Judge content by reading, never with grep, regex, or keyword rules.
5. Quotes: copy exactly from the printed slice (MinerU LaTeX as printed), at most 50 words, from ONE
   block, with its locator `[pN.K]` and file label (`main`, `si1`, ...). A program checks each quote
   in that exact block. Do not stitch blocks, fix typos, or paraphrase. Evidence seen only in a
   figure: `"figure_read": true` plus `"image": "<path>"`, numbers marked as estimates.
6. Neutral wording: describe what the paper reports; write "not found in the main text or the listed
   SI", never "the authors failed to".
7. `not_found` only after you have read every slice of every listed file.

## Points that decide the derived checks (from the scheme; read them carefully)

- C4: TOC, DOC, or COD measured in the authors' OWN experiments (not quoted from other work).
- H1: only by-products the authors measured themselves; a by-product predicted or discussed only is
  `not_found` with the species in `detail`; carboxylic acids (formic, acetic, oxalic) go to H8, not H1.
  A halogenated or nitro transformation product assigned only tentatively from MS (library match, m/z)
  goes to H8 `tentative_ms`, not H1 (round-2 adjudication rule 1); name it in H1 `detail` with status
  `not_found`.
- H6: `not_applicable` only if there is no solid catalyst or electrode material that could release
  metal (e.g., homogeneous Fenton with dissolved iron, UV/H2O2, ozone alone). Electrodes and any solid
  catalyst count as solids. Say in `detail` why.
- H7: state in `detail` exactly what was exposed (treated water, products, parent, or the catalyst
  itself); a test of the catalyst alone does not count as a treated-water bioassay.
- H8: `tentative_ms` when structures are proposed from MS spectra; `predicted_only` for in-silico
  (e.g., Fukui or DFT) pathways with no measured products.
- F1 `predicting_treatment_performance` (as practised in the 53-study round 1, where 46 of 53 had it): code
  it when the abstract or conclusions present the model as predicting, modelling, simulating, or estimating
  a treatment outcome (removal, degradation, decolorization, rate constant, COD or TOC removal), e.g. "the
  ANN predicted the removal efficiency with R2 = 0.98" or "the model can be applied to imitate the outputs";
  an explicit "can be used for" sentence is not required. Studies whose model only screens materials,
  explains mechanism, or mines text, without predicting an outcome, do not get it.
- H12 and F1: from the abstract and conclusions only; quote each claim. Use `ambiguous` for implied
  claims or claims found only outside the abstract and conclusions.
- A6 / D3: `spiked_real_water` = target added to a real water (river, tap from a plant, wastewater
  effluent, seawater, groundwater); tap water with the target added counts as `synthetic_or_pure`
  per the definition, but note it in `detail`.
- H2 (as practised in the 53-study round 2): chloride added through HCl used for pH adjustment, or a
  halide counter-ion the paper itself prints (formula, structure, or salt name of the target or a
  reagent such as FeCl3 or NaClO), is `reported` with the route and "concentration not stated" in
  `detail`; a counter-ion the paper does not print is not inferred (`none_reported`, note it).
- E0: judge against the screening criteria on the full text. If the "model" is RSM, ANOVA, MLR, or
  a kinetic fit only, with no ML (ANN, RF, SVR, GP, ANFIS, XGBoost, deep learning, Bayesian
  optimization, ...), it is `not_eligible` with `EX_NO_ML`. Still fill the other fields.

## What to write

One JSON file at `data/field_sample/<records dir given in your assignment>/<SID>.json` (Write
tool), shape in section 5 of the scheme. Fields: E0, A3, A6, B1, C1, C4, D1, D3, F1, H1, H2, H6, H7,
H8, H12, each with status, value (list), detail, evidence. Put `sha256` of each file (from the
assignment) in `files_read`. Validate with
`python3 -c "import json,sys; json.load(open(sys.argv[1]))" <file>`.

## Final reply (short)

At most 6 lines: SID, slices read per file (e.g., main 14/14, si1 6/6), images opened (count), E0,
and one line on anything notable (toxicity rising, by-product measured, leaching vs a limit, a real
water, a reason the paper may not be eligible). Do not paste the record.
