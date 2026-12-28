"""Read SQL examples as text only. Flag mismatches for the human semantic review."""
from pathlib import Path
import json,re,sys
root=Path(__file__).resolve().parents[4]
batch=sys.argv[1]
assert batch in ('e16','e16r1')
src=root/'breadth-work'/batch/'branches.jsonl'
assert src.resolve()==src
flags=[]
for b in map(json.loads,src.read_text().splitlines()):
    k=b['branch_id']
    if k.endswith('COLUMNS#B5'):continue
    s=b.get('next_check') or ''
    parts=re.findall(r'```sql\s*([\s\S]*?)```',s,re.I)
    assert parts,k
    lines=[l.strip() for part in parts for l in part.splitlines() if l.strip() and not l.strip().startswith('--')]
    text='\n'.join(lines)
    def check(ok,msg):
        if not ok:flags.append((k,msg))
    def has(pattern):return re.search(pattern,text,re.I) is not None
    if k.endswith(('TABLES#B1','TABLES#B2','TABLES#B3','TABLES#B5','TABLES#B7','COLUMNS#B1')):
        check(has(r'\bUSE\s+`?e16db`?\s*;') and has(r'SELECT\s+DATABASE\(\)'), 'verify default schema before unqualified reads')
    if k.endswith('TABLES#B3'):
        check(not re.search(r'1\s*=\s*1\s*1\s*行',s), 'two visible objects expected for true predicate')
    if k.endswith('TABLES#B4'):
        check(has(r'SHOW (?:FULL )?TABLES IN '),'check IN against FROM')
    if k.endswith('TABLES#B6'):
        check(len(re.findall(r'SELECT\s+DATABASE\(\)',text,re.I))>=2,'verify DATABASE() before and after unselected connection')
    if k.endswith(('COLUMNS#B2','COLUMNS#B4')):
        check(has(r'SELECT[^;]*\bENGINE\b[^;]*FROM\s+information_schema\.TABLES'),'check actual engine')
    if k.endswith('COLUMNS#B4'):
        check(not has(r'FROM\s+e16db\.nosuchtbl\s+FROM\s+nosuchdb'),'mixed missing schema/table')
    check(not any(re.search(r';\s*SHOW WARNINGS;',line,re.I) for line in lines),'diagnostics sharing target line')
for k,why in flags:print('Inspect',k,why)
print('Text screening flags',len(flags),'manual review required')
