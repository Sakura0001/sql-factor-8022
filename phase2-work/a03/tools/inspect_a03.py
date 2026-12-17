"""Independent A03 source audit: selected deep claims/cases, specs/runs, bindings and Q03 against the original library."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
CAND = ROOT / 'phase2-work/candidate-a03/sprint8022'
P = CAND / 'phase2'
def read(p): return json.loads(Path(p).read_text())
def lines(p): return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def main():
    raw = lines(P/'deep/raw-cases.jsonl'); cases = {}
    for x in raw:
        p = ROOT / x['original_project_path']
        assert (ROOT/'evidence/mysql-8.0.22') in p.resolve().parents, x['original_project_path']
        if p not in cases:
            cases[p] = {y['case_id']: y for y in lines(p)}
        assert x['case'] == cases[p][x['case_id']], x['case_id']
        assert x['run_id'] == p.parent.name, (x['run_id'], p.parent.name)
    claims = read(P/'claims/selected-deep-claims.json')['claims']
    stepmap = {}; diffs = []
    for c in claims:
        src = read(ROOT/'claims/8022'/f"{c['package']}.json")
        orig = next(v for v in src['claims'] if v['claim_id'] == c['claim_id'])
        assert all(c[k] == orig[k] for k in ('status','statement','scope','conditions')), c['claim_id']
        assert c['source_evidence_count'] == len((orig.get('evidence') or []) + (orig.get('contrary_evidence') or [])), c['claim_id']
        by = {s['step_id']: s for s in (orig.get('evidence') or []) + (orig.get('contrary_evidence') or [])}
        for s in c['steps']:
            a = raw[s['raw_case_ref']['index']]
            assert (a['case_id'], a['run_id']) == (s['case_id'], s['run_id'])
            if s['step_id'] not in by or any(s[k] != by[s['step_id']][k] for k in ['case_id','run_id','sql','actual','expected','verdict']):
                diffs.append(s['step_id'])
            stepmap[c['claim_id'], s['step_id']] = s
    runs = {}; specs = sorted((P/'evidence/specs').glob('*.json'))
    for q in specs:
        spec = read(q); pair = []
        for side in 'ab':
            path = P/'evidence/runs'/(q.stem + '-' + side + '.json')
            d = read(path)
            assert d['server']['version'] == '8.0.22' and d['server']['mysqld_sha256'] == 'e4d95450e84d2639c7b75309baa3518157816917cc789032cdc03b3814487a8c'
            assert not d['server_died'] and not d['proc_handle_suspect'] and len(spec['steps']) == len(d['steps'])
            assert d['run_id'] not in runs
            runs[d['run_id']] = d
            for n,(a,b) in enumerate(zip(spec['steps'], d['steps']), 1):
                assert n == b['seq'] and all(a.get(k) == b.get(k) for k in ['sql','label','expect_errno','expect_rows'])
                assert b['errno'] == a['expect_errno'] and b['rows'] == a.get('expect_rows') and b.get('errno_ok') is not False and b.get('rows_ok') is not False
            pair.append([[s.get(k) for k in ('sql','rows','errno','warning_count','warnings')] for s in d['steps']])
        assert pair[0] == pair[1], q.name
    recs = lines(P/'records.jsonl'); fs = next(r for r in recs if r['id'] == 'P2-F-SUBSTRING')
    q03 = next(f for f in fs['facts'] if f['fact_id'] == 'P2-F-SUBSTRING.omitted-length-vs-null')
    q03_sql = [stepmap[e['claim_id'], s]['sql'] for e in q03['evidence'] for s in e['step_ids']]
    assert q03['evidence'][0]['step_ids'] == ['cas.F-str-substring.grid-binary-5.0017.s03']
    assert q03['evidence'][1]['step_ids'] == ['cas.F-str-substring.ext-null-length-binary-5.2112.s03']
    assert q03_sql == ['SELECT HEX(SUBSTRING(b, -1)) FROM t', 'SELECT HEX(SUBSTRING(b, -1, NULL)) FROM t']
    bindings = read(P/'fact-bindings.json')
    assert len(bindings['facts']) == 48 and len(bindings['record_facts']) == 12 and len(bindings['claims']) == 28
    partial = [cid for cid, b in bindings['claims'].items() if b['partial']]
    assert len(partial) == 6
    sys.path.insert(0, str(CAND))
    import phase2
    invalid = []
    for r in recs:
        v = phase2.validate_record(r)
        if not v['validation']['valid']:
            invalid.append((r['id'], v['validation']['errors'][:3]))
    for cid in phase2._claims():
        ce = phase2.validate_claim(cid)
        if ce:
            invalid.append((cid, ce[:3]))
    out = {'deep': {'cases': len(raw), 'claims': len(claims), 'steps': len(stepmap), 'diffs': diffs},
           'runs': {k: len(v['steps']) for k, v in runs.items()}, 'run_count': len(runs),
           'q03': {'steps': q03['evidence'], 'sql': q03_sql},
           'bindings': {'facts': len(bindings['facts']), 'records': len(bindings['record_facts']), 'claims': len(bindings['claims']), 'partial_claims': partial},
           'invalid_records_or_claims': invalid}
    dest = ROOT/'phase2-work/a03/logs/inspect-a03.json'; dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(out, ensure_ascii=False))
    if diffs or invalid or len(runs) != 8 or len(claims) != 28 or len(raw) != 71:
        raise SystemExit(1)
if __name__ == '__main__': main()
