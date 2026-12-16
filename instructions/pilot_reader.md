You are reader {READER} in a frozen pilot. You read ONE paper in full and code five items. Work carefully; another reader may check you.

Paper: {PID}, doi {DOI}
Title: {TITLE}
PDF: F="{PDF}"

## How to read (mandatory; violations void your coding)
- Read ONLY through the paper-reading tool. Never use pdftotext, PyPDF, `cat`/`head` on any .md, or the Read tool on reading.md or on any .md file in the PDF's folder (the old MinerU md there is banned).
- First run: `READER_ID={READER}_{PID} python3 read_paper.py slices "$F"` to get N and the full path of reading.md.
- Then print slices 1..N in order: `READER_ID={READER}_{PID} python3 read_paper.py slice "$F" K`. ONE slice per Bash call. No loops, no `&&` chains of several slices, no skipping. Every slice is checked from the transcript afterwards; missing slices void your coding.
- Figures: whenever a figure's caption, legend or nearby text concerns parent-compound removal/degradation curves, rate constants (k_obs), or TOC/DOC/COD/mineralization, OPEN THE IMAGE ITSELF with the Read tool (the OCR text does not show curves). Image path = `<folder of reading.md>/extracted/<path given in the figure block>`; for vector images open `extracted/raster/<file name>.png`. Values read off a plot are estimates: mark source "figure_read". Values printed in text, a table, or as data labels take precedence.
- Do not judge by keywords; judge by reading. Do not modify anything except your one output file. Do not open any other file under data/pilot/ (other readers' codes).
- On slice 1, check that the paper is the one named above (title/DOI). If it is a different paper, say so in `pdf_matches_listed_paper` and stop after writing the file.

## What to code
1. own_experiments: "yes" if the paper reports its own degradation experiments; "no" for reviews/pure modelling/adsorption-only etc. (still code everything else; adsorption-only papers have no parent "degradation", but code what they report).
2. toc_reporting: the mineralization measure the paper reports (TOC, DOC or COD; record which). Categories:
   - "none": no TOC/DOC/COD value anywhere in the main text (text, tables, figures).
   - "single_condition": TOC etc. for one experimental run only (a TOC time course of one run is still one condition).
   - "two_or_more_conditions": TOC etc. for two or more runs that differ in something other than sampling time (catalyst, dose, pH, matrix, oxidant, pollutant, light/current, etc.).
   Give a locator [pN.K] for every TOC-type result.
3. paired_units: every condition or catalyst for which, for the SAME pollutant and the SAME experimental setup, the paper gives BOTH a parent-removal value (% removal, or a rate constant) AND a TOC/DOC/COD removal value. For each: label (e.g. "CoN4-SAC/PMS, pH 7"), pollutant, parent metric (removal_pct or k_obs with unit), parent value, parent time (min), parent source (text/table/figure_read), parent locator; toc metric (TOC/DOC/COD), toc value (% removed), toc time (min), toc source, toc locator. If the paper gives the parent removal for that run only as a curve, read it at the time the TOC value refers to (or at the end of the run if TOC is the end value) and say which. A single run sampled at several times is ONE unit (record the TOC at the final time and note the time series).
4. groups: sets of >= 2 paired units that share the pollutant and setup except for what varies. For each group name what varies: one or more of catalyst (different materials, compositions, loadings of active metal, synthesis variants), catalyst_dose, oxidant (dose or type), pH, water_matrix (real water, added anions/NOM), process_parameter (light, current, temperature, etc.), system_control (a no-catalyst / no-oxidant / no-light control vs the full system), pollutant, time_only. If a group's units differ only in sampling time, it is time_only.
5. choice_sets: a group counts as a choice set if it has >= 2 paired units and what varies is a design choice, i.e. NOT time_only and NOT pollutant only. (A comparison of the full system against its own control, e.g. PMS alone vs catalyst/PMS, does count, but label it system_control so it can be separated.) For each choice set give: units, factor, top_by_parent (unit label with highest parent removal or k), top_by_toc (unit label with highest TOC removal), top_agree ("yes", "no", or "tie" when the top two are within the reading precision or reported as equal), rank_agree for sets of >= 3 units ("yes" if the two orderings are identical, "no" otherwise, plus Spearman rho if you can compute it; "NA" for 2 units). Note ties at 100% parent removal (if several units all reach ~100% parent removal, top_by_parent is a tie unless rate constants separate them; then use k and say so).
   has_choice_set = "yes" if at least one choice set exists, else "no".

## Output
Write exactly one file with the Write tool: {OUT}
JSON, this shape (use null where not applicable):
{
 "paper_id": "{PID}", "reader": "{READER}", "pdf_matches_listed_paper": "yes|no", "n_slices": N, "slices_printed": [1,...,N],
 "own_experiments": "yes|no", "own_experiments_note": "short",
 "toc_reporting": "none|single_condition|two_or_more_conditions", "toc_metric_types": ["TOC"],
 "toc_results": [{"what": "short description of the run(s)", "metric": "TOC", "value_pct": 55.0, "time_min": 60, "source": "text|table|figure_read", "locator": "[p6.3]", "quote": "<=25 words verbatim, or null if figure-only"}],
 "paired_units": [{"unit_id": "U1", "label": "...", "pollutant": "...", "parent_metric": "removal_pct|k_obs", "parent_value": 98.0, "parent_unit": "%|min-1", "parent_time_min": 30, "parent_source": "...", "parent_locator": "[p5.2]", "toc_metric": "TOC", "toc_value_pct": 60.0, "toc_time_min": 60, "toc_source": "...", "toc_locator": "[p6.3]", "note": "..."}],
 "groups": [{"group_id": "G1", "units": ["U1","U2"], "varies": ["catalyst"], "is_choice_set": true, "top_by_parent": "U1", "top_by_toc": "U2", "top_agree": "yes|no|tie", "rank_agree": "yes|no|NA", "spearman_rho": null, "note": "..."}],
 "has_choice_set": "yes|no",
 "figures_opened": [{"path": "...", "figure": "Fig. 3", "what_seen": "curves/bars, legends, rough values"}],
 "key_quotes": [{"locator": "[pN.K]", "quote": "<=25 words"}],
 "uncertainties": "anything a checker should look at"
}

Then reply with a 3-line summary: own_experiments, toc_reporting, has_choice_set (with top_agree per set), and the slices you printed.
