"""Static indicators for review, not SQL execution or semantic approval."""
import json,re,sys
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parents[3]
source=(root/sys.argv[1]).resolve()
assert root in source.parents and source.name=='branches.jsonl'
def history(run):
    return {s['seq']:s for s in json.loads((root/'sprint8022/work/evidence'/run).read_text())['steps']}
b=history('B/create-spatial-reference-system.json')
r=history('R2/ddl/create-spatial-reference-system.json')
t=history('B2/admin-objects.json')
assert b[5]['sql'].count('AXIS[')==2 and b[5]['errno']==0
assert 'AXIS[' not in b[34]['sql'] and b[34]['errno']==3517
assert b[32]['errno']==1525 and '\n' in b[32]['sql'].split('DEFINITION')[1]
assert r[6]['sql'].index('NORTH')<r[6]['sql'].index('EAST') and r[6]['errno']==0
assert r[7]['sql'].index('EAST')<r[7]['sql'].index('NORTH') and r[7]['errno']==3716
for i,n in [(17,4096),(18,4097)]:
    val=t[i]['sql'].split("DEFINITION '")[1].split("'")[0]
    assert len(val)==n and len(val.rstrip(' '))==170
    print('B2/admin-objects',i,'input length',len(val),'trailing spaces',n-170,'errno',t[i]['errno'])
rows=list(map(json.loads,source.read_text().splitlines()))
assert len(rows)==11
for row in rows:
    key=row['branch_id']
    s=row['next_check'] or ''
    w=re.findall(r"GEOGCS\[[^']+",s,re.I)
    targets=re.findall(r"(?i)\b(?:CREATE(?: OR REPLACE)?|DROP)\s+SPATIAL REFERENCE SYSTEM\s+(?:IF (?:NOT )?EXISTS\s+)?(-?\d+)",s)
    print(key,'WKT',len(w),'review <2 axes',sum(x.upper().count('AXIS[')<2 for x in w),'outside proposed 200001-200099',sorted({v for v in targets if not 200001<=int(v)<=200099}))
    if key.startswith('15.1-CREATE-') and key.endswith('#B3'):
        print('B3 insert',bool(re.search(r'INSERT INTO',s,re.I)),'axis reversal',bool(re.search(r'EAST\]\s*,\s*AXIS\[[^]]+NORTH',s,re.I)))
    if key.startswith('15.1-CREATE-') and key.endswith('#B5'):
        print('B5 LF in NAME',bool(re.search(r"NAME\s+'[^']*\n",s)))
