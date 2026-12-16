# -*- coding: utf-8 -*-
"""Model-side refit, step 2: fit parent and carbon on each eligible design table, find each model's optimum in the
factorial box, compare, bootstrap; and evaluate the authors' own polynomial equations the same way.

Rules (fixed before any fit): protocols/2026-12-13_endpoint_refit_protocol.md, sections 3-10 (model, fit statistics,
exact optimum by face enumeration with a grid check, search region, the pre-set outputs, residual bootstrap, authors'
equations, summary).
Inputs (all inside endpoint_refit/, so that folder is enough to run it):
  out_20261214_b1b2b3/eligibility.csv and designs/<id>.csv   (from build_designs_20261213.py; eligible studies only)
  design_specs_20261214.json                                (factor names, units, box, operating or not)
  fit_inputs_20261214/swap_rows.csv                         (endpoint-swap result per study, prep_swap_rows_20261214.py)
  fit_inputs_20261214/paper_equations_20261214.json         (authors' equations as printed; optional)
Outputs (--out, default endpoint_refit/fit_20261214/):
  fit_stats.csv            protocol section 4, per study and endpoint
  optima.csv               protocol section 7 item 1-2, one row per study and factor (refit)
  results.csv              protocol sections 7 and 8, one row per study (refit), with the endpoint-swap result beside it
  paper_equations.csv      protocol section 9, one row per study (used or why not), items 1-4 and a transcription check
  paper_equation_optima.csv  as optima.csv, for the authors' equations
  summary.csv              protocol section 10 counts and ranges
  run_info.txt             inputs with SHA-256, numpy version, seed, B
Usage (build computer, project environment):
  OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
  python -I endpoint_refit/scripts/fit_refit_20261214.py
Run from the repository (mirror) root. Prints FIT_DONE at the end.
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")  # single thread: identical floating-point results run to run

import argparse, csv, hashlib, json, sys
from itertools import combinations, product
from pathlib import Path

import numpy as np

REFIT = Path(__file__).resolve().parents[1]
SEED = 20261213        # protocol section 8
B_BOOT = 2000          # protocol section 8
SAME_TOL = 0.05        # protocol section 7 item 2: each operating factor within 5 % of its range
POOR_Q2 = 0.5          # protocol section 4
TIE_TOL = 1e-6         # protocol section 5
GRID_TOL = 0.01        # protocol section 5
GRID_MAX_POINTS = 250000
H_MAX = 0.9999         # protocol section 8
FACTOR_KIND = {"A354": "catalyst preparation variables"}   # all others: operating conditions of the treatment


def fmt(x):
    if x is None:
        return ""
    if isinstance(x, (bool, np.bool_)):
        return str(bool(x))
    if isinstance(x, (int, np.integer)):
        return str(int(x))
    if isinstance(x, str):
        return x
    x = float(x)
    if not np.isfinite(x):
        return "nan" if np.isnan(x) else ("inf" if x > 0 else "-inf")
    if x == 0:
        return "0"
    return f"{x:.6g}"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def terms(k, form):
    """Same term order as build_designs_20261213.py: () intercept, (i,) linear, (i, i) square, (i, j) interaction."""
    t = [()] + [(i,) for i in range(k)]
    if form in ("quadratic", "main+squares"):
        t += [(i, i) for i in range(k)]
    if form == "quadratic":
        t += [(i, j) for i, j in combinations(range(k), 2)]
    return t


def feats(Z, tt):
    out = np.ones((Z.shape[0], len(tt)))
    for c, t in enumerate(tt):
        for i in t:
            out[:, c] *= Z[:, i]
    return out


def quad_from_beta(beta, tt, k):
    """beta (S, p) -> c (S,), g (S, k), Bm (S, k, k) with f(z) = c + g.z + z'Bm z."""
    beta = np.atleast_2d(beta)
    S = beta.shape[0]
    c = np.zeros(S)
    g = np.zeros((S, k))
    Bm = np.zeros((S, k, k))
    for col, t in enumerate(tt):
        b = beta[:, col]
        if len(t) == 0:
            c += b
        elif len(t) == 1:
            g[:, t[0]] += b
        elif t[0] == t[1]:
            Bm[:, t[0], t[0]] += b
        else:
            Bm[:, t[0], t[1]] += b / 2
            Bm[:, t[1], t[0]] += b / 2
    return c, g, Bm


