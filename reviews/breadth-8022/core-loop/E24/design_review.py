"""Static structural hints for the reviewer. No client connections."""
from pathlib import Path
import json,re,sys
here=Path(__file__).resolve().parent
root=here.parents[3]
batch=sys.argv[1]
assert re.fullmatch('e24(?:r[0-9]+)?',batch)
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
    check('kill_other' not in text+scope,'restricted routine name')
    check(not re.search(r'精确样式',text+scope),'unescaped underscore is a wildcard')
    step_map=next(v['steps'] for v in map(json.loads,(here/'step-map.jsonl').read_text().splitlines()) if v['branch_id']==key)
    restricted=key in [F+'#B5',P+'#B8']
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
    check(all(re.match('(?:SELECT |SHOW (?:SESSION |GLOBAL |LOCAL )?(?:STATUS|VARIABLES))',s) and s.endswith(';') and s.count(';')==1 for s in sql),'read only')
    check(not any(re.search(r'\bmysql\.|\bsys\.|status_by_(?:account|thread)|OWNER_THREAD_ID|OWNER_EVENT_ID|\bCALL\b|\bSLEEP\b',s,re.I) for s in sql),'restricted background only')
    check(not any(re.fullmatch('SHOW (?:SESSION |GLOBAL |LOCAL )?(?:STATUS|VARIABLES);',s,re.I) for s in sql),'unfiltered results')
    check(not any(re.search(r'@@SESSION\.(?:max_connections|innodb_buffer_pool_size)',s,re.I) for s in sql),'unsupported scope as positive')
    def order(lines,tag):
        statements=[v for v in lines if v.startswith(('SHOW ','SELECT ')) and v!='SHOW WARNINGS;']
        pos=[i for i,v in enumerate(statements) if v.startswith('SHOW ')]
        if not pos:check(False,tag+' no SHOW');return
        pre,post=statements[:min(pos)],statements[max(pos)+1:]
        check(any('VERSION()' in v and 'sql_mode' in v for v in pre),tag+' version+mode')
        check(any('VARIABLE_NAME' in v and 'ORDER BY' in v for v in set(pre)&set(post)),tag+' inventory before and after')
    if key==P+'#B4':
        split=next((i for i,v in enumerate(text.splitlines()) if v.startswith('-- c2')),None)
        check(split is not None,'distinct c2')
        if split:
            order(text.splitlines()[:split],'c1')
            order(text.splitlines()[split:],'c2')
    else:order(sql,'main')
    if key==F+'#B4':
        check(all(any(re.search(r"WHERE\s+Variable_name\s*=\s*'"+name+"'",s,re.I) for s in sql) for name in ('Slave_running','Replica_running')),'literal equality controls')
    if key==P+'#B3':
        check(any('@@global.max_connections' in v.lower() and '> 100' in v for v in sql),'numeric precondition')
        check(any('@@session.sql_mode' in v.lower() and 'STRICT' in v for v in sql),'string precondition')
    if key==P+'#B7':
        check('SHOW VARIABLES LIMIT 1;' in sql and 'SELECT @@nosuchvar;' in sql,'negative cases')
for issue in issues:print(*issue)
print('Screening flags',len(issues),'manual review required')
