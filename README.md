# Data and code for "What Artificial Intelligence Optimizes in Advanced Oxidation and What Water Treatment Needs"

Public data, protocols, reader instructions, and scripts behind the review. Every number in the article and its Supporting Information (SI) is traced here to a coded value, and every coded value to a page and block of the source it was read from.

Verbatim quotations from the sources, their texts, figures, and SI files, and Web of Science abstracts and export files are not in this package, because they are under copyright.

## How to check a value

1. Find the study in `data/tables/review_source_roster_20261122.csv` (sources cited) or `data/tables/fulltext_list_20261215.csv` (321 full texts).
2. Find the coded value and its locator, for example `[p5.12]` for page 5, block 12.
3. `data/tables/files_read_20261216.csv` gives the SHA-256 of the file that was read, the converter (MinerU 4.0.9), and the version of the reading pipeline. A file with the same hash, converted with the same version, gives the same pages and blocks. Word files have no pages; their text is on page 1.

`data_dictionary.csv` gives the meaning of every column of every CSV file. `CHECKSUMS.sha256` lists the hash of every file.

## Folders

| Folder | Contents |
|:--|:--|
| `data/tables/` | Tables of the article and the SI, counts with their definitions, source roster, list of full texts, list of files read, search and screening decisions |
| `data/coded_studies/` | Coded values of the studies examined in detail, with locators (`coded_evidence.csv`), the environmental fields H1 to H12 (`env_studies.csv`), and classes derived after reading |
| `data/abstract_codes/` | Adjudication of the abstract codes; the codes are in `data/tables/abstract_six_checks_734_20261122.csv` |
| `data/field_sample/`, `data/uncertain_records/` | Draws, study numbers, and differences between readers of the field sample and of the uncertain records |
| `data/field_estimates/` | Features of each study behind the field estimates, the estimates, and the evidence ladder |
| `data/headline_removal/` | Headline removal and concentration codes (Table S14) |
| `data/wet_checks/` | Codes of the wet checks (Table S15) |
| `data/endpoint_comparison/` | Paired parent and carbon values by condition (Table S13), one JSON file for each study |
| `data/human_second_reader/` | Values re-read by the human second reader |
| `endpoint_refit/` | Design tables, refits, and their scripts (Table S16) |
| `figures/supporting/data/` | Small tables read by the figure scripts |
| `protocols/` | Protocols, coding schemes, and rules fixed before reading, with dates and later changes |
| `instructions/` | Instructions given to the readers and checkers |
| `scripts/` | Build, estimation, figure, and checking scripts |

## Notes on the data

- "The 53" in names of files and columns is the number of studies first coded in detail. One of them (10.1016/j.envres.2021.112359) was retracted in December 2026. It is left out of the coded values and of every count, so 52 remain; it still appears in the screening list (as excluded, `EX_RETRACTED`), the abstract codes, the lists of study keys and labels, and the two validation tables `ledger13_redo_20261122.csv` and `diagnostic20_redo_20261122.csv`. `coded_studies.csv` has one more row, 10.1016/j.jenvman.2026.130684, a source read with the same scheme that is not one of the 52.
- Studies are numbered M (field sample), R (reserve), A (the 734 records in abstract reading: the 733 eligible records and the study retracted later, A236), and S53 (studies examined in detail). `fulltext_list_20261215.csv` links the numbers to DOIs and accession numbers.
- In `wos_screening_20261122.csv` and `abstract_six_checks_734_20261122.csv` a DOI is printed only for the studies examined in detail; the other records are identified by their accession number.
- "Reader" means an instance of a language model (claude-opus-5-5) unless a person is named as human second reader or expert. Codes such as `W3R2` identify reader instances.
- `not_found` means not found in the files read. It does not mean that the authors did not do it.
- Columns ending in `_zh` hold the Chinese labels of the same items, used for a Chinese reading copy of the tables.

## Endpoint comparison files

