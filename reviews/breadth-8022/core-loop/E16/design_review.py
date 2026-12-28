"""Offline screening of SHOW designs. Flags require manual review."""
import json,re,sys
from pathlib import Path
from collections import Counter
here=Path(__file__).resolve().parent
root=here.parents[3]
batch=sys.argv[1]
assert re.fullmatch('e16(r[0-9]+)?',batch)
base=root/'breadth-work'/batch
assert base.resolve()==base and not (base/'branches.jsonl').is_symlink()
def history(run):
    return {t['seq']:t for t in json.loads((root/'sprint8022/work/evidence'/run).read_text())['steps']}
t=history('R4/show-columns.json')[40]
assert dict(zip(t['columns'],t['rows'][0]))=={'Field':'q','Type':'int','Null':'YES','Key':'','Default':None,'Extra':'NULL'}
print('R4/show-columns #40: Null=YES, Default=SQL NULL, Extra=text NULL.')
flags=Counter()
designs=0
for b in map(json.loads,(base/'branches.jsonl').read_text().splitlines()):
    k=b['branch_id']
    n=b['next_check'] or ''
    parts=re.findall(r'```sql\s*([\s\S]*?)```',n,re.I)
    if k.endswith('COLUMNS#B5'):
        if parts:flags[k,'sensitive boundary']+=1
        continue
    if not parts:flags[k,'missing SQL']+=1;continue
    designs+=1
    code='\n'.join(l.strip() for s in parts for l in s.splitlines() if not l.strip().startswith('--'))
    lines=[s.strip() for s in code.split(';') if s.strip()]
    if any(s=='SHOW WARNINGS' and i and lines[i-1]==s for i,s in enumerate(lines)):
        flags[k,'repeated diagnostics']+=1
    for i,s in enumerate(lines):
        if s.startswith(('SHOW ', 'CREATE ', 'DROP ')) and s!='SHOW WARNINGS' and lines[i+1:i+2]!=['SHOW WARNINGS']:
            flags[k,'confirm diagnostics']+=1
    if 'TABLES#' in k:
        if k.endswith('#B6'):
            if 'SELECT DATABASE()' not in code:flags[k,'no default check']+=1
        elif any(re.match(r'^SHOW (?:EXTENDED )?(?:FULL )?TABLES(?! FROM | IN )(?:$| LIKE | WHERE )',l) for l in lines):
            if not any(l.startswith('USE ') for l in lines):flags[k,'implicit default schema']+=1
    if 'Null 列显示字符串 NULL' in n:flags[k,'Null vs Extra']+=1
    if 'TEMPORARY TABLE' in code and 'DROP TEMPORARY TABLE' not in code:flags[k,'temp cleanup']+=1
    if 'CREATE VIEW' in code and 'DROP VIEW' not in code:flags[k,'view cleanup']+=1
    if re.search(r'CREATE\s+USER|GRANT\s+EXECUTE|DEFINER\s*=|IDENTIFIED\s+BY',code,re.I):flags[k,'sensitive SQL']+=1
for (k,kind),v in flags.items():print('Inspect',k,kind,v)
print(designs,'designs,',sum(flags.values()),'screening flags; no automatic semantic acceptance.')
