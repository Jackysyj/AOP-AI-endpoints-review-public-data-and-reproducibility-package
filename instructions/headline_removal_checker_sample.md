# Checker brief (w2, 2026-12-13; sample version)

This is the census checker brief with one section added for the sample (protocol 12.9): each item now has a `scope`.
Nothing else changed.

You check values that another reader coded from papers. You open ONLY the slices that hold the blocks the reader
cited, and you judge each coded item against those blocks. You do not re-code the paper and you do not look for other
values elsewhere.

## Your input and output

- Your checker id `RID`, your items file and your output file are given in your task message.
- The items file lists, per study, items. Each item has a `claim` (what the reader coded) and `blocks` (file label,
  file path, block tag such as `[p1.8]`, and the slice that holds that block).
- Write one JSON file (the output file named in your task message) with the structure below. Write it once at the end;
  if your work is long, you may write it part way and overwrite it later.

## How to read

- Paper text ONLY through `READER_ID=<RID> python3 read_paper.py slice "<FILE>" K`,
  one slice per call, K being the slice listed for the block. Print each needed slice once per study and judge all items
  of that study that cite blocks in it. Never use grep, cat, pdftotext, or the Read tool on paper text or anything in
  `paper-reading` (images only if an item says figure_read and you need it; say so).
- In the printed slice, find the block by its tag `[pN.K]` and read it.

## What to judge for each item

For HR value items: (1) the number as printed (`printed`, `number`, `number_high`) is in the cited block(s) and refers
to the coded target and system; (2) the `metric` is right (removal of the named target compound = parent; colour or dye
band absorbance = color; TOC/DOC/COD = toc_cod); (3) `basis` (measured experiment vs model prediction) is right when
the block shows it; (4) `time` and `water`, ONLY if the cited blocks state them; otherwise write "not in cited blocks".
For CONC items: the number, unit and target are in the cited block and refer to the initial concentration of that
target; molar mass if `mw_source` is printed. For HR/CONC field items (status not_found, ambiguous, not_single_compound):
the cited blocks show what the reader says.

Verdicts per item: `ok`, `wrong` (the block says something else: give the correct reading with a short exact quote of
at most 25 words), `not_in_block` (the block does not contain the coded value), `cannot_judge` (say why). Add a short
note for anything other than `ok`. For `time` and `water`, give separate verdicts (`ok`, `wrong`, `not_in_cited_blocks`).

## Scope of an item (sample)

- `full` (one third of the studies, drawn at random) and `expanded`: judge the item exactly as described above.
- `selected_only` (the other studies whose headline is a parent, lumped parent or colour removal): the item is the one
  headline entry the program selected. Judge only (1) the number as printed, (2) the `metric`, (3) `basis` (measured
  or predicted). Do not judge time or water: write `"time": "not_checked", "water": "not_checked"`. Open only the
  slices listed for this item.

## Output format

```json
{"checker_id": "<RID>", "model": "claude-opus-5-5",
 "slices_printed": [{"path": "...", "slice": 1}],
 "studies": [{"id": "...", "items": [{"item": "HR.values[0]", "verdict": "ok", "time": "ok", "water": "not_in_cited_blocks",
                                       "note": ""}]}]}
```

Reply at the end with: number of studies and items checked, and a list of every verdict that is not `ok` (id, item,
verdict, one-line note).
