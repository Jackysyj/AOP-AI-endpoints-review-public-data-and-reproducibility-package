#!/usr/bin/env python3
"""Assemble the 2026-11-22 revision of the critical review from its working sections.

Reads manuscript_sources/sections_*.md, puts the sections in manuscript order,
writes manuscript/critical_review_draft_20261122_src.md (DOI-tagged citations), and
reports the word count before the references (whitespace split, headings, table and
PENDING markers included).
"""
import re
import sys
from pathlib import Path

W = Path("manuscript_sources")
OUT = Path("manuscript/critical_review_draft_20261122_src.md")
OUT_TOK = Path("manuscript/critical_review_draft_20261122_tokens.md")  # before tokens are filled; read by the numbers registry

# numbers of the project's own counts are written as tokens {{prefix:name}}
# that name a row of a counts table, as in the SI (scripts/build_si_20261125.py), and are filled here.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_si_20261125 import load_tables, resolve_tokens  # noqa: E402


def blocks(path: Path) -> dict[str, str]:
    """Split a sections file into {heading line: full block text} at '## ' and '### ' headings."""
    text = path.read_text(encoding="utf-8")
    parts = re.split(r"\n(?=#{2,3} )", "\n" + text)
    out = {}
    for p in parts:
        p = p.strip("\n")
        if p:
            out[p.splitlines()[0].strip()] = p.strip() + "\n"
    return out


front = (W / "sections_front.md").read_text(encoding="utf-8").strip() + "\n"
intro = (W / "sections_intro.md").read_text(encoding="utf-8").strip() + "\n"
s = blocks(W / "sections_stable.md")
d = blocks(W / "sections_discussion.md")


def take(src: dict, heading: str) -> str:
    if heading not in src:
        sys.exit(f"missing section: {heading}")
    return src[heading]


# Environmental framing: results follow what remains in the water.
# 2026-12-11 rewrite: Methods shortened, details in SI S1 and S4
METHODS = ("## Review Scope and Methods", "### Studies examined in detail", "### Coding", "### Checks of the record",
           "### Endpoint comparison", "### Field-level estimate")
# 2026-12-10 restructure: saturation, oxidant selectivity, chemical triggers
# 2026-12-11 full rewrite: results in four steps, the loop moved from Implications to step four
# 2026-12-14: the second heading names TOC or COD instead of carbon
RESULTS = ("## Parent Removal Is Near Its Ceiling", "## TOC or COD Removal Varies Far More Than Parent Removal",
           "## What Each Process Leaves in the Water Was Mostly Not Measured", "## AI Does Not Close the Gap",
           "### A validation score answers a narrower question", "### Attribution is not reactive-species evidence",
           "### Compiled data carry the parent endpoint forward")
DISCUSSION = ("## Implications", "### An environmental evidence ladder", "### What a reviewer can ask for",
              "## Outlook")
methods = [take(s, h) for h in METHODS]
results = [take(s, h) for h in RESULTS]
discussion = [take(d, h) for h in DISCUSSION]
BACK = ("## Supporting Information", "## Use of Artificial Intelligence", "## Notes", "## Acknowledgments",
        "## Data and Code Availability")  # SI paragraph: ; Notes and Acknowledgments placeholders: 
back = [take(s, h) for h in BACK]
used = set(METHODS + RESULTS + BACK)
left = [h for h in list(s) if h not in used] + [h for h in list(d) if h not in DISCUSSION]
if left:
    sys.exit(f"sections not placed in the manuscript: {left}")

doc = "\n".join([front, intro] + methods + results + discussion + back)
OUT_TOK.write_text(doc, encoding="utf-8")
doc = resolve_tokens(doc, load_tables(), [])
OUT.write_text(doc, encoding="utf-8")
body = doc.split("\n## References")[0]
print(f"wrote {OUT}; words before references: {len(body.split())}")
print("PENDING markers:", len(re.findall(r"\[PENDING", body)))
