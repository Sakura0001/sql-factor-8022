"""Build B02R1 result cards from the real B02R1 clean-suite log and artifacts."""
import argparse, hashlib, importlib.util, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CAND=ROOT/'phase2-work/candidate-b02r1/sprint8022'
ZIP=ROOT/'phase2-work/releases/mysql-8022-p2-b02r1.zip'
DEFAULT_LOG=ROOT/'phase2-work/b02r1/logs/command-results.json'
DEFAULT_OUT=ROOT/'phase2-work/b02r1'
CARDS=['F-HEX','F-CONCAT','F-TRIM','F-CAST','F-COALESCE','F-IFNULL','F-ROUND','F-DATE_ADD','F-JSON_EXTRACT','F-COUNT','F-SUM','F-ROW_NUMBER','F-RANK','C00']
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p): return json.loads(Path(p).read_text())
def load_mod(name,path):
    spec=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
def need(ok,msg):
    if not ok: raise SystemExit('FAIL: '+msg)
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--log',default=str(DEFAULT_LOG)); ap.add_argument('--out',default=str(DEFAULT_OUT)); ap.add_argument('--release',default=str(ZIP)); a=ap.parse_args()
    logp=Path(a.log); log=load(logp); outroot=Path(a.out); rel_zip=Path(a.release)
    need(log.get('round')=='B02R1','log round is not B02R1')
    need(log.get('release_sha256')==sha(rel_zip),'release SHA-256 mismatch')
    cmds=log.get('commands') or []; byid={c['id']:c for c in cmds}
    need(all(c['exit_code']==0 for c in cmds),'log contains a failing command')
    # import suite command list dynamically (file lives in b02/tools)
    mod=load_mod('b02_suite',ROOT/'phase2-work/b02r1/tools/run_b02r1_suite.py')
    required=[x[0] for x in mod.command_list()]
    for x in required: need(x in byid,'required command missing from log: '+x)
    need(len(cmds)==len(required),'log command count differs from required')
    b02_digest=load_mod('b02_clean',CAND/'tools/p2_common.py').package_digest()
    need(log.get('candidate_digest')==b02_digest,'candidate digest mismatch')
    need(log.get('clean_digest')==b02_digest,'clean digest differs from candidate digest')
    # preserved manifest
    a03p=ROOT/'phase2-work/b02r1/logs/preserved.json'; need(a03p.is_file(),'preservation manifest missing')
    man=load(a03p)
    for rel,exp in (man.get('files') or {}).items(): need(sha(ROOT/rel)==exp,'preserved file changed: '+rel)
    digests={'phase2-work/candidate-a03/sprint8022':'a03','phase2-work/candidate-b01/sprint8022':'b01','phase2-work/candidate-b01r1/sprint8022':'b01r1','phase2-work/candidate-b01r2/sprint8022':'b01r2','phase2-work/candidate-b01r3/sprint8022':'b01r3','phase2-work/candidate-b02/sprint8022':'b02'}
    for rel,exp in (man.get('digests') or {}).items():
        need(rel in digests,'unknown preserved digest '+rel)
        actual=load_mod('x_'+digests[rel],ROOT/rel/'tools/p2_common.py').package_digest()
        need(actual==exp,'preserved candidate digest changed: '+rel)
    # checks artifacts from clean
    art=log.get('artifacts') or {}
    def art_loaded(rel):
        p=ROOT/art[rel]; need(p.is_file(),'artifact missing '+rel); return load(p)
    checks=art_loaded('output/p2/b02r1-checks.json')
    need(checks.get('status')=='PASS','B02R1 checks not PASS')
    need(checks['records']=={'total':54,'b02':14,'old':40},'B02R1 records summary changed')
    need(checks['facts']=={'total':174,'b02':53,'old':121},'B02R1 facts summary changed')
    need(checks['runs']=={'pairs':3,'runs':6,'steps':{'p2-b02-functions':76,'p2-b02-c00':97,'p2-b02r1-extra':16},'total_steps':378},'B02R1 run summary changed')
    need(checks.get('criteria_cases')=={'functions':39,'c00':8,'extra':6},'B02R1 criteria summary changed')
    neg=art_loaded('output/p2/b02r1-negative.json')
    need(len(neg)==11 and all(v.get('rejected') is True for v in neg.values()),'B02R1 negative not 11/11 rejected')
    b01=art_loaded('output/p2/b01-checks.json'); b01c=b01.get('checks') or b01; need(b01c.get('status')=='PASS' and b01c.get('findings_summary')=={'total':26,'citable':5,'observed':21},'B01 checks not PASS/26-5-21')
    b01n=art_loaded('output/p2/b01-negative.json'); need(len(b01n)==15 and all(v.get('rejected') is True for v in b01n.values()),'B01R3 negatives not 15/15')
    # records/bindings
    recs={r['id']:r for r in (json.loads(x) for x in (CAND/'phase2/records.jsonl').read_text().splitlines() if x.strip())}
    bind=load(CAND/'phase2/fact-bindings.json')
    need(len(recs)==54 and len(bind['facts'])==174,'record/binding totals changed')
    def art_entries(ids):
        out=[]
        for cid in ids:
            c=byid.get(cid)
            if not c: continue
            out.append({'id':cid,'command':c['command'],'cwd_kind':c['cwd_kind'],'exit_code':c['exit_code'],'result':c['last_line'][:1200]})
        return out
    results={}
    CHANGES={
      'F-HEX':'B02R1 返修 F-HEX：补内部 00 非零两侧 HEX(X\'410042\')=410042 vs 4142；binary-edge 补引 #5 的空串证据；literal-types 与 binary-edge 分开三组对照；表列 VARBINARY 链接补齐。',
      'F-CONCAT':'B02R1 返修 F-CONCAT：保留空串/NULL 同位置与表列；二进制端补纯文本端 CHARSET/COLLATION 探针并限定描述。',
      'F-TRIM':'B02R1 返修 F-TRIM：表列改成 CONCAT 包装的真实表达式；补默认 TRIM(str) 签名与 VARBINARY 关联。',
      'F-CAST':'B02R1 返修 F-CAST：numeric-warning 的即时 1292/warning_count=1 纳入独立 criteria，成为行为引用条件。',
      'F-COALESCE':'B02R1 返修 F-COALESCE：区分外层 CAST/CHARSET 与原表达式值；新增 raw-values 原值事实并明列未测 CTAS 类型。',
      'F-IFNULL':'B02R1 返修 F-IFNULL：新增同一源表/同一 fallback 的直接查询，与 CTAS 持久化结果分开。',
      'F-ROUND':'B02R1 返修 F-ROUND：新增 raw-values 原值事实，区分外层 CAST AS SIGNED 与原值；保留本构建近似半值偶舍入限定。',
      'F-DATE_ADD':'B02R1 返修 F-DATE_ADD：区分字符串字面量直接查询、真实 DATE/DATETIME 列与 CTAS 物化类型探针（date/datetime）。',
      'F-JSON_EXTRACT':'B02R1 返修 F-JSON_EXTRACT：移除未使用的 VARCHAR(5) 与 VARCHAR 关联；保留 JSON null/缺失/SQL NULL 与多路径 ARRAY 限定。',
      'F-COUNT':'B02R1 返修 F-COUNT：修正表列 VARCHAR(5) 关联（去掉 VARBINARY）；group 追到 #57-58；total 独立 criteria 校验 5/3/2。',
      'F-SUM':'B02R1 返修 F-SUM：删去“所有均值/聚合忽略 NULL”泛化，限定 SUM 与 COUNT，AVG 未测。',
      'F-ROW_NUMBER':'B02R1 返修 F-ROW_NUMBER：全部事实补 #69-70；外层 ORDER BY val IS NULL, val, id 写完整；保留无稳定键不变量。',
      'F-RANK':'B02R1 返修 F-RANK：全部事实补 #69-70；明确 RANK(ORDER BY val) 与 ROW_NUMBER(ORDER BY val,id) 不同排序键。',
      'C00':'B02R1 返修 C00：8 规则逐项绑定共享会话/库存；移除 Q13 重音推论；可表示 😀 成功、三种 1366 单列；库存 ID/PAD/sortlen 回链 R4 #20；手册定位 12.8。',
    }
    SPECS_ORDER=['phase2/evidence/specs/p2-b02-functions.json','phase2/evidence/specs/p2-b02-c00.json','phase2/evidence/specs/p2-b02r1-extra.json']
    for card in CARDS:
        rid='P2-'+card; r=recs.get(rid); need(r is not None,'missing record '+rid)
        facts=r['facts']; need(len(facts)>=3,card+' fewer than 3 facts')
        if card=='C00': need(len(facts)==8,'C00 facts != 8')
        runlist=sorted({e['path'] for f in facts for e in f['evidence'] if e.get('source')=='p2_run'})
        specs=sorted({e['spec'] for f in facts for e in f['evidence'] if e.get('source')=='p2_run'})
        crits=sorted({e['criteria_path'] for f in facts for e in f['evidence'] if e.get('criteria_path')})
        need(runlist and specs and crits,card+' missing runs/specs/criteria')
        table_fids=[]
        for f in facts:
            sqls=[]
            for e in f['evidence']:
                if e.get('source')=='p2_run':
                    for sq in e['seqs']:
                        st=phase2_step(e['path'],sq)
                        if st: sqls.append(st.get('sql') or '')
            if any('FROM t_' in x or 'FROM c00_' in x or 'CREATE TABLE c00_' in x for x in sqls): table_fids.append(f['fact_id'])
        if card.startswith('F-'): need(table_fids,card+' has no table/SQL clause fact')
        ver_ids=['clean.lookup.'+card,'clean.p2_b02r1_checks','clean.p2_b02r1_negative','clean.p2_reverse_validation','clean.r6_audit']
        if card in ('F-COUNT','F-SUM','F-ROW_NUMBER','F-RANK','F-JSON_EXTRACT','C00'): ver_ids.append('clean.p2_b01_checks')
        ev={'record_id':rid,'citation':r['citation'],'citable':r['citable'],'manual':r['manual'],'syntax':r['syntax'],'objects':r['objects'],'inputs':r['inputs'],
            'facts':[{k:f.get(k) for k in ('fact_id','statement','conditions','citation','evidence','citable')} for f in facts],
            'specs':specs,'criteria':crits,'runs':runlist,'run_ids':{Path(x).stem:load(CAND/x)['run_id'] for x in runlist}}
        if card=='C00': ev['inventory']=r.get('inventory'); ev['inventory_source']=r.get('inventory_source'); ev['inventory_ref']=r.get('inventory_ref')
        if r.get('questions'): ev['questions']=r['questions']
        srcs=[str(Path('phase2-work/b02r1/logs/preserved.json')),str(Path('phase2-work/b02r1/logs/command-results.json')),str(Path('phase2-work/b02r1/logs/inspect-b02r1.json')),
              'phase2-work/b02r1/logs/clean-artifacts/output__p2__b02r1-checks.json','phase2-work/b02r1/logs/clean-artifacts/output__p2__b02r1-negative.json',
              'phase2-work/candidate-b02r1/sprint8022/phase2/records.jsonl','phase2-work/candidate-b02r1/sprint8022/phase2/fact-bindings.json']
        srcs += ['phase2-work/candidate-b02r1/sprint8022/'+x for x in specs+runlist+crits]
        srcs += r['sources'].get('r6_work',[])
        cardev={'task_id':card,'wave':'B','status':'done','target':'8.0.22','dependencies':['S02'],'sources':sorted(set(srcs)),
                'changes':[CHANGES[card]],'evidence':ev,
                'acceptance':{'facts_checked':len(facts),'at_least_3_facts':len(facts)>=3,'table_clause_fact_ids':table_fids,
                              'double_runs':ev['run_ids'],'criteria_cases':{Path(x).stem:len((load(CAND/x) or {}).get('cases') or {}) for x in crits},'manual_version':r['manual']['version'],'q_notes':list((r.get('questions') or {}).keys())},
                'verification':art_entries(ver_ids),'untested_reasons':r.get('gaps') or []}
        results[card]=cardev
    # write
    for card,data in results.items():
        d=outroot/card; d.mkdir(parents=True,exist_ok=True); (d/'result.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'status':'PASS','cards':len(results),'commands':len(cmds),'required':len(required),'out_root':str(outroot),'release_sha256':log.get('release_sha256'),'candidate_digest':b02_digest,
                      'b02r1_checks':{'records':checks['records'],'facts':checks['facts'],'runs':checks['runs'],'criteria':checks.get('criteria_cases')},'negative':len(neg)},ensure_ascii=False))
def phase2_step(rel,seq):
    d=load(CAND/rel); return next((s for s in d.get('steps') or [] if s.get('seq')==seq),None)
if __name__=='__main__': main()
