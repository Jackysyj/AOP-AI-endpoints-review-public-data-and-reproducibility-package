# Further reading: uncertain records and SI files

Fixed on 2026-12-01, before the draw of B4 and before any new file is read. Changes later are recorded as deviations.

## B2. SI files of the 32 coded studies read without SI

- For each of the 32 coded studies whose record lists no SI file, the publisher's page is checked for SI. Every SI file
  found is read in full under the procedure of Section S4, and the record is updated only on fields the SI changes, with
  locator and quote, marked "after SI reading (2026-12)".
- All counts, the six checks, and the census part of the field estimate are recomputed with the updated records, which
  replace the old ones (the scheme defines "not found" as not found in the main text and every SI file available).
- Reported: how many of the 32 have SI, how many records changed, and which counts moved. A study whose SI cannot be
  obtained stays as coded and is listed.

## B3. SI files of the 17 pilot papers without carbon data in the main text

- For each of the 17, the SI is obtained and read for parent and carbon data under the pilot's rules (Section S5).
- The gate (at least 4 of 30 papers with a choice set) is applied again with main text plus SI. Whatever the result,
  it is reported. If the gate is met, the pilot's rule says all 531 papers would be read.

## B4. Fifteen of the 124 records screened uncertain

- Frame: the 124 records with decision "uncertain" in `data/tables/wos_screening_20261122.csv`.
- Draw: 15 records by simple random sampling, records sorted by UT, Python `random.Random(2026120124)`. A drawn record
  that is one of the 53 coded studies keeps its existing record and is not read again.
- Reading: full text and every SI file on the publisher's page, coded exactly as the field sample (Section S6.4):
  eligibility on full text, the six checks, the treatment claim, and a solid catalyst or electrode.
- Use: the share eligible among the uncertain records (Wilson 95% CI); the field estimate recomputed with the uncertain
  records as a tenth stratum (N = 124, weight N/n for the records read), which then becomes the reported field estimate,
  with the nine-stratum estimate kept in the SI. Records that cannot be obtained are not replaced and enter the bounds
  as the five missing sample studies do.
- Script: `scripts/checks/draw_uncertain15_20261201.py`; output `data/uncertain_records/uncertain15_sample_20261201.csv`.
