"""Offline consistency tests only. No SQL, connections, database behavior claims or raw output."""
from pathlib import Path
from collections import defaultdict
import json

def keyed(rows, width):
    out={}
    for row in rows:
        if len(row)!=width or not isinstance(row[0],str) or not row[0]:
            raise ValueError("invalid_shape")
        name=row[0].casefold()
        if name in out:
            raise ValueError("duplicate")
        out[name]=tuple(row[1:])
    return out

def compare(before, plain, storage, after):
    a,b=keyed(before,5),keyed(after,5)
    if a!=b:
        return 'unstable'
    p,s=keyed(plain,6),keyed(storage,6)
    if p.keys()!=s.keys() or p.keys()!=a.keys():
        return 'key_difference'
    if p!=s:
        return 'show_difference'
    if any((v[0],*v[2:])!=a[k] for k,v in p.items()):
        return 'projection_difference'
    return 'equal'

def groups(rows):
    by_status=defaultdict(set)
    for name,fields in keyed(rows,5).items():
        by_status[fields[0]].add(name)
    return by_status

def synthetic():
    # Fixtures describe alternative inputs for the oracle, never MySQL observations.
    sample=[('alpha','DEFAULT','aa','YES','YES','YES'),('beta','NO','bb',None,None,None)]
    disabled=('gamma','DISABLED','cc',None,None,None)
    ndb=('NDB','YES','dd','YES','NO','NO')
    for show in [sample[:1],sample,sample+[disabled],sample+[disabled,ndb]]:
        view=[(x[0],x[1],*x[3:]) for x in show]
        assert compare(view,show,show[::-1],view)=='equal'
        assert sum(map(len,groups(view).values()))==len(view)
        assert len(groups(view)['DISABLED'])==int(disabled in show)
        assert ('ndb' in groups(view)['YES'])==(ndb in show)
        assert compare(view,show,show,view[:-1])=='unstable'
        assert compare(view,show[:-1],show[:-1],view)=='key_difference'
        assert compare(view[:-1],show,show,view[:-1])=='key_difference'
    altered=[('alpha','DEFAULT','ab','YES','YES','YES'),*show[1:]]
    assert compare(view,show,altered,view)=='show_difference'
    for val in ('', 'NULL', 'NO'):
        changed=[*view]
        changed[1]=('beta','NO',val,None,None)
        assert compare(changed,show,show,changed)=='projection_difference'
    for col in range(4):
        inputs=[view,show,show,view]
        inputs[col]=inputs[col]+[('ALPHA',*inputs[col][0][1:])]
        try:
            compare(*inputs)
        except ValueError as exc:
            assert str(exc)=='duplicate'
        else:
            raise AssertionError('duplicate escaped')
    print('PASS synthetic: variable cardinality, optional states, reordered rows, both key differences, drift, equal-length comments, NULL, duplicate keys')

def historical():
    root=Path(__file__).resolve().parents[4]
    f=root/'sprint8022/work/evidence/G1/admin.json'
    assert f.resolve()==f
    steps={s['seq']:s for s in json.loads(f.read_text())['steps']}
    plain,storage,projection=[steps[i]['rows'] for i in (15,16,20)]
    # One historical projection only. Do not claim stability checks across two snapshots.
    p,s,a=keyed(plain,6),keyed(storage,6),keyed(projection,5)
    assert p==s and {k:(v[0],*v[2:]) for k,v in p.items()}==a
    assert len(a)==9 and len(groups(projection)['DISABLED'])==0
    print('PASS G1 #15/#16/#20: six-column equality, five-column projection, one snapshot only')

if __name__=='__main__':
    synthetic()
    historical()
