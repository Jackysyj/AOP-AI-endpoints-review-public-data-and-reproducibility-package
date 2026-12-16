#!/usr/bin/env python3
"""Title/abstract screening of the 2026-11-22 WoS Q1 re-run (3,908 records).

Run with `python3 -I`. The WoS files are downloaded, untrusted data: this script
only parses them as text; it never executes or imports anything from the data
directory. Screening decisions are made by model readers, not by this script
(project rule: no keyword or regex judgement of content).

Subcommands
  parse     WoS plain-text -> records.jsonl + reader chunk files (work dir)
  assemble  reader outputs -> data/tables/wos_screening_20261122.csv + stats
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import sys
import textwrap
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / 'data' / 'raw' / 'wos_20261122'
KEEP = ['UT', 'DI', 'TI', 'SO', 'PY', 'EA', 'DT', 'DE', 'ID', 'AB', 'PT']
JOIN_SPACE = {'TI', 'SO', 'AB', 'DE', 'ID', 'DT', 'EA', 'PY', 'DI', 'UT', 'PT'}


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


def wrap(text: str, width: int = 150) -> str:
    return '\n'.join(textwrap.wrap(text, width=width)) if text else '(none)'


def fmt_record(r: dict) -> str:
    return '\n'.join([
        f"=== {r['rid']} ===",
        f"UT: {r['UT']}",
        f"DOI: {r.get('DI', '') or '(none)'}",
        f"Document type: {r.get('DT', '')} | Year: {r.get('PY', '') or r.get('EA', '')} | Journal: {r.get('SO', '')}",
        'Title: ' + wrap(r.get('TI', '')),
        'Author keywords: ' + wrap(r.get('DE', '')),
        'Keywords Plus: ' + wrap(r.get('ID', '')),
        'Abstract:',
        wrap(r.get('AB', '')),
        '',
    ])


def cmd_parse(a):
    work = Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    recs = []
    for f in sorted(RAW.glob('Q1_2026-11-22_*.txt')):
        for i, r in enumerate(parse_wos(f), 1):
            r['source_file'] = f.name
            r['source_pos'] = i
            recs.append(r)
    for n, r in enumerate(recs, 1):
        r['rid'] = f'R{n:04d}'
    uts = Counter(r['UT'] for r in recs)
    print('records', len(recs), 'unique UT', len(uts), 'with AB', sum(bool(r.get('AB')) for r in recs),
          'with DI', sum(bool(r.get('DI')) for r in recs))
    with (work / 'records.jsonl').open('w') as fh:
        for r in recs:
            fh.write(json.dumps(r, ensure_ascii=False) + '\n')
    # primary batches: shuffled order (seed fixed), n_batches equal parts, chunks of chunk_size
    order = list(range(len(recs)))
    random.Random(20261122).shuffle(order)
    nb = a.batches
    size = -(-len(recs) // nb)
    manifest = {'primary': {}, 'reliability': {}}
    for b in range(nb):
        idx = order[b * size:(b + 1) * size]
        manifest['primary'][f'P{b + 1:02d}'] = write_chunks(work / 'primary' / f'P{b + 1:02d}',
                                                            [recs[i] for i in idx], a.chunk)
    # reliability sample: 10% simple random sample, separate seed
    k = round(len(recs) * 0.10)
    samp = sorted(random.Random(1122).sample(range(len(recs)), k))
    random.Random(2211).shuffle(samp)
    nr = a.rel_batches
    rs = -(-k // nr)
    for b in range(nr):
        idx = samp[b * rs:(b + 1) * rs]
        manifest['reliability'][f'Q{b + 1:02d}'] = write_chunks(work / 'reliability' / f'Q{b + 1:02d}',
                                                                [recs[i] for i in idx], a.chunk)
    (work / 'manifest.json').write_text(json.dumps(manifest, indent=1))
    print('primary batches', {k: len(v['rids']) for k, v in manifest['primary'].items()})
    print('reliability batches', {k: len(v['rids']) for k, v in manifest['reliability'].items()})


def write_chunks(d: Path, recs: list[dict], chunk: int) -> dict:
    d.mkdir(parents=True, exist_ok=True)
    files = []
    for c in range(0, len(recs), chunk):
        p = d / f'chunk_{c // chunk + 1:02d}.txt'
        p.write_text('\n'.join(fmt_record(r) for r in recs[c:c + chunk]))
        files.append(p.name)
    return {'rids': [r['rid'] for r in recs], 'chunks': files}


DECISIONS = {'include': {'INC'},
             'exclude': {'EX_REVIEW', 'EX_NONRESEARCH', 'EX_AIR', 'EX_NOT_AOP', 'EX_ENERGY',
                         'EX_SCOPE_OTHER', 'EX_NO_ML', 'EX_ML_NOT_DEGRADATION', 'EX_OTHER'},
             'uncertain': {'UNC_TYPE', 'UNC_AOP', 'UNC_WATER', 'UNC_ML', 'UNC_SCOPE'}}
FAMILIES = {'fenton_like', 'photo_fenton', 'persulfate', 'ozone', 'uv_oxidant', 'photocatalysis',
            'electrochemical', 'sonochemical', 'cavitation', 'plasma', 'other'}


def norm(s: str) -> str:
    # whitespace-free comparison: the reader chunks were hard-wrapped (textwrap also breaks
    # after hyphens), so a verbatim copy may differ from the raw abstract only in whitespace
    return ''.join((s or '').split()).lower()


def load_records(work: Path) -> dict:
    return {r['rid']: r for r in map(json.loads, (work / 'records.jsonl').open())}


def read_reader_dir(d: Path, expected: list[str], recs: dict) -> tuple[dict, list[str]]:
    """Format check only (no content judgement): coverage, codes, verbatim quote."""
    out, problems = {}, []
    for f in sorted(d.glob('chunk_*.jsonl')):
        for ln, line in enumerate(f.open(), 1):
            if not line.strip():
                continue
            try:
                o = json.loads(line)
            except json.JSONDecodeError as e:
                problems.append(f'{f.name}:{ln} bad json {e}')
                continue
            rid = o.get('rid')
            if rid not in recs:
                problems.append(f'{f.name}:{ln} unknown rid {rid}')
                continue
            if rid in out:
                problems.append(f'{f.name}:{ln} duplicate {rid}')
            r = recs[rid]
            if o.get('ut') != r['UT']:
                problems.append(f'{rid} ut mismatch')
            if o.get('decision') not in DECISIONS or o.get('reason') not in DECISIONS[o.get('decision')]:
                problems.append(f"{rid} bad decision/reason {o.get('decision')}/{o.get('reason')}")
            fam = o.get('aop_family') or []
            if not isinstance(fam, list) or set(fam) - FAMILIES:
                problems.append(f'{rid} bad aop_family {fam}')
            q = norm(o.get('quote', ''))
            o['quote_verbatim'] = bool(q) and (q in norm(r.get('AB', '')) or q in norm(r.get('TI', '')))
            out[rid] = o
    missing = [x for x in expected if x not in out]
    extra = [x for x in out if x not in set(expected)]
    if missing:
        problems.append(f'missing {len(missing)}: {missing[:10]}')
    if extra:
        problems.append(f'extra {len(extra)}: {extra[:10]}')
    return out, problems


def cmd_check(a):
    work = Path(a.work)
    recs = load_records(work)
    man = json.loads((work / 'manifest.json').read_text())
    for group in ('primary', 'reliability'):
        for b, info in man[group].items():
            d = work / 'out' / b
            if a.only and b not in a.only:
                continue
            if not d.exists():
                print(b, 'no output yet')
                continue
            out, probs = read_reader_dir(d, info['rids'], recs)
            nq = sum(not o['quote_verbatim'] for o in out.values())
            c = Counter(o.get('decision') for o in out.values())
            print(b, len(out), '/', len(info['rids']), dict(c), 'non-verbatim quotes', nq,
                  'problems', len(probs), probs[:3])


def gather(work: Path, group: str, recs: dict) -> dict:
    man = json.loads((work / 'manifest.json').read_text())
    out = {}
    for b, info in man[group].items():
        o, probs = read_reader_dir(work / 'out' / b, info['rids'], recs)
        if probs:
            sys.exit(f'{b}: {probs}')
        for k, v in o.items():
            v['batch'] = b
            out[k] = v
    return out


def kappa(pairs: list[tuple[str, str]]) -> tuple[float, float]:
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n / n
    return po, (po - pe) / (1 - pe) if pe < 1 else float('nan')


def cmd_reliability(a):
    work = Path(a.work)
    recs = load_records(work)
    p, q = gather(work, 'primary', recs), gather(work, 'reliability', recs)
    pairs = [(p[r]['decision'], q[r]['decision']) for r in q]
    po, k = kappa(pairs)
    pb, kb = kappa([(x == 'include', y == 'include') for x, y in pairs])
    print(f'n={len(pairs)} 3-class agreement={po:.4f} kappa={k:.4f} | include-vs-not agreement={pb:.4f} kappa={kb:.4f}')
    print('crosstab (primary, second):', sorted(Counter(pairs).items()))
    dis = [r for r in q if p[r]['decision'] != q[r]['decision']]
    with (work / 'disagreements.txt').open('w') as fh:
        for r in sorted(dis):
            fh.write(fmt_record(recs[r]))
            for tag, o in (('READER A (primary)', p[r]), ('READER B (second)', q[r])):
                fh.write(f"{tag}: {o['decision']} {o['reason']} {o.get('aop_family')} | note: {o.get('note', '')}\n")
            fh.write('\n')
    print('disagreements', len(dis), '->', work / 'disagreements.txt')


YEARS = ('2014', '2015', '2016', '2017', '2018', '2019', '2020', '2021', '2022', '2023', '2024', '2025', '2026', '2027')


def rec_year(r: dict) -> str:
    if r.get('PY'):
        return r['PY']
    ea = (r.get('EA') or '').split()
    return ea[-1] if ea else ''


def cmd_assemble(a):
    work = Path(a.work)
    recs = load_records(work)
    p, q = gather(work, 'primary', recs), gather(work, 'reliability', recs)
    adj = {}
    if a.adjudication:
        for row in csv.DictReader(open(a.adjudication, encoding='utf-8')):
            adj[row['rid']] = row
    known = {d.lower() for d in json.loads(Path(a.known).read_text())}
    rows = []
    for rid in sorted(recs):
        r, o = recs[rid], p[rid]
        rel = q.get(rid)
        final_d, final_r, fam = o['decision'], o['reason'], o.get('aop_family') or []
        adj_note = ''
        if rel and rel['decision'] != o['decision']:
            if rid not in adj:
                sys.exit(f'disagreement {rid} not adjudicated')
            j = adj[rid]
            final_d, final_r, adj_note = j['final_decision'], j['final_reason'], j['note']
            if final_d == rel['decision'] and final_d != o['decision']:
                fam = rel.get('aop_family') or []
            if final_d == 'exclude':
                fam = []
        rows.append({
            'rid': rid, 'UT': r['UT'], 'DOI': r.get('DI', ''), 'year': rec_year(r),
            'journal': r.get('SO', ''), 'wos_document_type': r.get('DT', ''), 'title': r.get('TI', ''),
            'decision': final_d, 'reason_code': final_r, 'aop_family': ';'.join(fam),
            'evidence_quote': o['quote'] if final_d == o['decision'] else rel['quote'],
            'reader_note': o.get('note', '') if final_d == o['decision'] else rel.get('note', ''),
            'reader1_batch': o['batch'], 'reader1_decision': o['decision'], 'reader1_reason': o['reason'],
            'reliability_sample': 'yes' if rel else 'no',
            'reader2_batch': rel['batch'] if rel else '', 'reader2_decision': rel['decision'] if rel else '',
            'reader2_reason': rel['reason'] if rel else '',
            'reader2_aop_family': ';'.join(rel.get('aop_family') or []) if rel else '',
            'adjudication_note': adj_note,
            'known_coded53': 'yes' if (r.get('DI') or '').lower() in known else 'no',
            'source_file': r['source_file'], 'source_position': r['source_pos'],
        })
    out = ROOT / 'outputs' / 'tables' / 'wos_screening_20261122.csv'
    with out.open('w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    c = Counter(x['decision'] for x in rows)
    print('wrote', out, len(rows), dict(c))
    print('exclude reasons', Counter(x['reason_code'] for x in rows if x['decision'] == 'exclude').most_common())
    print('uncertain reasons', Counter(x['reason_code'] for x in rows if x['decision'] == 'uncertain').most_common())
    kp = [x for x in rows if x['known_coded53'] == 'yes']
    print('known53 in set', len(kp), Counter(x['decision'] for x in kp))
    (work / 'final_rows.json').write_text(json.dumps(rows, ensure_ascii=False))


FAM_ORDER = ['persulfate', 'photocatalysis', 'fenton_like', 'photo_fenton', 'ozone', 'electrochemical',
             'uv_oxidant', 'sonochemical', 'cavitation', 'plasma', 'other']


def pct(n, d):
    return f'{n} ({100 * n / d:.0f}%)' if d else str(n)


def cmd_stats(a):
    """Descriptive comparison only: included population vs the 53 coded studies."""
    rows = list(csv.DictReader(open(ROOT / 'data/tables/wos_screening_20261122.csv', encoding='utf-8')))
    inc = [x for x in rows if x['decision'] == 'include']
    labels = {r['key'] for r in csv.DictReader(open(ROOT / 'data/coded_studies/study_labels.csv', encoding='utf-8'))}
    coded = [r for r in csv.DictReader(open(ROOT / 'data/coded_studies/coded_studies.csv', encoding='utf-8'))
             if r['key'] in labels]
    by_doi = {x['DOI'].lower(): x for x in rows if x['DOI']}
    k53 = []
    for c in coded:
        w = by_doi.get(c['doi'].lower())
        k53.append({'year': (w['year'] if w else c['year']) or 'n/a',
                    'journal': (w['journal'] if w else c['journal'].upper()),
                    'fam_full': [f for f in c['A3_value'].split(';') if f],
                    'fam_abs': w['aop_family'].split(';') if w and w['aop_family'] else None,
                    'in_wos': bool(w)})
    N, K = len(inc), len(k53)
    print(f'## Year (include n={N}; coded 53)')
    print('| Year | Population | 53 |\n|---|---:|---:|')
    yp, yk = Counter(x['year'] for x in inc), Counter(x['year'] for x in k53)
    for y in sorted(set(yp) | set(yk)):
        print(f'| {y} | {pct(yp[y], N)} | {pct(yk[y], K)} |')
    print(f'\n## AOP family (multi-label; share of studies)')
    fp = Counter(f for x in inc for f in x['aop_family'].split(';') if f)
    fk = Counter(f for x in k53 for f in x['fam_full'])
    k49 = [x for x in k53 if x['fam_abs'] is not None]
    fa = Counter(f for x in k49 for f in x['fam_abs'])
    print(f'| Family | Population (abstract) | 53 (full-text code) | 49 in WoS (abstract, same readers) |')
    print('|---|---:|---:|---:|')
    for f in FAM_ORDER:
        print(f'| {f} | {pct(fp[f], N)} | {pct(fk[f], K)} | {pct(fa[f], len(k49))} |')
    print(f'\n## Journals (top {a.top} in population)')
    jp, jk = Counter(x['journal'] for x in inc), Counter(x['journal'] for x in k53)
    print('| Journal | Population | 53 |\n|---|---:|---:|')
    for j, n in jp.most_common(a.top):
        print(f'| {j.title()} | {pct(n, N)} | {pct(jk[j], K)} |')
    rest = N - sum(n for _, n in jp.most_common(a.top))
    rest_k = K - sum(jk[j] for j, _ in jp.most_common(a.top))
    print(f'| Other journals | {pct(rest, N)} | {pct(rest_k, K)} |')
    print(f'\nDistinct journals: population {len(jp)}, 53 {len(jk)}')
    print('53 journals not in population top list:', [(j, n) for j, n in jk.most_common() if j not in dict(jp.most_common(a.top))][:12])


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest='cmd', required=True)
    p = sp.add_parser('parse')
    p.add_argument('--work', required=True)
    p.add_argument('--batches', type=int, default=20)
    p.add_argument('--rel-batches', type=int, default=3)
    p.add_argument('--chunk', type=int, default=4)
    p.set_defaults(fn=cmd_parse)
    p = sp.add_parser('check')
    p.add_argument('--work', required=True)
    p.add_argument('--only', nargs='*')
    p.set_defaults(fn=cmd_check)
    p = sp.add_parser('reliability')
    p.add_argument('--work', required=True)
    p.set_defaults(fn=cmd_reliability)
    p = sp.add_parser('assemble')
    p.add_argument('--work', required=True)
    p.add_argument('--known', required=True, help='JSON list of the 53 coded DOIs (comparison only)')
    p.add_argument('--adjudication', help='CSV rid,final_decision,final_reason,note')
    p.set_defaults(fn=cmd_assemble)
    p = sp.add_parser('stats', help='reads data/tables/wos_screening_20261122.csv and data/coded_studies/')
    p.add_argument('--top', type=int, default=10)
    p.set_defaults(fn=cmd_stats)
    a = ap.parse_args()
    a.fn(a)


if __name__ == '__main__':
    main()
