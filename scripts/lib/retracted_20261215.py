"""Records retracted by 14 December 2026 are not eligible.

Checked against Crossref (`updated-by` of type retraction) for every record of the sampling frame and every cited or
coded study: data/human_second_reader/reference_status_20261214/ (scripts in scripts/checks/reference_status_20261214/).

Two records carry a retraction:
  10.1016/j.envres.2021.112359  a coded study, screened eligible, a census unit of the field estimate; retraction notice
                                10.1016/j.envres.2026.126334 (Crossref record created 2026-12-07). Under the rule it is
                                not eligible: it leaves the coded studies (53 -> 52), the screened-eligible records
                                (734 -> 733) and the census stratum (46 -> 45). The sampled strata do not change.
  10.1016/j.jwpe.2023.103959    a drawn record of the uncertain stratum (U15), already coded not eligible on its full
                                text; it stays a drawn, read, not-eligible unit, so that stratum does not change.

Every script that forms the coded studies, the screened-eligible records or the census stratum filters with
`drop_retracted()` / `is_retracted()` here, so the rule is applied in one place.
"""

RETRACTED = {
    "10.1016/j.envres.2021.112359": "10.1016/j.envres.2026.126334",
}
# already not eligible on its content; listed for completeness, not filtered (the uncertain stratum keeps it)
RETRACTED_NOT_FILTERED = {"10.1016/j.jwpe.2023.103959"}


def doi_key(doi: str) -> str:
    """Record key used under data/coded_studies (DOI with '.' and '/' written as '_')."""
    return doi.lower().replace("/", "_").replace(".", "_")


RETRACTED_KEYS = {doi_key(d) for d in RETRACTED}


def is_retracted(doi_or_key: str) -> bool:
    s = (doi_or_key or "").strip().lower()
    return s in RETRACTED or s in RETRACTED_KEYS


def drop_retracted(rows, field="doi"):
    """Rows (dicts) without the retracted records, matched on `field` (a DOI or a record key)."""
    return [r for r in rows if not is_retracted(r.get(field, ""))]
