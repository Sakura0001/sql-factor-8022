"""Static text diagnostics only. Does not run SQL."""
from pathlib import Path
import sys,re,json
name=sys.argv[1]
assert re.fullmatch('e18(r[0-9]+)?',name)
f=Path(__file__).resolve().parents[4]/'breadth-work'/name/'branches.jsonl'
assert f.resolve()==f
flags=[]
total=0
for b in map(json.loads,f.read_text().splitlines()):
    key=b['branch_id']
    def check(ok,msg):
        if not ok:flags.append((key,msg))
    case=b['next_check'] or ''
    blocks=re.findall(r'\x60{3}sql\s*\n(.*?)\x60{3}',case,re.I|re.S)
    if key.endswith('VIEW#B3'):
        check(not blocks,'restricted history only')
        check(not re.search(r'CALL\s+\w+\.',b['scope']+case,re.I),'remove procedure identifiers')
        continue
    check(len(blocks)==1,'verify design independence')
    sql='\n'.join(blocks)
    def has(q):return bool(re.search(q,sql,re.I))
    lines=[l.strip().upper() for l in sql.splitlines() if l.strip() and not l.strip().startswith('--')]
    check(len(lines)%2==0 and all(l.endswith(';') and (l=='SHOW WARNINGS;')==(j%2==1) for j,l in enumerate(lines)),'immediate diagnostics')
    total+=sum(l!='SHOW WARNINGS;' for l in lines)
    check(not has(r'\b(CREATE|ALTER|DROP)\s+(?:DATABASE|SCHEMA|USER)\b|SET\s+GLOBAL') or not re.search(r'^(?:CREATE|ALTER|DROP)\s+(?:DATABASE|SCHEMA|USER)\b|^SET\s+GLOBAL',sql,re.I|re.M),'scope')
    if 'DATABASE' in key:
        if key.endswith(('B1','B4')):
            check('INFORMATION_SCHEMA.SCHEMATA' in sql.upper().split('SHOW CREATE DATABASE IF NOT EXISTS E18_NOSUCH;')[-1],'recheck missing schema after negative')
        if key.endswith('B3'):check(has('information_schema.SCHEMATA'),'schema visibility precheck')
        continue
    check(has('information_schema.SCHEMATA'),'verify databases before object setup')
    setup=sql.upper().split('CREATE TABLE')[0]
    check('INFORMATION_SCHEMA.TABLES' in setup and any('INFORMATION_SCHEMA.TABLES' in x and 'TABLE_NAME' not in x for x in setup.splitlines()),'whole schema emptiness')
    check(has('INSERT INTO'),'nonempty fixture')
    check(has(r'SELECT\s+.*\s+FROM\s+\w+\.V\w*\s*;'),'positive view read')
    if key.endswith('B1'):
        initial=sql.upper().split('DROP TABLE')[0]
        check('SHOW CREATE VIEW E18DB.V_DEP;' in initial and 'FROM E18DB.V_DEP;' in initial,'before dependency drop')
    if key.endswith('B2'):
        check(has('@@sql_quote_show_create'),'quote precondition')
    if key.endswith('B4'):
        check(has('VIEW_DEFINITION') or '仅' in case.splitlines()[0],'definition comparison scope')
for k,msg in flags:print('Inspect',k,msg)
print('Non-diagnostic lines',total,'screening flags',len(flags),'manual review required')