def qeval(c, g, Bm, Z):
    """f at points Z (S, m) for S models (c, g, Bm batched over S)."""
    return c + np.einsum("si,si->s", g, Z) + np.einsum("si,sij,sj->s", Z, Bm, Z)


def maximize(c, g, Bm, linear_only):
    """Exact maximum of S quadratics over [-1, 1]^m by face enumeration (protocol section 5).
    Returns z (S, m), f (S,), and for each model the list of (f, z, flat) candidates (used for S == 1 only)."""
    S, m = g.shape
    cand_f, cand_z, cand_flat = [], [], []
    for face in product((-1.0, 1.0, None), repeat=m):
        free = [i for i, v in enumerate(face) if v is None]
        fix = [i for i, v in enumerate(face) if v is not None]
        z = np.zeros((S, m))
        for i in fix:
            z[:, i] = face[i]
        flat = np.zeros(S, dtype=bool)
        ok = np.ones(S, dtype=bool)
        if free:
            if linear_only:
                continue
            A = 2 * Bm[:, free][:, :, free]
            rhs = -g[:, free]
            if fix:
                sfix = np.array([face[i] for i in fix])
                rhs = rhs - 2 * np.einsum("sij,j->si", Bm[:, free][:, :, fix], sfix)
            try:
                zf = np.linalg.solve(A, rhs[..., None])[..., 0]
            except np.linalg.LinAlgError:
                zf = np.zeros((S, len(free)))
                for s in range(S):
                    sol, *_ = np.linalg.lstsq(A[s], rhs[s], rcond=None)
                    if np.linalg.norm(A[s] @ sol - rhs[s]) > 1e-9 * max(1.0, np.linalg.norm(rhs[s])):
                        ok[s] = False
                    elif np.linalg.matrix_rank(A[s]) < len(free):
                        flat[s] = True
                    zf[s] = sol
            z[:, free] = zf
            ok &= np.all(np.abs(zf) <= 1 + 1e-9, axis=1)
            z = np.clip(z, -1.0, 1.0)
        f = qeval(c, g, Bm, z)
        f = np.where(ok, f, -np.inf)
        cand_f.append(f)
        cand_z.append(z)
        cand_flat.append(flat)
    F = np.stack(cand_f, axis=1)            # (S, faces)
    Zc = np.stack(cand_z, axis=1)           # (S, faces, m)
    FL = np.stack(cand_flat, axis=1)
    fmax = F.max(axis=1)
    near = F >= fmax[:, None] - TIE_TOL
    norm = np.where(near, np.linalg.norm(Zc, axis=2), np.inf)
    best = np.argmin(norm, axis=1)          # nearest to the box centre among ties
    zbest = Zc[np.arange(S), best]
    fbest = F[np.arange(S), best]
    return zbest, fbest, (F, Zc, FL, near)


def point_optimum(c, g, Bm, linear_only):
    """S == 1, with the full tie rule (nearest the centre, then lexicographically smallest coded vector) and a flag."""
    z, f, (F, Zc, FL, near) = maximize(c[None], g[None], Bm[None], linear_only)
    idx = np.where(near[0])[0]
    pts = sorted(((round(float(np.linalg.norm(Zc[0, j])), 12), tuple(np.round(Zc[0, j], 12)), j) for j in idx))
    j0 = pts[0][2]
    distinct = {tuple(np.round(Zc[0, j], 6)) for j in idx}
    nonunique = len(distinct) > 1 or bool(FL[0, idx].any())
    return Zc[0, j0], float(F[0, j0]), nonunique


def grid_points(m):
    """Protocol section 5: per operating factor M equally spaced points, M the largest odd number <= 101 with M^m <= 250000."""
    M = 101
    while M ** m > GRID_MAX_POINTS:
        M -= 2
    axis = np.linspace(-1.0, 1.0, M)
    G = np.array(list(product(axis, repeat=m))) if m else np.zeros((1, 0))
    return G, M


