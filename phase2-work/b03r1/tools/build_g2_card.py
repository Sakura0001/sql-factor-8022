"""Build B03R1 G2 card after X cards; verify 54 content cards, G2 assertions and G2 semantic negatives."""
import json, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]; CAND=ROOT/'phase2-work/candidate-b03r1/sprint8022'; OUT=ROOT/'phase2-work/b03r1'; LOG=OUT/'logs/command-results.json'; ZIP=ROOT/'phase2-work/releases/mysql-8022-p2-b03r1.zip'
def load(p): return json.loads(Path(p).read_text())
def need(ok,msg):
    if not ok: raise SystemExit('FAIL: '+msg)
def main():
    log=load(LOG); byid={c['id']:c for c in log['commands']}; zsha=hashlib.sha256(ZIP.read_bytes()).hexdigest()
    need(log.get('round')=='B03R1' and log.get('release_sha256')==zsha and log.get('candidate_digest')==log.get('clean_digest'),'log/zip/digest')
    need(len(byid)==124 and all(c['exit_code']==0 for c in log['commands']),'log 124/0')
    def art(rel):
        p=log['artifacts'].get(rel); need(p and Path(p).is_file(),'artifact '+rel); return load(p)
    g2=art('output/p2/g2-checks.json'); need(g2.get('status')=='PASS' and g2.get('errors')==[] and g2.get('assertion_count')==69 and len(g2.get('questions') or {})==20,'G2 checks')
    gn=art('output/p2/g2-negative.json'); need(gn.get('all_rejected') is True and len(gn.get('cases') or {})==4,'G2 negatives')
    need(gn['cases']['step7-one-side']['g2_exit']!=0 and gn['cases']['step7-one-side']['g2_exit']!=0,'gate probe not rejected')
    need(gn['cases']['step7-one-side'].get('g2_exit')==1,'step7 G2 exit')
    need(g2['batch']=={'B01_cards':27,'B02_cards':14,'B03_cards':['X03','X04','X05','X07','X08','X09','X10','X11','X12','X13','X14','X15','X16'],'B_content_cards':54,'G1':'done','A03_cards':12,'total_records':68,'types':12,'functions':16,'scenarios':16,'e_reviews':17,'c00_rules':8},'batch changed')
    b01=['T-INT','T-DECIMAL','T-DATE','T-DATETIME','T-TIMESTAMP','T-CHAR','T-BLOB','T-TEXT','T-JSON','E-B02','E-B04','E-B05','E-B06','E-B10','E-B11','E-B12','E-B13','E-B14','E-V02','E-V03','E-V04','E-V05','E-V06','E-V10','E-V12','E-V15','X06']
    b02=['F-HEX','F-CONCAT','F-TRIM','F-CAST','F-COALESCE','F-IFNULL','F-ROUND','F-DATE_ADD','F-JSON_EXTRACT','F-COUNT','F-SUM','F-ROW_NUMBER','F-RANK','C00']; b03=['X03','X04','X05','X07','X08','X09','X10','X11','X12','X13','X14','X15','X16']; card_paths=[]
    for folder,ids in [('b01r2',b01),('b02r2',b02),('b03r1',b03)]:
        for i in ids:
            p=ROOT/'phase2-work'/folder/i/'result.json'; need(p.is_file(),'card missing '+folder+'/'+i); d=load(p); need(d.get('status')=='done' and d.get('target')=='8.0.22','card not done '+i); card_paths.append(str(p.relative_to(ROOT)))
    need(len(card_paths)==54,'cards != 54')
    g1=load(ROOT/'phase2-work/G1/result.json'); need(g1.get('status')=='done','G1')
    a03=['S01','S02','S03','S04','T-VARCHAR','T-BINARY','T-VARBINARY','F-SUBSTRING','F-LENGTH','F-CHAR_LENGTH','X01','X02']
    for i in a03: need((ROOT/'phase2-work/a03'/i/'result.json').is_file(),'A03 card '+i)
    man={'note':'B03R1 G2 reuse manifest: 54 B content cards + G1; evidence/cards reused by reference; no DB rerun for old cards.','cards':[{'path':p,'sha256':hashlib.sha256((ROOT/p).read_bytes()).hexdigest()} for p in card_paths],'g1':{'path':'phase2-work/G1/result.json','sha256':hashlib.sha256((ROOT/'phase2-work/G1/result.json').read_bytes()).hexdigest()}}
    mp=OUT/'reuse-manifest.json'; mp.parent.mkdir(parents=True,exist_ok=True); mp.write_text(json.dumps(man,ensure_ascii=False,indent=2)+'\n')
    tasks={json.loads(x)['id']:json.loads(x) for x in (ROOT/'docs/phase2-8022/tasks.jsonl').read_text().splitlines() if x.strip()}
    deps=tasks['G2']['depends_on']
    ver_ids=['clean.g2_checks','clean.p2_b03r1_g2_negative','clean.check_routes','clean.p2_b03r1_checks','clean.p2_b03r1_negative','clean.p2_b01_checks','clean.p2_b01_negative','clean.p2_b02r1_negative','clean.p2_b02_negative','clean.b02r2_routes_negative','clean.b02r2_boundary','clean.p2_reverse_validation','clean.p2_audit_negative','clean.r6_run_reverse','clean.r6_cli_checks','clean.r6_doc_check','clean.check_links']
    ver=[{'id':i,'command':byid[i]['command'],'cwd_kind':byid[i]['cwd_kind'],'exit_code':byid[i]['exit_code'],'result':byid[i]['last_line'][:1000]} for i in ver_ids]
    q={k:{'assertions':v['assertions'],'gap':v.get('gap','')} for k,v in g2['questions'].items()}
    card={'task_id':'G2','wave':'B','status':'done','target':'8.0.22','source':'phase2-work/candidate-b03r1/sprint8022 + clean extraction','dependencies':deps,
          'sources':['phase2-work/b03r1/logs/preserved.json','phase2-work/b03r1/logs/command-results.json','phase2-work/b03r1/logs/inspect-b03r1.json','phase2-work/b03r1/logs/clean-artifacts/output__p2__g2-checks.json','phase2-work/b03r1/logs/clean-artifacts/output__p2__g2-negative.json','phase2-work/b03r1/logs/clean-artifacts/output__p2__b03r1-checks.json','phase2-work/b03r1/logs/clean-artifacts/output__p2__b03r1-negative.json','phase2-work/b03r1/reuse-manifest.json','phase2-work/G1/result.json']+card_paths,
          'changes':['G2 单列：核对 A03/G1 与 B 批 54 内容卡；12 类型、16 函数、16 场景、17 E 复核、8 规则。','干净包 Q01–Q20：69 条独立断言，逐题校验实际值、条件、步骤、引用等级与缺口；第7步单侧改坏使 G2 自身 exit 1。','加入 G2 语义负例 4/4：第7步单侧、错关联、误升观察、错返回值；均保留 C00.binary 对照。','核对 R6 原 23 项与 7 例、check_routes 225 事实/450 查询、反查、审计、B03R1 专项与相关负例。'],
          'evidence':{'batch':g2['batch'],'questions':q,'assertion_count':g2['assertion_count'],'g2_checks':{'status':g2['status'],'errors':g2['errors'],'path':'phase2-work/b03r1/logs/clean-artifacts/output__p2__g2-checks.json'},'g2_negative':{'all_rejected':gn['all_rejected'],'cases':{k:{'g2_exit':v['g2_exit'],'g2_errors':v['g2_errors'],'control_citable':v.get('control_citable'),'rejected':v['rejected']} for k,v in gn['cases'].items()},'path':'phase2-work/b03r1/logs/clean-artifacts/output__p2__g2-negative.json'},'g1':{'task_id':'G1','status':g1.get('status')},'reuse_manifest':'phase2-work/b03r1/reuse-manifest.json','card_count':len(card_paths)},
          'acceptance':{'B_content_cards':54,'B01_cards':27,'B02_cards':14,'B03_cards':13,'G1':'done','A03_cards':12,'types':12,'functions':16,'scenarios':16,'e_reviews':17,'c00_rules':8,'questions':20,'assertions':69,'errors':g2['errors'],'g2_semantic_negatives':'4/4 rejected; step7 gate probe G2 exit 1','clean_routes':{'facts':225,'queries':450,'errors':[]},'r6_old':{'checks':'clean.r6_run_reverse/r6_cli_checks/r6_doc_check exit 0','examples':'clean.example.1-7 + exact exit 0','frozen':'1,394/1,394'}},
          'verification':ver,
          'untested_reasons':g2.get('gaps') or {},
          'notes':['G2 只做验收汇总，不新增行为事实；Q11–Q17/Q19 依赖 B03R1 新卡与旧证据，Q01–Q10/Q18/Q20 依赖旧卡/R6。','X04 NEW.g 为 conflict，behavior=0；同卡部分失效 behavior 过滤保守边界保留；冲突/观察不升级。']}
    (OUT/'G2').mkdir(parents=True,exist_ok=True); (OUT/'G2/result.json').write_text(json.dumps(card,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'status':'PASS','cards':len(card_paths)+1,'B_content_cards':len(card_paths),'questions':len(q),'assertions':g2['assertion_count'],'g2_negative':len(gn['cases'])},ensure_ascii=False))
if __name__=='__main__': main()
