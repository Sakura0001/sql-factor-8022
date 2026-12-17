"""B01 checks: 9 T type cards, 17 E reviews, X06/Q10 double-run criteria, Q09 evidence and new-card lookup."""
import csv, json, sys, hashlib
from pathlib import Path
B = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(B)); sys.path.insert(0, str(B/'tools'))
import lookup, phase2
from p2_common import package_digest
def read(p): return json.loads(Path(p).read_text())
def need(cond,msg):
    if not cond: raise SystemExit('FAIL: '+msg)
def main():
    bindings=phase2._bindings(); records={r['id']:r for r in phase2._records()}; claims=phase2._claims()
    out={'target':'8.0.22','package_digest':package_digest(),'checks':{}}
    # --- global ID sets ---
    cov=phase2.validate_bindings_coverage(); need(not cov,'binding coverage: '+str(cov))
    need(set(bindings['claims'])==set(claims),'claim IDs differ')
    out['checks']['coverage']={'claims':len(claims),'facts':len(bindings['facts']),'records':len(records),'e_reviews':len(bindings['e_reviews'])}
    # --- T type cards ---
    ttypes={'T-INT':'P2-T-INT','T-DECIMAL':'P2-T-DECIMAL','T-DATE':'P2-T-DATE','T-DATETIME':'P2-T-DATETIME','T-TIMESTAMP':'P2-T-TIMESTAMP','T-CHAR':'P2-T-CHAR','T-BLOB':'P2-T-BLOB','T-TEXT':'P2-T-TEXT','T-JSON':'P2-T-JSON'}
    t_out={}
    for task,rid in ttypes.items():
        rec=lookup.validate_record(records[rid]) if hasattr(lookup,'validate_record') else phase2.validate_record(records[rid])
        need(rec['citable'] is True,rid+' not citable')
        facts=rec['facts']; fids={f['fact_id'] for f in facts}
        need(len(facts)>=3,rid+' fewer than 3 facts')
        acc=rec.get('acceptance') or {}
        bnd=acc.get('boundary_fact_ids') or []; obj=acc.get('object_fact_ids') or []
        need(bnd and set(bnd)<=fids,rid+' boundary facts missing')
        need(obj and set(obj)<=fids,rid+' object facts missing')
        for f in facts:
            need(f.get('citable') is True and f.get('citation')=='behavior',rid+' fact not citable: '+f['fact_id'])
            for e in f.get('evidence') or []:
                if e.get('source')=='deep_claim':
                    c=lookup.query(claim=e['claim_id'], citation='behavior')
                    need(c.get('citable') is True,rid+' claim not citable: '+e['claim_id'])
        need(rec.get('r6_branch_ids'),rid+' has no R6 branches')
        need(all(bid.split('#',1)[0]==rec['r6_entry_ids'][0] for bid in rec['r6_branch_ids']),rid+' R6 branch entry mismatch')
        t_out[task]={'record':rid,'facts':len(facts),'boundary_facts':bnd,'object_facts':obj,'claims':len(rec.get('deep_claim_ids') or []),'r6_branches':len(rec.get('r6_branch_ids') or []),'conflict_notes':len(rec.get('conflict_notes') or [])}
    need(all(records[ttypes[t]].get('conflict_notes') for t in ('T-DATE','T-DATETIME')),'DATE/DATETIME conflict notes missing')
    out['checks']['types']=t_out
    # --- E reviews ---
    factor_rows={r['factor_id']:r for r in csv.DictReader((B/'output/r4/binary-varbinary-factors.tsv').open(),delimiter='\t')}
    e_out={}
    for rid,er in bindings['e_reviews'].items():
        rec=records[rid]; v=phase2.validate_record(rec)
        need(v['validation']['valid'],rid+' invalid: '+str(v['validation']['errors'])[:300])
        need(rec.get('kind')=='factor_review' and rec.get('old_level')=='observed' and rec.get('citation')=='observed' and rec.get('citable') is False,rid+' must keep observed level')
        fid=er['factor_id']; row=factor_rows[fid]
        need(rec.get('observation_refs')==er.get('observation_refs'),rid+' observation_refs differ')
        need(er['observation_refs']==[x for x in row['observation_refs'].split(';') if x],rid+' factor observation_refs differ from R6 table')
        for it in rec['findings']:
            need(set(it.get('observation_refs') or [])<=set(er['observation_refs']),rid+' finding refs outside factor')
            if it['verdict']=='citable':
                if it['match_type']=='same_condition_deep':
                    need(it.get('claim_ids'),rid+' citable item missing claim')
                    for cid in it['claim_ids']:
                        need(claims[cid]['status']=='verified',rid+' citable claim not verified: '+cid)
                        need(lookup.query(claim=cid,citation='behavior').get('citable') is True,rid+' citable claim rejected: '+cid)
                elif it['match_type']=='same_condition_p2_fact':
                    need(it.get('fact_ids'),rid+' citable fact missing')
                    for f_id in it['fact_ids']:
                        fr=next((r for r in records.values() for f in r.get('facts') or [] if f['fact_id']==f_id),None)
                        need(fr is not None,rid+' missing fact '+f_id)
                        fv=phase2.validate_record(fr); ff=next(f for f in fv['facts'] if f['fact_id']==f_id)
                        need(ff.get('citable') is True,rid+' citable P2 fact not behavior: '+f_id)
                else:
                    raise SystemExit('FAIL: '+rid+' unknown citable match type')
            elif it['verdict']=='observed':
                if it['match_type']=='same_condition_observed':
                    need(it.get('claim_ids'),rid+' observed same-condition missing claim')
                    for cid in it['claim_ids']:
                        need(claims[cid]['status']=='observed',rid+' observed claim not observed: '+cid)
                elif it['match_type']=='related':
                    for cid in it.get('claim_ids') or []:
                        need(cid in claims,rid+' missing related claim '+cid)
                elif it['match_type']=='none':
                    need(not it.get('claim_ids') and not it.get('fact_ids'),rid+' none item has refs')
                else:
                    raise SystemExit('FAIL: '+rid+' unknown observed match type')
            else:
                raise SystemExit('FAIL: '+rid+' unexpected item verdict '+str(it.get('verdict')))
        need(rec.get('citable_claim_ids')==er['citable_claim_ids'],rid+' citable claim set differs')
        need(rec.get('citable_fact_ids')==er['citable_fact_ids'],rid+' citable fact set differs')
        need(rec.get('related_claim_ids')==er['related_claim_ids'],rid+' related claim set differs')
        e_out[fid]={'record':rid,'old_level':'observed','verdict':rec['verdict'],'citable_claims':len(rec['citable_claim_ids']),'citable_facts':len(rec['citable_fact_ids']),'related_claims':len(rec['related_claim_ids']),'observed_items':len(rec['retained_observed'])}
    need(len(e_out)==17,'E review count != 17')
    out['checks']['e_reviews']=e_out
    # E card retrieval: E-xx and fact ID; bare R6 factor V02 stays A03/P2-V02
    for fid in e_out:
        r=lookup.query('E-'+fid); need(r['count']==1 and r['items'][0]['id']=='P2-E-'+fid,'E-' + fid + ' lookup')
    need(lookup.query('V02',citation='observed')['count']==1 and lookup.query('V02',citation='observed')['items'][0]['id']=='P2-V02','V02 A03 entry changed')
    out['checks']['e_lookup']={'E_records':len(e_out),'V02_preserved':True}
    # --- X06/Q10 double run criteria ---
    crit=read(B/'phase2/evidence/specs/x06-overlong-criteria.json')
    runs={}
    for tag,path in [('a','phase2/evidence/runs/x06-overlong-a.json'),('b','phase2/evidence/runs/x06-overlong-b.json')]:
        d=read(B/path); need(d.get('server',{}).get('version')=='8.0.22' and d.get('server',{}).get('mysqld_sha256')==phase2.QUALIFIED_BUILD,'x06 run build '+tag)
        need(not d.get('server_died'),'x06 server died '+tag); need(len(d.get('steps') or [])==38,'x06 step count '+tag)
        runs[tag]=(path,d,{s['label']:s for s in d['steps']})
    need(runs['a'][1]['run_id']!=runs['b'][1]['run_id'],'x06 run ids not distinct')
    need([ (s['seq'],s['label'],s['sql'],s['errno'],s['rows'],s['expect_errno'],s['expect_rows']) for s in runs['a'][1]['steps']] == [ (s['seq'],s['label'],s['sql'],s['errno'],s['rows'],s['expect_errno'],s['expect_rows']) for s in runs['b'][1]['steps']],'x06 A/B differ')
    x06={}
    for label,exp in crit['expected'].items():
        steps={tag:runs[tag][2][label] for tag in ('a','b')}
        for tag,s in steps.items():
            need(s.get('errno')==exp['errno'],'x06 '+label+' '+tag+' errno')
            codes=[w[1] for w in (s.get('warnings') or [])]
            for code in exp['warnings_include']:
                need(code in codes,'x06 '+label+' '+tag+' warning '+str(code)+' got '+str(codes))
            need("X'4142434445'" in s.get('sql',''),'x06 '+label+' '+tag+' value differs')
            post_label=label.replace('.action','.post'); post=runs[tag][2][post_label]
            need(post.get('rows')==exp['post_rows'],'x06 '+label+' '+tag+' post rows')
        x06[label]={'errno':exp['errno'],'warnings':[w[1] for w in (steps['a'].get('warnings') or [])],'post_rows':exp['post_rows']}
    # pre rows / modes / cleanup
    for tag in ('a','b'):
        mp=runs[tag][2]
        need(mp['strict.mode.read'].get('rows')==[['STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION']],'x06 strict mode read '+tag)
        need(mp['empty.mode.read'].get('rows')==[['']],'x06 empty mode read '+tag)
        need(mp['cleanup.drop'].get('errno')==0,'x06 cleanup '+tag)
    out['checks']['x06']={'runs':{tag:runs[tag][1]['run_id'] for tag in ('a','b')},'criteria':crit['expected'],'observed':x06,'same_value_hex':'4142434445','cleanup':'DROP DATABASE x06'}
    # --- Q09 evidence ---
    r5=read(B/'work/evidence/R5/charset/charset-boundaries.json')
    need(r5.get('server',{}).get('version')=='8.0.22' and r5.get('server',{}).get('mysqld_sha256')==phase2.QUALIFIED_BUILD,'r5 build')
    def step(seq): return next(s for s in r5['steps'] if s['seq']==seq)
    need(step(6).get('rows')==[['F09F9880',1,4,'utf8mb4_0900_ai_ci']],'q09 utf8mb4 emoji')
    need(step(13).get('rows')==[['D6D0',1,2,'gbk_chinese_ci']],'q09 gbk cn')
    need(step(14).get('errno')==1366,'q09 gbk emoji errno')
    q09rec=phase2.validate_record(records['P2-Q09'])
    need(q09rec['validation']['valid'] and q09rec['citable'] is True,'Q09 record invalid')
    q09=lookup.query('Q09'); need(q09['count']==1 and q09['items'][0]['id']=='P2-Q09','Q09 lookup')
    out['checks']['q09']={'record':'P2-Q09','facts':[f['fact_id'] for f in q09rec['facts']],'gaps':q09rec.get('gaps') or [],'r5_run_id':r5.get('run_id')}
    # --- new card lookup ---
    cards=list(ttypes)+['E-'+x for x in ['B02','B04','B05','B06','B10','B11','B12','B13','B14','V02','V03','V04','V05','V06','V10','V12','V15']]+['X06']
    card_out={}
    for c in cards:
        q=lookup.query(c); need(q['count']==1 and q['items'][0]['id'] in {ttypes.get(c),'P2-'+c,'P2-E-'+c[2:] if c.startswith('E-') else None,'P2-X06'},'card lookup '+c)
        card_out[c]=q['items'][0]['id']
    need(len(card_out)==27,'new card count !=27')
    out['checks']['new_cards']=card_out
    out['checks']['status']='PASS'
    (B/'output/p2/b01-checks.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'status':'PASS','types':len(t_out),'e_reviews':len(e_out),'x06_runs':out['checks']['x06']['runs'],'q09':'P2-Q09','new_cards':len(card_out),'claims':len(claims),'facts':len(bindings['facts']),'records':len(records)},ensure_ascii=False))
if __name__=='__main__': main()
