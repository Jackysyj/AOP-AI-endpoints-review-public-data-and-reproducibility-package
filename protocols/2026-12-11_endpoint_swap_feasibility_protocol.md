# Endpoint-swap feasibility check: protocol (fixed 2026-12-11 19:20 Beijing time, before any re-reading)

## Question

The review argues that an optimizer trained on parent removal may choose a condition that leaves more organic carbon,
but the only within-study test so far is 3 PMS papers with no change of first choice. An endpoint-swap re-analysis would
take published designed or comparative experiments that report a parent (or color) removal and a carbon removal for the
same solutions under several conditions, and ask whether the best condition by parent removal is also the best by carbon
removal. This step only asks whether enough such data exist among studies this project has already read in full.

## Scope of step 1

- Frame: the 53 studies read in full, and the 95 eligible studies of the random full-text sample behind the field
  estimate. Candidates: those coded as measuring TOC, DOC, or COD in their own experiments (14 and 32; no overlap).
- Triage from the existing full-text records (`data/coded_studies/coded_studies.csv`, C4 detail;
  `data/field_sample/records*/`, C4 and C1 detail), done by Claude and listed in the results file:
  - excluded, with the reason taken from the record: carbon measured at one condition only (time points of one run
    do not count); carbon measured only in another matrix than the parent measure; no parent or color measure at all
    (carbon is the only endpoint); two different target compounds at one condition each;
  - recorded without re-reading: two-condition sets fully described in the record;
  - re-read: the other 17 (listed in `data/endpoint_comparison/candidates.json`).

## Definitions

- Condition: a distinct operating setting (dose, pH, current, power, time as a design factor), catalyst, oxidant system,
  or water composition. Time points within one run are not distinct conditions. Different target compounds are not
  alternative conditions for the same target.
- Paired: the parent measure and the carbon measure are reported for the same condition at the same reaction time.
  Sampling relation recorded as: same sample stated; same run stated; same conditions, sample relation not stated.
- Parent measure type: named compound; color (decolorization); lumped class (for example total phenols); rate constant.
- Carbon measure: TOC, DOC, or COD (recorded which).
- Carbon dominated by: target (synthetic solution of the target); matrix (real water whose organic carbon is mainly not
  the target); unclear.

## Gate (Claude's proposal, fixed before reading)

- A study counts toward the gate (tier 1) if at least one paired set has three or more conditions with numerical values
  for both measures (text or table; figure-read values allowed and flagged as estimates).
- Eight or more tier-1 studies: recommend step 2 (search the 734 eligible records for further studies, using the
  existing abstract codes for TOC or COD as a first filter, then read design tables). Fewer than eight: stop; the review
  keeps its present wording (paired data are largely missing).
- Two-condition sets are counted and reported separately (comparable with the definition of the earlier PMS pilot).

## Analysis rules for tier-1 sets (fixed now, applied whatever the result)

- Primary set per study: the paired set with the most conditions; other sets reported as secondary.
- Parent-best condition: highest parent removal (or highest rate constant); carbon-best: highest carbon removal.
- Outcomes per set: whether parent-best and carbon-best are the same condition; carbon given up = carbon removal at
  carbon-best minus carbon removal at parent-best, in percentage points; near-tie set = conditions within 1 percentage
  point of the best parent removal, with the range of carbon removal across them; Spearman rank correlation between the
  two measures across conditions when there are four or more conditions.
- Ties in parent removal at the maximum: carbon at parent-best is the mean over the tied conditions, and the range is
  reported.
- No pooling of studies into one estimate, no composite score, no regression on study features. Results are reported
  descriptively, including a result that the first choice rarely changes.

## Reading rules

- paper-reading skill; each reader sets READER_ID; full main text and every listed SI file, in order, one slice per call.
  An SI file over 20 slices may be read in part: the reader locates TOC, DOC, COD and mineralization passages by text
  search for navigation only, reads those slices and the slices they refer to, and lists the slices read; anything not
  found is written as "not found in the slices read".
- Every value carries the file, page and block locator, a verbatim quote, and for figures the image path and "estimate".
- Records: `data/endpoint_comparison/records/<id>.json`. Claude checks every quote against `reading.md`, checks
  coverage with `visible_coverage.py`, and computes the outcomes with a script from the records.
- Results: `data/tables/endpoint_swap_feasibility_20261211.md`.
