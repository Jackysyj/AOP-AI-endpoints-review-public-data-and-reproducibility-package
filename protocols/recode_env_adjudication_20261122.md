# Round-2 adjudication (post hoc, 2026-11-22)

Written after the 53 round-2 records were read, to resolve calls the readers flagged as borderline.
These rules clarify the scheme (`recode_env_scheme_20261122.md`); they are applied in
`scripts/recode_20261122/aggregate_env.py` and do not edit the reader records. Because they were
fixed after seeing the data, the manuscript states that the by-product and toxicity counts follow
these clarifications.

1. **By-products of concern (H1).** Counted only for halogenated organics, bromate, chlorate or
   perchlorate, and nitrogenous by-products measured by the authors in their own experiments.
   Values compiled from other studies are not counted (`10.1038/s41545-025-00530-x`, chlorate and
   perchlorate from seven source studies). Carboxylic acids (formic, acetic, oxalic) are counted as
   quantified transformation products under H8, not as by-products of concern
   (`10.3390/catal11101206`, `10.3390/w17091364`). A tentatively assigned nitro product of the dye
   (`10.1016/j.materresbull.2026.114379`) is counted under H8 (tentative), not H1.
2. **Residual oxidant (H3).** "Measured" only when the residual oxidant was determined in the
   treated samples used for analysis. H2O2 formed by ultrasound and measured to probe mechanism,
   with no added oxidant, is `not_stated` (`10.1016/j.cej.2023.147266`).
3. **Toxicity (H7).** Counted only for tests of treated water or transformation products. A test
   of the catalyst powder alone is not counted (`10.1016/j.materresbull.2026.114379`, E. coli
   exposed to the catalyst).
4. **Waste (H11).** "Waste or sludge addressed" requires data or a handling route for sludge,
   spent catalyst, or residual solids; dissolved-metal leaching alone does not qualify
   (`10.1038/s44221-026-00634-9`).
5. **Claims (H12).** Counted only when the reader coded the field `reported`; claims coded
   `ambiguous` (implied or outside the abstract and conclusions) are listed but not counted.
