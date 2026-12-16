#!/usr/bin/env python3
"""Rules of the w2 protocol (protocols/2026-12-13_sample_headline_removal_protocol.md, sections 2.1, 2.2 and 11 A-E)
applied by program to one reader record. Readers list what is printed; this module picks the headline value and the
concentration class. Standard library only (runs on the reading computer with python3.11 and on the build computer with the project env).

headline(rec) -> dict:
  hr_status, metric (study level, reader's), metric5 (parent / color / toc_cod / rate_constant / other), in_domain
  (reported and the selected entry is parent, lumped_parent_class or color), value (selected number), selected entry
  fields (target, system, printed, form, basis, time, water, figure_read), from_complete_words, ge90/ge95/ge99,
  tocod_pairs (also_printed TOC/DOC/COD removals with a number), problems (rule violations found).
conc(rec, hl) -> dict: conc_status, conc_class (mg_per_L_or_more, ug_per_L, ng_per_L, not_single_compound,
  spans_classes, or the status when not reported), mg_L_low, mg_L_high, entry used, problems.
"""
import re

PC = {"parent", "lumped_parent_class", "color"}
STATUS = {"reported", "not_found", "ambiguous", "not_applicable"}
METRICS = {"parent", "lumped_parent_class", "color", "toc_cod", "rate_constant", "model_score", "cost_or_energy",
           "compiled_or_simulated", "other", "none"}
FORMS = {"exact", "greater_than", "about", "up_to", "range", "remaining", "complete_words"}
WATERS = {"synthetic_or_pure", "spiked_real_water", "real_wastewater", "not_stated"}
UNITS = {"mg_L", "ug_L", "ng_L", "g_L", "ppm", "ppb", "M", "mM", "uM", "nM", "other"}

# Standard atomic weights (IUPAC 2021 abridged, conventional values), for molar masses from formulas (protocol 2.2).
AW = {"H": 1.008, "He": 4.0026, "Li": 6.94, "B": 10.81, "C": 12.011, "N": 14.007, "O": 15.999, "F": 18.998,
      "Na": 22.990, "Mg": 24.305, "Al": 26.982, "Si": 28.085, "P": 30.974, "S": 32.06, "Cl": 35.45, "K": 39.098,
      "Ca": 40.078, "Ti": 47.867, "V": 50.942, "Cr": 51.996, "Mn": 54.938, "Fe": 55.845, "Co": 58.933, "Ni": 58.693,
      "Cu": 63.546, "Zn": 65.38, "As": 74.922, "Se": 78.971, "Br": 79.904, "Mo": 95.95, "Ag": 107.87, "Cd": 112.41,
      "Sn": 118.71, "Sb": 121.76, "I": 126.90, "Ba": 137.33, "La": 138.91, "Ce": 140.12, "W": 183.84, "Hg": 200.59,
      "Pb": 207.2, "Bi": 208.98, "Gd": 157.25}


def molar_mass(formula):
    """Molar mass of a formula like C10H11N3O3S, Ca(OH)2, C16H18ClN3S·3H2O (hydrate with '.' or '·')."""
    f = formula.replace(" ", "").replace("·", ".").replace("•", ".")
    total = 0.0
    for part in f.split("."):
        m = re.match(r"^(\d+)(.*)$", part)
        mult, part = (int(m.group(1)), m.group(2)) if m else (1, part)
        total += mult * _mass(part)
    return round(total, 3)


