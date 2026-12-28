"""Static structural hints for the reviewer. No client connections."""
from pathlib import Path
import json,re,sys
here=Path(__file__).resolve().parent
root=here.parents[3]
batch=sys.argv[1]
assert re.fullmatch('e22(?:r[0-9]+)?',batch)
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
    check('6 列投影' not in text+scope,'extra #34 is 6 rows x 11 columns')
    step_map=next(v['steps'] for v in map(json.loads,(here/'step-map.jsonl').read_text().splitlines()) if v['branch_id']==key)
    restricted=key in [F+'#B5',P+'#B3',P+'#B4']
    for t in step_map:
        n=t['seq']
        path=root/'sprint8022'/t['run']
        assert path.resolve()==path and root/'sprint8022/work/evidence' in path.parents
        v=next(s for s in json.loads(path.read_text())['steps'] if s['seq']==n)
        fragment=re.split(re.escape(t['run']+'#'+str(n))+r'(?!\d)',scope)[-1].split('work/evidence/')[0]
        for w in v['warnings'] or []:check(w[0]+':'+str(w[1]) in fragment,'diagnostic '+str(n))
        if not v['warnings']:check('无诊断' in fragment,'no diagnostic '+str(n))
        if restricted:
            tag='无行集' if v['rows'] is None else ('成功零行' if not v['rows'] else str(len(v['rows']))+' 行×'+str(len(v['columns']))+' 列')
            check(tag in fragment,'restricted shape '+str(n)+' '+tag)
    if restricted:
        check('\x60\x60\x60sql' not in text,'restricted')
        continue
    lines=[s.strip() for block in re.findall(r'\x60\x60\x60sql\n(.*?)\x60\x60\x60',text,re.S) for s in block.splitlines() if s.strip() and not s.strip().startswith('--')]
    check(lines and len(lines)%2==0 and all(s=='SHOW WARNINGS;' for s in lines[1::2]),'immediate diagnostics')
    sql=lines[::2]
    check(all(re.match('(?:SELECT |SHOW (?:FUNCTION|PROCEDURE) STATUS|USE e22db2?;)',s) and s.endswith(';') and s.count(';')==1 for s in sql),'read only')
    check(not any(re.search(r'\bmysql\.|\bsys\.|\bDEFINER\b|ROUTINE_DEFINITION|\bCALL\b',s,re.I) for s in sql),'isolation')
    pre=sql[:next(i for i,s in enumerate(sql) if s.startswith('SHOW '))]
    post=sql[max(i for i,s in enumerate(sql) if s.startswith('SHOW '))+1:]
    check(any('sql_mode' in s.lower() for s in pre) and any('SCHEMATA' in s for s in pre),'config and schema')
    check(any('time_zone' in s.lower() for s in pre),'time zone')
    common=[s for s in set(pre)&set(post) if 'information_schema.ROUTINES' in s and 'e22db2' in s and 'ORDER BY' in s]
    check(common,'same inventory')
    if key in (F+'#B1',P+'#B1'):
        prefix='SHOW '+('FUNCTION' if key.startswith(F) else 'PROCEDURE')+' STATUS '
        for clause in ('FROM ','IN ','ORDER BY ','LIMIT '):
            check(any(s.startswith(prefix+clause) for s in sql),'missing '+clause)
    if key in (F+'#B4',P+'#B2'):
        check(any('ROUTINE_COMMENT' in s.upper() and 'LENGTH(' in s.upper() for s in sql),'comment indicator')
        check(any("Name='"+('f' if key.startswith(F) else 'p')+"_del'" in s and 'Db=' in s for s in sql),'literal absence')
for issue in issues:print(*issue)
print('Screening flags',len(issues),'manual review required')
