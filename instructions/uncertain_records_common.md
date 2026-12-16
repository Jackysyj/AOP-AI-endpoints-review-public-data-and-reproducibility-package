# Group B reading, 2026-12-07: rules for every reader

You are one of 14 readers in "group B", a set of further readings for a critical review of AI studies of
advanced oxidation processes (AOPs) for water treatment (ES&T). The plan is frozen in
`protocols/groupB_reading_20261201.md` (read it with the Read tool). Project root:
the project folder.
Your part has its own brief (named in your task); read it after this one.

## How to read (a record that breaks them is discarded)

1. Read papers only through the paper-reading tool, never pdftotext, PyPDF, textutil, python-docx, `cat`,
   `head`, or the Read tool on any `reading.md`:
   `READER_ID=<your reader id> python3 read_paper.py slices "<FILE>"`
   gives the count N and the path of reading.md; then
   `READER_ID=<your reader id> python3 read_paper.py slice "<FILE>" K`
   for K = 1..N in order, ONE slice per tool call (no shell loops, no `&&` chains of several slices, no
   `slice FILE K L`). Quote file paths: they contain spaces and Chinese characters. Every slice is checked from
   the transcript afterwards; a missing slice voids the record. Files are already converted: never run `convert`.
2. Figures: each figure block names `image: extracted/<path>`; the image is in the directory of that file's
   `reading.md`. For vector images open `extracted/raster/<file name>.png`. Open the image itself with the Read
   tool whenever a field or statement may depend on a curve, bar, or image-only table; OCR text alone cannot
   support a "not found". Record each image you opened and what you saw. Values read off a plot are estimates.
3. Judge content by reading, never with grep, regex, or keyword rules.
4. Quotes: copy exactly from the printed slice (keep MinerU's LaTeX and markup as printed), at most 50 words,
   from ONE block, with its locator `[pN.K]` and the file label (`main`, `si1`, ...). A program checks each
   quote in that exact block. Do not stitch blocks, fix typos, or paraphrase inside a quote. Word and Excel
   files have everything under `[page 1]`; block numbers still work.
5. Neutral wording: describe what the paper reports; write "not found in the main text or the listed SI",
   never "the authors failed to". No judgement adjectives about the studies.
6. Do not open other readers' output files, earlier ledgers, or notes about these papers unless your part's
   brief gives you a specific file to use.
7. Write only the output files your brief names (Write tool, UTF-8 JSON), then validate each with
   `python3 -c "import json,sys; json.load(open(sys.argv[1]))" <file>`.

## Records for the literature library (every part)

Each output file has a `library_readings` list: the most important points of what you read, each as
`{"file": "main|si1|...", "claim_zh": "<one sentence in plain Chinese, your own words, not a translation of
the quote>", "locator": "[pN.K]", "quote": "<verbatim from that block, 5 words / 30 characters at least, 50
words at most>"}`. Your part's brief says how many.

## Final reply

Short (your brief gives the line limit): per paper or file, the slices read (e.g. main 14/14, si1 6/6),
images opened, and anything a checker should look at. Do not paste records.
