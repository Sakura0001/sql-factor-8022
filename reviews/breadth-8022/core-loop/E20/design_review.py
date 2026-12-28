"""Read-only E20 checks against the issued task. SQL is only text."""
from pathlib import Path
import json,re,sys
root=Path(__file__).resolve().parents[4]
batch=sys.argv[1]
assert re.fullmatch('e20(?:r[0-9]+)?',batch)
p=root/'breadth-work'/batch
assert p==p.resolve()
C,L=json.loads((Path(__file__).parent/'dispatch.json').read_text())['topic_ids']
issues=[]
def check(value,message):
    if not value:issues.append((key,message))
for b in map(json.loads,(p/'branches.jsonl').read_text().splitlines()):
    key=b['branch_id']
    text=b['next_check']
    if key==C+'#B3':
        check('\x60\x60\x60sql' not in text,'restricted')
        continue
    lines=[s.strip() for block in re.findall(r'\x60\x60\x60sql\n(.*?)\x60\x60\x60',text,re.S) for s in block.splitlines() if s.strip() and not s.strip().startswith('--')]
    check(lines and len(lines)%2==0 and all(s=='SHOW WARNINGS;' for s in lines[1::2]),'immediate diagnostics')
    sql=lines[::2]
    check(all(re.match('(?:SELECT |SHOW (?:CREATE EVENT|EVENTS)|USE e20db;)',s) and s.endswith(';') and s.count(';')==1 for s in sql),'read only')
    check(not any(re.search(r'\bmysql\.|\bsys\.|DEFINER|EVENT_DEFINITION',s,re.I) for s in sql),'isolation')
    begin=next((i for i,s in enumerate(sql) if s.startswith('SHOW ')),len(sql))
    end=max([i for i,s in enumerate(sql) if s.startswith('SHOW ')]+[-1])
    pre,post=sql[:begin],sql[end+1:]
    check(any('@@event_scheduler' in s for s in pre) and any('SCHEMATA' in s for s in pre),'config and schema')
    def inventory(block):
        return [s for s in block if 'information_schema.EVENTS' in s and 'EVENT_NAME' in s and 'STATUS' in s and 'EVENT_SCHEMA' in s and 'e20db2' in s]
    check(set(inventory(pre)).intersection(inventory(post)),'same two-schema inventory pre/post')
    if key==C+'#B1':
        check(any(s=='SHOW CREATE EVENT E_MIN;' and 'SHOW CREATE EVENT e_min;' in sql[:i] and 'SHOW CREATE EVENT e_min;' in sql[i+1:] for i,s in enumerate(sql)),'e_min / E_MIN / e_min order')
        check('〔创建事件' not in b['scope'].split('show-create-event.json#6')[-1].split('work/evidence/')[0],'SHOW mislabeled as CREATE')
    if key==C+'#B4':
        check(any(all(x in s for x in ('EXECUTE_AT','SQL_MODE','ON_COMPLETION','EVENT_NAME','EVENT_TYPE')) for s in sql),'I_S projection')
        check(all(any(s.endswith('.'+v+';') or s=='SHOW CREATE EVENT '+v+';' for s in sql) for v in ('e_min','e_pres','e_blk','e_cs','e_sm')),'all 5 definitions')
    if key==L+'#B1':
        check(any(s.startswith('SHOW EVENTS FROM e20db LIKE ') for s in sql),'FROM + LIKE')
    if key==L+'#B3':
        check(not any(s.startswith('USE') for s in sql) and 'SELECT DATABASE();' in pre and 'SELECT DATABASE();' in post,'no default database')
    if key==L+'#B4':
        check(any('LAST_EXECUTED' in s and 'EXECUTE_AT' in s for s in sql),'execution time')
for issue in issues:print(*issue)
print('Screening flags',len(issues),'manual review required')