def _mass(f):
    """Formula without hydrate dots: elements with counts, nested () or [] groups with counts."""
    toks = re.findall(r"[A-Z][a-z]?|\d+|[()\[\]]", f)
    if "".join(toks) != f:
        raise ValueError(f"cannot parse formula {f!r}")
    pos = 0

    def group():
        nonlocal pos
        total = 0.0
        while pos < len(toks):
            t = toks[pos]
            if t in ")]":
                pos += 1
                return total
            pos += 1
            if t in "([":
                v = group()
            elif t.isdigit():
                raise ValueError(f"number without element in {f!r}")
            else:
                if t not in AW:
                    raise KeyError(f"unknown element {t} in {f}")
                v = AW[t]
            n = 1
            if pos < len(toks) and toks[pos].isdigit():
                n = int(toks[pos])
                pos += 1
            total += v * n
        return total

    return group()


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def entry_value(e):
    """Number used for one entry (protocol 2.1 rule 4 and 11 A). Returns (value, problem or None)."""
    f, n, nh = e.get("form"), num(e.get("number")), num(e.get("number_high"))
    if f == "complete_words":
        return 100.0, None
    if f in ("exact", "greater_than", "about", "up_to"):
        return (n, None) if n is not None else (None, f"form {f} without number")
    if f == "remaining":
        return (100.0 - n, None) if n is not None else (None, "remaining without number")
    if f == "range":
        sc = e.get("range_scope")
        if sc == "within":
            return (n, None) if n is not None else (None, "range without lower end")
        if sc == "across":
            return (nh, None) if nh is not None else (None, "range across without upper end")
        return None, f"range with scope {sc!r}"
    return None, f"unknown form {f!r}"


def metric5(m):
    return {"parent": "parent", "lumped_parent_class": "parent", "color": "color", "toc_cod": "toc_cod",
            "rate_constant": "rate_constant"}.get(m, "other")


def headline(rec):
    hr = (rec.get("fields") or {}).get("HR") or {}
    st, m = hr.get("status"), hr.get("metric")
    out = {"hr_status": st, "metric": m, "metric5": metric5(m), "in_domain": 0, "value": None, "sel_target": "",
           "sel_system": "", "sel_printed": "", "sel_form": "", "sel_basis": "", "sel_time": "", "sel_water": "",
           "sel_figure_read": "", "sel_locator": "", "from_complete_words": 0, "ge90": 0, "ge95": 0, "ge99": 0,
           "tocod_pairs": [], "problems": []}
    P = out["problems"]
    if st not in STATUS:
        P.append(f"HR status {st!r}")
    if m not in METRICS:
        P.append(f"HR metric {m!r}")
    vals = hr.get("values") or []
    for e in vals:
        if e.get("form") not in FORMS:
            P.append(f"form {e.get('form')!r}")
        if e.get("water") not in WATERS:
            P.append(f"water {e.get('water')!r}")
        if e.get("basis") not in ("measured", "predicted", "unclear"):
            P.append(f"basis {e.get('basis')!r}")
        if e.get("form") == "range" and e.get("range_scope") == "unclear" and st == "reported":
            P.append("range of unclear scope in a reported HR (should be ambiguous)")
    if st != "reported":
        return out
    pcv = [e for e in vals if e.get("metric") in PC]
    use = pcv or [e for e in vals if e.get("metric") == "toc_cod"]
    if not use:
        P.append("reported HR without usable values")
        return out
    # rule 3: within each (target, system) keep measured entries when there are any
    groups = {}
    for e in use:
        groups.setdefault(((e.get("target") or "").strip().lower(), (e.get("system") or "").strip().lower()), []).append(e)
    kept = []
    for g in groups.values():
        meas = [e for e in g if e.get("basis") == "measured"]
        kept += meas if meas and any(e.get("basis") == "predicted" for e in g) else g
    best, bv = None, None
    for e in kept:  # rule 5: highest; on a tie a printed number is preferred to complete_words
        v, prob = entry_value(e)
        if prob:
            P.append(prob)
            continue
        if bv is None or v > bv or (v == bv and best.get("form") == "complete_words" and e.get("form") != "complete_words"):
            best, bv = e, v
    if best is None:
        return out
    sel_metric = best.get("metric")
    out.update(value=round(bv, 4), sel_target=best.get("target", ""), sel_system=best.get("system", ""),
               sel_printed=best.get("printed", ""), sel_form=best.get("form", ""), sel_basis=best.get("basis", ""),
               sel_time=best.get("time", ""), sel_water=best.get("water", ""), sel_figure_read=int(bool(best.get("figure_read"))),
               sel_locator=";".join(f"{x.get('file')}{x.get('locator')}" for x in best.get("evidence") or []),
               from_complete_words=int(best.get("form") == "complete_words"))
    if sel_metric in PC:
        out.update(in_domain=1, ge90=int(bv >= 90), ge95=int(bv >= 95), ge99=int(bv >= 99))
        for a in hr.get("also_printed") or []:
            if a.get("metric") == "toc_cod":
                av, _ = entry_value(a) if a.get("form") else (num(a.get("number")), None)
                out["tocod_pairs"].append({"tocod_printed": a.get("printed", ""), "tocod_value": av,
                                           "tocod_target": a.get("target", "")})
    return out


