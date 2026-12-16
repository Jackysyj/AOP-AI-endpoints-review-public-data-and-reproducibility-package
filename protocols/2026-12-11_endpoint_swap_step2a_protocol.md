# Endpoint-swap step 2a (open-access part): protocol (fixed 2026-12-11 19:50 Beijing time, before any download or reading)

Step 1: `protocols/2026-12-11_endpoint_swap_feasibility_protocol.md`.

## Frame

- The 734 eligible records not yet read in full by this project (734 minus the 46 of the 53 that are in the 734, minus
  the 95 sample studies read; 593), whose abstract code for TOC or COD (`data/tables/abstract_six_checks_734_20261122.csv`,
  column `toc_cod`) is yes or unclear: 166 (140 yes, 26 unclear). List: `data/endpoint_comparison/step2/frame.csv`.
- Step 2a takes those whose publisher version is free to read (OpenAlex `oa_status` gold, hybrid, bronze or diamond,
  confirmed on the PDF's first page). Green-only records (only an accepted manuscript or preprint is free) count as
  subscription and wait for step 2b.
- Abstract-coded "no" records are not searched (known to miss some: 3 of 13 such studies qualified in step 1).

## Getting the texts

- Open-access copies come from the publisher, with the supporting information listed on the publisher page. A site that
  refuses is left. Missing SI is recorded, not guessed. Every file gets its SHA-256 at download.

## Reading

- Same reading rules, definitions and record schema as step 1 (`data/endpoint_comparison/reader_brief.md`), one pass
  per paper.
- Each paper is read in full: main text and every SI file in order, one slice per call; SI files over 20 slices may be read
  in part as in step 1. A paper without paired data is recorded with the reason.

## Tier rule and analysis (unchanged from step 1)

- Tier 1: at least one paired set with three or more conditions with numerical values for both measures (text or table;
  figure-read values allowed and flagged). Also counted separately: tier 1 on printed values only.
- Outcomes per tier-1 set and primary-set choice exactly as in step 1 (`scripts/endpoint_swap/analyze_20261211.py`):
  same first choice or not, carbon given up in percentage points, near-tie set within 1 percentage point of the best
  parent removal with its carbon range, Spearman rank correlation with four or more conditions; ties at the maximum
  averaged; primary set = most conditions, ties broken by record order. Remaining-concentration values are converted
  with the study's own stated initial value; untreated raw water is a baseline, not a condition.
- Results reported per study for step 2a and alongside step 1; no pooling into one estimate, no composite score, no
  regression on study features; a result that the first choice rarely changes is reported as such.
