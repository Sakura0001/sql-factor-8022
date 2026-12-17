"""B01R1 checks: condition-aware E reviews, X06 per-round criteria/warnings, Q09 R5/deep DDL binding, new-card lookup."""
import collections, csv, json, sys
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
    cov=phase2.validate_bindings_coverage(); need(not cov,'binding coverage: '+str(cov))
    need(set(bindings['claims'])==set(claims),'claim IDs differ')
    for rid,rec0 in records.items():
        v=phase2.validate_record(rec0)
        need(v['validation']['valid'],rid+' invalid: '+str(v['validation']['errors'])[:300])
    out['checks']['coverage']={'claims':len(claims),'facts':len(bindings['facts']),'records':len(records),'e_reviews':len(bindings['e_reviews'])}
    # --- T type cards ---
    ttypes={'T-INT':'P2-T-INT','T-DECIMAL':'P2-T-DECIMAL','T-DATE':'P2-T-DATE','T-DATETIME':'P2-T-DATETIME','T-TIMESTAMP':'P2-T-TIMESTAMP','T-CHAR':'P2-T-CHAR','T-BLOB':'P2-T-BLOB','T-TEXT':'P2-T-TEXT','T-JSON':'P2-T-JSON'}
    t_out={}
    branches=phase2._branches()
    cmp_total=0; refs=0; unique_refs=set()
    for task,rid in ttypes.items():
        rec=phase2.validate_record(records[rid])
        need(rec['citable'] is True,rid+' not citable')
        facts=rec['facts']; fids={f['fact_id'] for f in facts}
        need(len(facts)>=3,rid+' fewer than 3 facts')
        acc=rec.get('acceptance') or {}; bnd=acc.get('boundary_fact_ids') or []; obj=acc.get('object_fact_ids') or []
        need(bnd and set(bnd)<=fids,rid+' boundary facts missing'); need(obj and set(obj)<=fids,rid+' object facts missing')
        for f in facts:
            need(f.get('citable') is True and f.get('citation')=='behavior',rid+' fact not citable: '+f['fact_id'])
            for e in f.get('evidence') or []:
                if e.get('source')=='deep_claim': need(lookup.query(claim=e['claim_id'],citation='behavior').get('citable') is True,rid+' claim not citable: '+e['claim_id'])
        need(rec.get('r6_branch_ids'),rid+' has no R6 branches')
        rc=rec.get('r6_comparison') or {}
        cmps=rc.get('fact_comparison')
        need(isinstance(cmps,list) and len(cmps)==len(facts),rid+' fact_comparison missing/length')
        fmap={f['fact_id']:f for f in facts}
        need(collections.Counter(c.get('fact_id') for c in cmps)==collections.Counter(f['fact_id'] for f in facts),rid+' fact_comparison fact set or duplicates')
        branch_list={b.get('branch_id') for b in rc.get('branches') or []}
        for c in cmps:
            cmp_total+=1
            f=fmap.get(c.get('fact_id'))
            need(f is not None,rid+' fact_comparison unknown fact '+str(c.get('fact_id')))
            ev_claims=[e.get('claim_id') for e in f.get('evidence') or [] if e.get('source')=='deep_claim']
            need(c.get('claim_id') in ev_claims,rid+' fact_comparison claim mismatch '+str(c.get('fact_id')))
            need(c.get('deep_conditions')==f.get('conditions'),rid+' fact_comparison conditions mismatch '+str(c.get('fact_id')))
            for b in c.get('r6_branch_ids') or []:
                refs+=1; unique_refs.add(b)
                need(b in branches,rid+' unknown branch '+str(b))
                need(b.split('#',1)[0] in (rec.get('r6_entry_ids') or []),rid+' cross-type branch '+str(b))
                need(b in (rec.get('r6_branch_ids') or []) and b in branch_list,rid+' branch not listed '+str(b))
        need(all(isinstance(g,str) for g in rec.get('gaps') or []),rid+' gaps not flat strings')
        need(all(isinstance(g,str) for g in rec.get('untested_reasons') or []),rid+' untested reasons not flat')
        need(rc.get('reuse_scope'),rid+' reuse_scope missing')
        t_out[task]={'record':rid,'facts':len(facts),'boundary_facts':bnd,'object_facts':obj,'claims':len(rec.get('deep_claim_ids') or []),'r6_branches':len(rec.get('r6_branch_ids') or []),'fact_comparison':len(rc['fact_comparison']),'conflict_notes':len(rec.get('conflict_notes') or [])}
    need(all(records[ttypes[t]].get('conflict_notes') for t in ('T-DATE','T-DATETIME')),'DATE/DATETIME conflict notes missing')
    need(cmp_total==46 and refs==60 and len(unique_refs)==36,'comparison counts changed: '+str((cmp_total,refs,len(unique_refs))))
    out['checks']['comparisons']={'comparisons':cmp_total,'refs':refs,'unique_refs':len(unique_refs)}
    out['checks']['types']=t_out
    # --- E reviews ---
    factor_rows={r['factor_id']:r for r in csv.DictReader((B/'output/r4/binary-varbinary-factors.tsv').open(),delimiter='\t')}
    expected_verdict={'B02':'observed','B04':'citable','B05':'citable','B06':'observed','B10':'observed','B11':'citable','B12':'observed','B13':'observed','B14':'observed','V02':'citable','V03':'observed','V04':'citable','V05':'observed','V06':'observed','V10':'observed','V12':'observed','V15':'observed'}
    expected_claims={'B04':['clm.T-type-binary.deep-len-boundary-255'],'B05':['clm.T-type-binary.deep-len-boundary-256-rejected'],'V02':['clm.T-type-varbinary.deep-len-omitted-rejected'],'V04':['clm.T-type-varbinary.declaration-forms']}
    nested={'B02':['B02','V03','B06','V06'],'V03':['B02','V03','B06','V06'],'B06':['B02','V03','B06','V06'],'V06':['B02','V03','B06','V06']}
    e_out={}
    for rid,er in bindings['e_reviews'].items():
        rec=records[rid]; v=phase2.validate_record(rec)
        need(v['validation']['valid'],rid+' invalid: '+str(v['validation']['errors'])[:300])
        need(rec.get('kind')=='factor_review' and rec.get('old_level')=='observed' and rec.get('citation')=='observed' and rec.get('citable') is False,rid+' must keep observed level')
        fid=er['factor_id']; row=factor_rows[fid]
        need(rec.get('observation_refs')==er.get('observation_refs'),rid+' observation_refs differ')
        need(er['observation_refs']==[x for x in row['observation_refs'].split(';') if x],rid+' factor observation_refs differ from R6 table')
        need(rec.get('verdict')==expected_verdict[fid],rid+' verdict expected '+expected_verdict[fid]+' got '+str(rec.get('verdict')))
        need(sorted(rec.get('citable_claim_ids') or [])==sorted(expected_claims.get(fid,[])),rid+' citable_claim_ids differ')
        if fid in ('B02','V03','B06','V06'):
            need(rec.get('citable_claim_ids')==[] and rec.get('citable_fact_ids')==[],rid+' must not advertise citable evidence')
            for it in rec['findings']:
                need(not (it.get('verdict')=='citable'),rid+' wrong same-condition finding: '+it['item'])
        if fid=='B11':
            need(rec.get('citable_fact_ids')==['P2-X02.binary-unique'] and rec.get('citable_claim_ids')==[],'E-B11 citable scope')
            it=next(x for x in rec['findings'] if x.get('match_type')=='same_condition_p2_fact')
            need(it.get('caveats') and any('id' in c for c in it['caveats']),'E-B11 caveats missing')
        for it in rec['findings']:
            need(set(it.get('observation_refs') or [])<=set(er['observation_refs']),rid+' finding refs outside factor')
            need(it.get('verdict') in ('citable','observed'),rid+' unexpected verdict')
            need(it.get('scope') in ('r6_condition','deep_related'),rid+' missing/unknown scope')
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
            else:
                if it['match_type']=='same_condition_observed':
                    need(it.get('claim_ids'),rid+' observed same-condition missing claim')
                    for cid in it['claim_ids']: need(claims[cid]['status']=='observed',rid+' observed claim not observed: '+cid)
                elif it['match_type']=='related':
                    for cid in it.get('claim_ids') or []: need(cid in claims,rid+' missing related claim '+cid)
                elif it['match_type']=='none':
                    need(not it.get('claim_ids') and not it.get('fact_ids'),rid+' none item has refs')
                else:
                    raise SystemExit('FAIL: '+rid+' unknown observed match type')
        need(rec.get('citable_claim_ids')==er['citable_claim_ids'],rid+' citable claim set differs')
        need(rec.get('citable_fact_ids')==er['citable_fact_ids'],rid+' citable fact set differs')
        need(rec.get('related_claim_ids')==er['related_claim_ids'],rid+' related claim set differs')
        e_out[fid]={'record':rid,'old_level':'observed','verdict':rec['verdict'],'citable_claims':len(rec['citable_claim_ids']),'citable_facts':len(rec['citable_fact_ids']),'related_claims':len(rec['related_claim_ids']),'observed_items':len(rec['retained_observed'])}
    need(len(e_out)==17,'E review count != 17')
    findings_total=sum(len(records['P2-E-'+fid]['findings']) for fid in e_out)
    citable_total=sum(1 for fid in e_out for it in records['P2-E-'+fid]['findings'] if it['verdict']=='citable')
    observed_total=sum(1 for fid in e_out for it in records['P2-E-'+fid]['findings'] if it['verdict']=='observed')
    need(findings_total==26 and citable_total==5 and observed_total==21,'E findings summary changed: '+str((findings_total,citable_total,observed_total)))
    out['checks']['findings_summary']={'total':findings_total,'citable':citable_total,'observed':observed_total}
    out['checks']['e_reviews']=e_out
    for fid in e_out:
        r=lookup.query('E-'+fid); need(r['count']==1 and r['items'][0]['id']=='P2-E-'+fid,'E-'+fid+' lookup')
    need(lookup.query('V02',citation='observed')['count']==1 and lookup.query('V02',citation='observed')['items'][0]['id']=='P2-V02','V02 A03 entry changed')
    out['checks']['e_lookup']={'E_records':len(e_out),'V02_preserved':True}
    # --- X06/Q10 per-round criteria and warnings ---
    crit=read(B/'phase2/evidence/specs/x06-overlong-criteria.json'); cases=crit['cases']
    runs={}
    for tag,path in [('a','phase2/evidence/runs/x06-overlong-a.json'),('b','phase2/evidence/runs/x06-overlong-b.json')]:
        d=read(B/path); need(d.get('server',{}).get('version')=='8.0.22' and d.get('server',{}).get('mysqld_sha256')==phase2.QUALIFIED_BUILD,'x06 run build '+tag)
        need(not d.get('server_died') and not d.get('proc_handle_suspect'),'x06 server issue '+tag); need(len(d.get('steps') or [])==38,'x06 step count '+tag)
        runs[tag]=(path,d,{s['label']:s for s in d['steps']})
    need(runs['a'][1]['run_id']!=runs['b'][1]['run_id'],'x06 run ids not distinct')
    key=lambda s:(s['seq'],s['label'],s['sql'],s['errno'],s['rows'],s['expect_errno'],s['expect_rows'],s.get('warning_count'),s.get('warnings'))
    need([key(s) for s in runs['a'][1]['steps']]==[key(s) for s in runs['b'][1]['steps']],'x06 A/B differ')
    x06={}
    for case_key,case in cases.items():
        labels=case['labels']; exp=case['expected']; res={}
        for tag in ('a','b'):
            mp=runs[tag][2]
            need(mp[labels['mode']]['sql']==exp['mode']['sql'],'x06 '+case_key+' '+tag+' mode SQL')
            need(mp[labels['mode']]['errno']==exp['mode']['errno'],'x06 '+case_key+' '+tag+' mode errno')
            need(mp[labels['mode_read']]['rows']==exp['mode_read']['rows'],'x06 '+case_key+' '+tag+' mode read')
            need(mp[labels['ddl']]['sql']==exp['ddl']['sql'] and mp[labels['ddl']]['errno']==0,'x06 '+case_key+' '+tag+' DDL')
            need(mp[labels['seed']]['sql']==exp['seed']['sql'] and mp[labels['seed']]['errno']==0,'x06 '+case_key+' '+tag+' seed')
            need(mp[labels['pre']]['rows']==exp['pre']['rows'],'x06 '+case_key+' '+tag+' pre rows')
            a=mp[labels['action']]
            need(a['sql']==exp['action']['sql'],'x06 '+case_key+' '+tag+' action SQL')
            need(a['errno']==exp['action']['errno'],'x06 '+case_key+' '+tag+' action errno')
            need([w[:2] for w in (a.get('warnings') or [])]==[w[:2] for w in exp['action']['warnings']],'x06 '+case_key+' '+tag+' immediate warning level/code')
            need(a.get('warning_count')==exp['action']['warning_count'],'x06 '+case_key+' '+tag+' warning_count')
            need(mp[labels['post']]['rows']==exp['post']['rows'],'x06 '+case_key+' '+tag+' post rows')
        res={'mode_sql':exp['mode']['sql'],'ddl_sql':exp['ddl']['sql'],'seed_sql':exp['seed']['sql'] if 'seed' in exp else case['expected']['seed']['sql'],'pre_rows':exp['pre']['rows'],'action_sql':exp['action']['sql'],'errno':exp['action']['errno'],'warnings':exp['action']['warnings'],'warning_count':exp['action']['warning_count'],'post_rows':exp['post']['rows']}
        x06[case_key]=res
    for tag in ('a','b'):
        mp=runs[tag][2]
        need(mp['strict.mode']['warnings'] and mp['strict.mode']['warnings'][0][1]==3135,'x06 strict mode 3135 observation changed '+tag)
        need(mp['cleanup.drop'].get('errno')==0,'x06 cleanup '+tag)
    # X06 fact evidence must bind criteria case and all labels
    x06rec=phase2.validate_record(records['P2-X06'])
    need(x06rec['validation']['valid'] and x06rec['citable'] is True,'X06 record invalid: '+str(x06rec['validation']['errors'])[:300])
    fact_map={f['fact_id']:f for r in records.values() for f in r.get('facts') or []}
    for fact_id,case_key in [('P2-X06.insert-strict','insert.strict'),('P2-X06.update-strict','update.strict'),('P2-X06.ignore-strict','ignore.strict'),('P2-X06.insert-empty','insert.empty'),('P2-X06.update-empty','update.empty'),('P2-X06.ignore-empty','ignore.empty')]:
        f=fact_map[fact_id]
        need(f.get('citable') is True,fact_id+' not citable')
        for ev in f.get('evidence') or []:
            need(ev.get('criteria_path')=='phase2/evidence/specs/x06-overlong-criteria.json' and ev.get('criteria_case')==case_key,fact_id+' criteria binding missing')
            need(ev.get('step_labels')==list(cases[case_key]['labels'].values()),fact_id+' labels differ')
    out['checks']['x06']={'runs':{tag:runs[tag][1]['run_id'] for tag in ('a','b')},'cases':x06,'mode_warning_3135_ignored':True,'same_value_hex':'4142434445','cleanup':'DROP DATABASE x06','criteria':'phase2/evidence/specs/x06-overlong-criteria.json'}
    # --- Q09 ---
    r5path='work/evidence/R5/charset/charset-boundaries.json'; r5=read(B/r5path); qcrit=read(B/'phase2/evidence/specs/q09-r5-criteria.json')
    need(r5.get('server',{}).get('version')=='8.0.22' and r5.get('server',{}).get('mysqld_sha256')==phase2.QUALIFIED_BUILD,'r5 build')
    need(qcrit.get('run_id')==r5.get('run_id'),'q09 criteria run_id')
    q09rec=phase2.validate_record(records['P2-Q09']); need(q09rec['validation']['valid'] and q09rec['citable'] is True,'Q09 record invalid')
    q09_fact_map={f['fact_id']:f for f in q09rec['facts']}
    for fid,spec in qcrit['facts'].items():
        f=q09_fact_map[fid]; need(f.get('citable') is True,fid+' not citable')
        # check bound R5 evidence labels/seqs include SET NAMES, DDL, insert, read/action
        for ev in f.get('evidence') or []:
            if ev.get('source')=='r5_run':
                need(ev.get('run_id')==r5.get('run_id'),fid+' run_id missing')
                need(ev.get('criteria_fact')==fid and ev.get('criteria_path')=='phase2/evidence/specs/q09-r5-criteria.json',fid+' criteria binding missing')
                need(ev.get('step_labels')==[st['label'] for st in spec['steps']],fid+' labels differ')
                roles={st['role'] for st in spec['steps']}
                need({'names','ddl','insert'}<=roles,fid+' missing names/ddl/insert')
                if fid!='P2-Q09.gbk-emoji-rejected': need('read' in roles,fid+' missing read')
        # compare actual R5 steps to criteria
        for st in spec['steps']:
            s=next(s for s in r5['steps'] if s['seq']==st['seq'])
            need(s.get('sql')==st['sql'] and s.get('label')==st['label'],fid+' step SQL/label '+str(st['seq']))
            need(s.get('errno')==st['errno'],fid+' step errno '+str(st['seq']))
            if 'rows' in st: need(s.get('rows')==st['rows'],fid+' step rows '+str(st['seq']))
    # deep DDL evidence for VARCHAR(4)
    deep_ev=[ev for ev in q09_fact_map['P2-Q09.utf8mb4-cn']['evidence'] if ev.get('source')=='deep_case_step']
    need(len(deep_ev)==1 and deep_ev[0].get('expected_sql','').startswith('CREATE TABLE t (b VARCHAR(4))'),'Q09 deep DDL evidence missing')
    q09=lookup.query('Q09'); need(q09['count']==1 and q09['items'][0]['id']=='P2-Q09','Q09 lookup')
    out['checks']['q09']={'record':'P2-Q09','facts':[f['fact_id'] for f in q09rec['facts']],'gaps':q09rec.get('gaps') or [],'r5_run_id':r5.get('run_id'),'deep_ddl':deep_ev[0].get('expected_sql')}
    # --- new card lookup ---
    cards=list(ttypes)+['E-'+x for x in ['B02','B04','B05','B06','B10','B11','B12','B13','B14','V02','V03','V04','V05','V06','V10','V12','V15']]+['X06']
    card_out={}
    for c in cards:
        q=lookup.query(c); need(q['count']==1 and q['items'][0]['id'] in {ttypes.get(c),'P2-'+c,'P2-E-'+c[2:] if c.startswith('E-') else None,'P2-X06'},'card lookup '+c)
        card_out[c]=q['items'][0]['id']
    need(len(card_out)==27,'new card count !=27')
    out['checks']['new_cards']=card_out; out['checks']['status']='PASS'
    (B/'output/p2/b01-checks.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'status':'PASS','types':len(t_out),'e_reviews':len(e_out),'findings':out['checks']['findings_summary'],'comparisons':out['checks']['comparisons'],'x06_runs':out['checks']['x06']['runs'],'q09':'P2-Q09','new_cards':len(card_out),'claims':len(claims),'facts':len(bindings['facts']),'records':len(records)},ensure_ascii=False))
if __name__=='__main__': main()
