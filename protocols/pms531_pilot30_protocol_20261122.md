# Pilot: do papers on peroxymonosulfate report parent and TOC values that can be paired? (fixed on 22 November 2026, before the draw)

English version of the project's protocol. Changes made after the draw are listed at the end and marked post hoc.

## Question

The planned test asks whether the condition or catalyst that is best by parent removal is still the best by TOC. It needs papers in which two or more conditions or catalysts each have a parent removal (or rate constant) and a TOC value. The pilot estimates how many of 531 papers are of this kind, to decide whether to read all 531.

## Population and text

- The 531 papers on peroxymonosulfate of the authors' earlier study, listed publicly as P001-P531 (Zenodo 18017674, `SI_literature_list.csv`).
- The publisher's PDF of each main text, converted anew. Only main texts were at hand, so pairs given only in an SI file are missed and the count is a lower bound.

## Draw

- Simple random sample: Python `random.Random(20261122).sample(<the 531 paper ids in order>, 40)`; the first 30 are the main sample, the next 10 are reserves in the order drawn.
- A reserve is used in two cases only, with the reason recorded: the PDF cannot be converted (also not on a second attempt), or it is not the listed paper.
- Reviews and papers without experiments of their own are not replaced; they count and are recorded as such.

## What is recorded for each paper

All slices of the main text are read. Every figure whose caption, legend, or surrounding text concerns parent removal, rate, or TOC is opened as an image.

1. Experiments of the authors' own (yes or no).
2. TOC reporting: none, one condition, or two or more; the kind of measure (TOC, DOC, or COD) and its place (page and block).
3. Paired units: conditions or catalysts with, for the same pollutant and set-up, both a parent removal (or rate constant) and a TOC removal. For each: parent value, TOC value, their reaction times, source of the number (text, table, or read from a figure), and place. Values read from a figure are marked as estimates.
4. What differs between the paired units: catalyst, dose, pH, water, oxidant, or time only. TOC at several times under one condition is a time series, not a choice.
5. Choice set: at least two paired units that differ in a design choice (not only in time). For a choice set: whether the first choice by parent removal and the first choice by TOC are the same (yes, no, or tied) and, with three or more units, whether the two orders agree.

Readers decide from the text; no keyword or pattern rule decides content.

## Readers and checks

- One model reader per paper; a reading with a missing slice is void and repeated.
- A second reader independently reads every paper coded as having a choice set and five others drawn at random (seed 20261123). Differences are settled at the place in the paper, and the numbers of agreeing and differing cells are recorded.

## Threshold for reading all 531 (fixed before any data)

- Four or more choice sets in 30 papers (13%, about 70 of 531): read all 531 in the same way.
- Fewer than four: stop; the pilot counts are reported as they are, with Wilson 95% intervals.
- The share reporting TOC is compared with the 311 of 531 in the earlier study (10.1016/j.jhazmat.2026.142422) as a coarse check of the reading.

## Deviations (post hoc, 22 November 2026)

- Fifth paper of the main sample, P064 (10.1016/j.cej.2024.156981): the PDF could not be converted in two attempts and was replaced, as the rule says, by the first reserve, P269 (10.1016/j.cej.2025.159712). The analysis set is the other 29 papers and P269.
- Coding detail, definitions unchanged: (a) two more classes of what differs between paired units, `pollutant` (only the pollutant changes; not a design choice, so no choice set) and `system_control` (the full system against its own control, such as oxidant alone; a choice set under the rule, but marked, and counts without them are also reported); (b) when parent removals are all tied near 100%, the rate constant decides the first choice, and if it cannot, the choice is tied; (c) DOC and COD count with TOC, as the protocol says, and counts for TOC alone are also given. The readers' instructions are in `instructions/pilot_reader.md`.
- One more paper read twice: besides the eight papers the rule selects (three with a choice set and P510, P409, P448, P371, and P225), P269, because the count would reach the threshold of four if its batch and continuous runs were taken as one set. Agreement is reported for the eight and with P269.
- "Experiments of the authors' own": the readers' instructions asked for degradation experiments, which is narrower than the protocol. Settled by the protocol's wording, with a second column for degradation experiments; P448 and P530 are affected, the threshold is not.