def load_csv(p):
    return list(csv.DictReader(open(p, encoding="utf-8")))


def write_csv(p, header, rows):
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        for r in rows:
            w.writerow([fmt(r.get(h)) for h in header])


def fit_ols(X, y):
    Q, R = np.linalg.qr(X)
    beta = np.linalg.solve(R, Q.T @ y)
    h = np.sum(Q ** 2, axis=1)
    return beta, h


def fit_stats(X, y, beta, h):
    n, p = X.shape
    e = y - X @ beta
    sse = float(e @ e)
    sst = float(((y - y.mean()) ** 2).sum())
    ok = h < H_MAX
    press = float(((e[ok] / (1 - h[ok])) ** 2).sum())
    return {"n": n, "p": p, "R2": 1 - sse / sst, "adj_R2": 1 - (sse / (n - p)) / (sst / (n - 1)),
            "resid_sd": (sse / (n - p)) ** 0.5, "loo_rmse": (press / ok.sum()) ** 0.5, "Q2": 1 - press / sst,
            "n_h_ge_0.9999": int((~ok).sum()), "poor_fit": 1 - press / sst < POOR_Q2}


def compare(zP, zC, Pq, Cq, rate):
    """Protocol section 7 items 2-3 for S pairs of optima (coded, operating factors); Pq and Cq are (c, g, Bm) batches."""
    frac = np.abs(zP - zC) / 2                      # coded range is 2
    same = np.all(frac <= SAME_TOL + 1e-12, axis=1)
    dist = np.sqrt(np.mean(frac ** 2, axis=1))
    P_at_P, P_at_C = qeval(*Pq, zP), qeval(*Pq, zC)
    C_at_P, C_at_C = qeval(*Cq, zP), qeval(*Cq, zC)
    c_up = C_at_C - C_at_P
    p_up = (P_at_P - P_at_C) / P_at_P * 100 if rate else P_at_P - P_at_C
    return frac, same, dist, c_up, p_up, (P_at_P, P_at_C, C_at_P, C_at_C)


def region(Pgrid, Cgrid, pmax):
    """Protocol section 7 item 4 for one model pair: grid points with parent >= min(max, 100) - 1."""
    thr = min(pmax, 100.0) - 1.0
    mask = Pgrid >= thr
    if not mask.any():
        return 0.0, None, None, None
    cv = Cgrid[mask]
    return float(mask.mean()), float(cv.min()), float(cv.max()), float(cv.max() - cv.min())


def q(v):
    v = np.asarray([x for x in v if x is not None and np.isfinite(x)], dtype=float)
    if v.size == 0:
        return None, None
    lo, hi = np.quantile(v, [0.025, 0.975])
    return float(lo), float(hi)


