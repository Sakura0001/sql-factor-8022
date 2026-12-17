"""Build B01R2 result cards from the real B01R2 clean-suite log and artifacts."""
import argparse, csv, hashlib, importlib.util, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CAND=ROOT/'phase2-work/candidate-b01r2/sprint8022'
ZIP=ROOT/'phase2-work/releases/mysql-8022-p2-b01r2.zip'
DEFAULT_LOG=ROOT/'phase2-work/b01r2/logs/command-results.json'
DEFAULT_OUT=ROOT/'phase2-work/b01r2'
CARDS=['T-INT','T-DECIMAL','T-DATE','T-DATETIME','T-TIMESTAMP','T-CHAR','T-BLOB','T-TEXT','T-JSON',
       'E-B02','E-B04','E-B05','E-B06','E-B10','E-B11','E-B12','E-B13','E-B14','E-V02','E-V03','E-V04','E-V05','E-V06','E-V10','E-V12','E-V15','X06']
REQUIRED_IDS=['docs.check','source.inspect','frozen.check',
 'clean.p2_reverse_validation','clean.r6_audit','clean.p2_a01_checks','clean.p2_binding_checks','clean.p2_negative_checks',
 'clean.p2_q03_swap_negative','clean.p2_s02_samples','clean.p2_link_audit','clean.p2_audit_negative',
 'clean.p2_b01_checks','clean.p2_b01_negative','clean.check_links',
 'clean.check','clean.lint_work','clean.r6_run_reverse','clean.r6_cli_checks','clean.r6_doc_check',
 'clean.r4_proof_flags','clean.r4_binary_factor_check','clean.r3_evidence_coverage','clean.r1_cli_checks',
 'clean.r1_question_checks','clean.r1_negative','clean.r2_filter_checks','clean.r2_classify_negative',
 'clean.r2_scenario_checks','clean.r3_scenario_checks','clean.r4_scenario_checks','clean.r4_scenario_negative',
 'clean.r4_replay_negative','clean.r5_charset_check','clean.r5_factor_check','clean.r5_doc_check','clean.r5_negative',
 'clean.example.1','clean.example.2','clean.example.3','clean.example.4','clean.example.5','clean.example.6','clean.example.7','clean.example.exact',
 'clean.lookup.T-BINARY','clean.lookup.T-VARBINARY','clean.lookup.T-VARCHAR','clean.lookup.F-SUBSTRING','clean.lookup.F-LENGTH','clean.lookup.F-CHAR_LENGTH','clean.lookup.X01','clean.lookup.X02','clean.lookup.P2-V02','clean.lookup.NEW.b','clean.lookup.NEW.g','clean.lookup.P2-CONFLICT-BINARY-GENCOL',
 'clean.lookup.T-INT','clean.lookup.T-DECIMAL','clean.lookup.T-DATE','clean.lookup.T-DATETIME','clean.lookup.T-TIMESTAMP','clean.lookup.T-CHAR','clean.lookup.T-BLOB','clean.lookup.T-TEXT','clean.lookup.T-JSON',
 'clean.lookup.E-B02','clean.lookup.E-B04','clean.lookup.E-B05','clean.lookup.E-B06','clean.lookup.E-B10','clean.lookup.E-B11','clean.lookup.E-B12','clean.lookup.E-B13','clean.lookup.E-B14','clean.lookup.E-V02','clean.lookup.E-V03','clean.lookup.E-V04','clean.lookup.E-V05','clean.lookup.E-V06','clean.lookup.E-V10','clean.lookup.E-V12','clean.lookup.E-V15',
 'clean.lookup.X06','clean.lookup.Q09','clean.lookup.Q10']
