"""Check the readback review against the original static R6 evidence, offline."""
import argparse
import csv
import hashlib
import json
from collections import Counter
from functools import lru_cache

from query_design import ROOT, HERE, design


EXTRA = {4:[9,10],9:[7,8],11:[23,24],17:[59],18:[7],19:[8],20:[19,20],
         21:[10],25:[74,75,76],27:[15,16,17],29:[36],31:[8,9],35:[9,10],
         38:[10],46:[8,9],49:[11],53:[48],59:[27,28],65:[43],83:[35],84:[45],
         86:[60],98:[45],99:[54],112:[42],114:[50]}
EXCLUDE = {7:{'Cardinality'},13:{'TABLE_ROWS'},21:{'DEFINER'},22:{'DEFINER'},
           35:{'DEFINER','CHARACTER_SET_CLIENT','COLLATION_CONNECTION'}}


@lru_cache(None)
def run(path):
    doc=json.loads((ROOT/path).read_text())
    assert doc['server']['version']=='8.0.22' and not doc['server_died']
    return {s['seq']:s for s in doc['steps']}


def expand(refs):
    ids=[]
    for part in refs.split(','):
        bounds=list(map(int,part.split('-')))
        ids.extend(range(bounds[0],bounds[-1]+1))
    assert ids==sorted(set(ids))
    return ids


def readback(step,exclude=()):
    assert step['errno']==0 and step['rows_ok'] and step['expect_rows']==step['rows']
    assert step['sql'].startswith(('SELECT ', 'SHOW '))
    assert set(exclude)<=set(step['columns'])
    indices=[i for i,c in enumerate(step['columns']) if c not in exclude]
    # No ORDER BY means compare as a multiset, including duplicates.
    return dict(seq=step['seq'],sql=step['sql'],project_columns=[step['columns'][i] for i in indices],
                compare='ordered' if 'ORDER BY' in step['sql'].upper() else 'multiset',
                expect_rows=[[row[i] for i in indices] for row in step['expect_rows']])


def review():
    catalog={b['branch_id']:b for row in map(json.loads,(ROOT/'breadth-8022/data/catalog.jsonl').read_text().splitlines())
             for b in row.get('branches',[])}
    with (HERE.parent/'ddl-dml-dql-20261228/review.tsv').open() as f:
        rows=list(csv.reader(f,delimiter='\t'))[1:]
    annotations=(HERE/'scopes.txt').read_text().splitlines()
    assert len(rows)==len(annotations)==115
    for i,(row,line) in enumerate(zip(rows,annotations),1):
        number,rating,seed,scope=line.split(maxsplit=3)
        assert int(number)==i and rating in ('A','L','X')
        module,key,path,n,j,kind,count=row
        n,j=int(n),int(j)
        branch=catalog[key]
        refs={(e['run'],s) for e in branch['evidence'] for s in e['seq']}
        bound={(e['run'],e['seq']) for e in branch['claim_review']['criteria_steps']}
        source=path[len('sprint8022/'):]
        assert branch['citation']=='behavior' and (source,n) in bound and (source,j) in refs-bound
        steps=run(path)
        a,b=steps[n],steps[j]
        assert a['errno_ok'] and a['errno']==a['expect_errno']==0
        assert j==n+1 and a['conn']==b['conn'] and a['conn']
        assert b['sql'].startswith(kind) and len(b['rows'])==int(count)
        prior=expand(seed)
        assert all(s<n and steps[s]['conn']==a['conn'] for s in prior)
        extra=EXTRA.get(i,[])
        assert all(j<s and steps[s]['conn']==a['conn'] for s in extra)
        assert all(steps[s]['sql'].startswith(('SELECT ','SHOW ')) for s in range(j+1,max(extra or [j])+1))
        yield dict(id=i,module=module,branch_id=key,source=path,conn=a['conn'],
                   prior_steps=prior,prior_sha256=hashlib.sha256(json.dumps([steps[s] for s in prior],sort_keys=True).encode()).hexdigest(),
                   action=dict(seq=n,sql=a['sql'],expect_errno=0),
                   readback=readback(b,EXCLUDE.get(i,())),additional_reads=[readback(steps[s]) for s in extra],
                   rating=rating,scope=scope)


def lines(rows):
    return ''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true',help='regenerate readbacks.jsonl only')
    args=parser.parse_args()
    pairs=list(review())
    # A repeated branch can carry different ratings. Retain both and report the strongest per branch.
    branches={}
    for p in pairs:
        k=p['branch_id']
        branches[k]=min(branches.get(k,'X'),p['rating'])
    assert len(branches)==111
    cases=design()
    assert len(cases)==len({c['branch_id'] for c in cases})==15
    for c in cases:
        assert any('expect_rows' in s for s in c['steps'])
        assert all('ORDER BY' in s['sql'] for s in c['steps'] if 'expect_rows' in s)
    assert (HERE/'query_cases.jsonl').read_text()==lines(cases)
    outfile=HERE/'readbacks.jsonl'
    if args.write:
        outfile.write_text(lines(pairs))
    assert outfile.read_text()==lines(pairs)
    print('PASS',len(pairs),'pairs',Counter(p['rating'] for p in pairs),
          len(branches),'branches',Counter(branches.values()),'additional reads',sum(len(p['additional_reads']) for p in pairs))
    print('query cases',len(cases),'history refs',sum(len(c['history']) for c in cases),
          Counter('rows' if 'expect_rows' in s else 'error' if s['expect_errno'] else 'success' for c in cases for s in c['steps']))
