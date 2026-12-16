#!/usr/bin/env python3
"""W3 tables and field estimates (protocol protocols/2026-12-13_wet_check_scope_protocol.md, sections 5 and 10, and
"Changes after review"). One command, from the project root (or the build computer mirror root), needs numpy:
    python scripts/wet_checks/estimate_w3.py
Inputs: scripts/wet_checks/frame_w3.json, records/*.json (as read), adjudication_changes.json (settled values,
applied here; the records stay as read), checks/*.json (checker verdicts, for agreement), the coded tables and the
estimator functions of scripts/sample100_20261122/estimate.py (imported, unchanged).
Outputs: data/wet_checks/w3_*_20261213.csv and wetcheck_reproduce_O1_20261213.txt. Deterministic: the
bootstrap uses estimate.bootstrap's fixed seed; rows are sorted; floats are rounded."""
import copy, csv, json, re, statistics, sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WD = ROOT / "scripts/wet_checks"
OUT = ROOT / "data/wet_checks"
TAG = "20261213"
sys.path.insert(0, str(ROOT / "scripts/sample100_20261122"))
sys.path.insert(0, str(ROOT / "scripts/figures"))
import estimate as es  # noqa: E402
import env_common as ec  # noqa: E402
import recode_common as rc  # noqa: E402
from ci import wilson  # noqa: E402

DIMS = ["water", "pollutant", "material", "scale"]
OUTCOMES = [("O1", "wet_any"), ("O2", "transfer_any"), ("O2w", "transfer_water"), ("O2p", "transfer_pollutant"),
            ("O2m", "transfer_material"), ("O2s", "transfer_scale"), ("O3", "same_system_only"),
            ("O4", "transfer_unclear"), ("O5", "outside_range_any"), ("O6", "ai_prediction_checked"),
            # added after the results were seen (protocol Change 6, dispatcher's request): a check set with a W3
            # 'different' that also has at least one W5 pair whose predicting_model is the AI model
            ("O7", "transfer_set_with_ai_pair"), ("O7w", "water_transfer_set_with_ai_pair"),
            ("O7p", "pollutant_transfer_set_with_ai_pair"), ("O7m", "material_transfer_set_with_ai_pair"),
            ("O7s", "scale_transfer_set_with_ai_pair")]
OKEYS = [k for k, _ in OUTCOMES]


# ---------- records and settlement ----------
def set_path(obj, path, value):
    keys = path.split(".")
    for k in keys[:-1]:
        obj = obj[int(k)] if isinstance(obj, list) else obj[k]
    last = keys[-1]
    if isinstance(obj, list):
        obj[int(last)] = value
    else:
        obj[last] = value


def get_path(obj, path):
    for k in path.split("."):
        obj = obj[int(k)] if isinstance(obj, list) else obj[k]
    return obj


def load_records():
    recs = {p.stem: json.load(open(p, encoding="utf-8")) for p in sorted((WD / "records").glob("*.json"))}
    settled = copy.deepcopy(recs)
    fp = WD / "adjudication_changes.json"
    changes = json.load(open(fp, encoding="utf-8")) if fp.exists() else []
    for c in changes:
        r = settled[c["id"]]
        if c.get("op") == "replace_record":
            settled[c["id"]] = c["to"]
            continue
        cs = next(s for s in r["check_sets"] if s["set_id"] == c["set_id"]) if c.get("set_id") else r
        assert get_path(cs, c["path"]) == c["from"], (c["id"], c.get("set_id"), c["path"], get_path(cs, c["path"]))
        set_path(cs, c["path"], c["to"])
    return recs, settled, changes


