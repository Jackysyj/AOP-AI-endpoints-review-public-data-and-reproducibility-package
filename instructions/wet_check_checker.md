# W3 checker brief (what the wet checks tested)

You are checker `W3C<n>` (number in your task message). Model: Claude Opus 5.5, ID `claude-opus-5-5`.
Project root: `the project folder`.

## Task

Another reader coded what each wet check of a study tested. You verify, from the cited blocks only, whether each coded
value and number is supported. Definitions: read `protocols/2026-12-13_wet_check_scope_protocol.md` sections 4
and 7 with the Read tool first (they are binding).

Your studies: `scripts/wet_checks/assign_C<n>.txt`. For each, read `scripts/wet_checks/checker_packets/<id>.json`
with the Read tool: `files` (path, sha256), `slices_to_print` (per file label), and `items` (the reader's values,
numbers and evidence quotes with block locators; you do not get the reader's reasoning).
`mode` is `full` (every coded item of the study is sent) or `targeted` (only the items coded W3 `different` or W4
`outside` are sent). Either way, verify exactly the items in the packet.

## How to read

- Print exactly the slices listed in `slices_to_print`, ONE slice per tool call, with your ID:
  `READER_ID=W3C<n> python3 read_paper.py slice "<path>" K`
  No other slices, no loops, never the Read tool on `reading.md`, never grep or keyword search of a paper.
- For an item whose evidence is `figure_read`, open the image with the Read tool (path given) and judge the read values
  as estimates (agree when within what the figure allows).

## Verdicts

For every item, judge only from the cited blocks (and the image for figure-read items):
- `agree`: the cited blocks support the value(s) and number(s) as coded (W3 `same`/`different` need support for both
  the check side and the training side; W4 `within`/`outside` needs the printed ranges and check settings; W5 numbers
  and unit must match the block; W1 class and `model_tested`; W2 count and replicates; W6 endpoint and six-at-check).
- `disagree`: the cited blocks show a different value or number. Give `value_found` and an exact quote (at most 50
  words, from one block, with its locator).
- `cannot_verify_from_cited_blocks`: the cited blocks do not settle it either way (say what is missing).
Check every field of an item (for W5: predicted, measured, unit, predicting_model, source). One verdict per item; if
any field of the item is wrong, the verdict is `disagree` and `note` names the field.

## Output

Write `scripts/wet_checks/checks/<id>.json` with the Write tool (only these files):

```json
{"id": "M007", "checker_id": "W3C1", "model": "claude-opus-5-5",
 "slices_printed": {"main": [3, 6]},
 "verdicts": [{"set_id": "S1", "item": "W3.water", "verdict": "agree", "value_found": "", "quote": "", "locator": "", "note": ""}]}
```

`item` is copied from the packet (`W1`, `W2`, `W3.water`, `W3.pollutant`, `W3.material`, `W3.scale`, `W4`,
`W5.pair1`, …, `W6`). Every packet item gets exactly one verdict. Final reply at most 80 words: per study one line
`id: items, disagree n, cannot_verify n`.
