"""B02 checks: 14 cards, 47 new facts, double-run 8.0.22 functions and C00, Q13-Q15/Q19 notes, old counts preserved."""
import json, sys
from pathlib import Path
B=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B))
import phase2
CARDS=['F-HEX','F-CONCAT','F-TRIM','F-CAST','F-COALESCE','F-IFNULL','F-ROUND','F-DATE_ADD','F-JSON_EXTRACT','F-COUNT','F-SUM','F-ROW_NUMBER','F-RANK','C00']
def need(ok,msg):
    if not ok: raise SystemExit('FAIL: '+msg)
def main():
    recs=phase2._records(); rmap={r['id']:r for r in recs}; bind=phase2._bindings()
    need(len(recs)==54,'record total != 54')
    need(all(phase2.validate_record(r)['validation']['valid'] for r in recs),'record validation failed')
    need(len(bind['facts'])==168 and len(bind['record_facts'])==54,'binding counts changed')
    need(len(bind['claims'])==87 and len(bind['e_reviews'])==17,'old claim/e counts changed')
    b02=[]; run_ids={}
    for card in CARDS:
        rid='P2-'+card
        need(rid in rmap,'missing '+rid); r=rmap[rid]; b02.append(r)
        need(r['status']=='verified' and r['citable'] is True,'not verified/citable '+rid)
        need(r.get('manual',{}).get('version')=='8.0.22','manual version '+rid)
        facts=r['facts']; need(len(facts)>=3,rid+' fewer than 3 facts')
        for f in facts:
            need(f.get('citable') is True and f.get('citation')=='behavior',rid+' fact not citable '+f['fact_id'])
            need(f['fact_id'] in bind['facts'],rid+' fact not bound')
            p2=[e for e in f['evidence'] if e.get('source')=='p2_run']
            need(len(p2)==2,rid+' fact lacks two p2 refs '+f['fact_id'])
            need(len({e['run_id'] for e in p2})==2,rid+' fact run ids not distinct '+f['fact_id'])
            for e in p2:
                run_ids[e['run_id']]=e['path']
                d=phase2._load(e['path']); need(phase2._run_ok(d),rid+' run build '+e['path'])
                need(d['run_id']==e['run_id'],rid+' run id mismatch')
                need(len(e['seqs'])==len(e['step_labels']),rid+' seq/label length')
        if card.startswith('F-'):
            table_ok=False
            for f in facts:
                for e in f['evidence']:
                    if e.get('source')!='p2_run': continue
                    for sq in e['seqs']:
                        st=phase2._step(e['path'],sq)
                        if st and 'FROM t_' in (st.get('sql') or ''): table_ok=True
            need(table_ok,rid+' lacks table/SQL clause evidence')
            need(len(facts)>=3,rid+' contrasts <3')
        if card=='C00':
            need(len(facts)==8,'C00 fact count != 8')
            for f in facts:
                cond=f['conditions']; need(cond.get('collation_id') and cond.get('pad_attribute'),'C00 fact conditions '+f['fact_id'])
                labs=[l for e in f['evidence'] for l in e['step_labels']]
                for suf in ('.compare','.sort','.group','.unique.i1'):
                    need(any(l.endswith(suf) for l in labs),'C00 fact lacks '+suf+' '+f['fact_id'])
    # runs: exactly four B02 run ids, each double pair same spec, A/B outputs same
    need(len(run_ids)==4,'B02 run count != 4')
    pairs={}
    for rid,path in run_ids.items():
        stem=Path(path).stem
        pairs.setdefault(stem.rsplit('-',1)[0],[]).append(path)
    for stem,paths in pairs.items():
        need(len(paths)==2,stem+' pair missing')
        a,b=[phase2._load(x) for x in sorted(paths)]
        need(a['run_id']!=b['run_id'],stem+' run ids equal')
        sig=lambda d:[[s.get(k) for k in ('sql','rows','errno','warning_count','warnings')] for s in d['steps']]
        need(sig(a)==sig(b),stem+' A/B outputs differ')
    # warning 1292 recorded on cast.warn (correctness criterion for numeric conversion)
    d=phase2._load('phase2/evidence/runs/p2-b02-functions-a.json')
    st=next(s for s in d['steps'] if s['label']=='cast.warn')
    need(st['warning_count']==1 and st['warnings']==[['Warning',1292,"Truncated incorrect INTEGER value: 'abc'"]],'cast warning evidence mismatch')
    # Q notes
    qs={}
    for cid,keys in [('P2-C00',['Q13']),('P2-F-COUNT',['Q14']),('P2-F-SUM',['Q14']),('P2-F-ROW_NUMBER',['Q15']),('P2-F-RANK',['Q15']),('P2-F-JSON_EXTRACT',['Q19'])]:
        for k in keys:
            need(rmap[cid].get('questions',{}).get(k),cid+' missing '+k); qs[cid+'.'+k]=rmap[cid]['questions'][k]
    # counts from details
    old_facts=len([fid for fid in bind['facts'] if not any(fid.startswith('P2-'+c+'.') for c in CARDS)])
    c00_facts=len(rmap['P2-C00']['facts']); f_facts=sum(len(rmap['P2-'+c]['facts']) for c in CARDS if c.startswith('F-'))
    out={'status':'PASS','records':{'total':len(recs),'b02':len(b02),'old':len(recs)-len(b02)},'facts':{'total':len(bind['facts']),'b02':f_facts+c00_facts,'function':f_facts,'c00':c00_facts,'old':old_facts},
         'cards':{c:{'record':'P2-'+c,'facts':len(rmap['P2-'+c]['facts']),'run_ids':sorted({e['run_id'] for f in rmap['P2-'+c]['facts'] for e in f['evidence']})} for c in CARDS},
         'runs':{'pairs':len(pairs),'runs':len(run_ids),'function_steps':len(phase2._load('phase2/evidence/runs/p2-b02-functions-a.json')['steps']),'c00_steps':len(phase2._load('phase2/evidence/runs/p2-b02-c00-a.json')['steps'])},
         'questions':qs,'old_counts':{'claims':len(bind['claims']),'e_reviews':len(bind['e_reviews'])},'manual_versions':'all 8.0.22'}
    (B/'output/p2/b02-checks.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(out,ensure_ascii=False))
if __name__=='__main__': main()