def study_outcomes(rec):
    """O1-O6 for a study with a wet check (records exist only for those)."""
    sets = rec["check_sets"]
    o = {"O1": 1}
    dimv = [{d: s["W3"][d]["value"] for d in DIMS} for s in sets]
    o["O2"] = int(any(v == "different" for dv in dimv for v in dv.values()))
    for d, k in zip(DIMS, ["O2w", "O2p", "O2m", "O2s"]):
        o[k] = int(any(dv[d] == "different" for dv in dimv))
    o["O3"] = int(all(v == "same" for dv in dimv for v in dv.values()))
    o["O4"] = int(not o["O2"] and not o["O3"])
    o["O5"] = int(any(s["W4"].get("value") == "outside" for s in sets))
    o["O6"] = int(any(p.get("predicting_model") == "ai_model" for s in sets for p in (s["W5"].get("pairs") or [])))
    ai = [any(p.get("predicting_model") == "ai_model" for p in (s["W5"].get("pairs") or [])) for s in sets]
    o["O7"] = int(any(a and any(v == "different" for v in dv.values()) for a, dv in zip(ai, dimv)))
    for d, k in zip(DIMS, ["O7w", "O7p", "O7m", "O7s"]):
        o[k] = int(any(a and dv[d] == "different" for a, dv in zip(ai, dimv)))
    return o


# ---------- estimation ----------
def domain_fns():
    """(name, sample dom(r), census filter, 53 filter, outcomes)."""
    el = lambda r: int(r["eligible"])
    wet = lambda r: int(r["eligible"]) * int(r["O1"])
    cl = lambda r: int(r["eligible"]) * int(r["claim_practical_application"])
    ncl = lambda r: int(r["eligible"]) * (1 - int(r["claim_practical_application"]))
    cwet = lambda r: cl(r) * int(r["O1"])
    nwet = lambda r: ncl(r) * int(r["O1"])
    c_cl = lambda r: ec.claim(r, "practical_application")
    c_wet = lambda r: r["O1"] == 1
    return [
        ("all eligible", el, lambda r: True, OKEYS),
        ("with a wet check", wet, c_wet, OKEYS[1:]),
        ("claims practical application", cl, c_cl, ["O1", "O2", "O2w"]),
        ("no practical-application claim", ncl, lambda r: not c_cl(r), ["O1", "O2", "O2w"]),
        ("claims practical application, with a wet check", cwet, lambda r: c_cl(r) and r["O1"] == 1, ["O2", "O2w"]),
        ("no practical-application claim, with a wet check", nwet, lambda r: (not c_cl(r)) and r["O1"] == 1, ["O2", "O2w"]),
    ]


def pct(x):
    return "" if x is None or x != x else f"{100 * x:.1f}"


def estimate_rows(sample, missing, cen, all53, strata_label):
    rows = []
    for dname, dom, cfilt, outs in domain_fns():
        cset = [r for r in cen if cfilt(r)]
        dset53 = [r for r in all53 if cfilt(r)]
        n_read = sum(dom(r) for r in sample) + len(cset)
        small = dname.startswith(("claims", "no practical")) and n_read < 10
        for key in outs:
            cy, ce = sum(r[key] for r in cset), len(cset)
            sk = sum(dom(r) * int(r[key]) for r in sample)
            k53 = sum(r[key] for r in dset53)
            row = {"strata": strata_label, "domain": dname, "outcome": key, "outcome_name": dict(OUTCOMES)[key],
                   "studies_read_in_domain": n_read, "sample_k": sk, "sample_n": sum(dom(r) for r in sample),
                   "census_k": cy, "census_n": ce, "the53_k": k53, "the53_n": len(dset53)}
            l53, h53 = wilson(k53, len(dset53)) if dset53 else (float("nan"), float("nan"))
            row.update({"the53_pct": pct(k53 / len(dset53)) if dset53 else "", "the53_ci_low": pct(l53), "the53_ci_high": pct(h53)})
            if small:
                row.update({"note": "fewer than 10 studies read in the domain: counts only"})
                rows.append(row)
                continue
            n_s = sum(dom(r) for r in sample)
            if sk in (0, n_s):
                row["note"] = (f"sample has {sk} of {n_s} in the domain: the linearized interval reflects only domain-size "
                               "variation, not uncertainty in the frame part; read frame_ci and the bounds")
            P, V, E, n_dom, pf, vf, Ef = es.design_estimate(sample, cen_y=cy, cen_e=ce, ykey=key, dom=dom)
            lo, hi, neff = es.wilson_eff(P, V, n_dom + ce)
            flo, fhi, _ = es.wilson_eff(pf, vf, n_dom)
            blo, bhi = es.bootstrap(sample, cy, ce, key, dom)
            row.update({"field_pct": pct(P), "field_ci_low": pct(lo), "field_ci_high": pct(hi),
                        "boot_low": pct(blo), "boot_high": pct(bhi), "n_eff": f"{neff:.1f}",
                        "population_size_est": f"{E:.1f}", "frame_only_pct": pct(pf), "frame_ci_low": pct(flo),
                        "frame_ci_high": pct(fhi)})
            if dname == "all eligible" and missing:
                for tag, y in (("low", 0), ("high", 1)):
                    extra = [{**{k: y for k in OKEYS}, "sid": s, "stratum": h, "eligible": 1, "treat": 1,
                              "claim_practical_application": 1} for s, h in missing]
                    Pb, *_ = es.design_estimate(sample + extra, cen_y=cy, cen_e=ce, ykey=key, dom=dom)
                    row[f"bound_{tag}_pct"] = pct(Pb)
                row["bound_n_missing"] = len(missing)
            rows.append(row)
    return rows


