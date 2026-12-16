#!/usr/bin/env python3
"""Census plus stratified-sample population estimate for the six environmental checks (scheme section 8,
protocols/sample100_scheme_20261122.md, fixed before reading).
Census stratum: the 45 coded studies (46 before ) that are in the eligible WoS population (env_common codes).
Frame: 688 studies in 9 strata, estimated from data/tables/sample100_coded_20261122.csv.
Writes data/tables/sample100_estimates_20261122.csv (nine strata) and, with the 124 uncertain records as a tenth
stratum, data/tables/sample100_estimates_10strata_20261207.csv (reported) and a sensitivity run with
the readers' eligibility codes. Run from the project root."""
import csv, math, sys
from collections import defaultdict
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/figures"))
import env_common as ec  # noqa: E402
from ci import wilson, Z95  # noqa: E402

N_H = {"a_<=2021|other": 81, "a_<=2021|persulfate": 18, "a_<=2021|photocatalysis": 79,
       "b_2022-2024|other": 74, "b_2022-2024|persulfate": 26, "b_2022-2024|photocatalysis": 95,
       "c_2025-2027|other": 126, "c_2025-2027|persulfate": 54, "c_2025-2027|photocatalysis": 135}
OUTCOMES = [("TOC or COD", "toc_cod"), ("Products identified", "products"), ("Toxicity bioassay", "bioassay"),
            ("Real water", "real_water"), ("By-products of concern", "byproducts"), ("Metal leaching", "leaching"),
            ("None of the six", "none")]
CENSUS_FN = dict(zip([k for _, k in OUTCOMES[:6]], [fn for _, fn in ec.CHECKS]))
CENSUS_FN["none"] = lambda r: ec.six(r) == 0
# Main-sample studies with no full text and not replaced (authors, 2026-11-23, decided after the fact; deviation
# record at the end of protocols/sample100_protocol_20261122.md). Point estimates use the studies coded;
# the bounds add these as eligible and claiming treatment, all with the outcome (high) or all without it (low).
NOT_OBTAINED = ["M002", "M016", "M020", "M052", "M093"]
# Tenth stratum (part B4, protocol protocols/groupB_reading_20261201.md): the 124 records
# screened uncertain, 15 drawn and read (data/tables/uncertain15_coded_20261207.csv, from
# scripts/checks/aggregate_uncertain15_20261207.py). Weight N/n over the records read; records not obtained enter the
# bounds as the five missing sample studies do. The ten-stratum estimate is the reported one; the nine-stratum
# estimate (the frame of screened-eligible records only) is kept in the SI.
UNC_STRATUM, UNC_N = "u_uncertain", 124
NOT_OBTAINED_UNC = ["U11", "U14"]


def census_rows():
    inc = {x["DOI"].lower() for x in csv.DictReader(open(ROOT / "data/tables/wos_screening_20261122.csv", encoding="utf-8"))
           if x["decision"] == "include" and x["known_coded53"] == "yes"}
    rows = ec.load()
    return rows, [r for r in rows if r["doi"].lower() in inc]


def design_estimate(sample, cen_y, cen_e, ykey, dom):
    """Ratio estimator over census + stratified frame sample. dom(r) -> 0/1 domain membership for a sampled row
    (eligible, and for the treat domain also claims treatment). Returns P, V, E, n_dom, frame-only (p, v)."""
    by = defaultdict(list)
    for r in sample:
        by[r["stratum"]].append(r)
    Yf = Ef = 0.0
    for h, rs in by.items():
        w = N_H[h] / len(rs)
        Yf += w * sum(dom(r) * int(r[ykey]) for r in rs)
        Ef += w * sum(dom(r) for r in rs)
    E = cen_e + Ef
    P = (cen_y + Yf) / E if E else float("nan")
    pf = Yf / Ef if Ef else float("nan")

    def var(R, denom):
        v = 0.0
        for h, rs in by.items():
            n, N = len(rs), N_H[h]
            z = [dom(r) * (int(r[ykey]) - R) for r in rs]
            if n > 1:
                v += N * N * (1 - n / N) * np.var(z, ddof=1) / n
        return v / denom ** 2 if denom else float("nan")

    n_dom = sum(dom(r) for r in sample)
    return P, var(P, E), E, n_dom, pf, var(pf, Ef), Ef


