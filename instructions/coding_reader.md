# Reader brief: Claude re-read of AI–AOP papers (2026-11-22)

You are one of several readers re-reading published papers for a critical review
("What Artificial Intelligence Studies of Advanced Oxidation Processes Actually Test",
target ES&T). Earlier records for these papers were made by another model and are not
trusted, so do not look at any older record, ledger, or reading note for these papers:
read the papers themselves. Project root: the project folder.

## How to read (a record that breaks them is discarded)

1. Read the coding scheme first: `protocols/recode_coding_scheme_20261122.md`
   (Read tool; it is a project file, not a paper).
2. Read papers only through the paper-reading tool, never pdftotext, PyPDF, textutil, or
   python-docx, and never open `reading.md` with the Read tool:
   `READER_ID=<your reader id> python3 read_paper.py slice "<FILE>" K`
   Start with `slices "<FILE>"` for the count, then print slices 1..N in order, ONE slice
   per tool call (no loops, no `slice FILE K L`). Read every slice of the main text and of
   every listed SI file. Files are already converted; do not run `convert`.
3. Figures: each figure block names `image: extracted/<path>`; the image is in the same
   directory as that file's `reading.md` (the `slices` output prints it). Open the image
   with the Read tool whenever a field or a manuscript claim may depend on a curve, bar,
   or image-only table (controls, quenching, EPR, TOC curves, parity plots, validation
   runs). OCR text alone cannot support a "not found". Record which images you opened.
4. Judge content by reading, never with grep, regex, or keyword rules. You may use the
   slice text you have printed to copy quotes exactly.
5. Quotes: copy exactly from the printed slice (keep MinerU's LaTeX as printed), at most
   50 words, and give the block locator `[pN.K]` of the block the quote is in plus the file
   label (`main`, `si1`, ...). A checker program will look for each quote in that exact
   block, so do not stitch text from two blocks into one quote and do not fix typos.
6. Neutral wording: describe what a paper reports; write "not found in the main text or
   the listed SI", never "the authors failed to".

## What to write

For each paper, write one JSON file (UTF-8) at
`data/coded_studies/records/<KEY>.json` (KEY given below) with this shape:

```json
{
  "doi": "...", "key": "...", "reader_id": "...", "model": "claude-opus-5-5",
  "role": "coded" or "claims_only",
  "files_read": [{"label": "main", "path": "...", "slices_total": 12, "slices_read": [1,2,...,12]}],
  "figures_opened": [{"image": "<full path>", "what_seen": "..."}],
  "fields": {
    "A1": {"status": "reported", "value": ["own_experiment_model"], "detail": "...",
           "evidence": [{"file": "main", "locator": "[p3.4]", "quote": "..."}]},
    "...": {}
  },
  "claim_checks": [
    {"unit_id": "U012", "concerns": "the part of the sentence about this paper",
     "verdict": "supported | partly_supported | not_supported | cannot_locate",
     "numbers": [{"number": "0.970", "locator": "[p6.2]", "matches": true}],
     "evidence": [{"file": "main", "locator": "[p6.2]", "quote": "..."}],
     "corrected_wording": "only when not fully supported: a corrected sentence limited to what the paper reports",
     "note": "..."}
  ],
  "notes": "anything a later reader should know (conflicting numbers, unreadable files)"
}
```

For role `coded`, fill every field A1–F3 of the scheme (all 28 fields: A1–A7, B1–B4,
C1–C6, D1–D4, E1–E4, F1–F3); for role `claims_only`, leave `fields` empty and do only
`claim_checks`. Every manuscript unit listed for the paper gets one claim check. Check
every number in the unit that concerns this paper. A statement that the paper does not
report something is checked against the full main text and every listed SI file.

Write the JSON with the Write tool, then validate it with
`python3 -c "import json,sys; json.load(open(sys.argv[1]))" <file>`.

## Final report (short)

When all your papers are done, reply in at most 12 lines: for each paper the key, slices
read per file (e.g. main 14/14, si1 9/9), images opened, and the unit ids whose verdict is
not `supported`, with one line each on why. Do not paste the records.