# ---------- gaps ----------
# W5 pairs whose two values are not on one scale (left out of the difference summary; listed with metric_kind)
NOT_COMPARABLE = {"M066": "assay call (0/1) set against a predicted probability"}


def pair_rows(settled, frame):
    out = []
    for sid in sorted(settled):
        r = settled[sid]
        prim = None
        cands = []
        for s in r["check_sets"]:
            for i, p in enumerate(s["W5"].get("pairs") or []):
                meas = p.get("measured")
                if meas is None and p.get("measured_replicates"):
                    meas = statistics.mean(p["measured_replicates"])
                pred = p.get("predicted")
                d = rel = None
                u = (p.get("unit") or "").strip().lower()
                kind = ("not_comparable" if sid in NOT_COMPARABLE else "percent" if u in ("%", "percent", "% removal", "pct")
                        else "fraction" if u == "fraction" else "log" if u.startswith(("lg", "log")) else "other")
                if isinstance(pred, (int, float)) and isinstance(meas, (int, float)) and kind != "not_comparable":
                    d = (meas - pred) * (100 if kind == "fraction" else 1)
                    rel = (d / pred * 100) if pred and kind == "other" else None
                cands.append((s, i, p, pred, meas, d, rel, kind))
        for s, i, p, *_ in cands:
            if s["W1"].get("value") == "recommended_optimum" and p.get("predicting_model") == "ai_model":
                prim = (s["set_id"], i)
                break
        if prim is None:
            for s, i, p, *_ in cands:
                if p.get("predicting_model") == "ai_model":
                    prim = (s["set_id"], i)
                    break
        if prim is None and cands:
            prim = (cands[0][0]["set_id"], cands[0][1])
        for s, i, p, pred, meas, d, rel, kind in cands:
            out.append({"id": sid, "part": frame[sid]["part"], "census46": frame[sid]["census46"], "set_id": s["set_id"],
                        "pair": i + 1, "primary": int(prim == (s["set_id"], i)), "W1": s["W1"].get("value"),
                        "condition": p.get("condition", ""), "metric": p.get("metric", ""), "unit": p.get("unit", ""),
                        "predicted": pred, "measured": "" if meas is None else round(meas, 6),
                        "predicting_model": p.get("predicting_model"), "source": p.get("source"),
                        "metric_kind": kind, "percent_metric": int(kind in ("percent", "fraction")),
                        "d_measured_minus_predicted": "" if d is None else round(d, 4),
                        "abs_d": "" if d is None else round(abs(d), 4),
                        "relative_pct": "" if rel is None else round(rel, 4),
                        "locators": " ".join(f"{e.get('file')}{e.get('locator', '')}" for e in p.get("evidence", []))})
    return out


