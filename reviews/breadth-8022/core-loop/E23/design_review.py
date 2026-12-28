"""Static structural hints for the reviewer. No client connections."""
from pathlib import Path
import json,re,sys
here=Path(__file__).resolve().parent
root=here.parents[3]
batch=sys.argv[1]
assert re.fullmatch('e23(?:r[0-9]+)?',batch)
p=root/'breadth-work'/batch
assert p==p.resolve()
F,P=json.loads((here/'dispatch.json').read_text())['topic_ids']
issues=[]
def check(value,message):
    if not value:issues.append((key,message))
for b in map(json.loads,(p/'branches.jsonl').read_text().splitlines()):
    key=b['branch_id']
    text=b['next_check']
    scope=b['scope']
    check(not re.search(r'1\s*行\s*×\s*11\s*列',text+scope),'stale 11-column shape')
    check(not re.search(r'lock_wait_timeout\s*=\s*\d',text+scope,re.I),'setting value in summary')
    step_map=next(v['steps'] for v in map(json.loads,(here/'step-map.jsonl').read_text().splitlines()) if v['branch_id']==key)
    restricted=key in [P+'#B5',F+'#B2',F+'#B3']
    for t in step_map:
        n=t['seq']
        path=root/'sprint8022'/t['run']
        assert path.resolve()==path and root/'sprint8022/work/evidence' in path.parents
        v=next(s for s in json.loads(path.read_text())['steps'] if s['seq']==n)
        fragment=re.split(re.escape(t['run']+'#'+str(n))+r'(?!\d)',scope)[-1].split('work/evidence/')[0]
        for w in v['warnings'] or []:check(w[0]+':'+str(w[1]) in fragment,'diagnostic '+str(n))
        if not v['warnings']:check('无诊断' in fragment,'no diagnostic '+str(n))
        if key==F+'#B1' and n==49:
            check('rows=[]' not in fragment and re.search(r'(?<!\d)7(?!\d)',fragment),'aggregate value missing')
        if key==P+'#B6' and n==29:
            check('NULL' in fragment.upper() and ('null, null, null, null' in fragment or 'NULL' in fragment),'preserve SQL NULL in owner columns')
        if restricted:
            tag='无行集' if v['rows'] is None else ('成功零行' if not v['rows'] else str(len(v['rows']))+' 行×'+str(len(v['columns']))+' 列')
            check(tag in fragment,'restricted shape '+str(n)+' '+tag)
    if restricted:
        check('\x60\x60\x60sql' not in text,'restricted')
        continue
    lines=[s.strip() for block in re.findall(r'\x60\x60\x60sql\n(.*?)\x60\x60\x60',text,re.S) for s in block.splitlines() if s.strip() and not s.strip().startswith('--')]
    check(lines and len(lines)%2==0 and all(s=='SHOW WARNINGS;' for s in lines[1::2]),'immediate diagnostics')
    sql=lines[::2]
    check(all(re.match('(?:SELECT |SHOW (?:DATABASES|SCHEMAS|OPEN TABLES))',s) and s.endswith(';') and s.count(';')==1 for s in sql),'read only')
    check(not any(re.search(r'\bmysql\.|\bsys\.|OWNER_THREAD_ID|OWNER_EVENT_ID|\bCALL\b|\bSLEEP\b',s,re.I) for s in sql),'isolation')
    positions=[i for i,s in enumerate(sql) if s.startswith('SHOW ')]
    pre,post=sql[:min(positions)],sql[max(positions)+1:]
    check(any('@@sql_mode' in v and 'VERSION()' in v for v in pre),'version+mode')
    check(any('SCHEMATA' in v and "LIKE 'e23%'" in v for v in pre),'prefix scope')
    check(any('SCHEMATA' in v and 'ORDER BY' in v for v in set(pre)&set(post)),'schema inventory before and after')
    if key.startswith(F):
        check('e23c' not in '\n'.join(x for x in text.splitlines() if x.startswith('-- 独立场景')),'mixed setup')
        check('SHOW SCHEMAS;' in sql and 'SHOW DATABASES;' in sql,'synonym')
        continue
    check(any('information_schema.TABLES' in v and 'ORDER BY' in v for v in set(pre)&set(post)),'table inventory')
    for db in ['e23a','e23b']:
        check(pre.count('SELECT COUNT(*) FROM '+db+'.t;')==1,'warmup '+db)
    if key in [P+'#B1',P+'#B2']:
        check(any(v.startswith('SHOW OPEN TABLES LIKE ') and ' WHERE ' in v and 'WHERE Database' not in v for v in sql),'pure negative')
    if key in [P+'#B3',P+'#B4']:
        check('无并发' not in '\n'.join(x for x in text.splitlines() if x.startswith('-- 独立场景')),'unqualified concurrency')
        check(len(positions)==(7 if key.endswith('B3') else 3),'window samples')
    if key==P+'#B6':
        check('SHOW OPEN TABLES FROM e23b;' in sql or any(v.startswith('SHOW OPEN TABLES WHERE ') and 'e23b' in v for v in sql),'both schemas for handles')
        check(not any(v.startswith('SELECT *') for v in sql),'unbounded projection')
for issue in issues:print(*issue)
print('Screening flags',len(issues),'manual review required')
