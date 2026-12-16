# Reader brief: headline result and initial target concentration (w2, 2026-12-13; sample version)

This is the calibration brief with three sentences added after calibration (protocol 12.3 and 12.4); they are marked
"(added after calibration)". No definition was changed.

You code TWO fields for each study in your group, from a few chosen parts of each paper. The rules below were fixed
before any paper was read; do not change a definition after seeing a paper. A case that fits no value is coded with
`other`, `not_found` or `ambiguous` and a note. `not_found`, `ambiguous` and `not_applicable` are valid results: never
guess to fill a field.

## 0. Your group and where to write

- Your reader id `RID` and your list of studies are given in your task message. The list (ids, DOIs, files with path,
  label, slice count) is in the assignments file named there, under your RID.
- Write one JSON record per study to the records folder named in your task message, file `<id>.json`. Write each record
  as soon as you finish that study.
- A file marked `do_not_open` must not be printed (printing it would rebuild a shared cache). If you need it, write in
  the record that this SI was not read for that reason, and code from the parts you read.

## 1. How to read (a record that breaks them is discarded)

1. Read paper text ONLY with the paper-reading tool, one slice per tool call, always with your reader id:
   `READER_ID=<RID> python3 read_paper.py slice "<FILE>" K`
   No loops, no `slice FILE K L`, no several slices in one call. Never use pdftotext, PyPDF, textutil, python-docx,
   cat, grep, rg, sed or the Read tool on a paper, a `reading.md` or anything in `paper-reading`.
2. To choose slices, first print the heading map of the main file (headings only; it is NOT evidence):
   `python3 scripts/headline_removal/slicemap.py "<FILE>"`
3. Then read, in this order, only:
   - slice 1 (title, abstract);
   - the slice(s) with the Conclusions;
   - the slice(s) of the experimental section that give the initial concentration of the target and the water used;
   - the results slice where the abstract's (or conclusions') removal number is reported, and, when the abstract number is
     a model-predicted optimum, the slice reporting the confirmation experiment at that optimum.
   Read an SI file only when a slice you read sends you there for the concentration, conditions or the confirmation run
   (for example "see Text S1"); print its heading map first and read only the slice(s) of that section.
   Limit: at most 6 slices of the main file and 2 slices of SI files per study. If something is still not found, stop
   and code `not_found` ("not found in the parts read: slices ...").
4. Judge content by reading. Do not search the text by keywords or regular expressions.
5. Figures: open a figure image (Read tool on `<first 2 characters of sha256>/<sha256>/` plus the
   `image:` path printed in the slice) only when the
   headline value or the concentration is given only in a figure. Mark such values `"figure_read": true`; they are
   estimates. List every image opened in `figures_opened`.
6. Quotes: copied exactly from ONE printed block (MinerU LaTeX exactly as printed, e.g. `$95 \%$`), at most 50 words,
   with the file label (`main`, `si1`, ...) and the block tag `[pN.K]`. Do not stitch blocks, do not fix typos, do not
   paraphrase. A shorter exact fragment is better than a long one. Use `...` only to skip words inside one block.
7. Your own judgments are marked "(reader judgment)" in `detail` or `notes`, apart from what the paper says. Keep the
   paper's qualifiers (about, nearly, up to, may). Neutral wording only.
8. (added after calibration) Keep records short: `detail` and `notes` hold only what the judgement needs (one or two
   sentences); do not restate the quotes.

## 2. Field HR: headline result

Definition (copied from the coding scheme): **the removal percentage the paper presents as its main result (abstract or
conclusion first): value, endpoint it refers to, and time.** You also record what kind of measure the main result is,
the conditions and time, and the water in which it was obtained.

- `source`: take the removal percentage(s) from the **abstract**; only if the abstract gives no removal percentage, from
  the **Conclusions**; if neither gives one, `none`. Highlights do not count.
