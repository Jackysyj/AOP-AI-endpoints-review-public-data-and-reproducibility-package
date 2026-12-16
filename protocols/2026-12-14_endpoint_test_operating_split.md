# Endpoint test in AI studies: operating choices or not, for all 52 analyzed sets (written 2026-12-14 22:00 Beijing time, after the results of step 2b were known and before any set was classified or counted)

This analysis was added after the results of the endpoint comparison were known (post hoc). It applies the rule of the near-tie sets to whole sets: every differing factor must be an operating choice. One classification serves both the split in Section S10 and the sentence on near-tie sets. Nothing in the judgement and calculation rules of steps 1, 2a, and 2b changes.

## 1. What is classified

Each study's analyzed set (the tier-1 set with the most conditions, Table S13): what differs between its conditions, from the reading
record (`varied`, each condition's `label` and `settings`, and the notes), not from the paper.

## 2. Classes

- **Operating choice**: every factor that differs between the conditions is one an operator or optimizer chooses for a given water:
  oxidant, catalyst or reagent dose (and dose ratios); pH; reaction or retention time where it is a design factor; current, power,
  voltage, temperature, pressure or flow; supporting electrolyte dose; catalyst, electrode or material, including its composition and
  preparation; oxidant system or process (with or without light, adsorbent or pretreatment; another oxidant); reactor configuration or
  gas injection; designed runs of such factors.
- **Not an operating choice**: every factor that differs is one that is not chosen for a given water: quencher or scavenger added or
  not; water matrix or source (different waters treated alike); added ions or organic matter; initial pollutant concentration (also when
  set by dilution); catalyst reuse cycle (fresh against reused); season or weather.
- **Mixed**: factors of both kinds differ (for example a designed experiment with the initial pollutant concentration among its
  factors, a catalyst crossed with a quencher, or processes run in summer and in winter).

## 3. Counting and reporting

- "Operating choices only" = sets of the first class. Mixed sets are not counted as operating choices. For this group: number of
  studies, first choice yes / tied / no, and carbon given up above 0 (number, range), computed with the unchanged outcomes of
  `scripts/endpoint_swap/analyze_20261211.py`. No test, no pooling.
- The near-tie sentence of the main text ("sets in which every condition was an operating choice") counts near-tie sets whose whole set
  is of the first class. This replaces the per-near-tie labels of section 5 of the step-2b protocol for the manuscript counts; where the
  two differ it is listed in the classification file with the reason.
- Reported in Section S10 as one sentence marked as an analysis added after the results were known, and as one column of Table S13
  (operating choice / not / mixed).

## 4. How the classification is made

- The model classifies all 52 sets from the records; a separate instance classified the same sets from the class lists of
  Section 2, without the earlier labels. Differences are settled against the records, and each settled case is listed with
  its reason in `data/tables/endpoint_swap_operating_split_20261214.csv`.
- The class of every set is fixed before the counts of section 3 are computed.

## Correction (14 December 2026, 22:39)

The separate instance was started at 21:55 with the class lists of Section 2 in its brief, four minutes before this file was saved (21:59); the model's own classification began at 22:03. The class lists were therefore fixed before any set was classified. The two classifications agree for all 52 sets.
