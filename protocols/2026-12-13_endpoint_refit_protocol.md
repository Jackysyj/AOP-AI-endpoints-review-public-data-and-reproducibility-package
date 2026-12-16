# Refit of printed design tables: does the optimum a model recommends move when the endpoint changes? (rules fixed on 13 December 2026, 22:05 Beijing time, before any fit)

English version of the project's protocol. Work allocation is left out. The feasibility tables that stood at the end of the document are given as data: `endpoint_refit/out_20261214_b1b2b3/eligibility.csv` and `endpoint_refit/design_specs_20261214.json`.

The endpoint comparison (Table S13) asks which of the conditions that were run is the best. This analysis asks what a model fitted to the runs recommends within the range that was run. The fits are the review's own recalculation and are not results of the original authors. When the rules were written no fit had been made or seen; what had been read were the records and program of the endpoint comparison and the places in seven candidate papers where regression equations are printed.

## 1. Scope

- Studies: those that qualify in the endpoint comparison (tier 1); 20 when the rules were written. When more studies qualified, the same scripts and rules were run on the longer list.
- Set: the main set of each study in the endpoint comparison. Every run with a value for both endpoints is used, including runs added to the design and confirmation runs; rows dropped there are dropped here. Replicates enter one by one.
- Values: converted as in the endpoint comparison (removal 0-100; remaining concentrations converted with the printed initial value; rate constants as printed).

## 2. Eligibility

1. Design: a planned multifactor design with at least two numerical operating factors varied together (full or fractional factorial, central composite, Box-Behnken, Doehlert, Taguchi, D-optimal, or similar). One-factor series and comparisons of categories only do not qualify; designs with a categorical factor are not handled.
2. Settings printed: the factor settings of every run are printed in a table or in the text, not read from a figure.
3. Responses: printed or read from a figure; the count on printed values only is also given.
4. Room in the model chosen by Section 3: full rank; runs minus coefficients at least 5; different settings minus coefficients at least 3. A study that still fails after the reduction of Section 3 does not qualify.

The factors, units, search range, and whether a factor is an operating factor were written down for each study before it was fitted (`design_specs`). Threshold: at least eight qualifying studies, otherwise stop.

## 3. Model

- Each factor is coded linearly to -1 to +1 over its search range (Section 6).
- Default: second-order polynomial (intercept, linear, square, and two-way interaction terms), the usual form of response surface methodology.
- Reduction, in a fixed order, taking the first that satisfies Section 2 item 4: full second order; linear and square terms; linear terms only. Square terms are kept before interactions because a model without them always has its optimum on the boundary.
- Both endpoints take the same form, each fitted by ordinary least squares, without term selection, transformation, or weights. A rate constant is fitted in its own unit.
- Predictions are not truncated; predictions above 100% are flagged.

## 4. Quality of fit

For each study and endpoint: R2, adjusted R2, residual standard deviation, leave-one-out root mean square error (from PRESS), and leave-one-out Q2 (1 - PRESS / total sum of squares). All qualifying studies are reported. A study with Q2 below 0.5 for either endpoint is flagged as a poor fit, and the counts say how many are.

## 5. Optimum

- The maximum of each model over the search range is found exactly: for each of the 3^k combinations of "lower bound, upper bound, free", the gradient equations of the free factors are solved, and the best point within the range is taken.
- A grid check (the largest odd number of points per factor up to 101 with at most 250,000 in all) must not exceed the exact solution by more than 0.01.
- Ties (within 1e-6): the point nearest the center, then the first in lexical order of coded values; flagged as not unique.

## 6. Search range (no extrapolation)

- Factors are searched between the factorial levels of the design (coded -1 to +1): for a central composite design the factorial cube, with axial points used in the fit but not searched; for face-centered and Box-Behnken designs the full range; for factorial and Taguchi designs the lowest to the highest level; for designs without a factorial core the lowest to the highest value run.
- Factors that are not operating choices (an initial concentration set by dilution or spiking, the water) are fixed at the center of their range.
- Added runs outside the range are used in the fit and counted.

