"""Detached checks against a real injected branch and checker failures in a disposable package."""
from pathlib import Path
import json,tempfile,shutil,sys
R=Path(__file__).resolve().parent
sys.path.insert(0,str(Path('tools').resolve()))
from p2_b01_negative import run_checker
lookup={'13-BLOB#7':0,'13-BLOB#B7':1}
fact='P2-T-BLOB.content-length'
out={}
with tempfile.TemporaryDirectory() as tmp:
 s=Path(tmp)/'sprint8022'
 shutil.copytree('.',s)
 f=s/'phase2/records.jsonl'
 raw=f.read_text()
 c=s/'tools/check_links.py'
 for bad in [None,'13-BLOB#7','13-TEXT#B7','13-BLOB#342']:
  rows=list(map(json.loads,raw.splitlines()))
  if bad:
   rr=next(x for x in rows if x['id']=='P2-T-BLOB')
   branches=next(x for x in rr['r6_comparison']['fact_comparison'] if x['fact_id']==fact)['r6_branch_ids']
   branches[branches.index('13-BLOB#B7')]=bad
   f.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows))
  errors=[[fact,bad,'unknown or cross-type branch']] if bad else []
  result=run_checker(s,int(bool(bad)),errors,lookup)
  assert result['ok'],result
  out[bad or 'clean']=result
 # Isolate failure during the negative leg even with syntactically valid output.
 data=json.loads(result['stdout'])
 for mode in ['missing','rc2','unrelated','wrong_fact','malformed','wrong_lookup','unmodified_report']:
  rc=1
  x=dict(data)
  if mode=='rc2':rc=2
  if mode=='unrelated':x['errors']=[[fact,'13-BLOB#7','unknown or cross-type branch']]
  if mode=='wrong_fact':x['errors']=[['P2-T-TEXT.content-length',bad,'unknown or cross-type branch']]
  if mode=='wrong_lookup':x['lookup']={'13-BLOB#7':1,'13-BLOB#B7':1}
  if mode=='unmodified_report':x['errors']=[]
  if mode=='missing':c.rename(c.with_suffix('.disabled'))
  else:
   msg='{' if mode=='malformed' else json.dumps(x)
   c.write_text('print('+repr(msg)+')\nraise SystemExit('+str(rc)+')\n')
  result=run_checker(s,1,errors,lookup)
  assert not result['ok'] and result['reason'],mode
  out[mode]=result
(R/'independent-probe.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
print({k:(v['exit'],v['ok']) for k,v in out.items()})
