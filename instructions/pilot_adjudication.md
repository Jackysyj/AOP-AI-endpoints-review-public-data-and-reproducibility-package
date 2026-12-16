# Second reader and adjudication, pilot (2026-11-22)

Second-reader set: choice-set papers per r1 (P397, P401, P447) + random 5 from the other 27 sorted by id, random.Random(20261123).sample -> P510, P409, P448, P371, P225. Post-hoc extra: P269 (pivotal: counting it would move the count to the gate of 4).
Coverage: all r1 30/30 readers full; all 9 r2 readers full; JHM reader 12/12.

Cells: 5 always (own_experiments, toc_reporting, toc_metric_types, n_paired_units, has_choice_set) + 3 when either reader has a choice set (factors, top_agree, rank_agree).
- Protocol set (8 papers): 49/50 cells agree. Only disagreement: P448 own_experiments (r1 yes / r2 no).
- With P269: 53/57. P269 disagreed on has_choice_set, factors, top_agree (r1 no / r2 yes, process_parameter, top_agree no).

Settled at the source:
- P448: protocol item 1 asks whether the paper has its own experiments (reviews = no). The paper has its own bench work (PMS treatment, conjugative transfer endpoints) but no degradation run. Settled own_experiments = yes, has_degradation_experiment = no. Same convention applied to P530 (adsorption-only; r1 had coded no).
- P269: orchestrator read [p4.6], Fig. 4 caption [p5.6], [p5.7] and opened Fig. 4e. Batch: 0.1 g/L powder, 30 min, CIP 96.0%, TOC 51.0%. Flow: 100 mg catalyst on PU sponge in an online reactor at 3 mL/min; CIP ~94% falling to ~88% by 240 min and ~85% by 300 min (Fig. 4e); TOC 80.6/76.6/72.7/55.8% at 60/120/180/240 min. Units differ in reactor mode, catalyst form and time basis at once; no common contact-time basis; the paper does not offer them as alternatives. Both readers already kept P397's flow unit (U9) out of its batch catalyst set for this reason. Settled: not a choice set. Sensitivity reported: 4/30 if counted.
- P448 r1 JSON was transcribed by the orchestrator from the r1 reader's final report (its file write was blocked by a safety classifier); r1 transcript shows 13/13 slices seen.

Other notes from readers (not changing codes): several TOC values are said to sit in SI figures/tables (P345 Fig. S10, P218 Fig. S12, P230 Table S6, P233 Table S3, P244 Table S4, P447 cites a TOC figure that is not in the main text). P505 (periodate), P509 (peracetic acid), P378 (plasma) are not PMS papers despite the list; P530 is adsorption only.
