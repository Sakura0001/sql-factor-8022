"""Verify reviewed data independently in a temporary copy. No SQL is executed."""
from pathlib import Path
from collections import Counter
import hashlib
import json
import tempfile
import zipfile

from fix_x05 import extract, repair, narrow_x16, narrow_baseline
from gates import P2, ZIP, GATE, HERE, invoke


def manifest(path):
    with zipfile.ZipFile(path) as z:
        return {n[len('sprint8022/'):]: hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist() if not n.endswith('/')}


def check(base):
    b03 = P2/'releases/mysql-8022-p2-b03.zip'
    assert hashlib.sha256(b03.read_bytes()).hexdigest()=='dfabbc52c85c2f9d2f98f665a368d647982082a5d67cbe863815bb5ecd282360'
    old = manifest(b03)
    new = manifest(ZIP)
    changes = {(('added' if k not in old else 'removed' if k not in new else 'modified'),k)
               for k in old.keys() | new.keys() if old.get(k) != new.get(k)}
    wanted = {tuple(x.split('\t')) for x in (P2/'b03r1/changes-vs-b03.tsv').read_text().splitlines()[1:]}
    print('Missing from TSV', sorted(changes - wanted), 'spurious', sorted(wanted - changes))
    assert changes - wanted == {('modified',f) for f in ('output/p2/a03-checks.json','output/p2/g1-checks.json','tools/p2_a01_checks.py')}
    assert not wanted - changes
    (HERE/'zip-delta.tsv').write_text('change\tpath\n'+''.join(f'{c}\t{n}\n' for c,n in sorted(changes)))
    print('ZIP delta',Counter(k for k,n in changes),flush=True)
    records = [json.loads(line) for line in (base/'phase2/records.jsonl').read_text().splitlines()]
    facts = {f['fact_id']:f for r in records if 'b03r1' in r['schema'] for f in r['facts']}
    assert len(records) == 68 and len(facts) == 51
    checked = set()
    for i,n in enumerate((78,69,97),1):
        ev = base/'phase2/evidence'
        cases = json.loads((ev/f'specs/p2-b03r1-g{i}-criteria.json').read_text())['cases']
        previous = None
        for side in 'ab':
            path = ev/f'runs/p2-b03r1-group{i}-{side}.json'
            data = json.loads(path.read_text())
            assert data['server']['version']=='8.0.22' and not data['server_died']
            assert data['server']['mysqld_sha256']=='e4d95450e84d2639c7b75309baa3518157816917cc789032cdc03b3814487a8c'
            steps = {t['label']:{k:v for k,v in t.items() if k!='duration_ms'} for t in data['steps']}
            assert len(steps)==n and steps['cleanup.drop']['errno']==0
            if previous:
                assert previous==steps and previous_id!=data['run_id']
            previous,previous_id=steps,data['run_id']
            for fid,case in cases.items():
                checked.add(fid)
                f=facts[fid]
                assert case['conditions']==f['conditions'],fid
                link, = [e for e in f['evidence'] if e.get('path')==str(path.relative_to(base))]
                assert link['run_id']==data['run_id']
                assert set(link['step_labels'])==set(case['steps']),fid
                assert [steps[label]['seq'] for label in link['step_labels']]==link['seqs']
                for label,fields in case['steps'].items():
                    got=steps[label].copy()
                    got['warnings']=[w[:2] for w in got['warnings']]
                    assert all(got.get(k)==v for k,v in fields.items()),(fid,label)
                    assert got.get('rows') is None or 'rows' in fields,(fid,label)
    assert checked == {k for k,f in facts.items() if f['citable']} and len(checked)==49
    print('488 steps matched in pairs, 49 criteria checked on each side',flush=True)
    repair(base)
    narrow_baseline(base)
    narrow_x16(base)
    for k,f in facts.items():
        rc,out,err=invoke(base,'lookup.py','--phase2',k,'--citation','behavior','--proof')
        assert not rc,err
        items=json.loads(out)['items']
        if k in checked:
            item,=items
            obj=item['phase2']
            got,=[g for g in obj['facts'] if g['fact_id']==k]
            assert obj['citable'] and obj['gaps'] and got['citable'] and got['resolved_steps'],k
        else:
            assert not items,k
    print('Corrected copy behavior 49 allowed, 2 excluded',flush=True)
    for tool in ('tools/p2_b03r1_checks.py',GATE):
        rc,out,err=invoke(base,tool)
        print(Path(tool).stem,rc,flush=True)
        assert not rc,(out,err)


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        check(extract(Path(tmp)/'check'))
