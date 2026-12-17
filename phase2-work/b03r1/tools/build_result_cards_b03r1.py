"""Build B03R1 13 X cards from real clean-suite log; X04 aggregates behavior P2-X04 + conflict P2-X04-NEWG."""
import json, hashlib, argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]; CAND=ROOT/'phase2-work/candidate-b03r1/sprint8022'; ZIP=ROOT/'phase2-work/releases/mysql-8022-p2-b03r1.zip'; DEFAULT_LOG=ROOT/'phase2-work/b03r1/logs/command-results.json'; DEFAULT_OUT=ROOT/'phase2-work/b03r1'
CARDS=['X03','X04','X05','X07','X08','X09','X10','X11','X12','X13','X14','X15','X16']
CHANGES={
'X03':'B03R1：改正 o=abcdef（a 同值），gv/gs=SUBSTRING(o,1,3)=abc；新增同源 AS(o) VIRTUAL/STORED 插入/更新对照；第7步保留 id,a,o 投影供单侧反例。',
'X04':'B03R1：纯基列 NEW.b 的 BEFORE/AFTER 读与 BEFORE 写分开；NEW.g 历史冲突拆 P2-X04-NEWG（conflict，citable=false），behavior=0；手册 CREATE TRIGGER 限制与冲突 basis 并列。',
'X05':'B03R1：同种子无索引/有索引两表；更新前后 gv/gs/b*2 谓词主键集；EXPLAIN 仅观察；不固定列名/表达式借证。',
'X07':'B03R1：HEX 标识 A 行；A vs a、A vs A  单变量；唯一键大小写/尾空格分别单变量；group 计数；仅 utf8mb4 三规则。',
'X08':'B03R1：混合 6 行、空表、非空全 NULL 表分别计数；补全 NULL 对照；V08b 单列。',
'X09':'B03R1：ROW_NUMBER/RANK 保留；ROWS(val) 按同值多重集、ROWS(val,id) 确定，RANGE(val) 同值组；不固定并列配对。',
'X10':'B03R1：内层含 NULL/无 NULL/空集三组；投影三值、WHERE 主键集；补空集投影与非 NULL 内层对照。',
'X11':'B03R1：每用例先恢复相同初态（(1,a,old1),(2,b,old2),(3,c,old3)）再 ODKU/REPLACE；PK/UNIQUE/双冲突/日志分开；不外推固定顺序。',
'X12':'B03R1：固定结构与动作分组：普通 RESTRICT/CASCADE；STORED 父列 CASCADE；STORED 子列 FK；VIRTUAL 子列 3733；读回父键与子键。',
'X13':'B03R1：c1/c2 角色先验 @@autocommit=1、@@transaction_isolation=REPEATABLE-READ；无 DDL/普通 DDL/临时表 DDL 与对象寿命；删除 READ COMMITTED 推断。',
'X14':'B03R1：每绑定独立 PREPARE/EXECUTE/DEALLOCATE；NULL/文本/数值/二进制；fresh binary HEX=41 且零警告，旧历史 0/1292 仅观察；显式转换与独立释放 1243。',
'X15':'B03R1：同路径 $.a/$.b 的投影与 VIRTUAL/STORED 实际值、CAST 文本、类型、NULL 标志；缺失/JSON null/SQL NULL/字符串/数值分开。',
'X16':'B03R1：DATE_ADD 月末/小时与 ROUND 半值两路径；函数、写回、零警告显式校验；保留本构建近似舍入限定。',
}
def load(p): return json.loads(Path(p).read_text())
def need(ok,msg):
    if not ok: raise SystemExit('FAIL: '+msg)
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--log',default=str(DEFAULT_LOG)); ap.add_argument('--out',default=str(DEFAULT_OUT)); a=ap.parse_args(); logp=Path(a.log); out_root=Path(a.out)
    log=load(logp); byid={c['id']:c for c in log['commands']}; zsha=hashlib.sha256(ZIP.read_bytes()).hexdigest()
    need(log.get('round')=='B03R1','round'); need(log.get('release_sha256')==zsha,'release SHA mismatch'); need(log.get('candidate_digest')==log.get('clean_digest'),'clean digest mismatch')
    need(len(byid)==len(log['commands'])==124,'commands !=124'); need(all(c['exit_code']==0 for c in log['commands']),'failing command')
    for k in ['clean.lookup.X16','clean.p2_b03r1_checks','clean.p2_b03r1_negative','clean.p2_b03r1_g2_negative','clean.g2_checks','clean.check_routes','clean.p2_b01_checks','clean.p2_reverse_validation','clean.r6_audit']:
        need(k in byid,'missing '+k)
    def art(rel):
        p=log['artifacts'].get(rel); need(p and Path(p).is_file(),'artifact '+rel); return load(p)
    checks=art('output/p2/b03r1-checks.json'); need(checks.get('status')=='PASS' and checks['records']=={'total':68,'x_cards':13,'old':54,'conflict_records':1} and checks['facts']=={'total':225,'x_behavior':49,'x_conflict':2,'old':174},'checks counts')
    need(checks['criteria_cases']=={'g1':18,'g2':15,'g3':16},'criteria counts')
    neg=art('output/p2/b03r1-negative.json'); need(len(neg)==8 and all(v.get('rejected') is True for v in neg.values()),'negative 8')
    g2=art('output/p2/g2-checks.json'); need(g2.get('status')=='PASS' and g2.get('errors')==[] and g2.get('assertion_count')==69,'G2 checks')
    gn=art('output/p2/g2-negative.json'); need(gn.get('all_rejected') is True and len(gn.get('cases') or {})==4,'G2 negative')
    cr=byid['clean.check_routes']; need(cr['exit_code']==0 and '"facts": 225' in cr['last_line'] and '"queries": 450' in cr['last_line'] and '"errors": []' in cr['last_line'],'routes 225/450')
    b01=art('output/p2/b01-checks.json'); b01c=b01.get('checks') or b01; need(b01c.get('status')=='PASS' and b01c.get('findings_summary',{}).get('total')==26 and b01c.get('findings_summary',{}).get('citable')==5,'B01 checks')
    recs=[json.loads(x) for x in (CAND/'phase2/records.jsonl').read_text().splitlines() if x.strip()]; rmap={r['id']:r for r in recs}; bind=load(CAND/'phase2/fact-bindings.json'); need(len(recs)==68 and len(bind['facts'])==225,'totals')
    pres=load(ROOT/'phase2-work/b03r1/logs/preserved.json'); need(pres and len(pres.get('files') or {})>=3000,'preserved')
    for card in CARDS:
        rs=[r for r in recs if (r.get('task_ids') or [None])[0]==card]; need(rs,'no record '+card)
        facts=[f for r in rs for f in r['facts']]; fids=[f['fact_id'] for f in facts]; behavior=[f['fact_id'] for f in facts if f.get('citable') is True]; nonc=[f['fact_id'] for f in facts if f.get('citable') is not True]
        specs=sorted({e['spec'] for f in facts for e in f['evidence'] if e.get('spec')}); runs=sorted({e['path'] for f in facts for e in f['evidence'] if e.get('path') and e.get('source')=='p2_run'}); crits=sorted({e['criteria_path'] for f in facts for e in f['evidence'] if e.get('criteria_path')})
        table=[]
        for f in facts:
            for e in f['evidence']:
                if e.get('source')!='p2_run': continue
                d=load(CAND/e['path']); sqls=[s['sql'] for s in d['steps'] if s['label'] in e['step_labels']]
                if any(('FROM ' in s.upper() or 'CREATE TABLE' in s.upper() or 'ALTER TABLE' in s.upper()) for s in sqls): table.append(f['fact_id']); break
        ev={'card':card,'records':[r['id'] for r in rs],'facts':facts,'behavior_fact_ids':behavior,'non_citable_fact_ids':nonc,'manual':rs[0]['manual'],'runs':runs,'specs':specs,'criteria':crits,'r6_entry_ids':rs[0].get('r6_entry_ids'),'conflict_notes':[x for r in rs for x in (r.get('conflict_notes') or [])],'observations':[x for r in rs for x in (r.get('observations') or [])],'objects':rs[0].get('objects'),'inputs':rs[0].get('inputs'),'links':rs[0].get('links')}
        ver=['clean.lookup.'+card,'clean.p2_b03r1_checks','clean.p2_b03r1_negative','clean.check_routes','clean.p2_reverse_validation','clean.r6_audit']
        if card in ('X03','X07','X09','X10','X11','X15'): ver.append('clean.g2_checks')
        if card=='X04': ver += ['clean.g2_checks','clean.p2_b03r1_g2_negative']
        srcs=['phase2-work/b03r1/logs/preserved.json','phase2-work/b03r1/logs/command-results.json','phase2-work/b03r1/logs/inspect-b03r1.json','phase2-work/b03r1/logs/clean-artifacts/output__p2__b03r1-checks.json','phase2-work/b03r1/logs/clean-artifacts/output__p2__b03r1-negative.json','phase2-work/candidate-b03r1/sprint8022/phase2/records.jsonl','phase2-work/candidate-b03r1/sprint8022/phase2/fact-bindings.json']
        srcs += ['phase2-work/candidate-b03r1/sprint8022/'+x for x in specs+runs+crits]
        srcs += ['sprint8022/work/'+x+'.json' for x in rs[0].get('r6_entry_ids') or []]
        cardev={'task_id':card,'wave':'B','status':'done','target':'8.0.22','source':'phase2-work/candidate-b03r1/sprint8022','records':[r['id'] for r in rs],'record':rs[0]['id'],'dependencies':rs[0].get('related_task_ids') or [],'sources':srcs,'changes':[CHANGES[card],'B03R1 双跑/判据/负例与对象检索；G2 单列。'],'evidence':ev,
                'acceptance':{'facts':len(facts),'behavior_facts':len(behavior),'non_citable_facts':len(nonc),'table_clause_fact_ids':sorted(set(table)),'double_runs':sorted({e['run_id'] for f in facts for e in f['evidence'] if e.get('run_id')}),'criteria_cases':len([f for f in facts if any(e.get('criteria_path') for e in f['evidence'])]),'manual_version':rs[0]['manual'].get('version'),'conflict_notes':len(ev['conflict_notes']),'observations':len(ev['observations']),'aliases_fact_ids_complete':all(fid in (rs[0].get('aliases') or []) or any(fid in (r.get('aliases') or []) for r in rs) for fid in fids),'objects':rs[0].get('objects'),'links':rs[0].get('links'),'unverified_gaps':[g for r in rs for g in (r.get('gaps') or [])]},
                'verification':[{'id':i,'command':byid[i]['command'],'cwd_kind':byid[i]['cwd_kind'],'exit_code':byid[i]['exit_code'],'result':byid[i]['last_line'][:800]} for i in dict.fromkeys(ver)],
                'untested_reasons':[g for r in rs for g in (r.get('gaps') or [])],'notes':ev['conflict_notes']+ev['observations']}
        out=out_root/card; out.mkdir(parents=True,exist_ok=True); (out/'result.json').write_text(json.dumps(cardev,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'status':'PASS','cards':len(CARDS),'commands':len(byid),'required':124,'out_root':str(out_root),'release_sha256':zsha,'candidate_digest':log.get('candidate_digest'),'b03r1_checks':{'records':checks['records'],'facts':checks['facts'],'criteria':checks['criteria_cases']},'negative':len(neg),'g2_negative':len(gn['cases']),'g2':{'assertions':g2.get('assertion_count')}},ensure_ascii=False))
if __name__=='__main__': main()
