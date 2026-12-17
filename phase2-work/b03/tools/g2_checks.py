"""G2 acceptance checks: B content cards, Q01-Q20 actual lookup queries, evidence/ids/citation limits."""
import json, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]; PKG=Path.cwd()
def q(args):
    p=subprocess.run([sys.executable,'-B','lookup.py']+args,cwd=PKG,capture_output=True,text=True,timeout=120)
    if p.returncode!=0: raise SystemExit('lookup failed: '+' '.join(args)+' '+p.stderr[-200:])
    return json.loads(p.stdout)
def items(d): return [(i.get('id'),i.get('kind'),i.get('name')) for i in d.get('items') or []]
def fact_ids(d):
    out=[]
    for i in d.get('items') or []:
        for f in (i.get('phase2') or {}).get('facts') or []: out.append((i.get('id'),f.get('fact_id'),f.get('citable')))
    return out
def main():
    # B batch content cards
    b01=[json.loads((ROOT/'phase2-work/b01r2'/c/'result.json').read_text()) for c in ['T-INT','T-DECIMAL','T-DATE','T-DATETIME','T-TIMESTAMP','T-CHAR','T-BLOB','T-TEXT','T-JSON','E-B02','E-B04','E-B05','E-B06','E-B10','E-B11','E-B12','E-B13','E-B14','E-V02','E-V03','E-V04','E-V05','E-V06','E-V10','E-V12','E-V15','X06']]
    b02=[json.loads((ROOT/'phase2-work/b02r2'/c/'result.json').read_text()) for c in ['F-HEX','F-CONCAT','F-TRIM','F-CAST','F-COALESCE','F-IFNULL','F-ROUND','F-DATE_ADD','F-JSON_EXTRACT','F-COUNT','F-SUM','F-ROW_NUMBER','F-RANK','C00']]
    recs=[json.loads(x) for x in (PKG/'phase2/records.jsonl').read_text().splitlines() if x.strip()]
    b03_recs=[r for r in recs if r.get('task_ids') and r['task_ids'][0] in ['X03','X04','X05','X07','X08','X09','X10','X11','X12','X13','X14','X15','X16']]
    b_cards=b01+b02; b_ids=[d['task_id'] for d in b_cards]+[r['task_ids'][0] for r in b03_recs]
    g1=json.loads((ROOT/'phase2-work/G1/result.json').read_text()); a03=[json.loads((ROOT/'phase2-work/a03'/c/'result.json').read_text()) for c in ['S01','S02','S03','S04','T-VARCHAR','T-BINARY','T-VARBINARY','F-SUBSTRING','F-LENGTH','F-CHAR_LENGTH','X01','X02']]
    need=lambda ok,msg: (_ for _ in ()).throw(SystemExit('FAIL: '+msg)) if not ok else None
    need(len(b_cards)==41 and len(b03_recs)==13 and len(b_ids)==54,'B content count != 54')
    need(all(d.get('status')=='done' and d.get('target')=='8.0.22' for d in b_cards),'B01/B02 card not done/target')
    need(all(r.get('status')=='verified' and r.get('target')=='8.0.22' and r.get('citable') is True for r in b03_recs),'B03 records not verified')
    need(g1.get('status')=='done' and len(a03)==12,'G1/A03 cards missing')
    types=[r for r in recs if r.get('kind')=='type']; funcs=[r for r in recs if r.get('kind')=='function']; scenarios=[r for r in recs if r.get('kind')=='scenario' and r.get('id')!='P2-C00']; evs=[r for r in recs if r.get('kind')=='factor_review']
    need(len(types)==12 and len(funcs)==16 and len(scenarios)==16 and len(evs)==17,'coverage counts types/functions/scenarios/E changed')
    c00=next(r for r in recs if r['id']=='P2-C00'); need(len(c00['facts'])==8,'C00 rules != 8')
    # Q01-Q20
    Q={}; errors=[]; checks=0
    def add(qid,args,mode,expected):
        nonlocal checks
        d=q(args); checks+=1
        if mode=='item':
            got=[x[0] for x in items(d)]
            ok=all(e in got for e in expected) and d.get('count',0)>=len(expected)
            Q.setdefault(qid,[]).append({'args':args,'count':d.get('count'),'ids':got,'expected':expected,'ok':ok})
            if not ok: errors.append([qid,args,got,expected])
        elif mode=='empty':
            ok=d.get('count')==0 and not (d.get('items') or [])
            Q.setdefault(qid,[]).append({'args':args,'count':d.get('count'),'ids':[],'expected':'0','ok':ok})
            if not ok: errors.append([qid,args,d.get('count')])
        elif mode=='run':
            st=d.get('steps') or []
            actual=[(s.get('seq'),s.get('errno')) for s in st]
            ok=all(e in actual for e in expected)
            Q.setdefault(qid,[]).append({'args':args,'steps':actual,'expected':expected,'ok':ok})
            if not ok: errors.append([qid,args,actual,expected])
        elif mode=='factor':
            ok=d.get('factor_id')=='V08b' and d.get('factor_count')==1 and d.get('branch_ids')=='13-VARBINARY#B4'
            Q.setdefault(qid,[]).append({'args':args,'factor_id':d.get('factor_id'),'factor_count':d.get('factor_count'),'branch_ids':d.get('branch_ids'),'ok':ok})
            if not ok: errors.append([qid,args,d.get('factor_id'),d.get('factor_count')])
        return d
    # Q01 aliases
    for a in ['SUBSTRING','SUBSTR','MID']: add('Q01',[a],'item',['P2-F-SUBSTRING'])
    # Q02
    d=add('Q02',['--phase2','P2-F-SUBSTRING.unit-model','--proof'],'item',['P2-F-SUBSTRING']); need(any(f[1]=='P2-F-SUBSTRING.unit-model' for f in fact_ids(d)),'Q02 fact missing')
    # Q03
    d=add('Q03',['--phase2','P2-F-SUBSTRING.omitted-length-vs-null','--proof'],'item',['P2-F-SUBSTRING']); need(any(f[1]=='P2-F-SUBSTRING.omitted-length-vs-null' for f in fact_ids(d)),'Q03 fact missing')
    # Q04
    for fid in ['P2-F-HEX.binary-edge','P2-F-HEX.internal-zero','P2-F-HEX.literal-types']:
        d=add('Q04',['--phase2',fid,'--proof'],'item',['P2-F-HEX']); need(any(f[1]==fid and f[2] is True for f in fact_ids(d)),'Q04 fact missing '+fid)
    # Q05
    add('Q05',['--branch','13-VARBINARY#B4'],'item',['13-VARBINARY'])
    # Q06
    for fid in ['P2-X04.before-new-b','P2-X04.after-new-g']:
        d=add('Q06',['--phase2',fid,'--proof'],'item',['P2-X04']); need(any(f[1]==fid for f in fact_ids(d)),'Q06 fact missing '+fid)
    d=add('Q06',['--phase2','P2-X04'],'item',['P2-X04']); need((d['items'][0]['phase2'].get('conflict_notes') or []),'Q06 conflict note missing')
    # Q07 SET
    add('Q07',['SET'],'item',['13-SET','15.7-SET'])
    # Q08 none
    add('Q08',['ZZ_P2_NO_SUCH_FUNCTION'],'empty',[])
    # Q09
    add('Q09',['--phase2','P2-F-CHAR_LENGTH.scalar','--proof'],'item',['P2-F-CHAR_LENGTH']); add('Q09',['--phase2','P2-F-LENGTH.scalar','--proof'],'item',['P2-F-LENGTH'])
    # Q10
    add('Q10',['X06'],'item',['P2-X06']); add('Q10',['--phase2','P2-X06.insert-strict','--proof'],'item',['P2-X06'])
    # Q11
    add('Q11',['--phase2','P2-X03.definition-insert','--proof'],'item',['P2-X03']); add('Q11',['--phase2','P2-X05.baseline-query','--proof'],'item',['P2-X05']); add('Q11',['--phase2','P2-X05.update-read','--proof'],'item',['P2-X05'])
    # Q12
    add('Q12',['--branch','15.1-CREATE-TRIGGER#B2'],'item',['15.1-CREATE-TRIGGER']); add('Q12',['--phase2','P2-X04'],'item',['P2-X04'])
    # Q13
    for fid in ['P2-X07.compare','P2-X07.unique','P2-X07.group']:
        add('Q13',['--phase2',fid,'--proof'],'item',['P2-X07'])
    # Q14
    add('Q14',['--phase2','P2-F-COUNT.total','--proof'],'item',['P2-F-COUNT']); add('Q14',['--phase2','P2-F-COUNT.group','--proof'],'item',['P2-F-COUNT']); add('Q14',['--factor','V08b'],'factor',[])
    # Q15
    for fid in ['P2-X09.baseline','P2-X09.invariant','P2-X09.rows-range']:
        add('Q15',['--phase2',fid,'--proof'],'item',['P2-X09'])
    # Q16
    for fid in ['P2-X10.projection','P2-X10.where-sets','P2-X10.empty']:
        add('Q16',['--phase2',fid,'--proof'],'item',['P2-X10'])
    # Q17
    add('Q17',['--branch','15.2-INSERT-ON-DUPLICATE-KEY-UPDATE#B3'],'item',['15.2-INSERT-ON-DUPLICATE-KEY-UPDATE']); add('Q17',['--phase2','P2-X11.dual-odku','--proof'],'item',['P2-X11']); add('Q17',['--phase2','P2-X11.replace','--proof'],'item',['P2-X11'])
    # Q18 first/repeated ADD COLUMN
    add('Q18',['--run','work/evidence/C/alter-table-columns.json','--seq','5'],'run',[(5,0)]); add('Q18',['--run','work/evidence/C/alter-table-columns.json','--seq','9'],'run',[(9,1060)]); add('Q18',['--branch','15.1-ALTER-TABLE#B1'],'item',['15.1-ALTER-TABLE'])
    # Q19
    for fid in ['P2-F-JSON_EXTRACT.missing-jsonnull-sqlnull','P2-X15.missing-jsonnull','P2-X15.sql-null']:
        add('Q19',['--phase2',fid,'--proof'],'item',[fid.split('.')[0]])
    # Q20 version exclusion
    add('Q20',['--run','work/evidence/E2/version-misc-extra.json','--seq','9'],'run',[(9,1064)]); add('Q20',['--run','work/evidence/E2/version-misc-extra.json','--seq','10'],'run',[(10,1064)]); add('Q20',['EXCEPT'],'empty',[])
    gaps={
      'Q01':'SUBSTR/MID 与 SUBSTRING 指向同一 P2-F-SUBSTRING；未另立独立主题。',
      'Q02':'由 P2-F-SUBSTRING.unit-model 覆盖 BINARY/VARBINARY/VARCHAR 的单位差异；未新增类型卡。',
      'Q03':'省略长度与显式 NULL 两条件分列在 P2-F-SUBSTRING.omitted-length-vs-null。',
      'Q04':'HEX 的尾零/内部零/空串/NULL/尾空格由 HEX 卡分列；不借用 SUBSTRING 尾字节结论。',
      'Q05':'R6 13-VARBINARY#B4 覆盖 VARBINARY(3) 唯一下 61/6100/6120 与重复 61 1062；本批未重跑。',
      'Q06':'X04 基列 NEW.b 行为与 NEW.g 历史冲突单列；冲突不升级。',
      'Q07':'SET 类型 13-SET 与语句 15.7-SET 为不同 ID；不互借。',
      'Q08':'0 命中；无已验证行为。',
      'Q09':'CHAR_LENGTH/LENGTH 与 GBK/utf8mb4 证据保留；未补新字符集。',
      'Q10':'X06 严格/空模式与 INSERT/UPDATE/IGNORE；旧证据复用。',
      'Q11':'SUBSTRING 单测与 VIRTUAL/STORED 建表/索引/更新由 X03/X05 分列；未测组合不升级。',
      'Q12':'R6 15.1-CREATE-TRIGGER#B2 有顺序与 FOLLOWS/PRECEDES；X04 有单个 BEFORE/AFTER 对照；两 BEFORE 顺序为旧证据复用。',
      'Q13':'X07 仅 utf8mb4 三规则；不外推其他规则/重音。',
      'Q14':'COUNT(*) / COUNT(n) 与 V08b 分列；X08 与 F-COUNT 证据；不挂唯一键。',
      'Q15':'X09 覆盖并列/稳定键/分区/ROWS/RANGE 累计 SUM；未测其他帧。',
      'Q16':'X10 覆盖内外 NULL/空集与 IN/NOT IN/EXISTS；旧 R6 证据复用。',
      'Q17':'R6 ODKU#B3 与 X11 dual/replace 分列；不外推固定冲突顺序。',
      'Q18':'R6 seq5 首次 ADD COLUMN 0、seq9 重复 1060；列状态见分支 B1。',
      'Q19':'JSON_EXTRACT 与 X15 生成列分列；通配符/非法路径未测。',
      'Q20':'8.0.22 的 EXCEPT/INTERSECT 报 1064；版本排除说明在 R6 15.2-VALUES/15.2-INSERT（8.0.31+）；无正例。',
    }
    out={'batch':{'B01_cards':len(b01),'B02_cards':len(b02),'B03_cards':[r['task_ids'][0] for r in b03_recs],'B_content_cards':len(b_ids),'G1':g1.get('status'),'A03_cards':len(a03),'total_records':len(recs),'types':len(types),'functions':len(funcs),'scenarios':len(scenarios),'e_reviews':len(evs),'c00_rules':len(c00['facts'])},
         'questions':{k:{'queries':v,'gap':gaps.get(k,'')} for k,v in Q.items()},'query_count':checks,'errors':errors,'gaps':gaps,'status':'PASS' if not errors else 'FAIL'}
    (PKG/'output/p2/g2-checks.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'status':out['status'],'batch':out['batch'],'questions':len(Q),'queries':checks,'errors':errors},ensure_ascii=False))
    if errors: raise SystemExit(1)
if __name__=='__main__': main()
