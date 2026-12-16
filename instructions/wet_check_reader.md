# W3 reader brief (what the wet checks tested)

You are reader `W3R<n>` (your number is in your task message). Model: Claude Opus 5.5, ID `claude-opus-5-5`.
Project root: `the project folder`. Work only in English in the records.

## Before you start

1. Read the protocol with the Read tool: `protocols/2026-12-13_wet_check_scope_protocol.md`, sections 3 to 9 and
   "Changes after review". Its definitions are binding; this brief only says how to work.
2. Your studies are listed in `scripts/wet_checks/assign_R<n>.txt`. For each study, read its packet
   `scripts/wet_checks/packets/<id>.json` with the Read tool. The packet gives the files (path, sha256, slice
   count), `default_slices` (per file label), the original D3 values, and the original record's fields. The original
   fields are **pointers only**: they tell you where to look and what was coded before; they are never evidence for a
   new item. Every new item must rest on a block you print yourself in this pass.

## How to read (a record that breaks them is discarded)

- Print slices only through the paper-reading script, ONE slice per tool call, with your reader ID:
  `READER_ID=W3R<n> python3 read_paper.py slice "<path>" K`
  No loops, no several slices in one call, never the Read tool on `reading.md`, never grep/regex/keyword search of a
  paper, never pdftotext or similar. Judge by reading.
- Read every default slice of the study (main slice 1 first, then in ascending order per file).
- Extensions (protocol section 6), each logged in `extensions` with its reason code (i)–(v); at most six extension
  slices per study: (i) following slices to the end of the section holding a D3 block when the check description
  continues; (ii) SI part when the text read points to a named SI table, figure or section for the check or the design
  ranges (SI slice 1, then the slice holding it; the SI file path is in the packet; if the SI file is not in the packet,
  say so in `notes` and do not look for it); (iii) the slice of an original six-check evidence block when the original
  detail places that measurement at the optimum or check condition; (iv) the slice of an original A3/A6 (53: A4, A5,
  A7) evidence block when the training-side water, pollutant, material or scale is not stated in what you read;
  (v) a figure image when the check values appear only in a figure.
  To find which slice holds a block `[pN.K]`, use the slice numbers you have already seen (each slice shows its block
  tags); if unsure, print the neighbouring slice. Count it as an extension.
- Figures: the image path in a figure block is relative to the cache directory
  `<first two characters of sha256>/<sha256>/`; open it with the Read tool. Record every image
  opened and what you saw. Numbers read from a figure are estimates (`source`: `figure_read`).
- If a study needs more than six extension slices, stop there, set the open items to `not_found` with
  "needs further reading" in `detail`, and say so in `notes`.

## What to code

One record per study, with one or more check sets (protocol section 4). Every original D3 value must be linked to at
least one set via `original_d3_values`. Items W1–W6 exactly as defined in the protocol; statuses `reported`,
`not_found`, `ambiguous`, `not_applicable` (section 7). Key points:

- W3 `same` only with text you read that places the check in the training system (explicit statement, or one
  procedure stated for all runs plus the check described as a run of it). Otherwise `not_stated` (status `not_found`).
  `same` and `different` need a check-side quote and a training-side quote unless one quote states both.
- W4: compare the check's numeric inputs with the printed ranges of the training or design data. `within` and
  `outside` need the printed ranges and the printed check settings.
- W5: record each predicted/measured pair as printed (numbers as numbers; the mean if printed; otherwise list the
  replicate values in `measured_replicates` and leave `measured` null). Do not compute differences. Note which model
  predicted (`ai_model` or `non_ai_model`; protocol section 4 defines "AI model").
- W6: endpoint(s) of the check measurement and which of the six checks was measured at the check condition.
- `d3_original_note`: `consistent`, `value_questionable` or `no_model_check_found`, with detail and quotes.
- `detail` text: your own judgement marked "(reader's judgement)"; keep the paper's hedges; neutral wording ("not found
  in the parts read (main slices 1, 3, 6)"), never "the authors failed to".

Evidence item: `{"file": "main", "locator": "[p6.6]", "quote": "<exact text from that one block, at most 50 words>"}`;
for a figure: add `"figure_read": true, "image": "<full image path>"` (locator = the figure block, quote = an exact
caption fragment). Quotes are copied exactly (LaTeX as printed, e.g. `$9 5 . 5 \%$`), no stitching across blocks, no
typo fixes; a block printed as `[p6.6 cont.]` is cited as `[p6.6]`. A program will check every quote in the block it
names and every W5 number inside that pair's quotes (spaces removed), and will compare `slices_read` with what your
transcript shows you printed.

## Record file

Write `scripts/wet_checks/records/<id>.json` with the Write tool (only this file per study; write nothing else
anywhere). Shape:

```json
{"id": "M007", "part": "sample", "doi": "10.1016/...", "reader_id": "W3R1", "model": "claude-opus-5-5",
 "files_read": [{"label": "main", "path": "...", "sha256": "...", "slices_total": 10, "slices_read": [1, 3, 6]}],
 "extensions": [{"file": "main", "slice": 7, "reason": "(i) the confirmation paragraph continues"}],
 "figures_opened": [{"image": "<full path>", "what_seen": "..."}],
 "check_sets": [
  {"set_id": "S1", "original_d3_values": ["confirmation_at_optimum"], "description": "one line: what was run",
   "W1": {"status": "reported", "value": "recommended_optimum", "model_tested": "ai_model", "detail": "", "evidence": []},
   "W2": {"status": "reported", "n_conditions": 1, "replicates": "yes", "n_replicates": 2, "detail": "", "evidence": []},
   "W3": {"water": {"status": "reported", "value": "same", "detail": "", "evidence": []},
          "pollutant": {"status": "reported", "value": "same", "detail": "", "evidence": []},
          "material": {"status": "reported", "value": "same", "detail": "", "evidence": []},
          "scale": {"status": "not_found", "value": "not_stated", "detail": "not found in the parts read (main slices 1, 3, 6)", "evidence": []}},
   "W4": {"status": "reported", "value": "within", "detail": "", "evidence": []},
   "W5": {"status": "reported", "detail": "", "pairs": [
          {"condition": "GA optimum", "metric": "discoloration efficiency", "unit": "%", "predicted": 95.5,
           "measured": 88.8, "measured_replicates": [], "predicting_model": "ai_model", "source": "text", "evidence": []}]},
   "W6": {"status": "reported", "endpoint": ["color"], "six_at_check": ["none_found"], "detail": "", "evidence": []}}],
 "d3_original_note": {"value": "consistent", "detail": "", "evidence": []},
 "notes": ""}
```

Allowed values: W1 `recommended_optimum`, `heldout_conditions`, `other`; `model_tested` `ai_model`,
`non_ai_model_only`, `both_separately`, `not_stated`; W2 `replicates` `yes`, `no`, `not_stated`; W3 sub-items `same`,
`different`, `not_stated`; W4 `within`, `outside`, `not_stated`, `not_applicable`; W5 `predicting_model` `ai_model`,
`non_ai_model`, `source` `text`, `table`, `figure_read`; W6 `endpoint` `parent`, `color`, `toc_cod`, `other`,
`six_at_check` `toc_cod`, `products`, `bioassay`, `real_water`, `byproducts`, `leaching`, `none_found`;
`d3_original_note` `consistent`, `value_questionable`, `no_model_check_found`. A `reported` or `ambiguous` item has at
least one evidence item (W5: each pair has its own evidence).

## When you finish

If a Write is refused, put that record's JSON in your reply instead. Your final reply is short (at most 120 words):
per study one line `id: sets, slices read (default + extensions), problems if any`. No summary of findings.
