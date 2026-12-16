# Differences between the human second reader and the record, and how they were settled (26 November 2026)

The second reader translated the full texts with a machine translation model (gpt-6-sol), filled in the worksheet before opening the model's record, and returned it on 24 November 2026. An expert then checked that table against the full texts, with the record available, and returned it on 26 November 2026. The expert kept all 23 statuses and changed only comments, so the second table is a check of the first and not another independent reading. The three tables are in `data/human_second_reader/`; the four values of a study retracted in December 2026 have since been left out, which leaves 19 values from 11 studies.

Three statuses differed. Both readings found the same facts; they differed on the definition. In the coding scheme the lists of wet checks (field D3) and of evidence on active species or mechanism (field E1) are closed.

| Item | Study and field | Record | Second reader and expert | What the paper has | Settled |
|:--|:--|:--|:--|:--|:--|
| 3 | 10.1016/j.cej.2024.152081, D3 | not reported | reported | Runs in real urine at conditions set by the experimental design (p10.13, p10.14, p11.5); no condition chosen by the model and no comparison of measured rate constants with predictions | not reported |
| 4 | the same study, E1 | ambiguous | reported | An oxygen-exclusion run (SI, p4.8), which is none of the methods listed in the scheme | not reported |
| 15 | 10.1016/j.dwt.2024.100721, E1 | not reported | reported | Controls with adsorption, with ultrasound alone, and with ultrasound and catalyst (about p8.8), none of the methods listed | not reported |

The first reader (the model) settled the three by the scheme. If the second reader's status for item 3 were taken instead, one study fewer would have no wet check of any kind (`data/tables/second_reader_counts_20261126.csv`); no other count would change.
