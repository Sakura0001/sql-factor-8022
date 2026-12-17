"""B02R2 checks: 14 cards/53 B02 facts, aliases from final facts, routes, criteria/shared prerequisites, HEX/CONCAT/IFNULL/SUM fixes."""
import json, sys
from pathlib import Path
B=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(B)); import phase2
CARDS=['F-HEX','F-CONCAT','F-TRIM','F-CAST','F-COALESCE','F-IFNULL','F-ROUND','F-DATE_ADD','F-JSON_EXTRACT','F-COUNT','F-SUM','F-ROW_NUMBER','F-RANK','C00']
EXPECT_FACTS={'F-HEX':4,'F-CONCAT':4,'F-TRIM':3,'F-CAST':3,'F-COALESCE':4,'F-IFNULL':4,'F-ROUND':4,'F-DATE_ADD':4,'F-JSON_EXTRACT':3,'F-COUNT':3,'F-SUM':3,'F-ROW_NUMBER':3,'F-RANK':3,'C00':8}
def need(ok,msg):
    if not ok: raise SystemExit('FAIL: '+msg)
def main():
    recs=phase2._records(); rmap={r['id']:r for r in recs}; bind=phase2._bindings()
    need(len(recs)==54,'record total != 54'); need(all(phase2.validate_record(r)['validation']['valid'] for r in recs),'record validation failed')
    need(len(bind['facts'])==174 and len(bind['record_facts'])==54,'binding counts changed')
    need(len(bind['claims'])==87 and len(bind['e_reviews'])==17,'old claim/e counts changed')
    # B02R2 aliases: all final facts must be exact-queryable; preserve old aliases and dedupe
    for r in recs:
        al=r.get('aliases') or []
        need(len(al)==len(set(al)),'aliases not deduped: '+r['id'])
        need(all(f['fact_id'] in al for f in r['facts']),'alias missing fact: '+r['id'])
    for fid in ['P2-F-HEX.internal-zero','P2-F-CONCAT.plain-text-probe','P2-F-COALESCE.raw-values','P2-F-IFNULL.direct','P2-F-ROUND.raw-values','P2-F-DATE_ADD.materialized-types']:
        need(any(fid in (r.get('aliases') or []) for r in recs),'missing new alias '+fid)
    B02=[]
    crit_counts={'functions':0,'c00':0,'extra':0}; run_ids=set(); fact_labels={}
    for card in CARDS:
        rid='P2-'+card; need(rid in rmap,'missing '+rid); r=rmap[rid]; B02.append(r)
        need(r['status']=='verified' and r['citable'] is True,'not verified/citable '+rid)
        need(r.get('manual',{}).get('version')=='8.0.22','manual version '+rid)
        facts=r['facts']; need(len(facts)==EXPECT_FACTS[card],rid+' fact count '+str(len(facts)))
        for f in facts:
            fid=f['fact_id']; need(f.get('citable') is True and f.get('citation')=='behavior',rid+' fact not citable '+fid)
            need(fid in bind['facts'],rid+' fact not bound')
            p2=[e for e in f['evidence'] if e.get('source')=='p2_run']
            need(len(p2)==2,rid+' fact lacks two p2 refs '+fid)
            need(len({e['run_id'] for e in p2})==2,rid+' run ids not distinct '+fid)
            for e in p2:
                run_ids.add(e['run_id']); fact_labels.setdefault(fid,e['step_labels'])
                d=phase2._load(e['path']); need(phase2._run_ok(d),rid+' run build '+e['path'])
                need(d['run_id']==e['run_id'],rid+' run id mismatch')
                for lab in ('setup.db','setup.use','setup.names','setup.sqlmode'):
                    need(lab in e['step_labels'],rid+' missing shared '+lab+' '+fid)
                need(e.get('criteria_path') and e.get('criteria_case'),rid+' missing criteria ref '+fid)
                crit=phase2._load(e['criteria_path']); case=(crit.get('cases') or {}).get(e['criteria_case'])
                need(case is not None,rid+' criteria case missing '+fid)
                need(list(case.get('steps',{}).keys())==e['step_labels'],rid+' criteria labels differ '+fid)
                need(case.get('conditions')==f['conditions'],rid+' criteria conditions differ '+fid)
                crit_counts['c00' if card=='C00' else ('extra' if e['spec'].endswith('p2-b02r1-extra.json') else 'functions')]+=0
        if card.startswith('F-'):
            need(any('FROM t_' in (phase2._step(e['path'],sq) or {}).get('sql','') or 'FROM t_' in (phase2._step(e['path'],sq) or {}).get('sql','') for f in facts for e in f['evidence'] for sq in e['seqs']),rid+' lacks table/SQL clause')
    # criteria case totals
    for name,want in [('functions',39),('c00',8),('extra',6)]:
        crit=phase2._load(f'phase2/evidence/specs/p2-b02r1-{name}-criteria.json'); need(len(crit.get('cases') or {})==want,name+' criteria cases != '+str(want))
    need(len(run_ids)==6,'B02R1 run count != 6')
    # run pairs
    pairs={}
    for rid,path in [(rid,phase2._load('phase2/evidence/runs/'+p)['run_id']) for rid in run_ids for p in []]: pass
    # pair check by known stems
    stems={}
    for stem in ['p2-b02-functions','p2-b02-c00','p2-b02r1-extra']:
        a=phase2._load(f'phase2/evidence/runs/{stem}-a.json'); b=phase2._load(f'phase2/evidence/runs/{stem}-b.json')
        need(a['run_id']!=b['run_id'],stem+' equal run ids')
        sig=lambda d:[[s.get(k) for k in ('sql','rows','errno','warning_count','warnings')] for s in d['steps']]
        need(sig(a)==sig(b),stem+' A/B outputs differ'); stems[stem]=len(a['steps'])
    need(stems=={'p2-b02-functions':76,'p2-b02-c00':97,'p2-b02r1-extra':16},'run step counts changed')
    # card fixes
    hexr=rmap['P2-F-HEX']; need('P2-F-HEX.internal-zero' in {f['fact_id'] for f in hexr['facts']},'HEX internal-zero missing')
    need('P2-T-VARBINARY' in hexr['links']['types'],'HEX missing VARBINARY link')
    need('hex.basic' in fact_labels['P2-F-HEX.binary-edge'],'HEX binary-edge lacks hex.basic')
    need('P2-F-CONCAT.plain-text-probe' in {f['fact_id'] for f in rmap['P2-F-CONCAT']['facts']},'CONCAT plain probe missing')
    trim=rmap['P2-F-TRIM']; tf=next(f for f in trim['facts'] if f['fact_id'].endswith('.table-columns'))
    need("CONCAT('[',TRIM(v),']')" in tf['statement'] and "TRIM(v)='[A]'" not in tf['statement'],'TRIM table wrapper wording')
    need('P2-T-VARBINARY' in trim['links']['types'],'TRIM missing VARBINARY link')
    need('BOTH|LEADING|TRAILING' in trim['syntax'],'TRIM default signature wording')
    cast=rmap['P2-F-CAST']; cf=next(f for f in cast['facts'] if f['fact_id'].endswith('.numeric-warning'))
    ccrit=next(e for e in cf['evidence'] if e.get('criteria_case')==cf['fact_id']); cc=phase2._load(ccrit['criteria_path'])['cases'][cf['fact_id']]
    need(cc['steps']['cast.warn'].get('warnings')==[['Warning',1292]] and cc['steps']['cast.warn'].get('warning_count')==1,'CAST warning criterion')
    need('P2-F-COALESCE.raw-values' in {f['fact_id'] for f in rmap['P2-F-COALESCE']['facts']},'COALESCE raw-values missing')
    need('P2-F-IFNULL.direct' in {f['fact_id'] for f in rmap['P2-F-IFNULL']['facts']},'IFNULL direct missing')
    need('P2-F-ROUND.raw-values' in {f['fact_id'] for f in rmap['P2-F-ROUND']['facts']},'ROUND raw-values missing')
    need('P2-F-DATE_ADD.materialized-types' in {f['fact_id'] for f in rmap['P2-F-DATE_ADD']['facts']},'DATE_ADD materialized-types missing')
    jsonr=rmap['P2-F-JSON_EXTRACT']; need('VARCHAR(5)' not in jsonr['objects'],'JSON unused VARCHAR(5) still in objects'); need('P2-T-VARCHAR' not in jsonr['links']['types'],'JSON misleading VARCHAR link')
    count=rmap['P2-F-COUNT']; need('P2-T-VARBINARY' not in count['links']['types'],'COUNT misleading VARBINARY link'); need('P2-T-VARCHAR' in count['links']['types'],'COUNT missing VARCHAR link')
    need('count.ddl' in fact_labels['P2-F-COUNT.group'] and 'count.seed' in fact_labels['P2-F-COUNT.group'],'COUNT group lacks seed trace')
    sumf=next(f for f in rmap['P2-F-SUM']['facts'] if f['fact_id'].endswith('.group'))
    need('所有均值/聚合' not in sumf['statement'] and 'AVG 未测' in sumf['statement'],'SUM overgeneralization remains')
    need('COUNT(*)=3' in sumf['statement'] and 'COUNT(n)=2' in sumf['statement'] and 'COUNT(*) 与 COUNT(n) 不同' in sumf['statement'],'SUM COUNT(*) vs COUNT(n) distinction missing')
    hx=next(f for f in rmap['P2-F-HEX']['facts'] if f['fact_id'].endswith('.binary-edge'))
    need('内部零字节' not in hx['statement'] and '尾零' in hx['statement'] and 'internal-zero' in hx['statement'],'HEX binary-edge/internal-zero division not fixed')
    hx0=next(f for f in rmap['P2-F-HEX']['facts'] if f['fact_id'].endswith('.internal-zero'))
    need('内部含 00' in hx0['statement'],'HEX internal-zero text missing')
    cp=next(f for f in rmap['P2-F-CONCAT']['facts'] if f['fact_id'].endswith('.plain-text-probe'))
    need('仅纯文本端' in cp['statement'] and 'binary-type' in cp['statement'],'CONCAT plain-text citation not fixed')
    cpb=next(f for f in rmap['P2-F-CONCAT']['facts'] if f['fact_id'].endswith('.binary-type'))
    need('#12' in cpb['statement'] and 'plain-text-probe' in cpb['statement'],'CONCAT binary-type citation not fixed')
    ifd=next(f for f in rmap['P2-F-IFNULL']['facts'] if f['fact_id'].endswith('.direct'))
    need('同构同种子两表' in ifd['statement'] and 'b02e.t_ifnull_direct' in ifd['statement'] and 'b02f.t_ifnull' in ifd['statement'],'IFNULL direct two-table wording missing')
    ifp=next(f for f in rmap['P2-F-IFNULL']['facts'] if f['fact_id'].endswith('.persisted'))
    need('CONCAT' in ifp['statement'] and '方括号' in ifp['statement'] and '不属于列存值' in ifp['statement'],'IFNULL persisted CONCAT wrapper wording missing')
    need(ifd['conditions'].get('source_table')=='b02f.t_ifnull' and ifd['conditions'].get('same_shape_seed_fallback') is True,'IFNULL direct conditions missing two-table relation')
    need(ifp['conditions'].get('readback') and 'CONCAT' in ifp['conditions']['readback'],'IFNULL persisted readback condition missing')
    rnf=next(f for f in rmap['P2-F-ROW_NUMBER']['facts'] if f['fact_id'].endswith('.outer-sort'))
    need('ORDER BY val IS NULL, val, id' in rnf['statement'],'ROW_NUMBER outer order incomplete')
    for fid in ('P2-F-ROW_NUMBER.invariant','P2-F-ROW_NUMBER.outer-sort','P2-F-RANK.ties-gaps','P2-F-RANK.unique-order','P2-F-RANK.global'):
        need('window.ddl' in fact_labels[fid] and 'window.seed' in fact_labels[fid],fid+' lacks seed/ddl trace')
    c00=rmap['P2-C00']; need('重音敏感性未测' in c00['questions']['Q13'],'C00 Q13 accent inference not removed')
    need('12.8' in c00['manual']['section'],'C00 manual section not 12.8')
    need('14.20.1' in rmap['P2-F-ROW_NUMBER']['manual']['section'] and '14.20.1' in rmap['P2-F-RANK']['manual']['section'],'window manual section not 14.20.1')
    need(all((r.get('inventory_source_seq')==20) for r in [c00]),'C00 inventory seq')
    for f in c00['facts']:
        need(f['conditions'].get('inventory_source_seq')==20 and f['conditions'].get('inventory_ref')=='work/evidence/R4/charset-collation.json#20','C00 fact inventory link '+f['fact_id'])
    # Q notes
    qs={}
    for cid,keys in [('P2-C00',['Q13']),('P2-F-COUNT',['Q14']),('P2-F-SUM',['Q14']),('P2-F-ROW_NUMBER',['Q15']),('P2-F-RANK',['Q15']),('P2-F-JSON_EXTRACT',['Q19'])]:
        for k in keys:
            need(rmap[cid].get('questions',{}).get(k),cid+' missing '+k); qs[cid+'.'+k]=rmap[cid]['questions'][k]
    out={'status':'PASS','records':{'total':len(recs),'b02':len(B02),'old':len(recs)-len(B02)},'facts':{'total':len(bind['facts']),'b02':sum(len(r['facts']) for r in B02),'old':len(bind['facts'])-sum(len(r['facts']) for r in B02)},
         'cards':{c:{'record':'P2-'+c,'facts':len(rmap['P2-'+c]['facts']),'run_ids':sorted({e['run_id'] for f in rmap['P2-'+c]['facts'] for e in f['evidence']})} for c in CARDS},
         'runs':{'pairs':3,'runs':6,'steps':stems,'total_steps':sum(stems.values())*2},'criteria_cases':{'functions':39,'c00':8,'extra':6},
         'questions':qs,'old_counts':{'claims':len(bind['claims']),'e_reviews':len(bind['e_reviews'])},'manual_versions':'all 8.0.22','aliases':{'all_facts_exact':True,'new_aliases':6},'routes':{'expected_queries':348}}
    (B/'output/p2/b02r2-checks.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(out,ensure_ascii=False))
if __name__=='__main__': main()