## 7. Outputs fixed in advance, for each study

1. Optimum of the parent model and of the carbon model in real units, both models' predictions at both points, and the factors at a bound.
2. Same or different: the same if no operating factor differs by more than 5% of its search range; otherwise the factors that do, and by how much. Distance: root mean square of the differences as shares of the ranges (0 = same point, 1 = opposite corners).
3. Given up: at the parent optimum, the carbon prediction at the carbon optimum minus that at the parent optimum (percentage points); at the carbon optimum, the same for the parent (as a share of the prediction if the parent measure is a rate constant).
4. Region of nearly complete parent removal: grid points with a parent prediction of at least min(largest prediction, 100) minus 1 percentage point; its share of the search range and the lowest, highest, and span of carbon predictions within it. Not computed for rate constants.
5. Flags: parent prediction above 100% at the optimum, optimum not unique, poor fit, values read from figures, known problems of the source.

## 8. Uncertainty

Residual bootstrap, 2,000 samples, seed 20261213. Modified residuals e/sqrt(1 - h), centered, are drawn by run for both endpoints together, which keeps their correlation; both models are refitted and items 2-4 of Section 7 recomputed. Reported: the share of samples with the same optimum and the 2.5% and 97.5% quantiles. Runs with leverage of 0.9999 or more have residual 0 and are counted. Runs are not resampled because the design points were set by the experimenters.

## 9. The papers' own equations (comparison)

Where a paper prints polynomial equations with all coefficients for both endpoints, they are evaluated as printed over the same range (Section 7, items 1-4, no bootstrap). Papers that print one endpoint only, a neural-network formula, or unreadable coefficients are left out. Results are placed side by side, without a judgement on which is right.

## 10. Summary

A table by study and counts: same and different (all; printed values only; poor fits), and the ranges of what is given up and of the carbon span in the region of nearly complete parent removal. No score, no combined endpoint, no regression across studies, no mean across studies.

## 11. Rerun

`endpoint_refit/scripts/`: `build_designs_20261213.py` (design tables and eligibility), `extend_specs_20261214.py`, `prep_swap_rows_20261214.py`, `fit_refit_20261214.py`, `summary_post_hoc_20261214.py`, and two diagnostics. Two runs gave identical output.

## 12. Additions made after results were seen (post hoc); Sections 3-10 were not changed

- 14 December 2026: the fitting script was tried once with 200 bootstrap samples at 22:06, before the file of the papers' equations was finished at 22:10. Which equations are used follows the rule of Section 9; for four studies (M005, M013, A555, A354) the reasons had been noted on 13 December, for two (A668, A731) they were set on 14 December. The reported results are the two runs with 2,000 samples at 22:12.
- The papers' equations were also evaluated at the papers' own design points and compared with the printed values, to see whether the transcribed equations reproduce the data. Two equations did not (the color equation of A405 and both equations of M081); the two diagnostic scripts look into these. The comparison of Section 9 still uses the equations as printed.
- The summary is also given without A731 (`endpoint_refit/fit_20261214_posthoc/summary_without_A731.csv`): in 20 of the 29 rows of its printed design table TOC removal and parent removal differ by exactly 5.00 percentage points. The main counts keep the study (12 studies: same 3, different 9); without it they are 3 and 8, and no range changes.

## 13. Feasibility

13 December 2026, before any fit: 7 of the 20 studies qualified (M005, M013, M068, M081, A315, A405, A555), so the analysis stopped under the threshold of eight. 14 December 2026, 22:00, before any fit, on the longer list of 52 studies: 12 qualified, all on printed values (the seven and A015, A354, A375, A668, A731), and the fits were made. Two of the twelve rest on a judgement: the factors of A354 are conditions of catalyst preparation, which the endpoint comparison also treats as operating choices, and A375 supports a linear model only, whose optimum is always at a corner. Without them ten would qualify.
