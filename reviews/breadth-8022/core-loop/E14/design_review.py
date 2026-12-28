"""Read static XA design snippets. This never connects or executes SQL."""
import re,sys,json
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parents[3]
batch=sys.argv[1]
assert re.fullmatch('e14(r[0-9]+)?',batch)
base=root/'breadth-work'/batch
assert base.resolve()==base
def raw(name):
    return {x['seq']:x for x in json.loads((root/'sprint8022/work/evidence/F1'/(name+'.json')).read_text())['steps']}
x=raw('xa-basic')
assert [x[i]['errno'] for i in (44,45,46,47,50,52,53,54)]==[1399,1399,1397,1397,1399,0,1399,0]
assert x[53]['sql']=="XA COMMIT 'x6'"
x=raw('xa-hex-xid')
assert x[13]['errno']==1399 and x[15]['rows']==[[1,1,0,'0x00'],[1,3,0,'0x0078FF']]
assert x[9]['rows']==[[1,3,0,'0x0078FF']]
print('Confirmed source context: xa-basic 44-47,50,52-54 and xa-hex-xid 9,13,15. No new branch bindings.')
issues=[]
def flag(k,why):issues.append((k,why))
for b in map(json.loads,(base/'branches.jsonl').read_text().splitlines()):
    k=b['branch_id']
    s=b['next_check']
    if not ('```sql' in s):continue
    sql='\n'.join(re.findall(r'```sql\s*([\s\S]*?)```',s,re.I))
    if k.endswith('COMMIT#B1') and re.search(r'SELECT a FROM .*e14_c1 ORDER BY',sql,re.I) and '只剩 5' in s:flag(k,'unfiltered ORDER BY reads keys 1,2,5')
    if k.endswith('COMMIT#B2') and sql.count('XA RECOVER;')<2:flag(k,'missing post-rollback RECOVER')
    if k.endswith('COMMIT#B3'):
        if re.search(r'END 后 COMMIT 0|END/COMMIT 0',s):flag(k,'incorrect success after END with plain COMMIT')
        if 'END/PREPARE' in s and 'XA PREPARE' not in sql:flag(k,'no PREPARE counterpart')
    if k.endswith('ROLLBACK#B4'):
        seq=sql.split("XA PREPARE X'0078FF';")[-1].split("XA ROLLBACK X'0078FF';")[0]
        if not re.search('XA RECOVER CONVERT XID;.*XA RECOVER;',seq,re.S):flag(k,'check CONVERT before raw read for binary XID')
    if not re.search('information_schema[.]TABLES',sql.split('CREATE TABLE')[0],re.I):flag(k,'review preflight before CREATE')
for k,w in issues:print('Inspect',k,w)
print(len(issues),'manual checks; no automatic semantic acceptance')
