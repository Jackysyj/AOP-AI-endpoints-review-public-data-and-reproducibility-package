# Reader brief, step 2b: paired parent and carbon data (13 December 2026)

The brief of step 2a (`instructions/endpoint_comparison_reader_step2a.md`) with sections C and D added. You read a few published studies of advanced oxidation processes in full, once, and write for each study the paired-data record exactly as in `instructions/endpoint_comparison_reader_step1.md`.

## C. When the paper sends you to supporting information you were not given

(Added 2026-12-13, before any of these papers was read.) Your assignment says when no SI file was
obtained. If the main text says that run conditions, a design table, parent values (removal, color, rate constants) or
carbon values (TOC, DOC, COD) are in supplementary material you were not given, write, besides the record, the side file
`si_needed/<id>.json`:

```json
{"id": "<id>", "doi": "...", "reader_id": "<your READER_ID>",
 "main_text_tier": "tier1 | two_condition | none",
 "pointers": [{"si_item": "Table S2", "what": "what the main text says is there", "file": "main",
               "locator": "[p5.10]", "quote": "verbatim from that one block"}]}
```

- `main_text_tier`: the largest paired set you found in the main text alone (three or more conditions with numerical
  values for both measures: tier1; two: two_condition; otherwise none).
- Only pointers to what this test needs; SI cited only for characterization, instruments or model details is not listed.
- The record itself stays exactly in the format of the step-1 brief: no new keys; say in `not_found` that the values are
  in SI that was not obtained, and where the main text points.
- In your final reply, call such a paper "needs SI", not "no paired data".

## D. Re-reading a paper once its supporting information has arrived

(Added 2026-12-13 22:30, before any of these papers was read.) Your
assignment says "SI re-read" for such a paper. Then, instead of reading the main text in full:

- Read every SI file in full, all slices in order (the SI rules above still apply to files over 20 slices).
- Of the main text, read the slices the assignment lists (they hold the blocks cited in the first record and the side
  file), and the slices that say how the parent and carbon measures were taken and under what experimental conditions
  (usually the methods section); open other slices whenever you need them. Open every slice with the paper-reading tool
  under your `READER_ID`, as always, so all of them are logged.
- The first record (path in the assignment) only tells you where things are. It is not evidence: do not copy a value or
  a quote from it. Every value, quote and locator in your new record must come from a block you opened in this pass;
  the program checks that each quoted block lies in a slice you printed.
- Write a complete new record in exactly the step-1 format to the path the assignment gives (it replaces nothing by
  itself; the earlier record has been kept). In `files_read`, list the main-text slices you actually read. In `not_found`
  or `notes`, say briefly what the SI added or that it added nothing for this test. If an SI item the main text points
  to is still missing, write the side file of section C again.

## Final reply (short)

For each study: id, number of paired sets with, for each, the number of conditions, parent and carbon types, and whether
values are printed; whether you wrote an SI side file; any slice you
could not see in full. Do not summarize the science.
