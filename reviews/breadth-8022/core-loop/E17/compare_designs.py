"""Compare static claims to local projections. Output only counts and issue labels."""
from pathlib import Path
import json,re,sys
here=Path(__file__).resolve().parent
root=here.parents[3]
name=sys.argv[1]
assert re.fullmatch('e17(r[0-9]+)?',name)
base=root/'breadth-work'/name
def read(path):
    assert path==path.resolve() and base in path.parents
    return path.read_text()
r={s['seq']:s for s in json.loads((root/'sprint8022/work/evidence/R5/show-table-status.json').read_text())['steps']}
assert {x[0] for x in r[49]['rows']}=={x[0] for x in r[48]['rows']}
assert any(x[0]=='v1' and x[1] is None and x[-1]=='VIEW' for x in r[49]['rows'])
assert 'VERSION' in [x[0] for x in r[55]['rows']] and 'VERSION' not in r[49]['columns']
print('PASS R5 #48 and #49 both include v1. #55 includes VERSION, absent in #49 projection. #55 context only.')
flags=[]
def check(ok,msg):
    if not ok: flags.append(msg)
doc=read(base/'README.md')+read(base/'topics/15.7-SHOW-TABLE-STATUS.md')
check(not re.search('视图不在 I_S.TABLES|视图不出现|无 I_S 列|I_S 无对应列',doc),'view and VERSION scope')
for b in map(json.loads,read(base/'branches.jsonl').splitlines()):
    k=b['branch_id'].split('#')[-1]
    if k=='B1':
        for ref in ['R5/show-table-status.json#51','R5/env-baseline.json#21']:
            frag=b['scope'].split(ref)[-1].split('work/evidence/')[0]
            check('rows=[[' not in frag and 'FROM mysql' not in frag,'sensitive system metadata '+ref)
    if k=='B5':continue
    sql=b['next_check'].split(chr(96)*3+'sql')[1].split(chr(96)*3)[0]
    lines=[x.strip().upper() for x in sql.splitlines() if x.strip() and not x.strip().startswith('--')]
    warn='SHOW WARNINGS;'
    repeats=sum(x==y==warn for x,y in zip(lines,lines[1:]))
    missing=sum(x!=warn and (j==len(lines)-1 or lines[j+1]!=warn) for j,x in enumerate(lines))
    print(k,'non-diagnostic lines',len(lines)-lines.count(warn),'adjacent duplicates',repeats,'missing immediate diagnostics',missing)
    check(not repeats and not missing,k+' diagnostics')
    created=[i for i,x in enumerate(lines) if x.startswith('CREATE TABLE ')]
    engines=[i for i,x in enumerate(lines) if 'ENGINE' in x and 'INFORMATION_SCHEMA.TABLES' in x]
    check(created and engines and max(engines)>max(created),k+' engine read after creation')
    if k=='B2':
        check(any("LIKE 'T_1'" in l for l in lines) and any("LIKE 'T"+chr(92)+"_1'" in l for l in lines) or 'TXINNODB' in sql.upper(),'B2 direct wildcard contrast')
    if k=='B3':
        for i,x in enumerate(lines):
            if x.startswith('SET SESSION INFORMATION_SCHEMA_STATS_EXPIRY'):
                check(any('@@' in y and 'INFORMATION_SCHEMA_STATS_EXPIRY' in y for y in [y for y in lines[i+1:] if y!=warn][:1]),'B3 session readback')
for f in flags:print('Inspect',f)
print('Manual review required',len(flags),'flags')
