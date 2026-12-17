"""Build B03 X03/X04/X05/X07-X16 result cards from real clean-suite log and artifacts."""
import json, sys, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]; CAND=ROOT/'phase2-work/candidate-b03/sprint8022'; ZIP=ROOT/'phase2-work/releases/mysql-8022-p2-b03.zip'; DEFAULT_LOG=ROOT/'phase2-work/b03/logs/command-results.json'; DEFAULT_OUT=ROOT/'phase2-work/b03'
CARDS=['X03','X04','X05','X07','X08','X09','X10','X11','X12','X13','X14','X15','X16']
def load(p): return json.loads(Path(p).read_text())
def need(ok,msg):
    if not ok: raise SystemExit('FAIL: '+msg)
CHANGES={
'X03':'新建生成列对照：普通列 o、VIRTUAL gv、STORED gs 与直接 SUBSTRING(o,1,3)；建表/插入/更新后读回分开；8.0.22 双跑。',
'X04':'BEFORE 读 NEW.b 基列对照 + AFTER 读 NEW.g；历史 NEW.g 冲突单列 conflict_notes 不升级；8.0.22 双跑。',
'X05':'生成列 VIRTUAL/STORED 二级索引与等价表达式谓词；命中行集合与更新读回；EXPLAIN 仅观察；8.0.22 双跑。',
'X07':'同字符集 utf8mb4 三规则比较/唯一/分组；复用 C00 双跑原件与独立 criteria；不外推其他规则。',
'X08':'空表/全 NULL/空串/尾零/重复的 COUNT/DISTINCT/分组；8.0.22 双跑；V08b 另查。',
'X09':'并列/NULL/分区下 ROW_NUMBER/RANK 与 ROWS/RANGE 累计 SUM；稳定键与不变量分开；8.0.22 双跑。',
'X10':'内外 NULL 与空集的 IN/NOT IN/EXISTS；投影三值与 WHERE 主键集分开；8.0.22 双跑。',
'X11':'主键/唯一/双冲突下 ODKU 与 REPLACE；行、目标、触发器日志分列；双冲突不外推固定顺序；8.0.22 双跑。',
'X12':'普通列/存储生成列/虚拟生成列的父子外键；RESTRICT/CASCADE 与虚拟列 3733；8.0.22 双跑。',
'X13':'无 DDL、普通 DDL、临时表 DDL 下的事务可见性与对象生命周期；c1/c2 两连接；8.0.22 双跑。',
'X14':'SQL PREPARE 绑定 NULL/文本/数值/二进制与显式转换、释放；原生协议留白；8.0.22 双跑。',
'X15':'JSON 缺失路径、JSON null、字符串/数值、SQL NULL 的投影与生成列；类型/IS NULL 标志分列；8.0.22 双跑。',
'X16':'DATE_ADD 月末与 ROUND 半值的函数输出、写回列转换与诊断；两路径独立；8.0.22 双跑。',
}
def main():
    log=load(DEFAULT_LOG); zsha=hashlib.sha256(ZIP.read_bytes()).hexdigest()
    need(log.get('round')=='B03','log round is not B03'); need(log.get('release_sha256')==zsha,'release SHA-256 mismatch'); need(log.get('candidate_digest')==log.get('clean_digest'),'clean digest differs from candidate digest')
    byid={c['id']:c for c in log['commands']}; need(len(byid)==len(log.get('commands') or [])==123,'commands != 123'); need(all(c['exit_code']==0 for c in log['commands']),'log contains a failing command')
    need('clean.lookup.X16' in byid,'required lookup missing')
    for k in ['clean.p2_b03_checks','clean.p2_b03_negative','clean.g2_checks','clean.check_routes','clean.p2_b01_checks','clean.p2_b01_negative','clean.p2_reverse_validation','clean.r6_audit']:
        need(k in byid,'required command missing '+k)
    def art(rel):
        p=log['artifacts'].get(rel); need(p and Path(p).is_file(),'artifact missing '+rel); return load(p)
    def art_eid(eid):
        need(eid in byid,'command missing '+eid); return byid[eid]
    checks=art('output/p2/b03-checks.json'); need(checks.get('status')=='PASS' and checks['records']=={'total':67,'x':13,'old':54} and checks['facts']=={'total':212,'x':38,'old':174},'B03 checks counts changed')
    neg=art('output/p2/b03-negative.json'); need(len(neg)==5 and all(v.get('rejected') is True for v in neg.values()),'B03 negative not 5/5')
    g2=art('output/p2/g2-checks.json'); need(g2.get('status')=='PASS' and g2.get('errors')==[] and len(g2.get('questions') or {})==20,'G2 checks not PASS')
    cr=art_eid('clean.check_routes'); need(cr['exit_code']==0 and '"facts": 212' in cr['last_line'] and '"queries": 424' in cr['last_line'] and '"errors": []' in cr['last_line'],'check_routes not 212/424')
    b01=art('output/p2/b01-checks.json'); b01c=b01.get('checks') or b01; need(b01c.get('status')=='PASS' and b01c.get('findings_summary',{}).get('total')==26 and b01c.get('findings_summary',{}).get('citable')==5,'B01 checks changed')
    recs={r['id']:r for r in (json.loads(x) for x in (CAND/'phase2/records.jsonl').read_text().splitlines() if x.strip())}; bind=load(CAND/'phase2/fact-bindings.json')
    need(len(recs)==67 and len(bind['facts'])==212,'record/binding totals changed')
    pres=load(ROOT/'phase2-work/b03/logs/preserved.json') if (ROOT/'phase2-work/b03/logs/preserved.json').is_file() else None
    need(pres and len(pres.get('files') or {})>=700,'preservation manifest missing')
    out_root=DEFAULT_OUT
    for card in CARDS:
        r=recs['P2-'+card]; facts=r['facts']; fids=[f['fact_id'] for f in facts]
        specs=sorted({e['spec'] for f in facts for e in f['evidence']}); runs=sorted({e['path'] for f in facts for e in f['evidence']}); crits=sorted({e['criteria_path'] for f in facts for e in f['evidence']})
        table=[f['fact_id'] for f in facts if any(x in (e.get('sql') or '').upper() for e in []) ] # placeholder
        table=[]
        for f in facts:
            sqls=[s['sql'] for s in load(CAND/specs[0])['steps']] if False else []
            if any(x in f['statement'].upper() for x in ['COUNT(','ROW_NUMBER','RANK','SUM(','IN (','EXISTS','JSON','HEX','DATE_ADD','ROUND','NEW.','FK','外键','GROUP BY','UNIQUE','ODKU','REPLACE','PREPARE']): pass
            # table/SQL clause facts: use evidence steps' SQL
            for e in f['evidence']:
                d=load(CAND/e['path']); sqls=[s['sql'] for s in d['steps'] if s['label'] in e['step_labels']]
                if any(('FROM ' in s.upper() or 'CREATE TABLE' in s.upper() or 'ALTER TABLE' in s.upper()) for s in sqls): table.append(f['fact_id']); break
        ev={'record':'P2-'+card,'card':card,'facts':facts,'manual':r['manual'],'runs':runs,'specs':specs,'criteria':crits,'r6_entry_ids':r.get('r6_entry_ids'),'conflict_notes':r.get('conflict_notes') or [],'observations':r.get('observations') or []}
        ver_ids=['clean.lookup.'+card,'clean.p2_b03_checks','clean.p2_b03_negative','clean.check_routes','clean.p2_reverse_validation','clean.r6_audit']
        if card in ('X08','X09','X10'): ver_ids.append('clean.g2_checks')
        srcs=['phase2-work/b03/logs/preserved.json','phase2-work/b03/logs/command-results.json','phase2-work/b03/logs/inspect-b03.json','phase2-work/b03/logs/clean-artifacts/output__p2__b03-checks.json','phase2-work/b03/logs/clean-artifacts/output__p2__b03-negative.json','phase2-work/candidate-b03/sprint8022/phase2/records.jsonl','phase2-work/candidate-b03/sprint8022/phase2/fact-bindings.json']
        srcs += ['phase2-work/candidate-b03/sprint8022/'+x for x in specs+runs+crits]
        srcs += ['sprint8022/work/'+x+'.json' for x in r.get('r6_entry_ids') or []]
        cardev={'task_id':card,'wave':'B','status':'done','target':'8.0.22','source':'phase2-work/candidate-b03/sprint8022','record':'P2-'+card,'dependencies':r.get('related_task_ids') or [],'sources':srcs,'changes':[CHANGES[card],'新增双跑基线/单变量对照/读回步骤与独立 criteria；G2 另列。'],'evidence':ev,
                'acceptance':{'facts':len(facts),'table_clause_fact_ids':table,'double_runs':sorted({e['run_id'] for f in facts for e in f['evidence']}),'criteria_cases':len([f for f in facts]),'manual_version':r['manual'].get('version'),'conflict_notes':len(r.get('conflict_notes') or []),'observations':len(r.get('observations') or []),'aliases_fact_ids_complete':all(fid in (r.get('aliases') or []) for fid in fids),'unverified_gaps':r.get('gaps') or []},
                'verification':[{'id':i,'command':byid[i]['command'],'cwd_kind':byid[i]['cwd_kind'],'exit_code':byid[i]['exit_code'],'result':byid[i]['last_line'][:800]} for i in ver_ids],
                'untested_reasons':r.get('gaps') or [],'notes':r.get('conflict_notes') or r.get('observations') or []}
        out=out_root/card; out.mkdir(parents=True,exist_ok=True); (out/'result.json').write_text(json.dumps(cardev,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'status':'PASS','cards':len(CARDS),'commands':len(byid),'required':123,'out_root':str(out_root),'release_sha256':zsha,'candidate_digest':log.get('candidate_digest'),'b03_checks':{'records':checks['records'],'facts':checks['facts'],'criteria':checks['criteria_cases']},'negative':len(neg),'g2':{'questions':len(g2['questions']),'queries':g2['query_count']}},ensure_ascii=False))
if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser(); ap.add_argument('--log',default=str(DEFAULT_LOG)); ap.add_argument('--out',default=str(DEFAULT_OUT)); a=ap.parse_args()
    DEFAULT_LOG=Path(a.log); DEFAULT_OUT=Path(a.out); main()
