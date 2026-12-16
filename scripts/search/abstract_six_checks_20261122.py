#!/usr/bin/env python3
"""Abstract-level coding of six environmental checks in the 734 eligible studies (WoS 2026-11-22).

Scheme: protocols/abstract_six_checks_scheme_20261122.md (fixed before reading).
Run with `python3 -I`. The WoS files are downloaded, untrusted data: this script only parses them
as text. Content is coded by model readers, not by this script (project rule: no keyword or regex
judgement of content). The `check` step tests format only (JSON, allowed codes, verbatim quotes).

Subcommands
  parse        include rows + WoS records -> data/abstract_codes/{records.jsonl, batches}
  check        format check of reader outputs
  reliability  agreement and kappa, primary vs re-read sample; lists disagreements
  assemble     final codes -> data/tables/abstract_six_checks_734_20261122.csv
  calibrate    46 full-text studies vs abstract codes; population shares; Rogan-Gladen
  sheet        authors' 40-record check sheet -> data/human_second_reader/abstract_check_40_20261122.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
import sys
import textwrap
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / 'data' / 'raw' / 'wos_20261122'
SCREEN = ROOT / 'outputs' / 'tables' / 'wos_screening_20261122.csv'
WORK = ROOT / 'work' / 'abstract_checks_20261122'
OUT_CSV = ROOT / 'outputs' / 'tables' / 'abstract_six_checks_734_20261122.csv'
SHEET = ROOT / 'outputs' / 'review' / 'abstract_check_40_20261122.csv'
KEEP = ['UT', 'DI', 'TI', 'SO', 'PY', 'EA', 'DT', 'DE', 'AB']

CHECKS = ['toc_cod', 'products', 'toxicity_bioassay', 'real_water', 'byproducts_concern', 'metal_leaching']
FIELDS3 = CHECKS[:5] + ['solid_material', 'treatment_claim']
CODES = {f: {'yes', 'no', 'unclear'} for f in FIELDS3}
CODES['metal_leaching'] = {'yes', 'no', 'unclear', 'not_applicable'}
SPECIES = {'halogenated_organic', 'bromate', 'chlorate_or_perchlorate', 'nitrogenous'}
TYPES = {'predict_performance', 'optimize_conditions', 'design_or_screen', 'mechanism_insight',
         'control_or_operation', 'other'}
CLAIMS = {'practical_application', 'environmentally_friendly', 'safe_or_detoxified'}
SOURCES = {'own_experiments', 'literature_compiled', 'computational', 'plant_operation', 'unclear'}


def parse_wos(path: Path) -> list[dict]:
    recs, cur, tag = [], {}, None
    with path.open(encoding='utf-8-sig') as fh:
        for raw in fh:
            line = raw.rstrip('\n').rstrip('\r')
            if line.startswith('ER'):
                if cur:
                    recs.append(cur)
                cur, tag = {}, None
                continue
            if line[:2] in ('FN', 'VR', 'EF') and not cur:
                continue
            if line.startswith('   ') and tag:
                if tag in cur:
                    cur[tag] = cur[tag] + ' ' + line.strip()
                continue
            if len(line) >= 2 and line[:2].isalnum() and (len(line) == 2 or line[2] == ' '):
                tag = line[:2]
                if tag in KEEP:
                    cur[tag] = line[3:].strip()
                continue
    return recs


def wrap(text: str, width: int = 140) -> str:
    if not text:
        return '(none)'
    return '\n'.join(textwrap.wrap(text, width=width, break_on_hyphens=False, break_long_words=False))


def fmt_record(r: dict) -> str:
    return '\n'.join([
        f"=== {r['aid']} ===",
        f"UT: {r['UT']}",
        f"Document type: {r.get('DT', '')} | Year: {r.get('PY', '') or r.get('EA', '')} | Journal: {r.get('SO', '')}",
        'Title: ' + wrap(r.get('TI', '')),
        'Author keywords: ' + wrap(r.get('DE', '')),
        'Abstract:',
        wrap(r.get('AB', '')),
        '',
    ])


def norm(s: str) -> str:
    return ''.join((s or '').split()).lower()


def load_records() -> dict:
    return {r['aid']: r for r in map(json.loads, (WORK / 'records.jsonl').open())}


# ---------------------------------------------------------------- parse
def write_batch(d: Path, recs: list[dict], chunk: int) -> dict:
    d.mkdir(parents=True, exist_ok=True)
    files = []
    for c in range(0, len(recs), chunk):
        p = d / f'chunk_{c // chunk + 1:02d}.txt'
        p.write_text('\n'.join(fmt_record(r) for r in recs[c:c + chunk]), encoding='utf-8')
        files.append(p.name)
    return {'aids': [r['aid'] for r in recs], 'chunks': files}


def cmd_parse(a):
    inc = [r for r in csv.DictReader(SCREEN.open(encoding='utf-8')) if r['decision'] == 'include']
    wos = {}
    for f in sorted(RAW.glob('Q1_2026-11-22_*.txt')):
        for r in parse_wos(f):
            wos[r['UT']] = r
    missing = [r['UT'] for r in inc if r['UT'] not in wos]
    if missing:
        sys.exit(f'missing UT in WoS files: {missing[:5]}')
    order = list(range(len(inc)))
    random.Random(20261122).shuffle(order)
    recs = []
    for n, i in enumerate(order, 1):
        s = inc[i]
        r = {k: wos[s['UT']].get(k, '') for k in KEEP}
        r.update(aid=f'A{n:03d}', rid=s['rid'])
        recs.append(r)
    WORK.mkdir(parents=True, exist_ok=True)
    with (WORK / 'records.jsonl').open('w', encoding='utf-8') as fh:
        for r in recs:
            fh.write(json.dumps(r, ensure_ascii=False) + '\n')
    print('records', len(recs), 'with AB', sum(bool(r['AB']) for r in recs), 'with DE', sum(bool(r['DE']) for r in recs))
    man = {'primary': {}, 'reliability': {}}
    nb = 20
    sizes = [len(recs) // nb + (1 if b < len(recs) % nb else 0) for b in range(nb)]
    pos = 0
    for b, sz in enumerate(sizes):
        man['primary'][f'B{b + 1:02d}'] = write_batch(WORK / 'batches' / f'B{b + 1:02d}', recs[pos:pos + sz], 19)
        pos += sz
    k = math.ceil(len(recs) * 0.10)
    samp = sorted(random.Random(1122).sample(range(len(recs)), k))
    random.Random(2211).shuffle(samp)
    nr = 4
    rs = -(-k // nr)
    for b in range(nr):
        idx = samp[b * rs:(b + 1) * rs]
        man['reliability'][f'R{b + 1:02d}'] = write_batch(WORK / 'batches' / f'R{b + 1:02d}', [recs[i] for i in idx], 19)
    (WORK / 'manifest.json').write_text(json.dumps(man, indent=1))
    print('primary', {k: len(v['aids']) for k, v in man['primary'].items()})
    print('reliability', {k: len(v['aids']) for k, v in man['reliability'].items()})


# ---------------------------------------------------------------- check (format only)
def quote_ok(q: str, r: dict) -> bool:
    q = norm(q)
    return bool(q) and any(q in norm(r.get(f, '')) for f in ('TI', 'AB', 'DE'))


def validate(o: dict, r: dict) -> list[str]:
    p = []
    aid = o.get('aid') or o.get('rid')
    if o.get('ut') != r['UT']:
        p.append(f'{aid} ut mismatch')
    for f in FIELDS3 + ['metal_leaching']:
        v = o.get(f)
        if not isinstance(v, dict):
            p.append(f'{aid} {f} missing')
            continue
        c = v.get('code')
        if c not in CODES[f]:
            p.append(f'{aid} {f} bad code {c}')
        if c in ('yes', 'unclear') and not quote_ok(v.get('quote', ''), r):
            p.append(f'{aid} {f} quote not verbatim')
    bc = o.get('byproducts_concern') or {}
    sp = bc.get('byproduct_species') or []
    if not isinstance(sp, list) or set(sp) - SPECIES:
        p.append(f'{aid} bad species {sp}')
    if bc.get('code') == 'yes' and not sp:
        p.append(f'{aid} byproducts yes without species')
    s, m = (o.get('solid_material') or {}).get('code'), (o.get('metal_leaching') or {}).get('code')
    if (s == 'no') != (m == 'not_applicable'):
        p.append(f'{aid} solid/leaching inconsistent {s}/{m}')
    tc = o.get('treatment_claim') or {}
    if not isinstance(tc.get('types', []), list) or set(tc.get('types', [])) - TYPES:
        p.append(f"{aid} bad types {tc.get('types')}")
    ec = o.get('env_claims')
    if not isinstance(ec, list):
        p.append(f'{aid} env_claims not list')
    else:
        for c in ec:
            if c.get('type') not in CLAIMS:
                p.append(f"{aid} bad claim {c.get('type')}")
            if not quote_ok(c.get('quote', ''), r):
                p.append(f"{aid} claim quote not verbatim")
    ds = (o.get('data_source') or {}).get('values')
    if not isinstance(ds, list) or not ds or set(ds) - SOURCES:
        p.append(f'{aid} bad data_source {ds}')
    return p


def read_dir(d: Path, expected: list[str], recs: dict) -> tuple[dict, list[str]]:
    out, probs = {}, []
    for f in sorted(d.glob('chunk_*.jsonl')):
        for ln, line in enumerate(f.open(encoding='utf-8'), 1):
            if not line.strip():
                continue
            try:
                o = json.loads(line)
            except json.JSONDecodeError as e:
                probs.append(f'{f.name}:{ln} bad json {e}')
                continue
            aid = o.get('aid') or o.get('rid')
            if aid not in recs:
                probs.append(f'{f.name}:{ln} unknown id {aid}')
                continue
            if aid in out:
                probs.append(f'{f.name}:{ln} duplicate {aid}')
            o['aid'] = aid
            probs += validate(o, recs[aid])
            out[aid] = o
    miss = [x for x in expected if x not in out]
    extra = [x for x in out if x not in set(expected)]
    if miss:
        probs.append(f'missing {len(miss)}: {miss[:8]}')
    if extra:
        probs.append(f'extra {len(extra)}: {extra[:8]}')
    return out, probs


def cmd_check(a):
    recs = load_records()
    man = json.loads((WORK / 'manifest.json').read_text())
    for group in ('primary', 'reliability'):
        for b, info in man[group].items():
            if a.only and b not in a.only:
                continue
            d = WORK / 'out' / b
            if not d.exists():
                print(b, 'no output yet')
                continue
            out, probs = read_dir(d, info['aids'], recs)
            print(b, f"{len(out)}/{len(info['aids'])}", 'problems', len(probs))
            for x in probs[: (200 if a.only else 4)]:
                print('   ', x)


# ---------------------------------------------------------------- helpers for analysis
sys.path.insert(0, str(ROOT / 'scripts' / 'figures'))
Z95 = 1.959964


def wilson(k, n, z=Z95):
    if n == 0:
        return float('nan'), float('nan')
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, mid - half), min(1.0, mid + half)


def kappa(pairs):
    n = len(pairs)
    if n == 0:
        return float('nan'), float('nan')
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    return po, (float('nan') if pe == 1 else (po - pe) / (1 - pe))


def gather(group: str) -> dict:
    recs = load_records()
    man = json.loads((WORK / 'manifest.json').read_text())
    out = {}
    for b, info in man[group].items():
        o, probs = read_dir(WORK / 'out' / b, info['aids'], recs)
        if probs:
            sys.exit(f'{b}: {probs[:5]}')
        for k, v in o.items():
            v['batch'] = b
            out[k] = v
    return out


def flat(o: dict) -> dict:
    """Variables compared and tabulated (codes as written by the reader)."""
    d = {f: o[f]['code'] for f in FIELDS3 + ['metal_leaching']}
    t = set(o['treatment_claim'].get('types') or [])
    d['claim_predict_performance'] = 'yes' if 'predict_performance' in t else 'no'
    cl = {c['type'] for c in o.get('env_claims') or []}
    for c in sorted(CLAIMS):
        d['env_' + c] = 'yes' if c in cl else 'no'
    ds = set(o['data_source']['values'])
    for s in ('own_experiments', 'literature_compiled', 'computational', 'plant_operation'):
        d['data_' + s] = 'yes' if s in ds else 'no'
    return d


ADJ = WORK / 'adjudication.csv'  # aid, field, final_code, reason (written by the lead run after review)


def load_adjudication() -> dict:
    if not ADJ.exists():
        return {}
    return {(r['aid'], r['field']): r for r in csv.DictReader(ADJ.open(encoding='utf-8'))}


# ---------------------------------------------------------------- reliability
def cmd_reliability(a):
    prim, rel = gather('primary'), gather('reliability')
    recs = load_records()
    rows, dis = [], []
    keys = list(flat(next(iter(rel.values()))).keys())
    for f in keys:
        pairs = [(flat(prim[x])[f], flat(rel[x])[f]) for x in rel]
        po, k = kappa(pairs)
        bp = [(p == 'yes', q == 'yes') for p, q in pairs]
        bpo, bk = kappa(bp)
        rows.append(dict(field=f, n=len(pairs), agree=round(po, 3), kappa=None if k != k else round(k, 3),
                         agree_yes_vs_not=round(bpo, 3), kappa_yes_vs_not=None if bk != bk else round(bk, 3),
                         yes_primary=sum(p == 'yes' for p, _ in pairs), yes_reread=sum(q == 'yes' for _, q in pairs)))
        for x in rel:
            p, q = flat(prim[x])[f], flat(rel[x])[f]
            if p != q:
                dis.append((x, f, p, q))
    (WORK / 'reliability.json').write_text(json.dumps(rows, indent=1))
    for r in rows:
        print(r)
    with (WORK / 'disagreements.txt').open('w', encoding='utf-8') as fh:
        for x, f, p, q in dis:
            base = f if f in FIELDS3 + ['metal_leaching'] else None
            fh.write(f"### {x} {f}: primary={p} ({prim[x]['batch']}) reread={q} ({rel[x]['batch']})\n")
            if base:
                fh.write(f"  P quote: {prim[x][base].get('quote', '')}\n  P note: {prim[x][base].get('note', '')}\n")
                fh.write(f"  R quote: {rel[x][base].get('quote', '')}\n  R note: {rel[x][base].get('note', '')}\n")
            elif f.startswith('env_'):
                fh.write(f"  P: {prim[x].get('env_claims')}\n  R: {rel[x].get('env_claims')}\n")
            elif f.startswith('claim_'):
                fh.write(f"  P: {prim[x]['treatment_claim']}\n  R: {rel[x]['treatment_claim']}\n")
            else:
                fh.write(f"  P: {prim[x]['data_source']}\n  R: {rel[x]['data_source']}\n")
    print('disagreements', len(dis), 'records with any', len({x for x, *_ in dis}))


# ---------------------------------------------------------------- assemble
def final_codes() -> tuple[dict, dict, dict]:
    """Primary codes with adjudicated overrides (adjudication.csv). Returns (final flat, primary raw, reread raw)."""
    prim = gather('primary')
    rel = gather('reliability') if all((WORK / 'out' / b).exists() for b in
                                       json.loads((WORK / 'manifest.json').read_text())['reliability']) else {}
    adj = load_adjudication()
    fin = {}
    for x, o in prim.items():
        d = flat(o)
        for (aid, f), r in adj.items():
            if aid == x:
                d[f] = r['final_code']
        if d['solid_material'] == 'no':
            d['metal_leaching'] = 'not_applicable'
        fin[x] = d
    return fin, prim, rel


def n_yes(d):
    return sum(d[c] == 'yes' for c in CHECKS)


def cmd_assemble(a):
    fin, prim, rel = final_codes()
    recs = load_records()
    scr = {r['rid']: r for r in csv.DictReader(SCREEN.open(encoding='utf-8'))}
    s100 = {r['UT']: r['role'] for r in csv.DictReader((ROOT / 'data/tables/sample100_20261122.csv').open(encoding='utf-8'))}
    adj = load_adjudication()
    cols = ['aid', 'rid', 'UT', 'DOI', 'year', 'journal', 'title', 'aop_family', 'known_coded53', 'sample100_role']
    for c in CHECKS[:5]:
        cols += [c, c + '_quote', c + '_note']
    cols += ['byproduct_species', 'solid_material', 'solid_material_quote', 'metal_leaching', 'metal_leaching_quote',
             'metal_leaching_note', 'n_checks_yes', 'n_checks_yes_or_unclear',
             'treatment_claim', 'treatment_claim_types', 'treatment_claim_quote',
             'claim_practical_application', 'claim_practical_application_quote',
             'claim_environmentally_friendly', 'claim_environmentally_friendly_quote',
             'claim_safe_or_detoxified', 'claim_safe_or_detoxified_quote',
             'data_source', 'data_source_quote', 'reader_note', 'reader_batch', 'reliability_sample', 'reread_batch',
             'adjudicated_fields']
    rows = []
    for x in sorted(fin):
        o, d, r, s = prim[x], fin[x], recs[x], scr[recs[x]['rid']]
        row = dict(aid=x, rid=r['rid'], UT=r['UT'], DOI=s['DOI'], year=s['year'], journal=s['journal'], title=r['TI'],
                   aop_family=s['aop_family'], known_coded53=s['known_coded53'], sample100_role=s100.get(r['UT'], ''))
        for c in CHECKS[:5] + ['solid_material', 'metal_leaching']:
            row[c] = d[c]
            src = o[c] if o[c]['code'] == d[c] else (rel.get(x, {}).get(c, {}) if rel.get(x, {}).get(c, {}).get('code') == d[c] else {})
            row[c + '_quote'] = src.get('quote', '') if d[c] in ('yes', 'unclear') else ''
            if c != 'solid_material':
                row[c + '_note'] = o[c].get('note', '')
        row['byproduct_species'] = ';'.join(o['byproducts_concern'].get('byproduct_species') or []) if d['byproducts_concern'] == 'yes' else ''
        row['n_checks_yes'] = n_yes(d)
        row['n_checks_yes_or_unclear'] = sum(d[c] in ('yes', 'unclear') for c in CHECKS)
        tc = o['treatment_claim']
        row['treatment_claim'] = d['treatment_claim']
        types = [t for t in (tc.get('types') or []) if t != 'predict_performance']
        if d['claim_predict_performance'] == 'yes':
            types = ['predict_performance'] + types
        row['treatment_claim_types'] = ';'.join(types)
        row['treatment_claim_quote'] = tc.get('quote', '') or (rel.get(x, {}).get('treatment_claim', {}).get('quote', ''))
        for c in sorted(CLAIMS):
            qs = [e['quote'] for e in o.get('env_claims') or [] if e.get('type') == c]
            if not qs and x in rel:
                qs = [e['quote'] for e in rel[x].get('env_claims') or [] if e.get('type') == c]
            row['claim_' + c] = d['env_' + c]
            row['claim_' + c + '_quote'] = ' | '.join(qs) if d['env_' + c] == 'yes' else ''
        ds = [s for s in ('own_experiments', 'literature_compiled', 'computational', 'plant_operation') if d['data_' + s] == 'yes']
        if 'unclear' in o['data_source']['values'] or not ds:
            ds.append('unclear')
        row['data_source'] = ';'.join(ds)
        row['data_source_quote'] = o['data_source'].get('quote', '')
        row['reader_note'] = o.get('note', '')
        row['reader_batch'] = o['batch']
        row['reliability_sample'] = 'yes' if x in rel else 'no'
        row['reread_batch'] = rel[x]['batch'] if x in rel else ''
        row['adjudicated_fields'] = ';'.join(f"{f}:{v['final_code']}" for (aid, f), v in sorted(adj.items()) if aid == x)
        rows.append(row)
    with OUT_CSV.open('w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    print('wrote', OUT_CSV.relative_to(ROOT), len(rows))


# ---------------------------------------------------------------- calibrate
def load_fulltext46() -> dict:
    import env_common as ec
    ft = {r['doi'].lower(): r for r in ec.load()}
    return ec, ft


def pct(k, n):
    return f'{k}/{n} ({100 * k / n:.0f}%)' if n else f'{k}/0'


def fmt_ci(lo, hi):
    return f'{100 * lo:.0f}–{100 * hi:.0f}%'


def rg(p, se, sp):
    den = se + sp - 1
    if den <= 0:
        return float('nan')
    return min(1.0, max(0.0, (p + sp - 1) / den))


def cmd_calibrate(a):
    ec, ft = load_fulltext46()
    rows = list(csv.DictReader(OUT_CSV.open(encoding='utf-8')))
    in46 = [r for r in rows if r['DOI'].lower() in ft]
    flag = [r for r in rows if r['known_coded53'] == 'yes']
    assert {r['aid'] for r in in46} == {r['aid'] for r in flag}, 'DOI match and known_coded53 flag differ'
    names = dict(zip(CHECKS, [n for n, _ in ec.CHECKS]))
    fns = dict(zip(CHECKS, [f for _, f in ec.CHECKS]))
    res = {'n46': len(in46), 'checks': {}, 'population': {}}
    lines = []

    def table(label, abs_pos, ft_pos, sub):
        a_ = sum(abs_pos(r) and ft_pos(r) for r in sub)
        b_ = sum(abs_pos(r) and not ft_pos(r) for r in sub)
        c_ = sum((not abs_pos(r)) and ft_pos(r) for r in sub)
        d_ = sum((not abs_pos(r)) and not ft_pos(r) for r in sub)
        se = a_ / (a_ + c_) if a_ + c_ else float('nan')
        sp = d_ / (b_ + d_) if b_ + d_ else float('nan')
        out = dict(label=label, n=len(sub), both=a_, abs_only=b_, ft_only=c_, neither=d_, ft_pos=a_ + c_, abs_pos=a_ + b_,
                   se=se, se_ci=wilson(a_, a_ + c_), sp=sp, sp_ci=wilson(d_, b_ + d_),
                   miss_overall=c_ / len(sub), miss_among_abs_neg=(c_ / (c_ + d_) if c_ + d_ else float('nan')),
                   misses=[r['aid'] for r in sub if (not abs_pos(r)) and ft_pos(r)],
                   false_pos=[r['aid'] for r in sub if abs_pos(r) and not ft_pos(r)])
        return out

    for rule, ok in (('yes', ('yes',)), ('yes_or_unclear', ('yes', 'unclear'))):
        res['checks'][rule] = []
        for c in CHECKS:
            if c == 'metal_leaching':
                ftp = lambda r, f=fns[c]: f(ft[r['DOI'].lower()])
            else:
                ftp = lambda r, f=fns[c]: f(ft[r['DOI'].lower()])
            res['checks'][rule].append(table(names[c], lambda r, c=c: r[c] in ok, ftp, in46))
        res['checks'][rule].append(table('At least one of six',
                                         lambda r: any(r[c] in ok for c in CHECKS),
                                         lambda r: ec.six(ft[r['DOI'].lower()]) > 0, in46))
    res['treat'] = [
        table('Treatment claim (abstract predict_performance) vs full-text treat',
              lambda r: r['treatment_claim'] == 'yes' and 'predict_performance' in r['treatment_claim_types'].split(';'),
              lambda r: ec.treat(ft[r['DOI'].lower()]), in46),
        table('Treatment claim (abstract code yes) vs full-text treat',
              lambda r: r['treatment_claim'] == 'yes', lambda r: ec.treat(ft[r['DOI'].lower()]), in46),
        table('Solid material (abstract yes or unclear) vs full-text solid',
              lambda r: r['solid_material'] != 'no', lambda r: ec.solid(ft[r['DOI'].lower()]), in46),
    ]
    # population shares
    N = len(rows)
    treat_rows = [r for r in rows if r['treatment_claim'] == 'yes' and 'predict_performance' in r['treatment_claim_types'].split(';')]
    rest = [r for r in rows if r['known_coded53'] != 'yes']
    pop = []
    cal = {t['label']: t for t in res['checks']['yes']}
    for c in CHECKS + ['any']:
        if c == 'any':
            pos = lambda r: int(r['n_checks_yes']) > 0
            lab = 'At least one of six'
        else:
            pos = lambda r, c=c: r[c] == 'yes'
            lab = names[c]
        den_all = [r for r in rows if c != 'metal_leaching' or r['solid_material'] != 'no']
        den_tr = [r for r in treat_rows if c != 'metal_leaching' or r['solid_material'] != 'no']
        den_46 = [r for r in in46 if c != 'metal_leaching' or r['solid_material'] != 'no']
        den_rest = [r for r in rest if c != 'metal_leaching' or r['solid_material'] != 'no']
        k = sum(pos(r) for r in den_all)
        n = len(den_all)
        p = k / n
        lo, hi = wilson(k, n)
        t = cal[lab]
        se, sp = t['se'], t['sp']
        corr = dict(p=rg(p, se, sp), lo=rg(lo, se, sp), hi=rg(hi, se, sp)) if t['ft_pos'] and se == se else None
        se_lo, se_hi = t['se_ci']
        corr_se_range = (rg(p, se_hi, sp), rg(p, se_lo, sp)) if corr else None
        tk, tn = sum(pos(r) for r in den_tr), len(den_tr)
        tlo, thi = wilson(tk, tn)
        tcorr = dict(p=rg(tk / tn, se, sp), lo=rg(tlo, se, sp), hi=rg(thi, se, sp),
                     se_range=(rg(tk / tn, se_hi, sp), rg(tk / tn, se_lo, sp))) if corr else None
        pop.append(dict(label=lab, k=k, n=n, p=p, ci=(lo, hi),
                        treat_k=tk, treat_n=tn, treat_ci=(tlo, thi), treat_corrected=tcorr,
                        k46=sum(pos(r) for r in den_46), n46=len(den_46),
                        k_rest=sum(pos(r) for r in den_rest), n_rest=len(den_rest),
                        se=se, sp=sp, corrected=corr, corrected_se_range=corr_se_range,
                        ft46_k=sum(fns[c](ft[r['DOI'].lower()]) if c != 'any' else ec.six(ft[r['DOI'].lower()]) > 0 for r in in46),
                        ))
    res['population'] = pop
    res['N'] = N
    res['treat_n'] = len(treat_rows)
    res['solid_n'] = sum(r['solid_material'] != 'no' for r in rows)
    res['zero_among_treat'] = sum(int(r['n_checks_yes']) == 0 for r in treat_rows)
    res['claims'] = {c: sum(r['claim_' + c] == 'yes' for r in rows) for c in sorted(CLAIMS)}
    res['claims_treat_zero'] = {c: sum(r['claim_' + c] == 'yes' and int(r['n_checks_yes']) == 0 for r in treat_rows) for c in sorted(CLAIMS)}
    res['data_source'] = Counter(v for r in rows for v in r['data_source'].split(';'))
    res['dist_n_yes'] = Counter(int(r['n_checks_yes']) for r in rows)
    (WORK / 'calibration.json').write_text(json.dumps(res, indent=1, default=str))
    # print compact summary
    for rule in res['checks']:
        print('== rule', rule)
        for t in res['checks'][rule]:
            print(f"{t['label']:<24} FT+ {t['ft_pos']:>2} Abs+ {t['abs_pos']:>2} both {t['both']:>2} abs_only {t['abs_only']} "
                  f"ft_only {t['ft_only']:>2} Se {t['se']:.2f} Sp {t['sp']:.2f} miss|abs- {t['miss_among_abs_neg']:.2f}")
    for t in res['treat']:
        print(t['label'], 'both', t['both'], 'abs_only', t['abs_only'], 'ft_only', t['ft_only'], 'neither', t['neither'])
    print('== population N', N, 'treat', len(treat_rows), 'solid', res['solid_n'], 'zero among treat', res['zero_among_treat'])
    for p in pop:
        c = p['corrected']
        print(f"{p['label']:<24} {pct(p['k'], p['n'])} CI {fmt_ci(*p['ci'])} | treat {pct(p['treat_k'], p['treat_n'])} | "
              f"46 {pct(p['k46'], p['n46'])} FT46 {p['ft46_k']} | rest {pct(p['k_rest'], p['n_rest'])} | "
              + (f"RG {100 * c['p']:.0f}% ({fmt_ci(c['lo'], c['hi'])}) Se-range {fmt_ci(*p['corrected_se_range'])}" if c else 'RG n/a'))
    print('claims', res['claims'], 'claims among treat with zero', res['claims_treat_zero'])
    print('data', res['data_source'], 'n_yes dist', sorted(res['dist_n_yes'].items()))


# ---------------------------------------------------------------- authors' sheet
def cmd_sheet(a):
    rows = {r['aid']: r for r in csv.DictReader(OUT_CSV.open(encoding='utf-8'))}
    recs = load_records()
    pool = [x for x, r in sorted(rows.items()) if r['known_coded53'] != 'yes' and r['reliability_sample'] == 'no']
    A = [x for x in pool if int(rows[x]['n_checks_yes']) > 0]
    B = [x for x in pool if int(rows[x]['n_checks_yes']) == 0]
    rng = random.Random(4040)
    pick = [(x, 'at_least_one_yes') for x in rng.sample(A, 20)] + [(x, 'no_yes') for x in rng.sample(B, 20)]
    rng.shuffle(pick)
    fields = CHECKS[:5] + ['solid_material', 'metal_leaching', 'treatment_claim']
    cols = ['sheet_no', 'aid', 'UT', 'DOI', 'year', 'journal', 'title', 'author_keywords', 'abstract']
    for f in fields:
        cols += [f'model_{f}', f'model_{f}_quote', f'author_{f}']
    cols += ['model_byproduct_species', 'model_treatment_claim_types', 'model_claims', 'model_data_source',
             'author_claims', 'author_note', 'stratum']
    out = []
    for i, (x, s) in enumerate(pick, 1):
        r, w = rows[x], recs[x]
        row = dict(sheet_no=i, aid=x, UT=r['UT'], DOI=r['DOI'], year=r['year'], journal=r['journal'], title=w['TI'],
                   author_keywords=w.get('DE', ''), abstract=w['AB'], stratum=s)
        for f in fields:
            row[f'model_{f}'] = r[f]
            row[f'model_{f}_quote'] = r.get(f + '_quote', '')
            row[f'author_{f}'] = ''
        row['model_byproduct_species'] = r['byproduct_species']
        row['model_treatment_claim_types'] = r['treatment_claim_types']
        row['model_claims'] = ' || '.join(f"{c}: {r['claim_' + c + '_quote']}" for c in sorted(CLAIMS) if r['claim_' + c] == 'yes')
        row['model_data_source'] = r['data_source']
        row['author_claims'] = row['author_note'] = ''
        out.append(row)
    SHEET.parent.mkdir(parents=True, exist_ok=True)
    with SHEET.open('w', newline='', encoding='utf-8-sig') as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(out)
    print('pool', len(pool), 'A', len(A), 'B', len(B), 'wrote', SHEET.relative_to(ROOT), len(out))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    for s in ('parse', 'reliability', 'assemble', 'calibrate', 'sheet'):
        sub.add_parser(s)
    c = sub.add_parser('check')
    c.add_argument('--only', nargs='*')
    a = ap.parse_args()
    {'parse': cmd_parse, 'check': cmd_check, 'reliability': cmd_reliability, 'assemble': cmd_assemble,
     'calibrate': cmd_calibrate, 'sheet': cmd_sheet}[a.cmd](a)


if __name__ == '__main__':
    main()
