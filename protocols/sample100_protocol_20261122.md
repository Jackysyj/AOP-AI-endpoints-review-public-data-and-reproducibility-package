# Random sample of the eligible studies (fixed on 22 November 2026, before the draw)

English version of the project's protocol.

## Frame

- The 688 studies screened eligible (`decision=include` in `data/tables/wos_screening_20261122.csv`) that had not been coded on their full texts (`known_coded53=no`).
- The 46 eligible studies already coded on their full texts form a stratum of their own, included whole; in the estimate they are a census stratum.
- The 124 records screened uncertain are not in this frame. (They became a tenth stratum later, see `protocols/uncertain_records_and_si_reading_20261201.md`.)

## Strata

- Three periods of publication (year in Web of Science): up to 2021, 2022-2024, 2025-2027.
- Three process families, from `aop_family` of the screening table: persulfate if the record has any persulfate process; otherwise photocatalysis if it has photocatalysis; otherwise other.
- Nine strata in all.

## Size and allocation

- Main sample: 100 studies, allocated in proportion to the strata of the 688 (largest remainder).
- Reserve: 30 more in the same proportions, ordered within each stratum.

## Random numbers

`numpy.random.default_rng(20261122)`; strata in the order of their names; each stratum is shuffled, the first n go to the main sample and the next to the reserve.

## Replacement rule (fixed before any full text was seen)

- A study of the main sample whose full text cannot be obtained is replaced by the next reserve of the same stratum, with the reason recorded.
- A study is not replaced for its length, language, or content. A study found on its full text not to be eligible (a review, for example) is recorded as an error of the frame, is not replaced, and counts in the accuracy of the screening.

The draw is made by `scripts/search/draw_sample100_20261122.py`, output `data/tables/sample100_20261122.csv`.

## Deviations (recorded after the draw and the start of reading; nothing above was changed)

- 23 November 2026: the studies whose full texts could not be obtained were not replaced and are reported as not obtained: M002, M016, M020, M052, and M093. The file `replacements.csv` that the scripts look for was therefore never written.
- The estimate weights each stratum by the number coded. Bounds are given for the cases that all five have none of the checks and that all five have at least one, taking them as eligible and as claiming treatment performance (`NOT_OBTAINED` in `scripts/sample100_20261122/estimate.py`).
- M052 was one of the 15 studies set aside for a second reading, so the reliability sample has 14.