def paper_quad(eq, facs, box_mid, box_half, endpoint):
    """Authors' equation as a quadratic in our coded variables (all k factors): exact by evaluation at 0, +/-e_i,
    e_i + e_j (the equation has degree <= 2 and our coding is linear in the actual values)."""
    sym = eq["symbols"]          # symbol -> {"factor": name, "centre": c, "step": s}; paper variable = (actual - c) / s
    idx = {f["name"]: i for i, f in enumerate(facs)}
    tl = eq[endpoint]["terms"]
    for coef, t in tl:
        assert t == "" or sum(2 if "^2" in u else 1 for u in t.split("*")) <= 2, (t, "degree above 2")
    k = len(facs)

    def f(z):
        actual = box_mid + z * box_half
        v = {s: (actual[idx[d["factor"]]] - d["centre"]) / d["step"] for s, d in sym.items()}
        tot = 0.0
        for coef, t in tl:
            val = float(coef)
            if t:
                for u in t.split("*"):
                    val *= v[u[:-2]] ** 2 if u.endswith("^2") else v[u]
            tot += val
        return tot

    e = np.eye(k)
    c = f(np.zeros(k))
    g = np.array([(f(e[i]) - f(-e[i])) / 2 for i in range(k)])
    Bm = np.zeros((k, k))
    for i in range(k):
        Bm[i, i] = (f(e[i]) + f(-e[i])) / 2 - c
    for i, j in combinations(range(k), 2):
        Bm[i, j] = Bm[j, i] = (f(e[i] + e[j]) - c - g[i] - g[j] - Bm[i, i] - Bm[j, j]) / 2
    # check the quadratic reproduces the equation at a few other points
    rng = np.random.default_rng(1)
    for _ in range(5):
        z = rng.uniform(-1.5, 1.5, k)
        assert abs(f(z) - (c + g @ z + z @ Bm @ z)) <= 1e-7 * max(1.0, abs(f(z))), "equation is not quadratic"
    return c, g, Bm, f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--designs", default=str(REFIT / "out_20261214_b1b2b3"))
    ap.add_argument("--specs", default=str(REFIT / "design_specs_20261214.json"))
    ap.add_argument("--swap", default=str(REFIT / "fit_inputs_20261214/swap_rows.csv"))
    ap.add_argument("--equations", default=str(REFIT / "fit_inputs_20261214/paper_equations_20261214.json"))
    ap.add_argument("--out", default=str(REFIT / "fit_20261214"))
    ap.add_argument("--boot", type=int, default=B_BOOT)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    specs = json.loads(Path(a.specs).read_text(encoding="utf-8"))
    swap = {r["id"]: r for r in load_csv(a.swap)}
    eqs = json.loads(Path(a.equations).read_text(encoding="utf-8")) if Path(a.equations).exists() else {}
    elig = [r for r in load_csv(Path(a.designs) / "eligibility.csv") if r["eligible"] == "True"]

    stats_rows, opt_rows, res_rows, peq_rows, peq_opt_rows = [], [], [], [], []
    for er in elig:
        sid = er["id"]
        facs = specs[sid]["factors"]
        k = len(facs)
        op = [i for i, f in enumerate(facs) if f.get("operating", True)]
        m = len(op)
        lo = np.array([f["box_low"] for f in facs], dtype=float)
        hi = np.array([f["box_high"] for f in facs], dtype=float)
        mid, half = (lo + hi) / 2, (hi - lo) / 2
        rows = load_csv(Path(a.designs) / "designs" / f"{sid}.csv")
        Z = np.array([[float(r[f"coded_{i + 1}"]) for i in range(k)] for r in rows])
        yP = np.array([float(r["parent"]) for r in rows])
        yC = np.array([float(r["carbon"]) for r in rows])
        rate = rows[0]["parent_kind"] == "rate"
        fig = sum(r["parent_figure_read"] == "True" or r["carbon_figure_read"] == "True" for r in rows)
        form = er["model"]
        tt = terms(k, form)
        X = feats(Z, tt)
        n, p = X.shape
        bP, hP = fit_ols(X, yP)
        bC, hC = fit_ols(X, yC)
        stP, stC = fit_stats(X, yP, bP, hP), fit_stats(X, yC, bC, hC)
        for ep, st in (("parent", stP), ("carbon", stC)):
            stats_rows.append({"id": sid, "endpoint": ep, "model": form, **st})
        poor = stP["poor_fit"] or stC["poor_fit"]

        def restrict(cgb):
            c, g, Bm = cgb
            return c, g[:, op], Bm[:, op][:, :, op]

        Pq = restrict(quad_from_beta(bP[None], tt, k))
        Cq = restrict(quad_from_beta(bC[None], tt, k))
        lin = form == "linear"
        zP, fP, nuP = point_optimum(Pq[0][0], Pq[1][0], Pq[2][0], lin)
        zC, fC, nuC = point_optimum(Cq[0][0], Cq[1][0], Cq[2][0], lin)
        frac, same, dist, c_up, p_up, vals = compare(zP[None], zC[None], Pq, Cq, rate)

        # grid (operating factors only; others at the box centre) and the grid check
        G, M = grid_points(m)
        Zg = np.zeros((G.shape[0], k))
        Zg[:, op] = G
        Phi = feats(Zg, tt)
        Pg, Cg = Phi @ bP, Phi @ bC
        gap = max(Pg.max() - fP, Cg.max() - fC)
        assert gap <= GRID_TOL, (sid, "grid maximum above the exact maximum", gap)
        reg = (None, None, None, None) if rate else region(Pg, Cg, fP)

        # residual bootstrap (protocol section 8)
        rng = np.random.default_rng(SEED)
        def mod_res(y, b, h):
            e = y - X @ b
            r = np.where(h >= H_MAX, 0.0, e / np.sqrt(np.clip(1 - h, 1e-300, None)))
            return r - r.mean()
        rP, rC = mod_res(yP, bP, hP), mod_res(yC, bC, hC)
        n_hi = int(((hP >= H_MAX)).sum())
        idx = rng.integers(0, n, size=(a.boot, n))
        XP = np.linalg.pinv(X)
        BP = (XP @ (X @ bP + rP[idx]).T).T          # (B, p)
        BC = (XP @ (X @ bC + rC[idx]).T).T
        PqB, CqB = restrict(quad_from_beta(BP, tt, k)), restrict(quad_from_beta(BC, tt, k))
        zPB, fPB, _ = maximize(*PqB, lin)
        zCB, fCB, _ = maximize(*CqB, lin)
        fracB, sameB, distB, cupB, pupB, _ = compare(zPB, zCB, PqB, CqB, rate)
        regB = []
        worst_gap = -np.inf
        for s0 in range(0, a.boot, 50):
            sl = slice(s0, min(a.boot, s0 + 50))
            PG, CG = Phi @ BP[sl].T, Phi @ BC[sl].T
            worst_gap = max(worst_gap, float((PG.max(axis=0) - fPB[sl]).max()), float((CG.max(axis=0) - fCB[sl]).max()))
            if not rate:
                for j in range(PG.shape[1]):
                    regB.append(region(PG[:, j], CG[:, j], fPB[s0 + j]))
        assert worst_gap <= GRID_TOL, (sid, "bootstrap grid maximum above the exact maximum", worst_gap)

        xP, xC = mid[op] + zP * half[op], mid[op] + zC * half[op]
        diff_names = []
        for j, i in enumerate(op):
            f = facs[i]
            d = xC[j] - xP[j]
            big = frac[0, j] > SAME_TOL + 1e-12
            if big:
                diff_names.append(f"{f['name']} {fmt(xP[j])} -> {fmt(xC[j])} {f['unit']} ({fmt(frac[0, j] * 100)} % of range)")
            opt_rows.append({"id": sid, "factor": f["name"], "unit": f["unit"], "box_low": lo[i], "box_high": hi[i],
                             "x_parent_opt": xP[j], "x_carbon_opt": xC[j], "difference": d,
                             "fraction_of_range": frac[0, j], "differs_over_5pct": big,
                             "parent_opt_at_bound": abs(abs(zP[j]) - 1) < 1e-9, "carbon_opt_at_bound": abs(abs(zC[j]) - 1) < 1e-9})
        for i in range(k):
            if i not in op:
                opt_rows.append({"id": sid, "factor": facs[i]["name"] + " (not operating: held at the box centre)",
                                 "unit": facs[i]["unit"], "box_low": lo[i], "box_high": hi[i], "x_parent_opt": mid[i],
                                 "x_carbon_opt": mid[i], "difference": 0.0, "fraction_of_range": 0.0,
                                 "differs_over_5pct": False, "parent_opt_at_bound": False, "carbon_opt_at_bound": False})
        P_at_P, P_at_C, C_at_P, C_at_C = (float(v[0]) for v in vals)
        flags = []
        if P_at_P > 100:
            flags.append("parent prediction at its optimum above 100")
        if C_at_C > 100:
            flags.append("carbon prediction at its optimum above 100")
        if nuP:
            flags.append("parent optimum not unique")
        if nuC:
            flags.append("carbon optimum not unique")
        if poor:
            flags.append("poor fit (Q2 < 0.5: " + ", ".join(e for e, s in (("parent", stP), ("carbon", stC)) if s["poor_fit"]) + ")")
        if fig:
            flags.append(f"{fig} runs with figure-read values")
        if sid in FACTOR_KIND:
            flags.append("factors are " + FACTOR_KIND[sid])
        regs = [r for r in regB if r[1] is not None]
        sw = swap[sid]
        res_rows.append({
            "id": sid, "design": specs[sid]["design"], "factor_kind": FACTOR_KIND.get(sid, "operating conditions"),
            "parent_measure": sw["parent_type"], "carbon_measure": sw["carbon_type"], "water": sw["solution"],
            "n_runs": n, "k_factors": k, "k_operating": m, "model": form, "n_coef": p,
            "Q2_parent": stP["Q2"], "Q2_carbon": stC["Q2"], "poor_fit": poor,
            "parent_kind": "rate constant" if rate else "removal %",
            "P_at_parent_opt": P_at_P, "P_at_carbon_opt": P_at_C, "C_at_parent_opt": C_at_P, "C_at_carbon_opt": C_at_C,
            "same_optimum": bool(same[0]), "n_factors_differ": len(diff_names), "factors_differ": "; ".join(diff_names),
            "distance": dist[0], "carbon_given_up_pp": c_up[0],
            "parent_given_up": p_up[0], "parent_given_up_unit": "% of parent optimum (rate)" if rate else "pp",
            "grid_points_per_factor": M, "grid_points": G.shape[0], "grid_check_gap": gap,
            "near_max_fraction": reg[0], "near_max_C_min": reg[1], "near_max_C_max": reg[2], "near_max_C_span": reg[3],
            "near_max_note": "not applicable (parent is a rate constant)" if rate else ("" if reg[1] is not None else "no grid point"),
            "flags": "; ".join(flags),
            "boot_B": a.boot, "boot_seed": SEED, "boot_runs_h_ge_0.9999": n_hi,
            "boot_share_same": float(sameB.mean()),
            "boot_carbon_given_up_lo": q(cupB)[0], "boot_carbon_given_up_hi": q(cupB)[1],
            "boot_parent_given_up_lo": q(pupB)[0], "boot_parent_given_up_hi": q(pupB)[1],
            "boot_distance_lo": q(distB)[0], "boot_distance_hi": q(distB)[1],
            "boot_near_max_fraction_lo": None if rate else q([r[0] for r in regB])[0],
            "boot_near_max_fraction_hi": None if rate else q([r[0] for r in regB])[1],
            "boot_near_max_C_span_lo": None if rate else q([r[3] for r in regs])[0],
            "boot_near_max_C_span_hi": None if rate else q([r[3] for r in regs])[1],
            "boot_share_region_empty": None if rate else 1 - len(regs) / len(regB),
            "boot_grid_check_worst_gap": worst_gap,
            "swap_parent_best": sw["parent_best"], "swap_carbon_best": sw["carbon_best"],
            "swap_first_choice": sw["first_choice_class"], "swap_carbon_given_up_pp": sw["carbon_given_up_pp"],
        })

        # authors' own equations (protocol section 9)
        e = eqs.get(sid)
        prow = {"id": sid, "status": "not_used", "reason": "no entry" if e is None else e.get("reason", ""),
                "source": "" if e is None else e.get("source", "")}
        if e is not None and e.get("status") == "used":
            c1, g1, B1, fp = paper_quad(e, facs, mid, half, "parent")
            c2, g2, B2, fc = paper_quad(e, facs, mid, half, "carbon")
            Pe = (np.array([c1]), g1[None][:, op], B1[None][:, op][:, :, op])
            Ce = (np.array([c2]), g2[None][:, op], B2[None][:, op][:, :, op])
            ezP, efP, enuP = point_optimum(Pe[0][0], Pe[1][0], Pe[2][0], False)
            ezC, efC, enuC = point_optimum(Ce[0][0], Ce[1][0], Ce[2][0], False)
            efr, esame, edist, ecup, epup, evals = compare(ezP[None], ezC[None], Pe, Ce, rate)
            Gm = G
            PgE = c1 + Gm @ g1[op] + np.einsum("ni,ij,nj->n", Gm, B1[op][:, op], Gm)
            CgE = c2 + Gm @ g2[op] + np.einsum("ni,ij,nj->n", Gm, B2[op][:, op], Gm)
            egap = max(PgE.max() - efP, CgE.max() - efC)
            assert egap <= GRID_TOL, (sid, "paper equation: grid maximum above the exact maximum", egap)
            ereg = (None, None, None, None) if rate else region(PgE, CgE, efP)
            pref = tuple(e.get("fit_runs_prefix", ""))      # runs the authors fitted on, for the transcription check
            sel = [i for i, r in enumerate(rows) if not pref or r["label"].startswith(pref)]
            prP = np.array([fp(Z[i]) for i in sel])
            prC = np.array([fc(Z[i]) for i in sel])
            exP = efr[0]
            ediff = []
            for j, i in enumerate(op):
                f = facs[i]
                a1, a2 = mid[i] + ezP[j] * half[i], mid[i] + ezC[j] * half[i]
                big = exP[j] > SAME_TOL + 1e-12
                if big:
                    ediff.append(f"{f['name']} {fmt(a1)} -> {fmt(a2)} {f['unit']} ({fmt(exP[j] * 100)} % of range)")
                peq_opt_rows.append({"id": sid, "factor": f["name"], "unit": f["unit"], "x_parent_opt": a1,
                                     "x_carbon_opt": a2, "difference": a2 - a1, "fraction_of_range": exP[j],
                                     "differs_over_5pct": big, "parent_opt_at_bound": abs(abs(ezP[j]) - 1) < 1e-9,
                                     "carbon_opt_at_bound": abs(abs(ezC[j]) - 1) < 1e-9})
            prow.update({
                "status": "used", "variables": e["variables"],
                "check_runs": len(sel), "check_rmse_parent": float(np.sqrt(np.mean((prP - yP[sel]) ** 2))),
                "check_rmse_carbon": float(np.sqrt(np.mean((prC - yC[sel]) ** 2))),
                "check_maxabs_parent": float(np.max(np.abs(prP - yP[sel]))),
                "check_maxabs_carbon": float(np.max(np.abs(prC - yC[sel]))),
                "P_at_parent_opt": evals[0][0], "P_at_carbon_opt": evals[1][0], "C_at_parent_opt": evals[2][0],
                "C_at_carbon_opt": evals[3][0], "same_optimum": bool(esame[0]), "n_factors_differ": len(ediff),
                "factors_differ": "; ".join(ediff), "distance": edist[0], "carbon_given_up_pp": ecup[0],
                "parent_given_up": epup[0], "near_max_fraction": ereg[0], "near_max_C_min": ereg[1],
                "near_max_C_max": ereg[2], "near_max_C_span": ereg[3], "grid_check_gap": egap,
                "nonunique": enuP or enuC, "refit_same_optimum": bool(same[0]),
            })
        peq_rows.append(prow)
        print(f"{sid}: n={n} k={k} op={m} {form}; Q2 P {stP['Q2']:.3f} C {stC['Q2']:.3f}; same {bool(same[0])}; "
              f"dist {dist[0]:.3f}; C up {c_up[0]:.2f}; P up {p_up[0]:.2f}; boot same {sameB.mean():.3f}; "
              f"paper eq {prow['status']}", flush=True)

    write_csv(out / "fit_stats.csv", ["id", "endpoint", "model", "n", "p", "R2", "adj_R2", "resid_sd", "loo_rmse", "Q2",
                                      "n_h_ge_0.9999", "poor_fit"], stats_rows)
    write_csv(out / "optima.csv", ["id", "factor", "unit", "box_low", "box_high", "x_parent_opt", "x_carbon_opt",
                                   "difference", "fraction_of_range", "differs_over_5pct", "parent_opt_at_bound",
                                   "carbon_opt_at_bound"], opt_rows)
    write_csv(out / "results.csv", list(res_rows[0].keys()), res_rows)
    pk = ["id", "status", "reason", "source", "variables", "check_runs", "check_rmse_parent", "check_rmse_carbon",
          "check_maxabs_parent", "check_maxabs_carbon", "P_at_parent_opt", "P_at_carbon_opt", "C_at_parent_opt",
          "C_at_carbon_opt", "same_optimum", "n_factors_differ", "factors_differ", "distance", "carbon_given_up_pp",
          "parent_given_up", "near_max_fraction", "near_max_C_min", "near_max_C_max", "near_max_C_span",
          "grid_check_gap", "nonunique", "refit_same_optimum"]
    write_csv(out / "paper_equations.csv", pk, peq_rows)
    write_csv(out / "paper_equation_optima.csv", ["id", "factor", "unit", "x_parent_opt", "x_carbon_opt", "difference",
                                                  "fraction_of_range", "differs_over_5pct", "parent_opt_at_bound",
                                                  "carbon_opt_at_bound"], peq_opt_rows)

    # protocol section 10: counts and ranges only (no score, no cross-study average or regression)
    def rng_of(key, rows):
        v = [float(r[key]) for r in rows if r.get(key) is not None]
        return (min(v), max(v)) if v else (None, None)
    summ = []
    groups = {"all": res_rows, "printed values only": [r for r in res_rows if "figure-read" not in r["flags"]],
              "poor fit": [r for r in res_rows if r["poor_fit"]],
              "operating conditions only (without A354)": [r for r in res_rows if r["id"] not in FACTOR_KIND]}
    for gname, rs in groups.items():
        summ.append({"group": gname, "name": "studies", "value": len(rs)})
        summ.append({"group": gname, "name": "same optimum", "value": sum(r["same_optimum"] for r in rs)})
        summ.append({"group": gname, "name": "different optimum", "value": sum(not r["same_optimum"] for r in rs)})
    rs = res_rows
    for key in ("carbon_given_up_pp", "distance", "near_max_C_span", "near_max_fraction"):
        lo_, hi_ = rng_of(key, rs)
        summ.append({"group": "all", "name": f"{key} min", "value": lo_})
        summ.append({"group": "all", "name": f"{key} max", "value": hi_})
    pp = [r for r in rs if r["parent_given_up_unit"] == "pp"]
    lo_, hi_ = rng_of("parent_given_up", pp)
    summ.append({"group": "all, parent as removal", "name": "parent_given_up_pp min", "value": lo_})
    summ.append({"group": "all, parent as removal", "name": "parent_given_up_pp max", "value": hi_})
    for cls in ("yes", "tied", "no"):
        sub = [r for r in rs if r["swap_first_choice"] == cls]
        summ.append({"group": f"endpoint-swap first choice = {cls}", "name": "studies", "value": len(sub)})
        summ.append({"group": f"endpoint-swap first choice = {cls}", "name": "refit same optimum",
                     "value": sum(r["same_optimum"] for r in sub)})
    used = [r for r in peq_rows if r["status"] == "used"]
    summ.append({"group": "authors' equations", "name": "studies with both equations used", "value": len(used)})
    summ.append({"group": "authors' equations", "name": "same optimum", "value": sum(r["same_optimum"] for r in used)})
    summ.append({"group": "authors' equations", "name": "agrees with the refit on same/different",
                 "value": sum(r["same_optimum"] == r["refit_same_optimum"] for r in used)})
    write_csv(out / "summary.csv", ["group", "name", "value"], summ)

    info = [f"numpy {np.__version__}", f"python {sys.version.split()[0]}", f"seed {SEED}", f"bootstrap B {a.boot}",
            "threads " + ", ".join(f"{v}={os.environ.get(v)}" for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS",
                                                                        "VECLIB_MAXIMUM_THREADS"))]
    for pth in [Path(a.designs) / "eligibility.csv"] + [Path(a.designs) / "designs" / f"{r['id']}.csv" for r in elig] + \
               [Path(a.specs), Path(a.swap), Path(__file__)] + ([Path(a.equations)] if Path(a.equations).exists() else []):
        info.append(f"sha256 {sha(pth)}  {pth.name if pth.parent.name != 'designs' else 'designs/' + pth.name}")
    (out / "run_info.txt").write_text("\n".join(info) + "\n", encoding="utf-8")
    print("FIT_DONE")


if __name__ == "__main__":
    main()
