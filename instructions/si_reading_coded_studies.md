# Part B1: six non-AI papers on parent abatement and effect

The review argues that AI studies of AOPs mostly report how fast a target compound (the "parent") disappears,
not what remains in the water. A reviewer is likely to point to the non-AI literature that already measured
or reviewed this. Before any of these six papers is cited, it is read in full. The manuscript will add at most
one paragraph: the gap between parent abatement and effect has been reviewed and measured outside AI studies,
and for activity tied to the parent's pharmacophore, parent abatement can stand in for loss of that activity.
If a paper says otherwise, the paragraph follows the paper. Your job is to find what each paper actually says.

Read every slice of each assigned file (they are main texts; no SI was downloaded for these).

## Output: one JSON per paper at `data/uncertain_records/b1_notes/<KEY>.json`

```json
{
 "doi": "...", "key": "...", "reader_id": "...", "model": "claude-opus-5-5",
 "files_read": [{"label": "main", "path": "...", "sha256": "...", "slices_total": 9, "slices_read": [1,2,3,4,5,6,7,8,9]}],
 "figures_opened": [{"image": "<full path>", "what_seen": "..."}],
 "paper_type": "review | experimental | full_scale_study | other",
 "summary": "3-5 sentences: question, systems, endpoints, main findings, as the paper states them",
 "q1_gap": {"answer": "yes | partly | no", "explanation": "does the paper review or measure a difference between parent abatement and effect-based outcomes (toxicity, bioassay response, biological activity) after oxidative treatment? say what it found and for which systems", "evidence": [{"file": "main", "locator": "[pN.K]", "quote": "..."}]},
 "q2_surrogate": {"answer": "supports | qualifies | contradicts | not_addressed", "explanation": "does the paper state or show that for activity tied to the parent's pharmacophore (e.g. antibacterial or estrogenic activity), parent abatement can stand in for loss of that activity? under which conditions, with which exceptions (e.g. transformation products that keep the active moiety, non-specific toxicity, by-products)", "evidence": [...]},
 "other_points": [{"point": "e.g. transformation products more toxic than the parent; by-product formation (bromate, NDMA); post-treatment needed; recommendations on which bioassays", "evidence": [...]}],
 "numbers": [{"what": "e.g. % of studies with increased toxicity; estrogenic activity removal vs parent removal", "value": "...", "locator": "[pN.K]", "quote": "..."}],
 "cite_for": "one or two sentences: what this paper can be cited for, limited to what its text states",
 "do_not_cite_for": "anything a reader might assume it says but it does not",
 "library_readings": [ up to 8 items, see brief_common.md ],
 "notes": "..."
}
```

KEY is the DOI lowercased with every run of characters other than a-z and 0-9 replaced by `_`
(e.g. 10.1021/es7023302 -> `10_1021_es7023302`).

Final reply: at most 8 lines.