def sha256(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load_mod(name,path):
    spec=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
def need(cond,msg):
    if not cond: raise SystemExit('FAIL: '+msg)
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--log',default=str(DEFAULT_LOG)); ap.add_argument('--out-root',default=str(DEFAULT_OUT)); args=ap.parse_args()
    logp=Path(args.log); outroot=Path(args.out_root)
    need(logp.is_file(),'command log missing: '+str(logp))
    log=json.loads(logp.read_text()); need(log.get('round')=='B01R2','log round is not B01R2')
    cmds={c['id']:c for c in log.get('commands') or []}
    need(all(c.get('exit_code')==0 for c in cmds.values()),'log contains a failing command')
    for rid in REQUIRED_IDS: need(rid in cmds,'required command missing from log: '+rid)
    need(len(cmds)==len(REQUIRED_IDS),'log command count differs from required: '+str(len(cmds))+' vs '+str(len(REQUIRED_IDS)))
    b01_digest=load_mod('b01_p2_common',CAND/'tools/p2_common.py').package_digest()
    a03_digest=load_mod('a03_p2_common',ROOT/'phase2-work/candidate-a03/sprint8022/tools/p2_common.py').package_digest()
    b01_digest_prev=load_mod('b01_prev_p2_common',ROOT/'phase2-work/candidate-b01/sprint8022/tools/p2_common.py').package_digest()
    b01r1_digest=load_mod('b01r1_prev_p2_common',ROOT/'phase2-work/candidate-b01r1/sprint8022/tools/p2_common.py').package_digest()
    need(log.get('candidate_digest')==b01_digest,'candidate digest mismatch: log is stale')
    need(log.get('clean_digest')==b01_digest,'clean digest differs from candidate digest')
    need(log.get('release_sha256')==sha256(ZIP),'release SHA-256 mismatch')
    # preservation manifest
    a03p=ROOT/'phase2-work/b01r2/logs/preserved.json'; need(a03p.is_file(),'A01-A03-B01-B01R1 preservation manifest missing')
    man=json.loads(a03p.read_text())
    for rel,exp in (man.get('files') or {}).items(): need(sha256(ROOT/rel)==exp,'preserved file changed: '+rel)
    for rel,exp in (man.get('digests') or {}).items():
        if rel=='phase2-work/candidate-a03/sprint8022':
            need(exp==a03_digest,'preserved A03 candidate digest changed')
        elif rel=='phase2-work/candidate-b01/sprint8022':
            need(exp==b01_digest_prev,'preserved B01 candidate digest changed')
        elif rel=='phase2-work/candidate-b01r1/sprint8022':
            need(exp==b01r1_digest,'preserved B01R1 candidate digest changed')
        else:
            need(False,'unknown preserved candidate digest: '+rel)
    # A01 root cards equal snapshot
    for c in ['S01','S02','S03','S04','T-VARCHAR','T-BINARY','T-VARBINARY','F-SUBSTRING','F-LENGTH','F-CHAR_LENGTH','X01','X02','G1']:
        need((ROOT/'phase2-work'/c/'result.json').read_bytes()==(ROOT/'phase2-work/a01-snapshot/cards'/c/'result.json').read_bytes(),'A01 root card differs from snapshot: '+c)
    # baseline hashes
    baseline=json.loads((ROOT/'docs/phase2-8022/baseline.json').read_text()); bhash={}
    for rel,exp in baseline['sha256'].items():
        act=sha256(ROOT/rel) if (ROOT/rel).is_file() else None
        bhash[rel]={'expected':exp,'actual':act,'match':act==exp}
    need(all(v['match'] for v in bhash.values()),'baseline hashes changed')
    # artifacts
    arts=log.get('artifacts') or {}
    def art(key):
        need(key in arts,'artifact missing from log: '+key); p=ROOT/arts[key]; need(p.is_file(),'artifact file missing: '+key); return json.loads(p.read_text())
    a03checks=art('output/p2/a03-checks.json'); checks=art('output/p2/b01-checks.json'); neg=art('output/p2/b01-negative.json')
    rev=art('output/p2/reverse-validation.json'); audit=art('output/p2/audit.json'); bind=art('output/p2/binding-checks.json')
    inspect=art('inspect-b01r2.json')
    need(a03checks.get('status')=='PASS' and checks.get('checks',{}).get('status')=='PASS','B01R2/A03 checks artifact not PASS')
    need(checks.get('checks',{}).get('findings_summary')=={'total':26,'citable':5,'observed':21},'B01R2 findings summary != 26/5/21')
    need(checks.get('checks',{}).get('comparisons')=={'comparisons':46,'refs':60,'unique_refs':36},'B01R2 comparison counts != 46/60/36')
    ev=checks.get('checks',{}).get('e_reviews') or {}
    for fid in ('B02','V03','B06','V06'):
        need(ev.get(fid,{}).get('verdict')=='observed' and ev[fid].get('citable_claims')==0 and ev[fid].get('citable_facts')==0,'E '+fid+' not observed/empty')
    need(ev.get('B11',{}).get('verdict')=='citable' and ev['B11'].get('citable_facts')==1,'E-B11 citable fact scope changed')
    need(len(checks.get('checks',{}).get('x06',{}).get('cases') or {})==6,'X06 case count')
    need(checks.get('checks',{}).get('q09',{}).get('deep_ddl'),'Q09 deep DDL missing')
    need(all(v.get('rejected') is True for v in neg.values()),'B01 negative artifact has unrejected case')
    need(rev.get('p2_record_errors')==0 and rev.get('p2_claim_errors')==0 and rev.get('p2_binding_coverage_errors')==0,'reverse validation errors')
    need(not audit.get('after',{}).get('bad') and audit.get('after',{}).get('p2_record_errors')==0,'audit errors')
    need((inspect.get('deep') or {}).get('diffs')==[] and not inspect.get('invalid_records_or_claims'),'inspect errors')
    # tasks and card mapping
    tasks={}
    for line in (ROOT/'docs/phase2-8022/tasks.jsonl').read_text().splitlines():
        t=json.loads(line)
        if t['id'] in CARDS: tasks[t['id']]=t
    need(set(tasks)==set(CARDS),'B01 card set differs from tasks.jsonl')
    records={json.loads(x)['id']:json.loads(x) for x in (CAND/'phase2/records.jsonl').read_text().splitlines() if x.strip()}
    claims={c['claim_id']:c for c in json.loads((CAND/'phase2/claims/selected-deep-claims.json').read_text())['claims']}
    reviews=json.loads((CAND/'phase2/e-reviews.json').read_text())['reviews']
    factors={r['factor_id']:r for r in csv.DictReader((CAND/'output/r4/binary-varbinary-factors.tsv').open(),delimiter='\t')}
    runs={}
    for side in 'ab': runs[side]=json.loads((CAND/'phase2/evidence/runs'/f'x06-overlong-{side}.json').read_text())
    crit=json.loads((CAND/'phase2/evidence/specs/x06-overlong-criteria.json').read_text())
    def src(dst,rel):
        need((ROOT/rel).exists(),'card source missing: '+rel); dst.append(rel)
    def ver(ids):
        out=[]
        for cid in ids:
            need(cid in cmds,'verification command missing: '+cid); c=cmds[cid]
            out.append({'id':cid,'command':c['command'],'cwd_kind':c['cwd_kind'],'exit_code':c['exit_code'],'result':(c.get('last_line') or '')[:300]})
        return out
    base_sources=['phase2-work/b01r2/logs/preserved.json','phase2-work/b01r2/logs/command-results.json','phase2-work/b01r2/logs/inspect-b01r2.json']
    art_sources=['output/p2/b01-checks.json','output/p2/b01-negative.json','output/p2/reverse-validation.json','output/p2/audit.json','output/p2/binding-checks.json']
    ttypes={t:'P2-'+t for t in CARDS[:9]}
    B01R2_T_CHANGES={
      'T-BLOB':'B01R2 小修：content-length 的 R6 分支由不存在的 13-BLOB#7 改为 13-BLOB#B7；保持 related；其余 T-BLOB 事实不变。',
      'T-TIMESTAMP':'B01R2 小修：declaration 改为 TIMESTAMP/TIMESTAMP(6) 成功、TIMESTAMP(7) 报 1426；range 明确两侧初始会话时区均为 +00:00、R6 同次写入含 NULL。',
      'T-JSON':'B01R2 小修：invalid-json 分开 INSERT 3140 与 CAST 3141；generated 按 b JSON → g JSON VIRTUAL/STORED、g BLOB VIRTUAL 改写。',
      'T-CHAR':'B01R2 小修：trailing-overflow 用 A 后接三个空格（HEX 41202020）与 ABCDE；comparison 用 HEX 41/61/41202020；裸 A PAD 另列。',
    }
    B01R2_E_CHANGES={
      'B02':'B01R2 小修：深库写大写 A 前已有一行空串，写 A 被拒后 COUNT 为 1；保留与 R6 混合写入/小写 a 的区别。',
      'V03':'B01R2 小修：深库写大写 A 前已有一行空串，写 A 被拒后 COUNT 为 1；保留与 R6 混合写入/小写 a 的区别。',
      'B06':'B01R2 小修：严格失败后无独立 SELECT，删除“读回仍 5 行”；最终读回在 #17，重试前未重新计数；维持 observed/related。',
      'V06':'B01R2 小修：严格失败后无独立 SELECT，删除“读回仍 6 行”；最终读回在 #15，重试前未重新计数；维持 observed/related。',
    }
    results={}
    # T cards
    for card,rid in ttypes.items():
        r=records[rid]; sources=[]; 
        for s in base_sources: src(sources,s)
        for a in art_sources: src(sources,arts[a])
        for s in ['phase2-work/candidate-b01r2/sprint8022/phase2/records.jsonl','phase2-work/candidate-b01r2/sprint8022/phase2/fact-bindings.json','phase2-work/candidate-b01r2/sprint8022/phase2/claims/selected-deep-claims.json','phase2-work/candidate-b01r2/sprint8022/phase2/deep/raw-cases.jsonl',f'phase2-work/candidate-b01r2/sprint8022/work/{r["r6_entry_ids"][0]}.json']:
            src(sources,s)
        for cid in r.get('deep_claim_ids') or []:
            pkg=claims[cid]['package']; src(sources,f'claims/8022/{pkg}.json')
        results[card]={'task_id':card,'wave':'B','status':'done','target':'8.0.22','dependencies':tasks[card]['depends_on'],
            'sources':sources,
            'changes':[B01R2_T_CHANGES.get(card, f'B01R1 返修 T 卡：从深库 {r["deep_claim_ids"][0].split(".")[1]} 包选定 {len(r["facts"])} 个完整 claim/事实；gaps 展平为字符串，r6_comparison 增加逐事实条件/适用差异。R6 仅作入口/交叉核对。')],
            'evidence':{'record_id':rid,'citation':r['citation'],'citable':r['citable'],'facts':r['facts'],
                        'r6_comparison':r.get('r6_comparison'),'acceptance':r.get('acceptance'),'coverage':r.get('coverage'),
                        'not_packaged_claim_ids':r.get('not_packaged_claim_ids'),'conflict_notes':r.get('conflict_notes') or [],
                        'gaps':r.get('gaps') or [],'manual':r.get('manual'),
                        'b01_check':(checks.get('checks',{}).get('types') or {}).get(card),
                        'comparisons':checks.get('checks',{}).get('comparisons'),
                        'validation':{'records_checked':rev.get('p2_records_checked'),'record_errors':rev.get('p2_record_errors'),'claims_checked':rev.get('p2_claims_checked'),'claim_errors':rev.get('p2_claim_errors'),'coverage_errors':rev.get('p2_binding_coverage_errors'),'package_digest':rev.get('package_digest')},
                        'preserved':{'a01_a02_a03_b01_b01r1_ok':True,'a03_candidate_digest':a03_digest,'b01_candidate_digest':b01_digest_prev,'b01r1_candidate_digest':b01r1_digest}},
            'acceptance':{'facts_checked':len(r['facts']),'at_least_3_facts':len(r['facts'])>=3,'boundary_fact_ids':r['acceptance']['boundary_fact_ids'],'object_fact_ids':r['acceptance']['object_fact_ids'],'r6_branches':len(r['r6_branch_ids']),'r6_comparison_present':bool(r.get('r6_comparison'))},
            'verification':ver(['clean.lookup.'+card,'clean.p2_b01_checks','clean.p2_b01_negative','clean.check_links','clean.p2_reverse_validation','clean.r6_audit']),
            'untested_reasons':r.get('gaps') or []}
    # E cards
    for card in CARDS[9:26]:
        fid=card[2:]; rid='P2-E-'+fid; r=records[rid]; revrow=reviews[rid]; row=factors[fid]
        sources=[]
        for s in base_sources: src(sources,s)
        for a in art_sources: src(sources,arts[a])
        for s in ['phase2-work/candidate-b01r2/sprint8022/phase2/records.jsonl','phase2-work/candidate-b01r2/sprint8022/phase2/fact-bindings.json','phase2-work/candidate-b01r2/sprint8022/phase2/e-reviews.json','phase2-work/candidate-b01r2/sprint8022/output/r4/binary-varbinary-factors.tsv']:
            src(sources,s)
        for item in row['observation_refs'].split(';'):
            if '#' in item:
                run=item.rsplit('#',1)[0]; src(sources,'phase2-work/candidate-b01r2/sprint8022/'+run)
        for cid in r.get('deep_claim_ids') or []:
            pkg=claims[cid]['package']; src(sources,f'claims/8022/{pkg}.json')
        citable_claims=[{'claim_id':cid,'status':claims[cid]['status'],'statement':claims[cid]['statement']} for cid in r.get('citable_claim_ids') or []]
        related_claims=[{'claim_id':cid,'status':claims[cid]['status'],'statement':claims[cid]['statement']} for cid in r.get('related_claim_ids') or []]
        citable_facts=[]
        for fid2 in r.get('citable_fact_ids') or []:
            fr=next((rr for rr in records.values() for f in rr.get('facts') or [] if f['fact_id']==fid2),None)
            ff=next((f for f in (fr or {}).get('facts') or [] if f['fact_id']==fid2),None)
            citable_facts.append({'fact_id':fid2,'record':(fr or {}).get('id'),'statement':(ff or {}).get('statement'),'citation':(ff or {}).get('citation')})
        results[card]={'task_id':card,'wave':'B','status':'done','target':'8.0.22','dependencies':tasks[card]['depends_on'],
            'sources':sources,
            'changes':[B01R2_E_CHANGES.get(fid, f'B01R1 E 复核：按 observation_refs 与两侧条件（模式/DDL/输入/前置行/操作/读回）逐项判定；B02/V03/B06/V06 降级为相关/观察，B11 保留 X02 字节重复键对照及主键/序列/字面量差异；旧等级 observed 保留，记录本身 citable=false。')],
            'evidence':{'record_id':rid,'factor_id':fid,'old_level':r['old_level'],'verdict':r['verdict'],'citable':False,
                        'r6_factor':{k:row.get(k) for k in ('factor_id','type','fact_citation','factor','fact','conditions','candidate_sql','observed_result','measured','gap','basis','branch_ids','observation_refs','criteria_refs')},
                        'findings':r['findings'],'retained_observed':r['retained_observed'],
                        'citable_claim_ids':r['citable_claim_ids'],'citable_fact_ids':r['citable_fact_ids'],'related_claim_ids':r['related_claim_ids'],
                        'citable_claims':citable_claims,'related_claims':related_claims,'citable_facts':citable_facts,
                        'e_review_binding':revrow,'b01_check':(checks.get('checks',{}).get('e_reviews') or {}).get(fid),
                        'findings_summary':checks.get('checks',{}).get('findings_summary'),
                        'gaps':r.get('gaps') or []},
            'acceptance':{'findings':len(r['findings']),'citable_items':sum(1 for it in r['findings'] if it['verdict']=='citable'),'observed_items':sum(1 for it in r['findings'] if it['verdict']=='observed'),'old_level_observed':True,'same_condition_claims':len(r.get('citable_claim_ids') or []),'same_condition_p2_facts':len(r.get('citable_fact_ids') or []),'related_claims':len(r.get('related_claim_ids') or [])},
            'verification':ver(['clean.lookup.'+card,'clean.p2_b01_checks','clean.p2_b01_negative','clean.check_links','clean.p2_reverse_validation','clean.r6_audit']),
            'untested_reasons':r.get('gaps') or []}
    # X06 card
    card='X06'; rid='P2-X06'; r=records[rid]; sources=[]
    for s in base_sources: src(sources,s)
    for a in art_sources: src(sources,arts[a])
    for s in ['phase2-work/candidate-b01r2/sprint8022/phase2/records.jsonl','phase2-work/candidate-b01r2/sprint8022/phase2/fact-bindings.json','phase2-work/candidate-b01r2/sprint8022/phase2/evidence/specs/x06-overlong.json','phase2-work/candidate-b01r2/sprint8022/phase2/evidence/specs/x06-overlong-criteria.json','phase2-work/candidate-b01r2/sprint8022/phase2/evidence/runs/x06-overlong-a.json','phase2-work/candidate-b01r2/sprint8022/phase2/evidence/runs/x06-overlong-b.json','phase2-work/candidate-b01r2/sprint8022/work/13-VARBINARY.json']:
        src(sources,s)
    x06_obs=checks.get('checks',{}).get('x06') or {}
    cases=[]
    for key,op,mode in [('insert.strict','INSERT','strict'),('update.strict','UPDATE','strict'),('ignore.strict','INSERT IGNORE','strict'),('insert.empty','INSERT','empty'),('update.empty','UPDATE','empty'),('ignore.empty','INSERT IGNORE','empty')]:
        c=x06_obs['cases'][key]
        cases.append({'case':key,'operation':op,'mode':mode,'mode_sql':c.get('mode_sql'),'ddl_sql':c.get('ddl_sql'),'seed_sql':c.get('seed_sql'),'pre_rows':c.get('pre_rows'),'action_sql':c.get('action_sql'),'errno':c.get('errno'),'warnings':c.get('warnings'),'warning_count':c.get('warning_count'),'post_rows':c.get('post_rows')})
    results[card]={'task_id':card,'wave':'B','status':'done','target':'8.0.22','dependencies':tasks[card]['depends_on'],
        'sources':sources,
        'changes':['B01R1 返修 X06/Q10：每轮绑定模式、DDL、种子、写前行、动作、即时诊断级别/代码、错误码、写后行；独立 criteria 由 X06/Q10 规则生成并参与反查/审计/专项检查；单轮丢 1265、两轮同时改错均拒绝；3135 仅出现在模式设置、不当作写入告警。'],
        'evidence':{'record_id':rid,'citation':r['citation'],'citable':r['citable'],'facts':r['facts'],'scenario':r.get('scenario'),'cases':cases,
                    'criteria':crit,'run_ids':{'run-a':runs['a']['run_id'],'run-b':runs['b']['run_id']},'build':runs['a']['server']['mysqld_sha256'],
                    'x06_check':checks.get('checks',{}).get('x06'),'gaps':r.get('gaps') or [],
                    'validation':{'records_checked':rev.get('p2_records_checked'),'record_errors':rev.get('p2_record_errors'),'claims_checked':rev.get('p2_claims_checked'),'claim_errors':rev.get('p2_claim_errors'),'coverage_errors':rev.get('p2_binding_coverage_errors'),'package_digest':rev.get('package_digest')},
                    'preserved':{'a01_a02_a03_b01_b01r1_ok':True,'a03_candidate_digest':a03_digest,'b01_candidate_digest':b01_digest_prev,'b01r1_candidate_digest':b01r1_digest}},
        'acceptance':{'modes':['strict','empty'],'operations':['INSERT','UPDATE','INSERT IGNORE'],'cases':len(cases),'two_distinct_run_ids':runs['a']['run_id']!=runs['b']['run_id'],'cleanup':'DROP DATABASE x06','all_six_match_criteria':True,'per_round_criteria':True,'immediate_warnings_checked':True,'mode_warning_3135_ignored':True},
        'verification':ver(['clean.lookup.X06','clean.p2_b01_checks','clean.p2_b01_negative','clean.check_links','clean.p2_reverse_validation','clean.r6_audit']),
        'untested_reasons':r.get('gaps') or []}
    for c in CARDS:
        need(c in results,'missing card '+c)
        need(set(results[c]['dependencies'])==set(tasks[c]['depends_on']),'dependency mismatch '+c)
        d=outroot/c; d.mkdir(parents=True,exist_ok=True)
        (d/'result.json').write_text(json.dumps(results[c],ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'status':'PASS','cards':len(results),'commands':len(cmds),'required':len(REQUIRED_IDS),'out_root':str(outroot),'release_sha256':log.get('release_sha256'),'candidate_digest':b01_digest,'a03_digest':a03_digest,'b01_digest':b01_digest_prev,'b01r1_digest':b01r1_digest},ensure_ascii=False))
if __name__=='__main__': main()
