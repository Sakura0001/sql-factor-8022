"""Use python3 -B /absolute/path/check_links.py from an extracted sprint8022. Read only."""
import json,sys,subprocess,collections
from pathlib import Path
def load(path):return [json.loads(s) for s in Path(path).read_text().splitlines() if s.strip()]
def check(rows,branches):
 errors=[]
 counts=collections.Counter()
 by_branch={b['branch_id']:r['id'] for r in branches for b in r['branches']}
 seen=set()
 for r in rows:
  rid=r['id']
  if rid.startswith('P2-E-'):
   counts['reviews']+=1
   for f in r['findings']:
    counts['findings']+=1
    counts[f['verdict']]+=1
   continue
  if rid not in {'P2-T-'+n for n in 'INT DECIMAL DATE DATETIME TIMESTAMP CHAR BLOB TEXT JSON'.split()}:continue
  counts['types']+=1
  cmps=r['r6_comparison']['fact_comparison']
  fm={f['fact_id']:f for f in r['facts']}
  if collections.Counter(c['fact_id'] for c in cmps)!=collections.Counter(fm.keys()):
   errors.append([rid,'fact set or duplicate'])
  for c in cmps:
   key=c['fact_id'];counts['comparisons']+=1
   f=fm.get(key)
   if not f or c['claim_id'] not in [e.get('claim_id') for e in f['evidence']] or c['deep_conditions']!=f['conditions']:
    errors.append([key,'claim or conditions'])
   for b in c['r6_branch_ids']:
    counts['refs']+=1
    seen.add(b)
    if by_branch.get(b) not in r['r6_entry_ids'] or b not in r['r6_branch_ids'] or b not in {j['branch_id'] for j in r['r6_comparison']['branches']}:
     errors.append([key,b,'unknown or cross-type branch'])
 counts['unique_refs']=len(seen)
 return counts,errors
if __name__=='__main__':
 rows=load('phase2/records.jsonl')
 counts,errors=check(rows,load('output/branches.jsonl'))
 probes={}
 for b in ('13-BLOB#7','13-BLOB#B7'):
  cmd=[sys.executable,'-B','lookup.py','--branch',b,'--proof']
  res=json.loads(subprocess.check_output(cmd,timeout=40))
  probes[b]=res['count']
 if probes!={'13-BLOB#7':0,'13-BLOB#B7':1}:errors.append(['branch probe mismatch',probes])
 print(json.dumps(dict(counts=counts,errors=errors,lookup=probes),ensure_ascii=False,indent=2))
 sys.exit(bool(errors))
