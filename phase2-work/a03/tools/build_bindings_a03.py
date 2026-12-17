"""Author the frozen A03 fact/claim binding manifest from the reviewed A02 package.

The generated manifest is a separate, versioned artifact. Runtime validation reads
this manifest and never derives expected conditions/steps from the record under test.
"""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
A02 = ROOT / 'phase2-work/candidate-a02/sprint8022'
A03 = ROOT / 'phase2-work/candidate-a03/sprint8022'

def read(p): return json.loads(Path(p).read_text())
def lines(p): return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]

def role_for(fact_id, idx, ref):
    if fact_id == 'P2-F-SUBSTRING.omitted-length-vs-null':
        return ['omitted-length', 'explicit-null'][idx]
    if fact_id == 'P2-F-SUBSTRING.alias-equivalence':
        return ['alias', 'baseline'][idx]
    if ref['source'] == 'p2_run':
        return 'run-a' if ref['path'].endswith('-a.json') else 'run-b'
    if ref['source'] == 'deep_claim':
        return ref['claim_id'].split('.')[-1]
    if ref['source'] == 'r6_factor':
        return 'r6-observation' if ref.get('observation_refs') else 'r6-criteria'
    return ref['source']

def main():
    recs = lines(A02 / 'phase2/records.jsonl')
    claims = read(A02 / 'phase2/claims/selected-deep-claims.json')['claims']
    bindings = {'schema': 'p2-a03-bindings/1', 'target': '8.0.22',
                'build': read(A02 / 'phase2/claims/selected-deep-claims.json')['build'],
                'authored_from': 'reviewed A02 facts/claims/specs; frozen; runtime validation never derives expected conditions/steps from the record under test',
                'facts': {}, 'record_facts': {}, 'claims': {}}
    for r in recs:
        fids = []
        for f in r['facts']:
            bevs = []
            for i, ref in enumerate(f['evidence']):
                b = dict(ref)
                b['role'] = role_for(f['fact_id'], i, ref)
                bevs.append(b)
            bindings['facts'][f['fact_id']] = {
                'record_id': r['id'], 'citation': f['citation'], 'statement': f['statement'],
                'conditions': f['conditions'], 'evidence': bevs,
            }
            fids.append(f['fact_id'])
        bindings['record_facts'][r['id']] = fids
    # claim package_facts from fact bindings (not from records at runtime)
    for c in claims:
        cid = c['claim_id']
        ref_facts = []
        for fid, b in bindings['facts'].items():
            for ref in b['evidence']:
                if ref.get('source') == 'deep_claim' and ref.get('claim_id') == cid:
                    if b['citation'] == 'behavior':
                        ref_facts.append(fid)
                    break
        ref_facts = sorted(set(ref_facts), key=lambda x: (list(bindings['facts']).index(x)))
        partial = c['selected_evidence_count'] < c['source_evidence_count']
        package_facts = ref_facts if (partial or (c['status'] == 'verified' and not partial)) else []
        if c['status'] == 'conflict':
            package_facts = []
        bindings['claims'][cid] = {
            'package': c.get('package'), 'status': c.get('status'), 'statement': c.get('statement'),
            'scope_target': (c.get('scope') or {}).get('target'),
            'scope_build': (c.get('scope') or {}).get('mysqld_sha256'),
            'source_evidence_count': c['source_evidence_count'], 'selected_evidence_count': c['selected_evidence_count'],
            'selected_step_ids': [s['step_id'] for s in c['steps']],
            'partial': partial, 'citable': (c['status'] == 'verified' and not partial),
            'independent_criterion': c.get('independent_criterion'),
            'package_facts': package_facts,
        }
    # sanity: every partial claim has nonempty package facts covering all selected steps
    for cid, cb in bindings['claims'].items():
        if must := cb['partial']:
            assert cb['package_facts'], f'partial claim lacks package_facts: {cid}'
            covered = set()
            for fid in cb['package_facts']:
                for ref in bindings['facts'][fid]['evidence']:
                    if ref.get('source') == 'deep_claim' and ref.get('claim_id') == cid:
                        covered.update(ref['step_ids'])
            assert covered == set(cb['selected_step_ids']), (cid, len(covered), len(cb['selected_step_ids']))
    out = A03 / 'phase2/fact-bindings.json'
    out.write_text(json.dumps(bindings, ensure_ascii=False, indent=2) + '\n')
    print('bindings facts', len(bindings['facts']), 'records', len(bindings['record_facts']), 'claims', len(bindings['claims']),
          'partial claims', sum(1 for x in bindings['claims'].values() if x['partial']))
    for cid, cb in bindings['claims'].items():
        if cb['partial']:
            print(' ', cid, 'package_facts', cb['package_facts'])

if __name__ == '__main__': main()
