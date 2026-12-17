"""G2 acceptance: 54 B content cards + Q01-Q20 actual values/conditions/steps/citation/gaps; independent expected steps."""
import json, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]; PKG=Path.cwd()
def lk(args):
    p=subprocess.run([sys.executable,'-B','lookup.py']+args,cwd=PKG,capture_output=True,text=True,timeout=120)
    if p.returncode!=0: raise SystemExit('lookup failed: '+' '.join(args)+' '+p.stderr[-200:])
    return json.loads(p.stdout)
def ids(d): return [i.get('id') for i in d.get('items') or []]
def fact(fid, behavior=True):
    d=lk(['--phase2',fid,'--proof']+(['--citation','behavior'] if behavior else []))
    fs=[f for i in d.get('items') or [] for f in i['phase2'].get('facts') or [] if f['fact_id']==fid]
    return d,fs[0] if fs else None
def item(fid,behavior=True):
    d,fs=fact(fid,behavior); return d,fs
class A:
    def __init__(self): self.rows=[]; self.errors=[]
    def ok(self,qid,desc,cond,detail=''):
        self.rows.append({'q':qid,'assert':desc,'ok':bool(cond),'detail':detail})
        if not cond: self.errors.append([qid,desc,detail])
    def fact(self,qid,fid,behavior=True,need_citable=True,contains=(),absent=()):
        if not behavior: need_citable=False
        d,f=fact(fid,behavior); it=(d.get('items') or [{}])[0]
        cit=it.get('phase2',{}).get('citation'); rec_cit=it.get('phase2',{}).get('citable')
        ok=bool(f) and (f.get('citable') is need_citable) and not f.get('validation_errors')
        if behavior: ok=ok and cit=='behavior' and rec_cit is True
        else: ok=ok and cit=='conflict' and rec_cit is False
        st=(f or {}).get('statement','')
        ok=ok and all(x in st for x in contains) and all(x not in st for x in absent)
        self.ok(qid,fid,ok,f'citable={None if not f else f.get("citable")} cit={cit} errs={(f or {}).get("validation_errors")} stmt={st[:120]}')
        return f
    def steps(self,qid,fid,label,expected_rows=None,conn=None,warnings=None,count=None):
        d,f=fact(fid,True)
        rs=(f or {}).get('resolved_steps') or []
        ss=[r for r in rs if r.get('label')==label]
        ok=len(ss)==2
        if expected_rows is not None: ok=ok and all(r.get('rows')==expected_rows for r in ss)
        if conn is not None: ok=ok and all(r.get('conn')==conn for r in ss)
        if warnings is not None: ok=ok and all([w[:2] for w in r.get('warnings') or []]==warnings for r in ss)
        if count is not None: ok=ok and all(r.get('warning_count')==count for r in ss)
        self.ok(qid,f'{fid}:{label}',ok,f'rows={[r.get("rows") for r in ss]} conn={[r.get("conn") for r in ss]} warn={[[w[:2] for w in r.get("warnings") or []] for r in ss]} count={[r.get("warning_count") for r in ss]}')
    def branch(self,qid,bid,contains=()):
        d=lk(['--branch',bid]); s=json.dumps(d,ensure_ascii=False)
        ok=d.get('count',0)==1 and all(x in s for x in contains)
        self.ok(qid,bid,ok,f'count={d.get("count")} contains={[x for x in contains if x in s]}')
        return d
    def run(self,qid,path,seq,errno,contains=()):
        d=lk(['--run',path,'--seq',str(seq)]); st=d.get('steps') or []
        ok=len(st)==1 and st[0].get('errno')==errno and st[0].get('seq')==seq and all(x in (st[0].get('sql') or '') for x in contains)
        self.ok(qid,f'{path}#{seq}',ok,f'steps={[(s.get("seq"),s.get("errno"),s.get("sql")) for s in st]}')
    def none(self,qid,args):
        d=lk(args); self.ok(qid,' '.join(args),d.get('count')==0 and not (d.get('items') or []),f'count={d.get("count")}')