- `metric` (one value for the study): `parent` (concentration or removal percent of the named target compound),
  `lumped_parent_class` (a lumped class of the target such as total phenols), `color` (colour or absorbance at the dye
  band), `toc_cod` (TOC, DOC, COD, or a "removal" computed from TOC), `rate_constant` (the main result is a rate constant
  and no removal percentage is given), `model_score` (R², accuracy, error and no removal percentage), `cost_or_energy`,
  `compiled_or_simulated` (no own experiments; results are on compiled or simulated data), `other` (say what), `none`.
  If the abstract (or conclusions) gives both a removal of the target or colour AND a TOC/DOC/COD removal, the metric is
  the target or colour removal, and the TOC/DOC/COD value goes to `also_printed`.
- `values`: every removal percentage of the target or colour (or, if there is none, of TOC/DOC/COD) given in that place
  (abstract, or conclusions), one entry each:
  - `target`, `system` (catalyst or process, as printed), `printed` (exactly as printed, e.g. ">95%", "85–100%"),
  - `form`: `exact`, `greater_than` (">x", "more than x"), `about` ("about", "nearly", "almost", "~x"), `up_to`
    ("up to x", "as high as x"), `range` ("x–y%"), `remaining` ("x% remained"), `complete_words` ("complete
    removal", "completely degraded", no number given);
  - `number` (for `range` the lower end; for `complete_words` leave null), `number_high` (upper end of a range, else null),
  - `range_scope` (only for `range`): `across` (the range spans several targets, catalysts or conditions, e.g. "ten
    drugs were removed by 85–100%"), `within` (one target, system and condition, e.g. replicate runs), `unclear`
    (cannot tell; then the study's HR status is `ambiguous` and `detail` says so);
  - `basis`: `measured`, `predicted` (a model's predicted value), `unclear`;
  - `metric` of this entry (`parent`, `lumped_parent_class`, `color`, `toc_cod`);
  - `time` (as printed, e.g. "60 min"; from the same place, else from the results or experimental slice you read; else
    "not stated in the parts read"), `conditions` (dose, catalyst loading, pH etc. as printed, short);
  - `water`: `synthetic_or_pure` (deionized, distilled, ultrapure, or tap water with the target added),
    `spiked_real_water` (target added to a natural or real water), `real_wastewater` (an actual effluent with its own
    constituents), `not_stated` (not said in the parts read);
    (added after calibration) when you code a water other than `not_stated`, add a quote of the sentence that states
    the water to the entry's `evidence`;
  - `figure_read` (true/false), `evidence` (at least one quote).
  When the abstract's number is a model-predicted optimum and the results slice you read prints the measured value of
  the confirmation experiment at that optimum, add that measured value as a separate entry (same target and system,
  `basis: measured`, with its quote).
  (added after calibration) A measured value and a predicted value at the same condition get the SAME `system` text,
  character for character: do not add "RSM model", "ANN", "experiment at optimum" or similar to `system`; put such
  words in `conditions`.
- `also_printed`: other removal values printed in the same place but not part of the headline (e.g. a TOC removal next
  to the parent removal): `metric`, `target`, `printed`, `form`, `number`, `number_high`, `evidence`.
- Do NOT pick the "highest" or convert anything yourself: list what is printed; the rule is applied by a program.

Status of HR:
- `reported`: the abstract or the conclusions give a removal percentage for the study's own process (any metric).
- `not_found`: neither gives a removal percentage. Fill `metric` with what the abstract presents as the main result
  (rate constant, model score, cost...) and give one quote showing it (unless `none`).
- `ambiguous`: the parts read contradict each other in a way the rule cannot settle: the same removal attributed to
  different systems or conditions in different places, two different values for the same target, system and condition
  (a measured versus predicted pair is NOT a contradiction), or a range whose scope is unclear. `detail` says where the
  contradiction is; give evidence for both sides.
- `not_applicable`: no own experiments (compiled data, simulation, text mining); `metric: compiled_or_simulated`.

## 3. Field CONC: initial concentration of the target

Definition: the initial concentration of the headline target at the headline condition, as printed with units.

- Target: the target of the headline entry. If there are several targets in `values`, record the concentration of each
  in `entries` (one per target). If HR is not `reported`, or the metric is `toc_cod`, use the first treated target
  named in the abstract.
- Condition: the value at the headline condition (the model optimum or the condition the abstract names). If the parts
  read give only one standard or baseline concentration, record it with `basis: baseline`. If they give only a design
  range and no value at the headline condition, record the range with `basis: range`.
- Each entry: `target`, `printed` (as printed), `number`, `number_high` (for a range), `unit` (`mg_L`, `ug_L`, `ng_L`,
  `g_L`, `ppm`, `ppb`, `M`, `mM`, `uM`, `nM`, `other` with the unit in `detail`), for molar units `molar_mass` and
  `mw_source` (`printed` if the paper prints the molar mass, then quote it; otherwise `formula` and give `formula`, the
  molecular formula of the compound as used, e.g. the salt of a dye), `basis` (`headline_condition`, `baseline`,
  `range`), `lumped` (true for a lumped class such as total phenols), `figure_read`, `evidence`.
- `not_single_compound: true` when the treated object is a real effluent or a mixture described only by a bulk measure
  (COD, TOC, BOD, colour units, absorbance) with no compound concentration printed; then record the printed bulk value in
  `detail` with a quote, and leave `entries` empty.

Status of CONC: `reported` (a concentration is printed, or `not_single_compound` applies); `not_found` (not in the parts
read, including an SI section the text sent you to); `ambiguous` (two different concentrations for the same condition;
say where); `not_applicable` (no own experiments).

## 4. Record format (one file per study; the values below are a made-up example of the format)

```json
{"id": "<id>", "doi": "<doi>", "reader_id": "<RID>", "model": "claude-opus-5-5",
 "files_read": [{"label": "main", "path": "<path>", "sha256": "<sha256 from the assignment>", "slices_total": 14,
                 "slices_read": [1, 3, 9, 13]}],
 "si_not_read": [], "figures_opened": [{"image": "<full path>", "what_seen": "..."}],
 "fields": {
  "HR": {"status": "reported", "source": "abstract", "metric": "parent",
         "values": [{"target": "sulfamethoxazole", "system": "CoFe2O4/PMS", "printed": "98.6%", "form": "exact",
                     "number": 98.6, "number_high": null, "basis": "predicted", "metric": "parent", "time": "30 min",
                     "conditions": "PMS 0.5 mM, catalyst 0.2 g/L, pH 7", "water": "synthetic_or_pure",
                     "figure_read": false,
                     "evidence": [{"file": "main", "locator": "[p1.5]", "quote": "..."}]}],
         "also_printed": [], "detail": "", "evidence": []},
  "CONC": {"status": "reported", "not_single_compound": false,
           "entries": [{"target": "sulfamethoxazole", "printed": "10 mg/L", "number": 10, "number_high": null,
                        "unit": "mg_L", "molar_mass": null, "mw_source": null, "formula": null,
                        "basis": "headline_condition", "lumped": false, "figure_read": false,
                        "evidence": [{"file": "main", "locator": "[p3.2]", "quote": "..."}]}],
           "detail": "", "evidence": []}},
 "notes": ""}
```

- `slices_read`: every slice you printed for that file, and only those. Every quote must come from a slice listed there.
- Every `values` entry, every CONC entry, and every `ambiguous` field has at least one evidence item. Each number you
  enter (`number`, `number_high`, `molar_mass`) must appear in one of its quotes, unless `figure_read` is true.
- Field-level `evidence` is for `not_found` (what the main result is instead), `ambiguous` and `not_single_compound`.

## 5. When you finish

Reply with: the ids you wrote; for each study, one line with HR status, metric, CONC status; any file you could not read
(missing text, `do_not_open` needed) and any problem. Keep the reply short; the records are what counts.