FACT = {"mg_L": 1.0, "ppm": 1.0, "ug_L": 1e-3, "ppb": 1e-3, "ng_L": 1e-6, "g_L": 1e3}
MOLAR = {"M": 1e3, "mM": 1.0, "uM": 1e-3, "nM": 1e-6}  # times molar mass (g/mol) gives mg/L


def to_mg_L(x, unit, mw):
    if x is None:
        return None
    if unit in FACT:
        return x * FACT[unit]
    if unit in MOLAR and mw:
        return x * MOLAR[unit] * mw
    return None


def cls(c):
    if c is None:
        return None
    return "mg_per_L_or_more" if c >= 1 else ("ug_per_L" if c >= 1e-3 else "ng_per_L")


def conc(rec, hl):
    c = (rec.get("fields") or {}).get("CONC") or {}
    st = c.get("status")
    out = {"conc_status": st, "conc_class": st or "", "mg_L_low": None, "mg_L_high": None, "conc_target": "",
           "conc_printed": "", "conc_unit": "", "conc_basis": "", "conc_mw": None, "conc_mw_source": "", "conc_lumped": 0,
           "conc_figure_read": 0, "conc_locator": "", "problems": []}
    P = out["problems"]
    if st not in STATUS:
        P.append(f"CONC status {st!r}")
        return out
    if st != "reported":
        return out
    if c.get("not_single_compound"):
        out["conc_class"] = "not_single_compound"
        return out
    ents = c.get("entries") or []
    if not ents:
        P.append("reported CONC without entries")
        out["conc_class"] = "problem"
        return out
    # the entry of the selected headline target; else the first entry
    t = (hl.get("sel_target") or "").strip().lower()
    e = next((x for x in ents if (x.get("target") or "").strip().lower() == t), ents[0]) if t else ents[0]
    unit = e.get("unit")
    if unit not in UNITS:
        P.append(f"unit {unit!r}")
    mw = num(e.get("molar_mass"))
    if unit in MOLAR:
        if e.get("mw_source") == "formula" and e.get("formula"):
            try:
                mw = molar_mass(e["formula"])
            except Exception as err:  # noqa: BLE001
                P.append(f"formula {e.get('formula')!r}: {err}")
                mw = None
        elif e.get("mw_source") != "printed" or mw is None:
            P.append("molar unit without molar mass")
    lo = to_mg_L(num(e.get("number")), unit, mw)
    hi = to_mg_L(num(e.get("number_high")), unit, mw) if e.get("number_high") not in (None, "") else lo
    out.update(conc_target=e.get("target", ""), conc_printed=e.get("printed", ""), conc_unit=unit or "",
               conc_basis=e.get("basis", ""), conc_mw=mw, conc_mw_source=e.get("mw_source") or "",
               conc_lumped=int(bool(e.get("lumped"))), conc_figure_read=int(bool(e.get("figure_read"))),
               conc_locator=";".join(f"{x.get('file')}{x.get('locator')}" for x in e.get("evidence") or []),
               mg_L_low=None if lo is None else round(lo, 6), mg_L_high=None if hi is None else round(hi, 6))
    if lo is None:
        P.append("concentration not convertible")
        out["conc_class"] = "problem"
        return out
    a, b = cls(lo), cls(hi)
    out["conc_class"] = a if a == b else "spans_classes"
    return out


if __name__ == "__main__":
    for f, v in (("C10H11N3O3S", 253.28), ("C16H18ClN3S", 319.85), ("Ca(OH)2", 74.09), ("C16H18ClN3S·3H2O", 373.9),
                 ("C22H24N2O8", 444.44), ("K2S2O8", 270.32), ("[Fe(CN)6]", 211.95)):
        print(f, molar_mass(f), "expected about", v)
