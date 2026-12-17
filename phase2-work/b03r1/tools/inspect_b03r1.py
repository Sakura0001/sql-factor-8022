"""Independent B03R1 source audit: deep claims/cases, B03R1 group1-3 runs, B02 evidence, R5 Q09, bindings, E reviews, aliases."""
import json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CAND=ROOT/'phase2-work/candidate-b03r1/sprint8022'
P=CAND/'phase2'
def read(p): return json.loads(Path(p).read_text())
def lines(p): return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def main():
    raw=lines(P/'deep/raw-cases.jsonl'); cases={}
    for x in raw:
        p=ROOT/x['original_project_path']
        assert (ROOT/'evidence/mysql-8.0.22') in p.resolve().parents, x['original_project_path']
        if p not in cases: cases[p]={y['case_id']:y for y in lines(p)}
        assert x['case']==cases[p][x['case_id']], x['case_id']
        assert x['run_id']==p.parent.name, (x['run_id'],p.parent.name)
    claims=read(P/'claims/selected-deep-claims.json')['claims']
    stepmap={}; diffs=[]
    for c in claims:
        src=read(ROOT/'claims/8022'/f"{c['package']}.json")
        orig=next(v for v in src['claims'] if v['claim_id']==c['claim_id'])
        assert all(c[k]==orig[k] for k in ('status','statement','scope','conditions')), c['claim_id']
        assert c['source_evidence_count']==len((orig.get('evidence') or [])+(orig.get('contrary_evidence') or [])), c['claim_id']
        by={s['step_id']:s for s in (orig.get('evidence') or [])+(orig.get('contrary_evidence') or [])}
        for s in c['steps']:
            a=raw[s['raw_case_ref']['index']]
            assert (a['case_id'],a['run_id'])==(s['case_id'],s['run_id'])
            if s['step_id'] not in by or any(s[k]!=by[s['step_id']][k] for k in ['case_id','run_id','sql','actual','expected','verdict']):
                diffs.append(s['step_id'])
            stepmap[c['claim_id'],s['step_id']]=s
    specs=[q for q in sorted((P/'evidence/specs').glob('*.json')) if 'criteria' not in q.stem]
    runs={}; run_ids={}
    for q in specs:
        spec=read(q); pair=[]
        for side in 'ab':
            path=P/'evidence/runs'/(q.stem+'-'+side+'.json'); d=read(path)
            assert d['server']['version']=='8.0.22' and d['server']['mysqld_sha256']=='e4d95450e84d2639c7b75309baa3518157816917cc789032cdc03b3814487a8c', path
            assert not d['server_died'] and not d['proc_handle_suspect'] and len(spec['steps'])==len(d['steps']), path
            assert d['run_id'] not in runs, d['run_id']
            runs[d['run_id']]=d; run_ids[q.stem+'-'+side]=d['run_id']
            for n,(a,b) in enumerate(zip(spec['steps'],d['steps']),1):
                assert n==b['seq'] and all(a.get(k)==b.get(k) for k in ['sql','label','expect_errno','expect_rows']), (path,n)
                assert b['errno']==a['expect_errno'] and ('expect_rows' not in a or b['rows']==a.get('expect_rows')) and b.get('errno_ok') is not False and b.get('rows_ok') is not False, (path,n)
            pair.append([[s.get(k) for k in ('sql','rows','errno','warning_count','warnings')] for s in d['steps']])
        assert pair[0]==pair[1], q.name
    # A03 checks preserved
    recs=lines(P/'records.jsonl')
    fs=next(r for r in recs if r['id']=='P2-F-SUBSTRING')
    q03=next(f for f in fs['facts'] if f['fact_id']=='P2-F-SUBSTRING.omitted-length-vs-null')
    q03_sql=[stepmap[e['claim_id'],s]['sql'] for e in q03['evidence'] for s in e['step_ids']]
    assert q03['evidence'][0]['step_ids']==['cas.F-str-substring.grid-binary-5.0017.s03']
    assert q03['evidence'][1]['step_ids']==['cas.F-str-substring.ext-null-length-binary-5.2112.s03']
    assert q03_sql==['SELECT HEX(SUBSTRING(b, -1)) FROM t','SELECT HEX(SUBSTRING(b, -1, NULL)) FROM t']
    bindings=read(P/'fact-bindings.json')
    assert len(bindings['facts'])==225 and len(bindings['record_facts'])==68 and len(bindings['claims'])==87 and len(bindings['e_reviews'])==17
    partial=[cid for cid,b in bindings['claims'].items() if b['partial']]
    assert len(partial)==6
    sys.path.insert(0,str(CAND)); import phase2
    invalid=[]
    for r in recs:
        v=phase2.validate_record(r)
        if not v['validation']['valid']: invalid.append((r['id'],v['validation']['errors'][:3]))
    for cid in phase2._claims():
        ce=phase2.validate_claim(cid)
        if ce: invalid.append((cid,ce[:3]))
    cov=phase2.validate_bindings_coverage()
    r5=read(CAND/'work/evidence/R5/charset/charset-boundaries.json')
    def r5step(seq): return next(s for s in r5['steps'] if s['seq']==seq)
    q09={'utf8mb4_emoji':r5step(6).get('rows'),'gbk_cn':r5step(13).get('rows'),'gbk_emoji_errno':r5step(14).get('errno'),'r5_run_id':r5.get('run_id')}
    x06={q.stem:{'run_a':run_ids[q.stem+'-a'],'run_b':run_ids[q.stem+'-b'],'steps':len(read(P/'evidence/runs'/(q.stem+'-a.json'))['steps'])} for q in specs if q.stem=='x06-overlong'}
    out={'deep':{'cases':len(raw),'claims':len(claims),'steps':len(stepmap),'diffs':diffs},
         'runs':{k:len(v['steps']) for k,v in runs.items()},'run_count':len(runs),'run_pairs':len(specs),
         'q03':{'steps':q03['evidence'],'sql':q03_sql},'q09':q09,'x06':x06,
         'bindings':{'facts':len(bindings['facts']),'records':len(bindings['record_facts']),'claims':len(bindings['claims']),'e_reviews':len(bindings['e_reviews']),'partial_claims':partial,'coverage_errors':cov},
         'records':{'A03':12,'T_types':9,'E_reviews':17,'X06':1,'Q09':1,'B02':14,'B03R1':14,'total':len(recs)},
         'invalid_records_or_claims':invalid,'aliases':{r['id']:{'facts':len(r['facts']),'missing':[f['fact_id'] for f in r['facts'] if f['fact_id'] not in r.get('aliases',[])]} for r in recs if any(f['fact_id'] not in r.get('aliases',[]) for f in r['facts'])} }
    dest=ROOT/'phase2-work/b03r1/logs/inspect-b03r1.json'; dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(out,ensure_ascii=False))
    if diffs or invalid or cov or len(runs)!=22 or len(claims)!=87 or len(raw)!=199 or len(recs)!=68:
        raise SystemExit(1)
if __name__=='__main__': main()
