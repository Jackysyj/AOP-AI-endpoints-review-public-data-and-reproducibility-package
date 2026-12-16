# Endpoint comparison, step 2b: the remaining candidate papers (rules fixed on 13 December 2026, 22:00 Beijing time, before any of these papers was received or read)

Public version of the project's protocol; notes on file handling, work allocation, and token use are left out. Steps 1 and 2a: `protocols/2026-12-11_endpoint_swap_feasibility_protocol.md` and `protocols/2026-12-11_endpoint_swap_step2a_protocol.md`. The judgement and calculation rules are those of the earlier steps.

## 1. Frame

- The 166 eligible records not read in full before whose abstract code for TOC or COD is yes or unclear (`data/endpoint_comparison/step2/frame.csv`; definition in the step 2a protocol).
- Step 2a handled 40 of them: 39 read, one (A666, 10.1039/d6ra01915c) that could not be converted.
- Step 2b takes the other 126 (abstract code: 107 yes, 19 unclear). Two have no DOI (A336 and A652).
- Records whose abstract code is no are not searched.

## 2. Reading and checking

- Readers and checkers are separate instances of one model (claude-opus-5-5). A reader reads every slice of the main text and of every SI file supplied, in order, one slice at a time (`instructions/endpoint_comparison_reader_step2b.md`); figures are opened when a value is only in a figure. A checker opens the cited blocks and figure images of each record and reports errors and anything the record missed there.
- Program checks: every slice was displayed to the reader (a reading with a missing slice is repeated); every quotation is found in its block and every printed value among the numbers of its quotation; for papers recorded without paired data the full text is searched for the carbon and parent measures before that is accepted.
- Issues are settled against the source, with locator and reason.

## 3. Judgement and calculation rules

- Definitions of condition, pairing, and parent and carbon measures as in step 1. Tier 1: at least one paired set of three or more conditions with numerical values for both measures (also counted on printed values only). Primary set: the tier-1 set with the most conditions, ties broken by record order. Outcomes for each set: same first choice; carbon given up in percentage points; the near-tie set within 1 percentage point of the best parent removal, with its range in carbon; Spearman rank correlation with four or more conditions. Ties at the parent maximum are averaged.
- The functions of `scripts/endpoint_swap/analyze_20261211.py` are imported, not copied or changed.
- Values read from bars or curves are numerical values flagged as estimates. `values_printed: false` is only for sets whose values by condition are not given at all (only a response surface, an equation, or a data set that is not printed).
- A set in which no condition includes an oxidation step is "other"; single controls inside an oxidation set stay.
- Parent and carbon measured at different reaction times are not paired.
- Remaining concentrations are converted with the study's own initial value; untreated water is a baseline, not a condition.
- Entries for single studies (baselines, dropped rows, sets judged "other") are kept in the tables of `scripts/endpoint_swap/analyze_step2b_20261213.py`.
- Near-tie sets are split into those whose conditions are operating choices (dose, pH, reaction time, current or power, temperature, flow, catalyst, oxidant system) and others (quencher or scavenger, water matrix, added ions, initial concentration, catalyst reuse cycle).

## 4. Outputs fixed before reading

For the earlier 20 studies, the new studies, and all together, each study counted once on its primary set:

1. Tier-1 studies, and those with a tier-1 set whose values are all printed.
2. First choice: yes (the parent-best condition is carbon-best), tied, or no; studies giving up any carbon, with the smallest and largest amount.
3. Spearman correlation: number of sets, range, number at 0.5 or above.
4. Near-tie sets: number, smallest and largest range in carbon, lowest best parent removal, number that are operating choices.
5. Items 2-4 for studies whose primary set has no value read from a figure.
6. Strata by parent measure, carbon measure, and water: counts and the classes of item 2 only.
7. The earlier 20 against the new studies, with one test: Fisher's exact test, two-sided, on carbon given up above 0 against none. A non-significant result is not read as "no difference".
8. Papers not read and bounds. M = candidates not read, T = tier-1 studies, Y = tier-1 studies giving up no carbon. Share giving up no carbon: lower bound Y / (T + M), upper bound (Y + M) / (T + M); the same for the class "no".

No pooled estimate, no composite score, and no regression on study features. The result is reported whatever its direction.

## 5. Supporting information (added 13 December 2026, 22:15 and 22:30, before any of these papers was received or read)

- Where a main text says that run conditions, a design table, or parent or carbon values are in an SI file that was not supplied, the reader writes a side note with the pointer. A paper with such a note and no tier-1 set in its main text is "pending SI", not "not qualified".
- When the SI file arrives later, one reader reads every SI file in full and, of the main text, the slices with the blocks cited in the first record and those that describe the measurements. The first record shows where things are and is not evidence.
- Five papers of step 2a (A518, A167, A235, A732, A103) have pointers of this kind.

## 6. Added when the files arrived (14 December 2026, before they were read)

- 122 of the 126 papers were obtained; 71 came with SI files, which were read with the main text in one pass. The four not obtained (A129, A336, A413, A601) count in M.
- Two SI workbooks with 1,008 and 616 slices (A239, 10.1016/j.watres.2026.125801; A477, 10.1021/acs.est.5c07324) were read in part: the first slice of every sheet, and a sheet in full only if it could hold parent and carbon values for the same conditions. The sheets are lists of molecular formulas from mass spectrometry.

## 7. Finished on 14 December 2026, 21:45

No rule of Sections 3 and 4 was changed. Decisions on single values, with locator and reason, are in `scripts/endpoint_swap/analyze_step2b_20261213.py`: TOC of A524 from the printed labels of its Figure 7a; rate constants of A274 assigned by the data of panel a; both sets of A313 and the second set of A135 counted as "other" under the rule on equal reaction times; A032 counted as "other" (a simulation).