def wilson_eff(P, V, n_fallback):
    """Wilson interval with effective sample size n_eff = P(1-P)/V (formula evaluated at a non-integer n_eff)."""
    neff = P * (1 - P) / V if V > 0 else n_fallback
    if not neff or neff <= 0 or P != P:
        return float("nan"), float("nan"), neff
    z = Z95
    den = 1 + z * z / neff
    mid = (P + z * z / (2 * neff)) / den
    half = z * math.sqrt(P * (1 - P) / neff + z * z / (4 * neff * neff)) / den
    return max(0.0, mid - half), min(1.0, mid + half), neff


def bootstrap(sample, cen_y, cen_e, ykey, dom, reps=2000, seed=20261122):
    rng = np.random.default_rng(seed)
    by = defaultdict(list)
    for r in sample:
        by[r["stratum"]].append(r)
    out = []
    for _ in range(reps):
        Y, E = cen_y, cen_e
        for h, rs in by.items():
            idx = rng.integers(0, len(rs), len(rs))
            w = N_H[h] / len(rs)
            Y += w * sum(dom(rs[i]) * int(rs[i][ykey]) for i in idx)
            E += w * sum(dom(rs[i]) for i in idx)
        out.append(Y / E if E else np.nan)
    return np.nanpercentile(out, 2.5), np.nanpercentile(out, 97.5)


def main():
    sample = [r for r in csv.DictReader(open(ROOT / "data/tables/sample100_coded_20261122.csv", encoding="utf-8"))]
    ids = {r["sid"]: r for r in csv.DictReader(open(ROOT / "data/field_sample/ids.csv", encoding="utf-8"))}
    coded = {r["sid"] for r in sample}
    missing = [(s, ids[s]["stratum"]) for s in NOT_OBTAINED if s not in coded]
    run(sample, missing, ROOT / "data/tables/sample100_estimates_20261122.csv", "nine strata")
    unc = [r for r in csv.DictReader(open(ROOT / "data/tables/uncertain15_coded_20261207.csv", encoding="utf-8"))]
    N_H[UNC_STRATUM] = UNC_N
    missing10 = missing + [(s, UNC_STRATUM) for s in NOT_OBTAINED_UNC if s not in {r["sid"] for r in unc}]
    run(sample + unc, missing10, ROOT / "data/tables/sample100_estimates_10strata_20261207.csv", "ten strata")
    # sensitivity: eligibility of the uncertain records as their readers coded it (U03, U09 eligible; b4_adjudication_log.md)
    unc_r = [{**r, "eligible": r["eligible_reader"]} for r in unc]
    run(sample + unc_r, missing10, ROOT / "data/tables/sample100_estimates_10strata_readerE0_20261207.csv", "ten strata, reader E0")


