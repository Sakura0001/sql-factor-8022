"""Read historical data and candidate strings without executing any candidate code."""
from pathlib import Path
import json,re,sys
here=Path(__file__).resolve().parent
root=here.parents[3]
batch=sys.argv[1]
assert re.fullmatch('e15(r[0-9]+)?',batch)
base=root/'breadth-work'/batch
assert base.resolve()==base
def read(name):
    p=root/'sprint8022/work/evidence'/name
    return {x['seq']:x for x in json.loads(p.read_text())['steps']}
x=read('R4/charset-collation.json')
y=read('R4/charset-collation-supp.json')
z=read('R4/charset-collation-is.json')
c=read('G1/set_show.json')
assert x[16]['rows']==[[41]] and y[29]['rows']==[[0]]
assert len(x[33]['rows'])==41 and all(t[0].endswith('_bin') for t in x[33]['rows'])
assert len(x[21]['rows'])==75 and z[8]['rows']==[[75]]
assert z[6]['rows']==[[49]] and len(z[7]['rows'])==49
assert y[27]['errno']==y[28]['errno']==1054
assert c[27]['rows']==c[29]['rows'] and c[27]['rows'][0][0]=='utf8mb4'
print('Confirmed historical differences: supp #29=0, base #16=41, #33=41, #21=75, is #6=49, supp #27/28=1054, G1 #27=#29.')
flags=[]
def flag(k,reason):flags.append((k,reason))
home=(base/'README.md').read_text()
if 'Charser' in home or '#21/#33' in home or '计数 41，R4 #16、supp #29' in home:flag('README','column name or incorrect reference')
for b in map(json.loads,(base/'branches.jsonl').read_text().splitlines()):
    k=b['branch_id']
    text=b['next_check'] or ''
    if '#B5' in k:continue
    page=(base/'topics'/(k.split('#')[0]+'.md')).read_text()
    sql='\n'.join(re.findall(r'```sql\s*([\s\S]*?)```',text,re.I))
    lines=[l.strip() for l in sql.splitlines() if l.strip() and not l.strip().startswith('--')]
    for i,line in enumerate(lines):
        if re.search(r'WHERE\s+CHARSET_NAME\s*=',line,re.I):
            if k.endswith('COLLATION#B2'):flag(k,'wrong column for positive count')
            if lines[i+1:i+2]!=['SHOW WARNINGS;']:flag(k,'no immediate diagnostics after wrong column')
    if k.endswith('COLLATION#B2') and not re.search(r"WHERE Collation LIKE 'utf8mb4_0900_ai_ci '",sql,re.I):flag(k,'is #14 not covered by identical predicate')
    if k.endswith('SET-CHARACTER-SET#B2') and '先置非默认前值（SET CHARACTER SET utf8mb4）' in text:flag(k,'precondition may match DEFAULT')
    if k.endswith('SET-CHARACTER-SET#B4') and 'c2 SET NAMES latin1' in text and 'SET NAMES latin1;' not in lines:flag(k,'comment and c2 cleanup differ')
    if k.endswith('COLLATION#B1') and 'NO_BACKSLASH_ESCAPES' not in page+home:flag(k,'review escaping mode')
    if k.endswith('#B4') and 'SHOW-' in k:
        table='COLLATIONS' if 'COLLATION' in k else 'CHARACTER_SETS'
        if not any(re.search('FROM information_schema[.]'+table+'( ORDER BY [^;]+)?;',line,re.I) and 'COUNT(' not in line.upper() and line.upper().startswith('SELECT ') for line in lines):
            flag(k,'review complete I_S projection')
for k,reason in flags:print('Inspect',k,reason)
print(len(flags),'flags, manual review required')
