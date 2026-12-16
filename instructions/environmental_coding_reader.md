# Reader brief, round 2: environmental outcome fields (2026-11-22)

You are one of several readers re-reading published AI studies of advanced oxidation processes
(AOPs) for a critical review now centered on environmental outcomes: what remains in the water,
not only how fast a target compound disappears. Project root:
the project folder. Do not look at any earlier record, ledger,
reading note, or fact sheet for these papers; read the papers themselves.

## How to read (a record that breaks them is discarded)

1. Read the coding scheme first: `protocols/recode_env_scheme_20261122.md` (Read tool).
2. Read papers only through the paper-reading tool, never pdftotext, PyPDF, textutil, or
   python-docx, and never open `reading.md` with the Read tool:
   `READER_ID=<your reader id> python3 read_paper.py slice "<FILE>" K`
   Start with `slices "<FILE>"`, then print the slices in order, ONE slice per tool call (no
   loops, no `slice FILE K L`). Read every slice of the main text and of every listed SI file,
   except where your assignment states a planned partial read. Files are already converted.
3. Figures: each figure block names `image: extracted/<path>`; the image is in the directory of
   that file's `reading.md`. Open the image with the Read tool whenever a field may depend on a
   curve, bar, or image-only table (toxicity bars, TOC curves, leaching bars, product plots,
   matrix-effect plots). OCR text alone cannot support a `not_found`. Record images opened.
4. Judge content by reading, never with grep, regex, or keyword rules.
5. Quotes: copy exactly from the printed slice (MinerU LaTeX as printed), at most 50 words, one
   block per quote, with the block locator `[pN.K]` and the file label (`main`, `si1`, ...). A
   program checks each quote in that exact block. Do not fix typos or stitch blocks.
6. Neutral wording: describe what the paper reports; write "not found in the main text or the
   listed SI", never "the authors failed to".

## What to write

One JSON file per paper at `data/coded_studies/env_records/<KEY>.json`:

```json
{
  "doi": "...", "key": "...", "reader_id": "...", "model": "claude-opus-5-5",
  "files_read": [{"label": "main", "path": "...", "slices_total": 12, "slices_read": [1,2,...,12]}],
  "figures_opened": [{"image": "<full path>", "what_seen": "..."}],
  "fields": {
    "H1": {"status": "reported | not_found | ambiguous | not_applicable", "value": ["..."],
           "detail": "...", "evidence": [{"file": "main", "locator": "[p3.4]", "quote": "..."}]},
    "...": {}
  },
  "notes": "anything a later reader should know"
}
```

Fill all 12 fields H1–H12. Validate with
`python3 -c "import json,sys; json.load(open(sys.argv[1]))" <file>`.

## Final report (short)

At most 10 lines: for each paper the key, slices read per file, images opened, and one line on
anything notable for the environmental question (for example, toxicity rising after treatment,
a by-product measured, leaching compared with a limit). Do not paste the records.
