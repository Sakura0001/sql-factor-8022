"""Build B02 result cards from the real B02 clean-suite log and artifacts."""
import argparse, hashlib, importlib.util, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CAND=ROOT/'phase2-work/candidate-b02/sprint8022'
ZIP=ROOT/'phase2-work/releases/mysql-8022-p2-b02.zip'
DEFAULT_LOG=ROOT/'phase2-work/b02/logs/command-results.json'
DEFAULT_OUT=ROOT/'phase2-work/b02'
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
    need(log.get('round')=='B02','log round is not B02')
    need(log.get('release_sha256')==sha(rel_zip),'release SHA-256 mismatch')
    cmds=log.get('commands') or []; byid={c['id']:c for c in cmds}
    need(all(c['exit_code']==0 for c in cmds),'log contains a failing command')
    # import suite command list dynamically (file lives in b02/tools)
    mod=load_mod('b02_suite',ROOT/'phase2-work/b02/tools/run_b02_suite.py')
    required=[x[0] for x in mod.command_list()]
    for x in required: need(x in byid,'required command missing from log: '+x)
    need(len(cmds)==len(required),'log command count differs from required')
    b02_digest=load_mod('b02_clean',CAND/'tools/p2_common.py').package_digest()
    need(log.get('candidate_digest')==b02_digest,'candidate digest mismatch')
    need(log.get('clean_digest')==b02_digest,'clean digest differs from candidate digest')
    # preserved manifest
    a03p=ROOT/'phase2-work/b02/logs/preserved.json'; need(a03p.is_file(),'preservation manifest missing')
    man=load(a03p)
    for rel,exp in (man.get('files') or {}).items(): need(sha(ROOT/rel)==exp,'preserved file changed: '+rel)
    digests={'phase2-work/candidate-a03/sprint8022':'a03','phase2-work/candidate-b01/sprint8022':'b01','phase2-work/candidate-b01r1/sprint8022':'b01r1','phase2-work/candidate-b01r2/sprint8022':'b01r2','phase2-work/candidate-b01r3/sprint8022':'b01r3'}
    for rel,exp in (man.get('digests') or {}).items():
        need(rel in digests,'unknown preserved digest '+rel)
        actual=load_mod('x_'+digests[rel],ROOT/rel/'tools/p2_common.py').package_digest()
        need(actual==exp,'preserved candidate digest changed: '+rel)
    # checks artifacts from clean
    art=log.get('artifacts') or {}
    def art_loaded(rel):
        p=ROOT/art[rel]; need(p.is_file(),'artifact missing '+rel); return load(p)
    checks=art_loaded('output/p2/b02-checks.json')
    need(checks.get('status')=='PASS','B02 checks not PASS')
    need(checks['records']=={'total':54,'b02':14,'old':40},'B02 records summary changed')
    need(checks['facts']=={'total':168,'b02':47,'function':39,'c00':8,'old':121},'B02 facts summary changed')
    need(checks['runs']=={'pairs':2,'runs':4,'function_steps':76,'c00_steps':97},'B02 run summary changed')
    neg=art_loaded('output/p2/b02-negative.json')
    need(len(neg)==4 and all(v.get('rejected') is True for v in neg.values()),'B02 negative not 4/4 rejected')
    b01=art_loaded('output/p2/b01-checks.json'); b01c=b01.get('checks') or b01; need(b01c.get('status')=='PASS' and b01c.get('findings_summary')=={'total':26,'citable':5,'observed':21},'B01 checks not PASS/26-5-21')
    b01n=art_loaded('output/p2/b01-negative.json'); need(len(b01n)==15 and all(v.get('rejected') is True for v in b01n.values()),'B01R3 negatives not 15/15')
    # records/bindings
    recs={r['id']:r for r in (json.loads(x) for x in (CAND/'phase2/records.jsonl').read_text().splitlines() if x.strip())}
    bind=load(CAND/'phase2/fact-bindings.json')
    need(len(recs)==54 and len(bind['facts'])==168,'record/binding totals changed')
    def art_entries(ids):
        out=[]
        for cid in ids:
            c=byid.get(cid)
            if not c: continue
            out.append({'id':cid,'command':c['command'],'cwd_kind':c['cwd_kind'],'exit_code':c['exit_code'],'result':c['last_line'][:1200]})
        return out
    spec_f='phase2/evidence/specs/p2-b02-functions.json'; spec_c='phase2/evidence/specs/p2-b02-c00.json'
    run_f=[f'phase2/evidence/runs/p2-b02-functions-{s}.json' for s in 'ab']; run_c=[f'phase2/evidence/runs/p2-b02-c00-{s}.json' for s in 'ab']
    results={}
    for card in CARDS:
        rid='P2-'+card; r=recs.get(rid); need(r is not None,'missing record '+rid)
        facts=r['facts']; need(len(facts)>=3,card+' fewer than 3 facts')
        if card=='C00': need(len(facts)==8,'C00 facts != 8')
        runlist=run_c if card=='C00' else run_f; spec=spec_c if card=='C00' else spec_f
        table_fids=[]
        for f in facts:
            sqls=[]
            for e in f['evidence']:
                if e.get('source')=='p2_run':
                    for sq in e['seqs']:
                        st=phase2_step(e['path'],sq)
                        if st: sqls.append(st.get('sql') or '')
            if any('FROM t_' in s or 'FROM c00_' in s or 'CREATE TABLE c00_' in s for s in sqls): table_fids.append(f['fact_id'])
        if card.startswith('F-'): need(table_fids,card+' has no table/SQL clause fact')
        ver_ids=['clean.lookup.'+card,'clean.p2_b02_checks','clean.p2_b02_negative','clean.p2_reverse_validation','clean.r6_audit']
        if card in ('F-COUNT','F-SUM','F-ROW_NUMBER','F-RANK','F-JSON_EXTRACT','C00'): ver_ids.append('clean.p2_b01_checks')
        ev={'record_id':rid,'citation':r['citation'],'citable':r['citable'],'manual':r['manual'],'syntax':r['syntax'],'objects':r['objects'],'inputs':r['inputs'],
            'facts':[{k:f.get(k) for k in ('fact_id','statement','conditions','citation','evidence','citable')} for f in facts],
            'spec':spec,'runs':runlist,'run_ids':{Path(x).stem:load(CAND/x)['run_id'] for x in runlist}}
        if card=='C00': ev['inventory']=r.get('inventory'); ev['inventory_source']=r.get('inventory_source')
        if r.get('questions'): ev['questions']=r['questions']
        changes=[{
            'F-HEX':'B02 新增 F-HEX：HEX 对数字/字符串/二进制、空串/内部零/尾空格/NULL 与表列；3 个行为事实，8.0.22 双跑。',
            'F-CONCAT':'B02 新增 F-CONCAT：空串与 NULL 同位置、二进制参数与结果类型、表列；3 个行为事实，8.0.22 双跑。',
            'F-TRIM':'B02 新增 F-TRIM：默认/显式移除串与方向、空格/零字节 HEX、表列；3 个行为事实，8.0.22 双跑。',
            'F-CAST':'B02 新增 F-CAST：CHAR/BINARY 带长度与省略、DECIMAL/SIGNED/UNSIGNED、非法数值警告与表列；3 个行为事实，8.0.22 双跑。',
            'F-COALESCE':'B02 新增 F-COALESCE：多 NULL/空串/参数次序、混合类型取值与 CHARSET、表列；3 个行为事实，8.0.22 双跑。',
            'F-IFNULL':'B02 新增 F-IFNULL：NULL/空串、数值/文本替代值、CTAS 持久化与 varchar 元数据；3 个行为事实，8.0.22 双跑。',
            'F-ROUND':'B02 新增 F-ROUND：精确半值远离零 vs 近似半值偶舍入、正负位数、DECIMAL/DOUBLE 表列；3 个行为事实，8.0.22 双跑。',
            'F-DATE_ADD':'B02 新增 F-DATE_ADD：月末/闰日、DAY/HOUR/QUARTER/YEAR 单位、DATE/DATETIME 返回与表列；3 个行为事实，8.0.22 双跑。',
            'F-JSON_EXTRACT':'B02 新增 F-JSON_EXTRACT：JSON null/缺失路径/SQL NULL、多路径 ARRAY、表列；3 个行为事实，8.0.22 双跑。',
            'F-COUNT':'B02 新增 F-COUNT：空表、NULL/重复值、COUNT(*)/COUNT(列)/COUNT(DISTINCT)、分组；3 个行为事实，8.0.22 双跑。',
            'F-SUM':'B02 新增 F-SUM：空表、全 NULL、分组、精确 DECIMAL 与近似 DOUBLE；3 个行为事实，8.0.22 双跑。',
            'F-ROW_NUMBER':'B02 新增 F-ROW_NUMBER：稳定键并列、无稳定键不变量、分区与外层排序分开；3 个行为事实，8.0.22 双跑。',
            'F-RANK':'B02 新增 F-RANK：并列/跳号/NULL、同种子唯一排序键、分区/全局排序与 ROW_NUMBER 对照；3 个行为事实，8.0.22 双跑。',
            'C00':'B02 新增 C00：8 个排序规则逐个建表/写入/比较/排序/分组/不可表示/唯一键；binary 单列按原始字节；8 个行为事实，8.0.22 双跑。',
        }[card]]
        cardev={'task_id':card,'wave':'B','status':'done','target':'8.0.22','dependencies':['S02'],
                'sources':[str(Path('phase2-work/b02/logs/preserved.json')),str(Path('phase2-work/b02/logs/command-results.json')),str(Path('phase2-work/b02/logs/inspect-b02.json')),
                           'phase2-work/b02/logs/clean-artifacts/output__p2__b02-checks.json','phase2-work/b02/logs/clean-artifacts/output__p2__b02-negative.json',
                           'phase2-work/candidate-b02/sprint8022/phase2/records.jsonl','phase2-work/candidate-b02/sprint8022/phase2/fact-bindings.json',
                           'phase2-work/candidate-b02/sprint8022/'+spec]+['phase2-work/candidate-b02/sprint8022/'+x for x in runlist]+r['sources'].get('r6_work',[]),
                'changes':changes,'evidence':ev,
                'acceptance':{'facts_checked':len(facts),'at_least_3_facts':len(facts)>=3,'table_clause_fact_ids':table_fids,
                              'double_runs':ev['run_ids'],'manual_version':r['manual']['version'],'q_notes':list((r.get('questions') or {}).keys())},
                'verification':art_entries(ver_ids),'untested_reasons':r.get('gaps') or []}
        results[card]=cardev
    # write
    for card,data in results.items():
        d=outroot/card; d.mkdir(parents=True,exist_ok=True); (d/'result.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'status':'PASS','cards':len(results),'commands':len(cmds),'required':len(required),'out_root':str(outroot),'release_sha256':log.get('release_sha256'),'candidate_digest':b02_digest,
                      'b02_checks':{'records':checks['records'],'facts':checks['facts'],'runs':checks['runs']},'negative':len(neg)},ensure_ascii=False))
def phase2_step(rel,seq):
    d=load(CAND/rel); return next((s for s in d.get('steps') or [] if s.get('seq')==seq),None)
if __name__=='__main__': main()