def describe(vals):
    vals = sorted(vals)
    if not vals:
        return {"n": 0}
    q = statistics.quantiles(vals, n=4, method="inclusive") if len(vals) > 1 else [vals[0]] * 3
    return {"n": len(vals), "median": round(statistics.median(vals), 2), "q1": round(q[0], 2), "q3": round(q[2], 2),
            "min": round(vals[0], 2), "max": round(vals[-1], 2)}


def write_csv(path, rows, fields=None):
    fields = fields or list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    frame = {f["id"]: f for f in json.load(open(WD / "frame_w3.json", encoding="utf-8"))}
    recs, settled, changes = load_records()
    assert set(recs) == set(frame), sorted(set(frame) ^ set(recs))
    oc = {k: study_outcomes(r) for k, r in settled.items()}
    notes = {k: (r.get("d3_original_note") or {}).get("value") for k, r in settled.items()}

    # sample and uncertain rows (all studies read, eligible or not)
    samp = list(csv.DictReader(open(ROOT / "data/tables/sample100_coded_20261122.csv", encoding="utf-8")))
    unc = list(csv.DictReader(open(ROOT / "data/tables/uncertain15_coded_20261207.csv", encoding="utf-8")))
    zero = {k: 0 for k in OKEYS}

    def row_of(r, part):
        o = dict(zero)
        if r["eligible"] == "1" and r["wet_check_any"] == "1":
            o = oc[r["sid"]]
        elif r["sid"] in oc:
            raise SystemExit(f"{r['sid']} has a W3 record but is not an eligible study with a wet check")
        return {"part": part, "id": r["sid"], "doi": r["DOI"], "stratum": r["stratum"], "eligible": int(r["eligible"]),
                "treat": int(r["treat"]), "claim_practical_application": int(r["claim_practical_application"]),
                "wet_check_any_table": int(r["wet_check_any"]), **o}
    s_rows = [row_of(r, "sample") for r in samp]
    u_rows = [{**row_of(r, "uncertain"), "stratum": es.UNC_STRATUM} for r in unc]
    es.N_H[es.UNC_STRATUM] = es.UNC_N
    all53, cen = es.census_rows()
    cenkeys = {r["key"] for r in cen}
    for r in all53:
        r.update(oc.get(r["key"], dict(zero)))
        assert (r["key"] in oc) == bool(rc.vals(r, "D3") - {"none_found"})

    # reproduce O1
    rep = [f"sample (eligible): {sum(r['O1'] for r in s_rows if r['eligible'])}/{sum(r['eligible'] for r in s_rows)}",
           f"uncertain stratum (eligible, settled): {sum(r['O1'] for r in u_rows if r['eligible'])}/{sum(r['eligible'] for r in u_rows)}",
           f"census stratum: {sum(r['O1'] for r in cen)}/{len(cen)}",
           f"the 53: {sum(r['O1'] for r in all53)}/{len(all53)}",
           f"O1 agrees with the coded tables' wet_check_any for every sampled study: "
           f"{all(r['O1'] == (r['wet_check_any_table'] if r['eligible'] else 0) for r in s_rows + u_rows)}"]
    (OUT / f"wetcheck_reproduce_O1_{TAG}.txt").write_text("\n".join(rep) + "\n", encoding="utf-8")
    print("\n".join(rep))

    # estimate inputs (enough to recompute by hand)
    nh = Counter(r["stratum"] for r in s_rows + u_rows)
    inputs = []
    for r in s_rows + u_rows:
        N = es.N_H[r["stratum"]]
        inputs.append({**{k: r[k] for k in ("part", "id", "doi", "stratum", "eligible", "treat", "claim_practical_application")},
                       "N_h": N, "n_h": nh[r["stratum"]], "weight": f"{N / nh[r['stratum']]:.6f}", **{k: r[k] for k in OKEYS}})
    for r in sorted(all53, key=lambda x: x["key"]):
        inputs.append({"part": "census" if r["key"] in cenkeys else "the53_not_census", "id": r["key"], "doi": r["doi"],
                       "stratum": "census" if r["key"] in cenkeys else "", "eligible": 1, "treat": int(bool(ec.treat(r))),
                       "claim_practical_application": int(bool(ec.claim(r, "practical_application"))),
                       "N_h": "", "n_h": "", "weight": "1" if r["key"] in cenkeys else "", **{k: r[k] for k in OKEYS}})
    write_csv(OUT / f"wetcheck_estimate_inputs_{TAG}.csv", inputs)

    # estimates: ten strata (reported design), nine strata; sensitivity without no_model_check_found
    ids = {r["sid"]: r for r in csv.DictReader(open(ROOT / "data/field_sample/ids.csv", encoding="utf-8"))}
    miss9 = [(s, ids[s]["stratum"]) for s in es.NOT_OBTAINED]
    miss10 = miss9 + [(s, es.UNC_STRATUM) for s in es.NOT_OBTAINED_UNC]
    est = estimate_rows(s_rows + u_rows, miss10, cen, all53, "ten strata (census + 9 frame strata + uncertain)")
    est += estimate_rows(s_rows, miss9, cen, all53, "nine strata (census + 9 frame strata)")
    nomc = sorted(k for k, v in notes.items() if v == "no_model_check_found")
    if nomc:
        z = lambda r: {**r, **zero} if r["id" if "id" in r else "key"] in nomc else r
        est += estimate_rows([z(r) for r in s_rows + u_rows], miss10, [z(r) for r in cen], [z(r) for r in all53],
                             f"sensitivity: ten strata, outcomes 0 for {len(nomc)} studies noted no_model_check_found")
    # sensitivity readings of a settled rule (sensitivity_w3.json: [{"label", "changes": [same format as settlements]}])
    sp = WD / "sensitivity_w3.json"
    for sc in (json.load(open(sp, encoding="utf-8")) if sp.exists() else []):
        alt = copy.deepcopy(settled)
        for c in sc["changes"]:
            cs = next(s for s in alt[c["id"]]["check_sets"] if s["set_id"] == c["set_id"])
            assert get_path(cs, c["path"]) == c["from"], ("sensitivity", c["id"], c["set_id"], c["path"])
            set_path(cs, c["path"], c["to"])
        oca = {k: study_outcomes(r) for k, r in alt.items()}
        sw = lambda r, k: {**r, **oca[r[k]]} if r[k] in oca else r  # noqa: E731
        est += estimate_rows([sw(r, "id") for r in s_rows + u_rows], miss10, [sw(r, "key") for r in cen],
                             [sw(r, "key") for r in all53],
                             f"sensitivity: ten strata, {sc['label']} ({len({c['id'] for c in sc['changes']})} studies)")
    write_csv(OUT / f"wetcheck_estimates_{TAG}.csv", est)

    # per study and per check
    per_study = []
    drw = json.load(open(WD / "checker_draw.json", encoding="utf-8")) if (WD / "checker_draw.json").exists() else {}
    fullset = set(sum(drw.get("full_check", {}).values(), []))
    targset = {p.stem for p in (WD / "checker_packets").glob("*.json")} - fullset if (WD / "checker_packets").exists() else set()
    for k in sorted(settled):
        f = frame[k]
        figp = sum(1 for s in settled[k]["check_sets"] for p in (s["W5"].get("pairs") or []) if p.get("source") == "figure_read")
        lvl = "full" if k in fullset else "targeted" if k in targset else "program_only"
        per_study.append({"id": k, "part": f["part"], "doi": f["doi"], "stratum": f["stratum"], "census46": f["census46"],
                          "reader": recs[k].get("reader_id"), "n_check_sets": len(settled[k]["check_sets"]),
                          "original_D3_status": f["D3_status"], "original_D3_value": f["D3_value"], **oc[k],
                          "d3_original_note": notes[k], "check_level": lvl, "figure_read_pairs": figp,
                          "figure_read_values_checked": int(lvl == "full") if figp else "",
                          "settled_changes": sum(1 for c in changes if c["id"] == k)})
    write_csv(OUT / f"wetcheck_per_study_{TAG}.csv", per_study)
    per_check, evid = [], []

    def evs(where, k, sidd, it):
        for e in it.get("evidence", []) or []:
            evid.append({"id": k, "set_id": sidd, "item": where, "file": e.get("file", ""), "locator": e.get("locator", ""),
                         "quote": e.get("quote", ""), "figure_read": int(bool(e.get("figure_read"))), "image": e.get("image", "")})

    for k in sorted(settled):
        for s in settled[k]["check_sets"]:
            row = {"id": k, "part": frame[k]["part"], "set_id": s["set_id"],
                   "original_d3_values": ";".join(s.get("original_d3_values", [])), "description": s.get("description", ""),
                   "W1": s["W1"].get("value"), "W1_status": s["W1"].get("status"), "model_tested": s["W1"].get("model_tested"),
                   "n_conditions": s["W2"].get("n_conditions"), "replicates": s["W2"].get("replicates"),
                   "n_replicates": s["W2"].get("n_replicates", ""), "W2_status": s["W2"].get("status")}
            for d in DIMS:
                row[d] = s["W3"][d]["value"]
                row[f"{d}_status"] = s["W3"][d]["status"]
                row[f"{d}_detail"] = s["W3"][d].get("detail", "")
                evs(f"W3.{d}", k, s["set_id"], s["W3"][d])
            row.update({"W4": s["W4"].get("value"), "W4_status": s["W4"].get("status"), "W4_detail": s["W4"].get("detail", ""),
                        "W5_status": s["W5"].get("status"), "n_pairs": len(s["W5"].get("pairs") or []),
                        "endpoint": ";".join(s["W6"].get("endpoint") or []),
                        "six_at_check": ";".join(s["W6"].get("six_at_check") or []), "W6_status": s["W6"].get("status")})
            for w in ("W1", "W2", "W4", "W6"):
                evs(w, k, s["set_id"], s[w])
            for i, p in enumerate(s["W5"].get("pairs") or []):
                evs(f"W5.pair{i + 1}", k, s["set_id"], p)
            row["locators"] = " ".join(sorted({f"{e['file']}{e['locator']}" for e in evid if e["id"] == k and e["set_id"] == s["set_id"]}))
            per_check.append(row)
    write_csv(OUT / f"wetcheck_per_check_{TAG}.csv", per_check)
    write_csv(OUT / f"wetcheck_evidence_{TAG}.csv", evid)

    # predicted vs measured, description only
    pairs = pair_rows(settled, frame)
    write_csv(OUT / f"wetcheck_gap_pairs_{TAG}.csv", pairs)
    summ = []
    for grp, flt in [("sample", lambda p: p["part"] == "sample"), ("the 53", lambda p: p["part"] == "coded53")]:
        for src, sf in [("printed values (text or table)", lambda p: p["source"] != "figure_read"),
                        ("all, including figure-read", lambda p: True)]:
            prim = [p for p in pairs if p["primary"] and flt(p) and sf(p) and p["d_measured_minus_predicted"] != ""]
            for kind, kf, val in [("percent or fraction metric: d in percentage points", lambda p: p["percent_metric"] == 1, "d_measured_minus_predicted"),
                                  ("percent or fraction metric: |d| in percentage points", lambda p: p["percent_metric"] == 1, "abs_d"),
                                  ("log-scale metric: d in log units", lambda p: p["metric_kind"] == "log", "d_measured_minus_predicted"),
                                  ("other units: relative difference, %", lambda p: p["metric_kind"] == "other" and p["relative_pct"] != "", "relative_pct")]:
                vals = [float(p[val]) for p in prim if kf(p)]
                summ.append({"group": grp, "values": src, "measure": kind, **describe(vals)})
    write_csv(OUT / f"wetcheck_gap_summary_{TAG}.csv", summ, ["group", "values", "measure", "n", "median", "q1", "q3", "min", "max"])

    # item counts (unweighted): sample, census, the 53
    cnt = []
    groups = [("sample", lambda k: frame[k]["part"] == "sample"), ("census", lambda k: frame[k]["census46"] == "1"),
              ("the 53", lambda k: frame[k]["part"] == "coded53")]
    for gname, gf in groups:
        ks = [k for k in sorted(settled) if gf(k)]
        sets = [s for k in ks for s in settled[k]["check_sets"]]
        c = Counter()
        for s in sets:
            c[("check sets", "all")] += 1
            c[("W1", s["W1"].get("value"))] += 1
            c[("W1 model_tested", s["W1"].get("model_tested"))] += 1
            c[("W2 replicates", s["W2"].get("replicates"))] += 1
            n = s["W2"].get("n_conditions")
            c[("W2 n_conditions", "1" if n == 1 else "2-5" if isinstance(n, int) and n <= 5 else "6 or more" if isinstance(n, int) else "not stated")] += 1
            for d in DIMS:
                c[(f"W3 {d}", s["W3"][d]["value"])] += 1
            c[("W4", s["W4"].get("value"))] += 1
            c[("W5 status", s["W5"].get("status"))] += 1
            for e in s["W6"].get("endpoint") or []:
                c[("W6 endpoint", e)] += 1
            for e in s["W6"].get("six_at_check") or []:
                c[("W6 six_at_check", e)] += 1
        for k in ks:
            c[("studies", "all")] += 1
            c[("d3_original_note", notes[k])] += 1
            for o in OKEYS:
                c[(f"study outcome {o}", "yes")] += oc[k][o]
        for (item, val), n in sorted(c.items(), key=lambda x: (x[0][0], str(x[0][1]))):
            cnt.append({"group": gname, "unit": "study" if item.startswith(("studies", "d3_", "study")) else "check set",
                        "item": item, "value": val, "count": n})
    write_csv(OUT / f"wetcheck_item_counts_{TAG}.csv", cnt)

    # agreement before settlement (checker verdicts)
    # full check = the random draw of checker_draw.json (Change 2 item 1); targeted = W3 'different' and W4 'outside'
    draw = json.load(open(WD / "checker_draw.json", encoding="utf-8")) if (WD / "checker_draw.json").exists() else {}
    full = set(sum(draw.get("full_check", {}).values(), []))
    agr, studs = Counter(), defaultdict(set)
    for p in sorted((WD / "checks").glob("*.json")) if (WD / "checks").exists() else []:
        ck = json.load(open(p, encoding="utf-8"))
        mode = "full" if ck["id"] in full else "targeted"
        for v in ck.get("verdicts", []):
            i = re.sub(r"pair\d+", "pair", v["item"])
            agr[(mode, i, v["verdict"])] += 1
            studs[(mode, i)].add(ck["id"])
    arows = []
    for mode in ("full", "targeted"):
        for i in sorted({i for m, i, _ in agr if m == mode}):
            a, d, c = (agr[(mode, i, v)] for v in ("agree", "disagree", "cannot_verify_from_cited_blocks"))
            arows.append({"check": mode, "item": i, "studies": len(studs[(mode, i)]), "entries": a + d + c, "agree": a,
                          "disagree": d, "cannot_verify": c, "agree_pct": f"{100 * a / max(1, a + d + c):.1f}"})
    write_csv(OUT / f"wetcheck_agreement_{TAG}.csv", arows,
              ["check", "item", "studies", "entries", "agree", "disagree", "cannot_verify", "agree_pct"])
    for r in est:
        if r["strata"].startswith("ten") and "field_pct" in r:
            print(f"{r['domain'][:45]:45s} {r['outcome']:4s} {r['field_pct']:>5s} [{r['field_ci_low']}, {r['field_ci_high']}] "
                  f"frame {r['frame_only_pct']} census {r['census_k']}/{r['census_n']} sample {r['sample_k']}/{r['sample_n']} "
                  f"53 {r['the53_k']}/{r['the53_n']}" + (f" bounds {r.get('bound_low_pct')}-{r.get('bound_high_pct')}" if r.get("bound_low_pct") else ""))


if __name__ == "__main__":
    main()
