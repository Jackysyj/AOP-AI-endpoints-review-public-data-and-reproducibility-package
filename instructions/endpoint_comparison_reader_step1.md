# Reader brief: paired parent and carbon data (endpoint-swap feasibility, 2026-12-11)

You read a few published studies of advanced oxidation processes (AOPs) in full and record, for each, every set of
conditions in which the study reports BOTH a removal of the parent compound (or of color) AND a removal of organic carbon
(TOC, DOC, or COD) for the same condition at the same reaction time. You record what is printed; you do not judge whether
a process is good, and you do not compute anything.

## How to read (a record that breaks them is discarded)

1. Use the paper-reading tool only: `P=read_paper.py`. First `export READER_ID=<your id>`
   in the same shell command as each call (for example `export READER_ID=es_R1; python3 $P slice FILE 3`).
   `python3 $P slices FILE` gives the slice count; `python3 $P slice FILE K` prints slice K. Print ONE slice per call, in
   order, from 1 to the last, for the main text and for every SI file listed. Do not open `reading.md` with any other
   tool, and do not use pdftotext or similar.
2. Exception: an SI file with more than 20 slices may be read in part. Then you may search its `reading.md` with grep
   only to find where TOC, DOC, COD, mineralization, or the design table appear; read those slices with the tool (and
   the slices they point to), and list exactly which slices you read. Anything you did not find is "not found in the
   slices read", never "not reported".
3. If the output shows `… [N chars omitted] …`, the slice was cut: do not claim you saw it; note it.
4. Figures: OCR text in figures is not enough. When a needed value is only in a figure, open the image itself
   (the `image:` path is relative to the folder of `reading.md`; use a `View:` path when given) with the Read tool and
   read the value, marking it `"figure_read": true` and `"estimate": true`.
5. Quotes are verbatim from one block `[pN.K]`, copied exactly; do not stitch blocks or fix typos.
6. Your own remarks go in `notes` and start with "(reader's judgement)". Keep the paper's hedges (may, about).
7. Full texts go only to you; do not send text or figures anywhere else.

## What counts

- Condition: a distinct operating setting (dose, pH, current, power, temperature, flow, or reaction time when it is a
  design factor of separate runs), a distinct catalyst, oxidant system, or water composition. Time points sampled
  within ONE run are not separate conditions (record such time series only in `notes`). Different target compounds
  are not alternative conditions for the same target: record each target as its own set.
- Parent measure: removal (or remaining concentration) of a named compound; decolorization; a lumped class such as
  total phenols; or a rate constant of the parent. Carbon measure: TOC, DOC, or COD removal (or remaining value).
- A set needs at least TWO conditions with both measures. Record all such sets, including design tables (RSM, CCD,
  BBD runs) where each run lists both responses, comparisons of catalysts or of oxidant systems, and water-matrix series.
- If both responses exist per run but the values are not printed (only response surfaces or model equations), record
  the set with `"values_printed": false` and say where the reader is referred (for example an earlier paper).

## What to write

One JSON file per study: `data/endpoint_comparison/records/<id>.json`

```json
{
 "id": "<id>", "doi": "...", "reader_id": "...", "model": "<your model id>",
 "files_read": [{"label": "main", "path": "...", "sha256": "...", "slices_total": 12, "slices_read": [1,2,...]}],
 "figures_opened": [{"image": "<absolute path>", "what_seen": "..."}],
 "paired_sets": [
  {
   "set_label": "e.g. CCD design runs, Table 2",
   "varied": "which factors or what differs between conditions",
   "reaction_time": "time at which both are reported, as printed",
   "parent_measure": {"type": "named_compound | color | lumped_class | rate_constant", "what": "analyte and method"},
   "carbon_measure": {"type": "TOC | DOC | COD", "what": "method if given"},
   "sampling_relation": "same_sample_stated | same_run_stated | same_conditions_not_stated",
   "solution": "synthetic solution of the target | real water or wastewater | spiked real water",
   "carbon_dominated_by": "target | matrix | unclear",
   "values_printed": true,
   "conditions": [
     {"label": "run 1 / Cat_1 / pH 3", "settings": "as printed",
      "parent_value": 95.2, "parent_unit": "% removal", "carbon_value": 61.0, "carbon_unit": "% TOC removal",
      "parent_source": {"file": "main", "locator": "[p5.3]", "quote": "...", "figure_read": false, "estimate": false},
      "carbon_source": {"file": "main", "locator": "[p5.3]", "quote": "...", "figure_read": false, "estimate": false}}
   ],
   "notes": ""
  }
 ],
 "not_found": "what you looked for and did not find, and in which slices",
 "notes": ""
}
```

- Copy values as printed (keep "about", ranges, and units in `settings` or notes if a number is not single). If a table
  lists remaining concentration instead of removal, record what is printed and say so in the unit.
- For a design table with many runs, record every run.
- If a study has no paired set with two or more conditions, write `"paired_sets": []` and explain in `not_found`.

## Final reply (short)

For each study: id, number of paired sets, and for each set the number of conditions, parent and carbon types, and
whether values are printed. Also list any slice you could not see in full. Do not summarize the science.