def main():
    a=A(); recs=[json.loads(x) for x in (PKG/'phase2/records.jsonl').read_text().splitlines() if x.strip()]
    b01=['T-INT','T-DECIMAL','T-DATE','T-DATETIME','T-TIMESTAMP','T-CHAR','T-BLOB','T-TEXT','T-JSON','E-B02','E-B04','E-B05','E-B06','E-B10','E-B11','E-B12','E-B13','E-B14','E-V02','E-V03','E-V04','E-V05','E-V06','E-V10','E-V12','E-V15','X06']
    b02=['F-HEX','F-CONCAT','F-TRIM','F-CAST','F-COALESCE','F-IFNULL','F-ROUND','F-DATE_ADD','F-JSON_EXTRACT','F-COUNT','F-SUM','F-ROW_NUMBER','F-RANK','C00']; b03=['X03','X04','X05','X07','X08','X09','X10','X11','X12','X13','X14','X15','X16']
    b03t=[r for r in recs if (r.get('task_ids') or [None])[0] in b03]
    a.ok('batch','B01+B02+B03 = 27+14+13 content cards',len(b01)==27 and len(b02)==14 and len({r.get('task_ids')[0] for r in b03t})==13 and len(b01)+len(b02)+13==54)
    a.ok('batch','records 68, types12/functions16/scenarios16/E17/C00 8',len(recs)==68 and sum(1 for r in recs if r.get('kind')=='type')==12 and sum(1 for r in recs if r.get('kind')=='function')==16 and sum(1 for r in recs if r.get('kind')=='scenario' and r['id']!='P2-C00')==16 and sum(1 for r in recs if r.get('kind')=='factor_review')==17 and len(next(r for r in recs if r['id']=='P2-C00')['facts'])==8)
    # Q01 aliases + X03
    for q in ['SUBSTRING','SUBSTR','MID']:
        d=lk([q]); a.ok('Q01',q,'P2-F-SUBSTRING' in ids(d) and 'P2-X03' in ids(d) if q=='SUBSTRING' else 'P2-F-SUBSTRING' in ids(d),f'ids={ids(d)}')
    a.fact('Q01','P2-F-SUBSTRING.alias-equivalence',contains=['SUBSTR','MID']); a.fact('Q01','P2-X03.substring-insert',contains=["o 的完整值为 'abcdef'","读回 'abc'"])
    a.steps('Q01','P2-X03.substring-insert','x03.read_insert',[[1,'abcdef','abcdef','abc','abc','abc']])
    # Q02 X01 stored values/units
    a.fact('Q02','P2-X01.tail-zero',contains=['4100000000','4100','HEX 都为 0']); a.fact('Q02','P2-X01.multibyte-unit',contains=['E4B8AD','AD','00']); a.fact('Q02','P2-F-SUBSTRING.unit-model',contains=['BINARY(5)','VARBINARY(5)','utf8mb4 VARCHAR(5)'])
    # Q03 omitted vs null
    a.fact('Q03','P2-F-SUBSTRING.omitted-length-vs-null',contains=['省略长度','显式长度 NULL',"HEX '00'",'SQL NULL'])
    # Q04 five byte inputs
    a.fact('Q04','P2-F-HEX.binary-edge',contains=['4100','4120','空串','NULL'],absent=['内部零字节'])
    a.fact('Q04','P2-F-HEX.internal-zero',contains=['410042','4142','内部含 00'])
    a.fact('Q04','P2-F-HEX.literal-types',contains=["HEX('A')='41'",'HEX(255)=','FF'])
    # Q05 branch
    a.branch('Q05','13-VARBINARY#B4',['6100','6120','1062'])
    # Q06 base vs NEW.g conflict
    a.fact('Q06','P2-X04.base-read',contains=['纯基列','@bi_b=5','@ai_b=5','g=10'],absent=['NEW.g 得'])
    a.fact('Q06','P2-X04-NEWG.before-g-conflict',behavior=False,contains=['历史冲突','禁止 behavior 引用'])
    a.fact('Q06','P2-X04-NEWG.after-g-observation',behavior=False,contains=['观察','禁止 behavior 引用'])
    d=lk(['--phase2','P2-X04.after-new-g','--proof','--citation','behavior']); a.ok('Q06','old after-new-g behavior',d.get('count')==0,f'count={d.get("count")}')
    d=lk(['--phase2','P2-X04-NEWG.before-g-conflict','--proof']); a.ok('Q06','conflict default citable false',d.get('count')==1 and all(f.get('citable') is False for i in d['items'] for f in i['phase2']['facts']),f'count={d.get("count")}')
    # Q07 SET
    d=lk(['SET']); a.ok('Q07','SET 13-SET+15.7-SET',set(ids(d))=={'13-SET','15.7-SET'},f'ids={ids(d)}')
    # Q08 none
    a.none('Q08',['ZZ_P2_NO_SUCH_FUNCTION'])
    # Q09 P2-Q09
    a.fact('Q09','P2-Q09.utf8mb4-emoji',contains=['F09F9880','OCTET_LENGTH=4']); a.fact('Q09','P2-Q09.gbk-cn',contains=['D6D0','OCTET_LENGTH=2']); a.fact('Q09','P2-Q09.gbk-emoji-rejected',contains=['1366'])
    # Q10 X06 modes
    for fid in ['P2-X06.insert-strict','P2-X06.update-strict']:
        a.fact('Q10',fid,contains=['1406','写前行','写后行'])
    for fid in ['P2-X06.ignore-strict','P2-X06.insert-empty','P2-X06.update-empty','P2-X06.ignore-empty']:
        a.fact('Q10',fid,contains=['1265','写前行','写后行'])
    # Q11 direct SUBSTRING vs b*2
    a.fact('Q11','P2-X03.substring-insert',contains=['直接 SUBSTRING(o,1,3)',"o 的完整值为 'abcdef'"])
    a.fact('Q11','P2-X05.baseline-index',contains=['gv=4','gs=4','b*2=4','{2}'])
    a.fact('Q11','P2-X05.update-index',contains=['gv=4','gs=4','均空','b*2=10'])
    # Q12 R6 trigger order + X04
    a.branch('Q12','15.1-CREATE-TRIGGER#B2',['second','third','zeroth','FOLLOWS','PRECEDES'])
    a.fact('Q12','P2-X04.base-read',contains=['BEFORE','AFTER','NEW.b'])
    # Q13 X07
    a.fact('Q13','P2-X07.compare',contains=['1/0/1','1/1/0','1/0/0']); a.fact('Q13','P2-X07.group',contains=['4/1','3/1/1','2/1/1/1'])
    a.fact('Q13','P2-X07.unique-case',contains=['1062','成功','A,a']); a.fact('Q13','P2-X07.unique-space',contains=['1062','成功','A,A '])
    a.steps('Q13','P2-X07.compare','x07.gen.cmp',[['41',1,1,1]]); a.steps('Q13','P2-X07.compare','x07.bin.cmp',[['41',0,1,0]]); a.steps('Q13','P2-X07.compare','x07.ai.cmp',[['41',1,0,0]])
    # Q14 COUNT/V08b
    a.fact('Q14','P2-F-COUNT.total',contains=['COUNT(*)=5','COUNT(v)=3','COUNT(DISTINCT v)=2']); a.fact('Q14','P2-F-COUNT.group',contains=['COUNT(*)=2','COUNT(v)=2','COUNT(DISTINCT v)=1'])
    a.fact('Q14','P2-X08.all-null',contains=['全 NULL','COUNT(*)=2','0'])
    d=lk(['--factor','V08b']); cs=json.dumps(d,ensure_ascii=False)
    a.ok('Q14','V08b factor R4#12 COUNT DISTINCT 5',d.get('factor_id')=='V08b' and d.get('factor_count')==1 and '13-VARBINARY#B4' in str(d.get('branch_ids')) and 'varbinary-facts.json' in cs and 'COUNT(DISTINCT a)=5' in cs,f'factor={d.get("factor_id")} branch={d.get("branch_ids")}')
    # Q15 X09
    a.fact('Q15','P2-X09.baseline',contains=['ROW_NUMBER','RANK','rn 1/2/3','rk 1/2/2']); a.fact('Q15','P2-X09.multiset',contains=['{1,2}','{2,2}','{2,4}','{4,4}']); a.fact('Q15','P2-X09.rows-id',contains=['ROWS(val,id)','RANGE(val)'])
    a.steps('Q15','P2-X09.multiset','x09.multiset',[['A',1,'1,2','2,2'],['A',2,'4','4'],['B',2,'2,4','4,4'],['B',None,None,None]])
    # Q16 X10
    a.fact('Q16','P2-X10.projection',contains=['含 NULL','无 NULL','空内层','NOT IN 1']); a.fact('Q16','P2-X10.where-null',contains=['{1,2}','∅','{3,4}']); a.fact('Q16','P2-X10.where-nonnull',contains=['NOT IN {4}']); a.fact('Q16','P2-X10.where-empty',contains=['{1,2,3,4}'])
    a.steps('Q16','P2-X10.projection','x10.proj_null',[[1,1,1,0,1,0],[2,2,1,0,1,0],[3,None,None,None,0,1],[4,3,None,None,0,1]])
    # Q17 ODKU branch + X11
    a.branch('Q17','15.2-INSERT-ON-DUPLICATE-KEY-UPDATE#B3',['1, 11','2, 20','u2'])
    a.fact('Q17','P2-X11.dual-odku',contains=['相同初态','只更新 row1','row2 不变']); a.fact('Q17','P2-X11.replace',contains=['相同初态','删除 row1 与 row2','insert'])
    # Q18 ADD COLUMN
    a.run('Q18','work/evidence/C/alter-table-columns.json',5,0,['ADD COLUMN d']); a.run('Q18','work/evidence/C/alter-table-columns.json',9,1060,['ADD COLUMN d'])
    # Q19 JSON
    a.fact('Q19','P2-F-JSON_EXTRACT.missing-sqlnull'.replace('.missing-sqlnull','.missing-jsonnull-sqlnull'),contains=['JSON null','缺失','SQL NULL'])
    a.fact('Q19','P2-X15.missing-jsonnull',contains=["CAST 文本 'null'",'IS NULL=0','IS NULL=1','JSON_TYPE NULL']); a.fact('Q19','P2-X15.sql-null',contains=['j=NULL','IS NULL=1','JSON_TYPE NULL'])
    a.steps('Q19','P2-X15.missing-jsonnull','x15.read_a',[[1,'1','1','1',0,'INTEGER',0,'INTEGER',0,'INTEGER'],[2,'null','null','null',0,'NULL',0,'NULL',0,'NULL'],[3,None,None,None,1,None,1,None,1,None],[4,'"z"','"z"','"z"',0,'STRING',0,'STRING',0,'STRING'],[5,None,None,None,1,None,1,None,1,None]])
    # Q20 version exclusion
    a.run('Q20','work/evidence/E2/version-misc-extra.json',9,1064,['EXCEPT']); a.run('Q20','work/evidence/E2/version-misc-extra.json',10,1064,['INTERSECT']); a.none('Q20',['EXCEPT'])
    gaps={
      'Q01':'SUBSTR/MID 与 SUBSTRING 同指 P2-F-SUBSTRING；X03 为直接组合入口。','Q02':'X01 存值与单位；未新增类型。','Q03':'省略长度与显式 NULL 两条件。','Q04':'HEX 五类字节输入。','Q05':'R6 13-VARBINARY#B4 旧证据复用。','Q06':'X04 纯基列行为；NEW.g 冲突单列且 behavior=0。','Q07':'13-SET 与 15.7-SET 分义。','Q08':'0 命中。','Q09':'P2-Q09 的 emoji/GBK/1366。','Q10':'X06 六模式读回。','Q11':'X03 直接 SUBSTRING 与 X05 b*2 分列；组合未测。','Q12':'R6 触发器顺序 observed；X04 仅纯基列。','Q13':'X07 三规则大小写/尾空格单变量。','Q14':'V08b 单列 R4#12；COUNT(*)/COUNT(n) 分列。','Q15':'X09 多重集/ROWS(val,id)/RANGE；其他帧未测。','Q16':'X10 内外 NULL/非 NULL/空集。','Q17':'R6 ODKU#B3 与 X11 分列；不外推顺序。','Q18':'R6 首次/重复 ADD COLUMN 与列状态。','Q19':'X15 同路径值/类型/NULL 标志；通配符未测。','Q20':'8.0.22 EXCEPT/INTERSECT 1064；8.0.31+ 版本排除；无正例。'}
    out={'status':'PASS' if not a.errors else 'FAIL','batch':{'B01_cards':27,'B02_cards':14,'B03_cards':b03,'B_content_cards':54,'G1':'done','A03_cards':12,'total_records':68,'types':12,'functions':16,'scenarios':16,'e_reviews':17,'c00_rules':8},'questions':{q:{'assertions':[r for r in a.rows if r['q']==q],'gap':gaps[q]} for q in [f'Q{i:02d}' for i in range(1,21)]},'assertions':a.rows,'assertion_count':len(a.rows),'errors':a.errors,'gaps':gaps}
    (PKG/'output/p2/g2-checks.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'status':out['status'],'assertions':len(a.rows),'errors':a.errors[:5],'error_count':len(a.errors)},ensure_ascii=False))
    if a.errors: raise SystemExit(1)
if __name__=='__main__': main()
