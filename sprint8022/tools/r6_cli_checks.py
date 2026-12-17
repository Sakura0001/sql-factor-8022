"""R6 CLI checks: per-step run refs, factor filters, exact-name priority and charset IDs/categories."""
import json,subprocess,sys
from pathlib import Path
B=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B))
import lookup
def need(x,why):
    if not x: raise SystemExit('FAIL: '+why)
def cli(*args):
    p=subprocess.run([sys.executable,'-B','lookup.py',*args],cwd=B,capture_output=True,text=True,timeout=120)
    need(p.returncode==0,'exit '+str(p.returncode)+' '+' '.join(args)+' '+p.stderr[-200:])
    return json.loads(p.stdout)
def main():
    # per-step run reverse
    q=cli('--run','work/evidence/A/binary.json','--seq','10')
    need([b['branch_id'] for b in q['referenced_by']]==['13-BINARY#B1','13-BINARY#B2'],'A/binary#10 refs')
    need(q['referenced_by_by_seq']['10']==['13-BINARY#B1','13-BINARY#B2'],'A/binary#10 by seq')
    q=cli('--run','work/evidence/R4/binary/binary-facts.json','--seq','5')
    need(q['referenced_by']==[] and q['referenced_by_by_seq']['5']==[],'R4#5 branch refs')
    need(any(x['factor_id']=='B01' and x['role']=='criterion' for x in q['factor_refs']),'R4#5 B01 factor ref')
    q=cli('--run','probe-20261216T065558Z-3804bb','--seq','111')
    need(q['referenced_by']==[],'run_id seq111 refs')
    # paging/empty/filter CLI
    q=cli('--run','work/evidence/A/binary.json','--seq','9,10,12-14','--step-limit','3')
    need([s['seq'] for s in q['steps']]==[9,10,12] and q['next']==3,'seq list page')
    q=cli('--run','work/evidence/A/binary.json','--seq','999999')
    need(q['total_steps']==0 and q['steps']==[] and q['referenced_by']==[] and q['factor_refs']==[],'empty seq')
    q=cli('--run','work/evidence/A/binary.json','--seq','10','--citation','behavior')
    need([b['branch_id'] for b in q['referenced_by']]==['13-BINARY#B1'],'citation run filter')
    # factor filters
    q=cli('--factor','all','--citation','behavior')
    need(q['factor_count']==22 and len(q['factors'])==22 and all(f['fact_citation']=='behavior' for f in q['factors']),'factor behavior')
    q=cli('--factor','all','--citation','observed')
    need(q['factor_count']==19 and all(f['fact_citation']=='observed' for f in q['factors']),'factor observed')
    q=cli('--factor','all','--citation','candidate')
    need(q['factor_count']==0 and q['factors']==[],'factor other')
    q=cli('--factor','V02','--citation','behavior')
    need(q['factor_count']==0 and q['factors']==[] and q.get('error'),'factor V02 mismatch')
    q=cli('--factor','V02','--citation','observed')
    need(q['factor_count']==1 and q['fact_citation']=='observed','factor V02 observed')
    q=cli('--factor','all','--proof')
    need(q['factor_count']==41 and all('observation_steps' in f for f in q['factors']),'factor all proof')
    q=cli('--factor','all','--citation','behavior','--proof')
    need(q['factor_count']==22 and all(f['fact_citation']=='behavior' and 'observation_steps' in f for f in q['factors']),'factor behavior proof')
    q=cli('--factor','all','--branch','13-BINARY#B1')
    need('error' in q and 'unsupported' in q,'factor unsupported option')
    # BINARY exact-name priority
    q=cli('BINARY','--branches','--proof','--limit','1')
    need(q['count']==3 and q['items'][0]['id']=='13-BINARY','BINARY first item')
    need(q['items'][0].get('detail') and q['items'][0]['detail']['id']=='13-BINARY','BINARY detail')
    qa=cli('BINARY','--branches','--proof','--limit','10')
    need(qa['count']==3 and {i['id'] for i in qa['items']}=={'13-BINARY','charset:binary','collation:binary'},'BINARY synthetic retained')
    need(next(i for i in qa['items'] if i['id']=='charset:binary')['kind']=='charset' and next(i for i in qa['items'] if i['id']=='collation:binary')['kind']=='collation','BINARY kinds')
    # IDs and categories
    q=cli('charset:gbk'); need(q['count']==1 and q['items'][0]['id']=='charset:gbk','charset id')
    q=cli('collation:gbk_chinese_ci'); need(q['count']==1 and q['items'][0]['id']=='collation:gbk_chinese_ci','collation id')
    q=cli('gbk','--category','字符集'); need(q['count']==1 and q['items'][0]['id']=='charset:gbk','charset category')
    q=cli('gbk_chinese_ci','--category','排序规则'); need(q['count']==1 and q['items'][0]['id']=='collation:gbk_chinese_ci','collation category')
    q=cli('charset:gbk','--category','排序规则'); need(q['count']==0,'charset id wrong category')
    q=cli('--category','字符集','--limit','100'); need(q['count']==41 and len(q['items'])==41,'charset category list')
    q=cli('--category','排序规则','--limit','100'); need(q['count']==272 and len(q['items'])==100,'collation category list')
    q=cli('zzz_no_such_charset'); need(q['count']==0,'unknown charset')
    q=cli('collation:zzz_no_such_collation'); need(q['count']==0,'unknown collation id')
    # all names and IDs map to the same record
    inv=json.loads((B/'output/r5/charset-collation-inventory.json').read_text())
    for c in inv['charsets']:
        a=cli(c['name'],'--category','字符集'); b=cli('charset:'+c['name'],'--category','字符集')
        need(a['count']>=1 and b['count']==1 and a['items'][0]['id']=='charset:'+c['name'] and b['items'][0]['charset']==a['items'][0]['charset'],'charset record '+c['name'])
    for c in inv['collations']:
        a=cli(c['name'],'--category','排序规则'); b=cli('collation:'+c['name'],'--category','排序规则')
        need(a['count']>=1 and b['count']==1 and a['items'][0]['id']=='collation:'+c['name'] and b['items'][0]['collation']==a['items'][0]['collation'],'collation record '+c['name'])
    print('PASS: R6 CLI run refs, factor filters, exact-name priority, 41 charset + 272 collation name/ID/category records')
if __name__=='__main__': main()
