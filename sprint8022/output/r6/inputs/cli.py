import sys, subprocess, json,collections
from pathlib import Path
d=Path(__file__).resolve().parent
def cmd(*args):
 p=subprocess.run([sys.executable,'-B','lookup.py',*args],text=True,capture_output=True,timeout=15)
 j=json.loads(p.stdout)
 return {'args':list(args),'exit':p.returncode,'count':j.get('count',j.get('total_steps',j.get('factor_count'))),'fact_citation':j.get('fact_citation'),'factor_levels':collections.Counter(f['fact_citation'] for f in j.get('factors',[])), 'item_ids':[i['id'] for i in j.get('items',[])],'referenced_by':[b['branch_id'] for b in j.get('referenced_by',[])],'steps':[(s['seq'],s['sql']) for s in j.get('steps',[])]}
out=[cmd(*a) for a in [
['--run','work/evidence/R4/binary/binary-facts.json','--seq','5'],
['--run','work/evidence/A/binary.json','--seq','10'],
['--run','probe-20261216T065558Z-3804bb','--seq','111'],
['--factor','all','--citation','behavior'],['--factor','V02','--citation','behavior'],
['BINARY','--branches','--proof','--limit','1'],['13-BINARY','--branches','--proof','--limit','1'],
['gbk'],['charset:gbk'],['collation:gbk_chinese_ci'],['gbk','--category','字符集'],['gbk_chinese_ci','--category','排序规则'],
['--factor','V08b'],['--factor','B01']]]
(d/'cli.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
for r in out:print(r['args'],r['exit'],r['count'],r['fact_citation'] or r['factor_levels'] or r['item_ids'] or r['referenced_by'])
