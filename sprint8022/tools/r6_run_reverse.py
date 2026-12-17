"""R6 full-set reverse-reference validation: (run,seq) -> branch refs and factor refs."""
import collections,sys
from pathlib import Path
B=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B))
import lookup
def need(x,why):
    if not x: raise SystemExit('FAIL: '+why)

def main():
    expected=collections.defaultdict(set); branch_meta={}
    for d in lookup.rows('branches'):
        for b in d['branches']:
            branch_meta[b['branch_id']]=b
            for e in b.get('evidence') or []:
                for seq in e.get('seq') or []:
                    expected[(e['run'],seq)].add(b['branch_id'])
    # factor expected
    fexp=collections.defaultdict(set)
    for row in lookup._factor_rows():
        for role,text in (('criterion',row.get('criteria_refs')),('observation',row.get('observation_refs'))):
            for run,seq in lookup._parse_refs(text):
                fexp[(run,seq)].add((row['factor_id'],row['fact_citation'],role))
    all_steps=[]
    for p in sorted((B/'work/evidence').rglob('*.json')):
        rel=str(p.relative_to(B)); data=lookup._load_json(rel)
        for s in data.get('steps') or []: all_steps.append((rel,s['seq']))
    need(len(all_steps)==27443,f'all steps {len(all_steps)}')
    # one full-page call per run
    for rel in sorted({r for r,_ in all_steps}):
        data=lookup._load_json(rel); q=lookup._run_result(rel,None,1000000,0)
        need(q['total_steps']==len(data['steps']),'total '+rel)
        union=set()
        for s in data['steps']:
            seq=s['seq']; got=sorted(q['referenced_by_by_seq'].get(str(seq),[]))
            exp=sorted(expected.get((rel,seq),set()))
            need(got==exp,'branch refs %s#%s got=%s exp=%s'%(rel,seq,got,exp))
            union.update(exp)
            gotf=sorted((x['factor_id'],x['fact_citation'],x['role']) for x in q['factor_refs_by_seq'].get(str(seq),[]))
            expf=sorted(fexp.get((rel,seq),set()))
            need(gotf==expf,'factor refs %s#%s'%(rel,seq))
        need([x['branch_id'] for x in q['referenced_by']]==sorted(union),'full-page union '+rel)
    # targeted examples
    examples=[('work/evidence/A/binary.json',10,['13-BINARY#B1','13-BINARY#B2']),
              ('work/evidence/R4/binary/binary-facts.json',5,[]),
              ('work/evidence/A/varbinary.json',4,['13-VARBINARY#B1']),
              ('work/evidence/R2/dml-rest/r2-insert-odku.json',6,['15.2-INSERT-ON-DUPLICATE-KEY-UPDATE#B3'])]
    for run,seq,exp in examples:
        q=lookup._run_result(run,{seq},50,0)
        need([b['branch_id'] for b in q['referenced_by']]==exp,'example '+run+'#'+str(seq))
        need([s['seq'] for s in q['steps']]==[seq],'example steps '+run)
    # run_id path
    rid=lookup._load_json('work/evidence/A/binary.json')['run_id']
    q=lookup._run_result(rid,{10},50,0)
    need([b['branch_id'] for b in q['referenced_by']]==['13-BINARY#B1','13-BINARY#B2'],'run_id example')
    # contiguous/non-contiguous seq union
    seqset={8,9,10,12,13,14}
    q=lookup._run_result('work/evidence/A/binary.json',seqset,50,0)
    exp=sorted(set().union(*(expected[('work/evidence/A/binary.json',s)] for s in seqset)))
    need([b['branch_id'] for b in q['referenced_by']]==exp,'seq union')
    # pagination: page-specific unions, not whole run
    full=lookup._run_result('work/evidence/A/binary.json',None,5,0)
    for offset in (0,5):
        q=lookup._run_result('work/evidence/A/binary.json',None,5,offset)
        seqs={s['seq'] for s in q['steps']}
        exp=sorted(set().union(*(expected[('work/evidence/A/binary.json',s)] for s in seqs)))
        need([b['branch_id'] for b in q['referenced_by']]==exp,'page union offset '+str(offset))
    need(full['next']==5,'page next')
    # empty page and no-seq step
    q=lookup._run_result('work/evidence/A/binary.json',{999999},5,0)
    need(q['total_steps']==0 and q['steps']==[] and q['referenced_by']==[] and q['factor_refs']==[] and q['next'] is None,'empty seq page')
    q=lookup._run_result('work/evidence/A/binary.json',None,5,999999)
    need(q['total_steps']>0 and q['steps']==[] and q['referenced_by']==[] and q['factor_refs']==[] and q['next'] is None,'empty offset page')
    # filters
    q=lookup._run_result('work/evidence/A/binary.json',{10},50,0,citation='behavior')
    need([b['branch_id'] for b in q['referenced_by']]==['13-BINARY#B1'],'citation filter')
    q=lookup._run_result('work/evidence/A/binary.json',{10},50,0,branch='13-BINARY#B1')
    need([b['branch_id'] for b in q['referenced_by']]==['13-BINARY#B1'],'branch filter')
    q=lookup._run_result('work/evidence/A/binary.json',{10},50,0,status='verified')
    exp=sorted(bid for bid in expected[('work/evidence/A/binary.json',10)] if branch_meta[bid].get('status')=='verified')
    need([b['branch_id'] for b in q['referenced_by']]==exp,'status filter')
    q=lookup._run_result('work/evidence/A/binary.json',None,50,0,citation='candidate')
    need(q['steps']==[] and q['referenced_by']==[] and q['factor_refs']==[],'empty filter')
    print('PASS: %d steps, branch refs and factor refs match per (run,seq); examples, paging, filters and empty pages pass'%len(all_steps))
if __name__=='__main__': main()