Each file in `records/`, `step2/records/`, and `step2b/records/` holds `id`, `doi`, `model` (reader), `files_read` (label, SHA-256, number of slices), and `paired_sets`. A paired set holds `set_label`, `varied` (what differs between conditions), `sampling_relation` (whether both measures come from the same sample), `solution`, `carbon_dominated_by`, `values_printed`, `parent_measure`, `carbon_measure`, and `conditions`. A condition holds `label`, `settings`, the parent and carbon values with their units, and for each value its file, locator, and the flag `figure_read` (read from a figure, an estimate). Units are described as the reader recorded them.

`existing_two_condition.json` holds two sets of two conditions taken from the coded records. `candidates*.json` list the studies read in each step, and `step2b/si_needed/` names the studies whose main text points to an SI file that was not available. `figure_recheck_20261215/corrections.json` lists values read from figures that were corrected on a second look at the figures (15 December 2026); the tables in `data/tables/` use the corrected values. `endpoint_refit/design_specs_20261214.json` gives the factors, units, and levels of each design, and `endpoint_refit/fit_inputs_20261214/paper_equations_20261214.json` the published response-surface equations.

## Running the scripts

Python 3.9 with the packages in `environment.yml`. Run from the top folder of this package with `PYTHONPATH=scripts:scripts/figures:scripts/figures_20261215`.

Before drawing figures, create the folders `figures/data` and `figures/supporting/data` where they are missing.

These scripts run on this package alone; the tables they write are identical to the ones shipped:

| Script | Reproduces |
|:--|:--|
| `scripts/sample100_20261122/estimate.py` | field estimates of the six checks (`sample100_estimates_*.csv`) |
| `scripts/search/field_estimate_counts_20261123.py` | counts of the search, the screening, and the field sample |
| `scripts/sample100_20261122/compare_abstract.py` | comparison of abstract and full-text codes |
| `scripts/field_counts/build_counts_fw_20261214.py` | field estimates of the other fields, third part of Table S7 |
| `scripts/field_counts/build_counts_wcs_20261214.py` | wet checks, Table S15 |
| `scripts/endpoint_swap/analyze_20261211.py`, `analyze_step2b_20261213.py` | outcomes of the endpoint comparison behind Table S13, from the JSON files (written to `data/endpoint_comparison/`) |
| `scripts/endpoint_swap/build_replicates_20261215.py` | check with replicate runs |
| `endpoint_refit/scripts/fit_refit_20261214.py`, `make_paper_equations_20261214.py`, `summary_post_hoc_20261214.py` | refits of the design tables (`run_info.txt`, which lists the hashes of the input files, is written anew) |
| `scripts/endpoint_swap/build_refit_20261214.py` | Table S16 |
| `scripts/recode_20261122/build_ci_table.py`, `derive_selectivity_saturation_20261210.py` | intervals for the studies examined in detail; classes derived after reading |
| `scripts/checks/build_second_reader_counts_20261126.py` | counts of the human second reading |
| `scripts/pms531_pilot30/registry_counts.py` | counts of the pilot |
| `scripts/figures_20261215/fig4_left_in_water.py`, `fig5_why_gap_stays.py`, `scripts/figures/fig2_evidence_map.py`, `fig5_extraction_checks.py` | Figures 4 and 5 and two SI figures |

The other scripts are given to show how the values were made. They do not run on this package alone, because they read material that is not in it: quotations and full records (`check_records*.py`, `check_w2.py`, `check_w3.py`, `check_env_records.py`, `aggregate*.py`, `derive_w2.py`, `estimate_w2.py`, `estimate_w3.py`, `build_counts_hr_20261214.py`, `build_counts_20261212.py`, `build_counts_20261214.py`, `halide_sources_20261201.py`, `build_designs_20261213.py`), Web of Science export files (the other scripts in `scripts/search/`, `build_counts_recall_20261214.py`, `fieldest_part_a_field_estimates.py`), or the text of the article (`assemble_review_20261122.py`, `build_si_20261125.py`, `build_si_counts_20261125.py`, `build_numbers_registry_20261122.py`, `build_review_references.py`, `build_source_roster_20261122.py`, `fig2_endpoint_gap.py`, `fig3_mechanism.py`). `fig1_loop_and_ladder.py` needs Google Chrome.

## License

Scripts: MIT (`LICENSE`). Data and documents: CC BY 4.0. See `LICENSES.md`.
