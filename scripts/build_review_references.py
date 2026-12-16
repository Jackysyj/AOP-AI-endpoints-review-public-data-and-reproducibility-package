#!/usr/bin/env python3
"""Number DOI-tagged citations in a manuscript draft and build its reference list.

Usage:
  python3 scripts/build_review_references.py SOURCE.md OUTPUT.md [--old manuscript/critical_review_draft_20261022.md]

SOURCE.md cites as [doi:10.xxxx/yyy] or [doi:A; doi:B]. Citations are numbered in
order of first appearance and rewritten as [1] or [1, 2]. Reference lines are taken
from the old draft's reference list when the DOI is there (already checked on
2026-10-22), otherwise from the literature library catalog
(works.csv). A DOI found in neither place
stops the build. Any "## References" section in SOURCE.md is replaced.
"""
import argparse
import os
import csv
import re
import sys
from pathlib import Path

LIB = Path(os.environ.get("AOP_LITLIB", Path.home() / "research/literature_library")) / "catalog/works.csv"
TAG = re.compile(r"\[(doi:[^\]]+)\]")

# 2026-12-14: titles whose chemical subscripts the library catalog stored as separate
# words (the Crossref <sub> markup was flattened to spaces, e.g. "TiO 2"). Each title was
# compared with its Crossref record; subscripts are written as Unicode subscripts, as in
# the main text. A pair is applied only where the wrong text is present, so the build
# keeps working once the catalog itself is corrected.
TITLE_FIX = {
    "10.1515/ijcre-2015-0220": [("UV/TiO 2 Process", "UV/TiO₂ Process")],
    "10.1039/d5ra04088d": [("TiO 2 -enhanced", "TiO₂-enhanced")],
    "10.1080/09593330.2024.2310525": [("nano-Fe 3 O 4 : modelling", "nano-Fe₃O₄: modelling")],
    "10.1021/acs.est.5c07324": [("Cu@Al 2 O 3 from", "Cu@Al₂O₃ from")],
}


def fix_line(doi: str, line: str) -> str:
    for wrong, right in TITLE_FIX.get(doi.lower(), []):
        line = line.replace(wrong, right)
        assert right in line, (doi, right)
    return line


def old_refs(path: Path) -> dict[str, str]:
    refs = {}
    text = path.read_text(encoding="utf-8")
    body = text.split("## References", 1)[1] if "## References" in text else ""
    for line in body.splitlines():
        m = re.match(r"\d+\.\s+(.*https://doi\.org/(\S+))\s*$", line.strip())
        if m:
            refs[m.group(2).lower().rstrip(".")] = m.group(1).strip()
    return refs


def lib_refs() -> dict[str, str]:
    refs = {}
    for r in csv.DictReader(open(LIB, encoding="utf-8")):
        if not r["doi"]:
            continue
        names = []
        for a in [x.strip() for x in r["authors"].split(";") if x.strip()]:
            if "," in a:
                fam, giv = [p.strip() for p in a.split(",", 1)]
                names.append(f"{giv} {fam}".strip())
            else:
                names.append(a)
        auth = "; ".join(names[:10]) + ("; et al." if len(names) > 10 else "")
        vol = r["volume"]
        iss = f" ({r['issue']})" if r["issue"] else ""
        pages = f", {r['pages']}" if r["pages"] else ""
        volpart = f", {vol}{iss}{pages}" if vol else (pages if pages else "")
        import html as _html
        r = {**r, "title": _html.unescape(r["title"]), "journal": _html.unescape(r["journal"])}
        end = lambda x: x if x.rstrip().endswith((".", "?", "!")) else x + "."  # no "et al.." or "?."
        refs[r["doi"].lower()] = (f"{end(auth)} {end(r['title'])} {r['journal']} {r['year']}{volpart}. "
                                  f"https://doi.org/{r['doi']}")
    return refs


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("output")
    ap.add_argument("--old", default="manuscript/critical_review_draft_20261022.md")
    ap.add_argument("--extra", default=None,
                    help="JSON {doi: reference line} for sources read but not yet in the library catalog")
    a = ap.parse_args()
    text = Path(a.source).read_text(encoding="utf-8").split("\n## References", 1)[0].rstrip() + "\n"
    old, lib = old_refs(Path(a.old)), lib_refs()
    if a.extra:
        import json
        extra = {k.lower(): v for k, v in json.load(open(a.extra, encoding="utf-8")).items()}
        lib = {**extra, **lib}
    order: list[str] = []

    def num(m: re.Match) -> str:
        dois = [d.strip()[4:].strip().lower().rstrip(".") for d in m.group(1).split(";")]
        out = []
        for d in dois:
            if d not in order:
                order.append(d)
            out.append(order.index(d) + 1)
        return "[" + ", ".join(str(n) for n in out) + "]"

    body = TAG.sub(num, text)
    missing = [d for d in order if d not in old and d not in lib]
    if missing:
        print("DOIs with no reference line (add them to the library catalog first):", *missing, sep="\n  ")
        return 1
    tidy = lambda x: re.sub(r"\?\.(?=\s)", "?", x.replace("et al..", "et al."))  # punctuation of reused lines
    refs = [f"{i}. {fix_line(d, tidy(old.get(d) or lib[d]))}" for i, d in enumerate(order, 1)]
    Path(a.output).write_text(body + "\n## References\n\n" + "\n".join(refs) + "\n", encoding="utf-8")
    src = {"old draft": sum(d in old for d in order), "library": sum(d not in old for d in order)}
    print(f"{len(order)} references ({src}); wrote {a.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
