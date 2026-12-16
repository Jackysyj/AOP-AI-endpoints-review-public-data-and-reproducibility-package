# Part B2: SI files of coded studies that were coded from the main text only

The review coded 53 AI-AOP studies on 40 fields: round 1 (A1-F3, 28 fields, scheme
`protocols/recode_coding_scheme_20261122.md`) and round 2 (H1-H12, environmental outcomes, scheme
`protocols/recode_env_scheme_20261122.md`, with the clarifications in
`protocols/recode_env_adjudication_20261122.md`). 32 of the 53 were coded without any SI file. The
authors has now downloaded the SI where the publisher offers one. The scheme defines "not found" as not found in
the main text AND every SI file available, so each record must be updated with what the SI adds.

For each assigned study you get its two current records (round 1 and round 2; they are the codes from the
main text, made by other readers). Read the three scheme files first (Read tool), then the two records, then
every slice of the SI file(s). Exception: a planned partial read is stated in your assignment (a large data
workbook): read slice 1 to learn its structure, then every slice that can bear on a field, and list which
slices you read and why the rest cannot bear on any field.

Decide for every one of the 40 fields whether the SI changes the code: a `not_found` that the SI shows is
reported, a value the SI adds or narrows (e.g. a real-water run, a TOC or COD measurement, a toxicity test,
leaching data, a validation type, an energy metric, a halide in a test water), or a number in the record that
the SI contradicts. Use the scheme's definitions and the clarifications exactly as written; the main-text
evidence already in the record stays valid. Code only what the SI itself reports (SI text, tables, figures);
do not re-judge the main text.

Rules that decide the derived checks are the same as for the 53 studies: C4 counts TOC/DOC/COD from the
authors' own experiments; H1 counts only by-products the authors measured (halogenated organics, bromate,
chlorate or perchlorate, nitrogenous by-products), carboxylic acids go to H8, a tentative MS assignment goes
to H8 `tentative_ms`; H7 counts tests of treated water or products, not of the catalyst alone; H6 is
`not_applicable` only without any solid catalyst or electrode.

## Output: one JSON per study at `data/uncertain_records/b2_si_deltas/<KEY>.json`

```json
{
 "doi": "...", "key": "...", "reader_id": "...", "model": "claude-opus-5-5",
 "files_read": [{"label": "si1", "path": "...", "sha256": "...", "slices_total": 9, "slices_read": [1,...,9], "partial_read_reason": null}],
 "figures_opened": [{"image": "<full path>", "what_seen": "..."}],
 "si_content": "2-3 sentences: what the SI contains (sections, tables, figures)",
 "changes": {
   "C4": {"old_status": "not_found", "old_value": [], "status": "reported", "value": ["toc_doc"],
          "detail": "after SI reading (2026-12): ...", "evidence": [{"file": "si1", "locator": "[p1.23]", "quote": "..."}]}
 },
 "checked_no_change": "one line: e.g. all 40 fields checked; SI confirms D2 values in Table S3, no field changes",
 "number_conflicts": [{"field": "D2", "record_value": "...", "si_value": "...", "locator": "[p1.5]", "quote": "..."}],
 "library_readings": [ up to 3 items from the SI, see brief_common.md ],
 "notes": "..."
}
```

`changes` lists only fields whose status or value changes; each gives the full new field (status, value,
detail starting with "after SI reading (2026-12): ", evidence from the SI). An empty `changes` object is a
valid and common result.

Final reply: at most 3 lines per study: key, slices read per file (and why, if partial), images opened, the
fields that change (old -> new), and any number conflict.