def run(sample, missing, dst, run_name):
    def filled(y):
        """Sample plus the not-obtained studies, eligible and claiming treatment, every outcome set to y."""
        extra = [{**{o: y for _, o in OUTCOMES}, "sid": s, "stratum": h, "eligible": 1, "treat": 1}
                 for s, h in missing]
        return sample + extra
    all53, cen = census_rows()
    elig = lambda r: int(r["eligible"])
    elig_treat = lambda r: int(r["eligible"]) * int(r["treat"])
    res = []
    for domain, dom, cen_set, d53 in [("all", elig, cen, all53),
                                       ("claims treatment", elig_treat, [r for r in cen if ec.treat(r)], [r for r in all53 if ec.treat(r)])]:
        for label, key in OUTCOMES:
            fn = CENSUS_FN[key]
            cy, ce = sum(bool(fn(r)) for r in cen_set), len(cen_set)
            P, V, E, n_dom, pf, vf, Ef = design_estimate(sample, cen_y=cy, cen_e=ce, ykey=key, dom=dom)
            lo, hi, neff = wilson_eff(P, V, n_dom + ce)
            flo, fhi, fneff = wilson_eff(pf, vf, n_dom)
            blo, bhi = bootstrap(sample, cy, ce, key, dom)
            k53 = sum(bool(fn(r)) for r in d53)
            p53 = k53 / len(d53)
            l53, h53 = wilson(k53, len(d53))
            diff = pf - p53
            sd = math.sqrt(vf + p53 * (1 - p53) / len(d53))  # Wald, kept for the record (replaced in the text)
            # Newcombe-type (MOVER) interval: the frame's design-based Wilson limits and the 53's Wilson limits
            mlo = diff - math.sqrt((pf - flo) ** 2 + (h53 - p53) ** 2)
            mhi = diff + math.sqrt((fhi - pf) ** 2 + (p53 - l53) ** 2)
            bnd = {}
            for tag, y in (("low", 0), ("high", 1)):
                Pb, Vb, _, nb, *_ = design_estimate(filled(y), cen_y=cy, cen_e=ce, ykey=key, dom=dom)
                blo_, bhi_, _ = wilson_eff(Pb, Vb, nb + ce)
                bnd[tag] = (Pb, blo_ if tag == "low" else bhi_)
            res.append({"domain": domain, "outcome": label,
                        "population_pct": round(100 * P, 1), "pop_ci_low": round(100 * lo, 1), "pop_ci_high": round(100 * hi, 1),
                        "pop_boot_low": round(100 * blo, 1), "pop_boot_high": round(100 * bhi, 1),
                        "bound_n_missing": len(missing),
                        "bound_low_pct": round(100 * bnd["low"][0], 1), "bound_high_pct": round(100 * bnd["high"][0], 1),
                        "bound_low_ci_low": round(100 * bnd["low"][1], 1), "bound_high_ci_high": round(100 * bnd["high"][1], 1),
                        "population_size_est": round(E, 1), "n_eff": round(neff, 1),
                        "census_k": cy, "census_n": ce,
                        "frame_pct": round(100 * pf, 1), "frame_ci_low": round(100 * flo, 1), "frame_ci_high": round(100 * fhi, 1),
                        "frame_size_est": round(Ef, 1), "sample_n_domain": n_dom,
                        "sample_k_domain": sum(dom(r) * int(r[key]) for r in sample),
                        "coded53_k": k53, "coded53_n": len(d53), "coded53_pct": round(100 * p53, 1),
                        "coded53_ci_low": round(100 * l53, 1), "coded53_ci_high": round(100 * h53, 1),
                        "frame_minus_53_pp": round(100 * diff, 1),
                        "diff_ci_low": round(100 * mlo, 1), "diff_ci_high": round(100 * mhi, 1),
                        "diff_wald_ci_low": round(100 * (diff - Z95 * sd), 1), "diff_wald_ci_high": round(100 * (diff + Z95 * sd), 1)})
    with open(dst, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(res[0]))
        w.writeheader()
        w.writerows(res)
    print(f"--- {run_name} -> {dst.relative_to(ROOT)}")
    for r in res:
        print(f"{r['domain']:17s} {r['outcome']:24s} pop {r['population_pct']:5.1f} [{r['pop_ci_low']}, {r['pop_ci_high']}] "
              f"boot [{r['pop_boot_low']}, {r['pop_boot_high']}]  frame {r['frame_pct']:5.1f}  53: {r['coded53_pct']:5.1f}  "
              f"diff {r['frame_minus_53_pp']:+.1f} [{r['diff_ci_low']}, {r['diff_ci_high']}]  "
              f"bounds({r['bound_n_missing']}) {r['bound_low_pct']}–{r['bound_high_pct']}")


if __name__ == "__main__":
    main()
