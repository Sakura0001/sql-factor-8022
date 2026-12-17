"""Build G2 acceptance card after B03 X cards exist; verify 54 B content cards and clean g2-checks."""
import json, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]; CAND=ROOT/'phase2-work/candidate-b03/sprint8022'; OUT=ROOT/'phase2-work/b03'; LOG=OUT/'logs/command-results.json'; ZIP=ROOT/'phase2-work/releases/mysql-8022-p2-b03.zip'
def load(p): return json.loads(Path(p).read_text())
def need(ok,msg):
    if not ok: raise SystemExit('FAIL: '+msg)
def main():
    log=load(LOG); byid={c['id']:c for c in log['commands']}; zsha=hashlib.sha256(ZIP.read_bytes()).hexdigest()
    need(log.get('round')=='B03' and log.get('release_sha256')==zsha and log.get('candidate_digest')==log.get('clean_digest'),'log/zip/digest mismatch')
    need(len(byid)==123 and all(c['exit_code']==0 for c in log['commands']),'log not 123/0')
    g2p=log['artifacts'].get('output/p2/g2-checks.json'); need(g2p and Path(g2p).is_file(),'g2 checks artifact missing'); g2=load(g2p)
    need(g2.get('status')=='PASS' and g2.get('errors')==[] and len(g2.get('questions') or {})==20,'g2 checks not PASS')
    need(g2['batch']['B01_cards']==27 and g2['batch']['B02_cards']==14 and len(g2['batch']['B03_cards'])==13 and g2['batch']['B_content_cards']==54,'B content counts changed')
    need(g2['batch']['types']==12 and g2['batch']['functions']==16 and g2['batch']['scenarios']==16 and g2['batch']['e_reviews']==17 and g2['batch']['c00_rules']==8,'coverage counts changed')
    b01=['T-INT','T-DECIMAL','T-DATE','T-DATETIME','T-TIMESTAMP','T-CHAR','T-BLOB','T-TEXT','T-JSON','E-B02','E-B04','E-B05','E-B06','E-B10','E-B11','E-B12','E-B13','E-B14','E-V02','E-V03','E-V04','E-V05','E-V06','E-V10','E-V12','E-V15','X06']
    b02=['F-HEX','F-CONCAT','F-TRIM','F-CAST','F-COALESCE','F-IFNULL','F-ROUND','F-DATE_ADD','F-JSON_EXTRACT','F-COUNT','F-SUM','F-ROW_NUMBER','F-RANK','C00']; b03=['X03','X04','X05','X07','X08','X09','X10','X11','X12','X13','X14','X15','X16']
    card_paths=[]
    for folder,ids in [('b01r2',b01),('b02r2',b02),('b03',b03)]:
        for i in ids:
            p=ROOT/'phase2-work'/folder/i/'result.json'; need(p.is_file(),'card missing '+folder+'/'+i); d=load(p); need(d.get('status')=='done' and d.get('target')=='8.0.22','card not done '+i); card_paths.append(str(p.relative_to(ROOT)))
    need(len(card_paths)==54,'cards != 54')
    g1=load(ROOT/'phase2-work/G1/result.json'); need(g1.get('status')=='done','G1 not done')
    a03=['S01','S02','S03','S04','T-VARCHAR','T-BINARY','T-VARBINARY','F-SUBSTRING','F-LENGTH','F-CHAR_LENGTH','X01','X02']
    for i in a03: need((ROOT/'phase2-work/a03'/i/'result.json').is_file(),'A03 card missing '+i)
    # reuse manifest for 54 cards + G1
    man={'note':'B03 G2 reuse manifest: 54 B content cards + G1; evidence/cards reused by reference; no DB rerun for old cards.','cards':[{'path':p,'sha256':hashlib.sha256((ROOT/p).read_bytes()).hexdigest()} for p in card_paths],'g1':{'path':'phase2-work/G1/result.json','sha256':hashlib.sha256((ROOT/'phase2-work/G1/result.json').read_bytes()).hexdigest()}}
    mp=OUT/'reuse-manifest.json'; mp.parent.mkdir(parents=True,exist_ok=True); mp.write_text(json.dumps(man,ensure_ascii=False,indent=2)+'\n')
    tasks={json.loads(x)['id']:json.loads(x) for x in (ROOT/'docs/phase2-8022/tasks.jsonl').read_text().splitlines() if x.strip()}
    deps=tasks['G2']['depends_on']
    ver_ids=['clean.g2_checks','clean.check_routes','clean.p2_b03_checks','clean.p2_b03_negative','clean.p2_b01_checks','clean.p2_b01_negative','clean.p2_b02r1_negative','clean.p2_b02_negative','clean.b02r2_routes_negative','clean.b02r2_boundary','clean.p2_reverse_validation','clean.p2_audit_negative','clean.r6_run_reverse','clean.r6_cli_checks','clean.r6_doc_check','clean.check_links']
    ver=[{'id':i,'command':byid[i]['command'],'cwd_kind':byid[i]['cwd_kind'],'exit_code':byid[i]['exit_code'],'result':byid[i]['last_line'][:1000]} for i in ver_ids]
    q={k:{'queries':v['queries'],'gap':v.get('gap','')} for k,v in g2['questions'].items()}
    card={'task_id':'G2','wave':'B','status':'done','target':'8.0.22','source':'phase2-work/candidate-b03/sprint8022 + clean extraction','dependencies':deps,
          'sources':['phase2-work/b03/logs/preserved.json','phase2-work/b03/logs/command-results.json','phase2-work/b03/logs/inspect-b03.json','phase2-work/b03/logs/clean-artifacts/output__p2__g2-checks.json','phase2-work/b03/logs/clean-artifacts/output__p2__b03-checks.json','phase2-work/b03/logs/clean-artifacts/output__p2__b03-negative.json','phase2-work/b03/reuse-manifest.json','phase2-work/G1/result.json']+card_paths,
          'changes':['G2 单列：核对 A03/G1 与 B 批 54 张内容卡；12 类型、16 函数、16 场景、17 E 复核、C00 8 规则。','干净解压累计实查 Q01–Q20（47 条检索命令）：实际关键词/对象、命中 ID、条件/证据、可引用性与缺口。','核对 R6 原 23 项与 7 例、check_routes 212 事实/424 查询、反查、审计、专项与相关负例；G2 不把观察/冲突升级。'],
          'evidence':{'batch':g2['batch'],'questions':q,'g2_checks':{'status':g2['status'],'query_count':g2['query_count'],'errors':g2['errors'],'path':'phase2-work/b03/logs/clean-artifacts/output__p2__g2-checks.json'},'g1':{'task_id':'G1','status':g1.get('status')},'reuse_manifest':'phase2-work/b03/reuse-manifest.json','card_count':len(card_paths)},
          'acceptance':{'B_content_cards':54,'B01_cards':27,'B02_cards':14,'B03_cards':13,'G1':'done','A03_cards':12,'types':12,'functions':16,'scenarios':16,'e_reviews':17,'c00_rules':8,'questions':20,'query_commands':g2['query_count'],'errors':g2['errors'],'clean_routes':{'facts':212,'queries':424,'errors':[]},'r6_old':{'checks':'clean.r6_run_reverse/r6_cli_checks/r6_doc_check exit 0','examples':'clean.example.1-7 + exact exit 0','frozen':'1,394/1,394'}},
          'verification':ver,
          'untested_reasons':g2.get('gaps') or {},
          'notes':['G2 只做验收汇总，不新增行为事实；Q11–Q17/Q19 部分依赖 B03 新卡与旧证据，Q01–Q10/Q18/Q20 依赖旧卡/R6。','同卡部分失效 behavior 过滤保守边界保留；冲突/观察不升级。']}
    (OUT/'G2').mkdir(parents=True,exist_ok=True); (OUT/'G2/result.json').write_text(json.dumps(card,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'status':'PASS','cards':len(card_paths)+1,'B_content_cards':len(card_paths),'questions':len(q),'queries':g2['query_count'],'reuse_manifest':str(mp.relative_to(ROOT))},ensure_ascii=False))
if __name__=='__main__': main()
