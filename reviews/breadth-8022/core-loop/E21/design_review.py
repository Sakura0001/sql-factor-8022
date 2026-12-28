"""Static structural hints for the reviewer. No client connections."""
from pathlib import Path
import json,re,sys
here=Path(__file__).resolve().parent
root=here.parents[3]
batch=sys.argv[1]
assert re.fullmatch('e21(?:r[0-9]+)?',batch)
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
    check('Routine,sql_mode' not in scope and 'utf8mb4/latin1_swedish_ci?' not in scope,'header or unresolved charset')
    if key in (F+'#B2',P+'#B3'):
        check('\x60\x60\x60sql' not in text,'restricted')
        for name,seqs in [('R4/show-create-routine',[46,55]),('G2/g2-batch3',[61,66])]:
            for n in seqs:
                block=scope.split(name+'.json#'+str(n)+'\x60')[-1].split('work/evidence/')[0]
                check('NULL' in block and re.search(r'1\s*[x×*]\s*6|1\s*行.{0,8}6\s*列',block),'shape/NULL '+name+'#'+str(n))
        continue
    lines=[s.strip() for block in re.findall(r'\x60\x60\x60sql\n(.*?)\x60\x60\x60',text,re.S) for s in block.splitlines() if s.strip() and not s.strip().startswith('--')]
    check(lines and len(lines)%2==0 and all(s=='SHOW WARNINGS;' for s in lines[1::2]),'immediate diagnostics')
    sql=lines[::2]
    check(all(re.match('(?:SELECT |SHOW (?:CREATE (?:FUNCTION|PROCEDURE)|(?:FUNCTION|PROCEDURE) STATUS)|USE e21db;)',s) and s.endswith(';') and s.count(';')==1 for s in sql),'read only')
    check(not any(re.search(r'\bmysql\.|\bsys\.|DEFINER|ROUTINE_DEFINITION|\bCALL\b',s,re.I) for s in sql),'isolation')
    begin=next((i for i,s in enumerate(sql) if s.startswith('SHOW ')),len(sql))
    end=max([i for i,s in enumerate(sql) if s.startswith('SHOW ')]+[-1])
    pre,post=sql[:begin],sql[end+1:]
    check(any('@@sql_mode' in s for s in pre) and any('SCHEMATA' in s for s in pre),'config and schema')
    check(any('sql_quote_show_create' in s.lower() for s in pre),'missing quote setting')
    check(any('information_schema.ROUTINES' in s and 'e21db2' in s and 'ORDER BY' in s for s in set(pre)&set(post)),'same inventory')
    if key in (F+'#B1',P+'#B1'):
        kind,name,other=('FUNCTION','f_min','p_min') if key.startswith(F) else ('PROCEDURE','p_min','f_min')
        prefix='SHOW CREATE '+kind
        lower=prefix+' '+name+';'
        check(any(s==prefix+' '+name.upper()+';' and lower in sql[:i] and lower in sql[i+1:] for i,s in enumerate(sql)),'case order')
        check(all(prefix+' '+k+';' in sql for k in ('e21db.'+name,other,'e21db.nosuch','e21_nosuch.'+name)),'qualification/type/missing')
        check(all(any(s.startswith(prefix+x) for s in sql) for x in (';',' '+name+' ',' e21db.'+name+'.',' LIKE ',' '+name+' WHERE ',' IF NOT EXISTS ')),'six syntax cases')
    if key in (F+'#B3',P+'#B4'):
        check(any(all(t in s for t in ('SPECIFIC_SCHEMA','ROUTINE_TYPE','SPECIFIC_NAME','ORDINAL_POSITION','PARAMETER_MODE','PARAMETER_NAME','DTD_IDENTIFIER','CHARACTER_SET_NAME','COLLATION_NAME','information_schema.PARAMETERS')) for s in sql),'parameters')
        check('ROUTINES 独有 SQL_DATA_ACCESS/SECURITY_TYPE' not in text,'security type is shared')
        if key.startswith(P):
            names={s.rstrip(';').split()[-1].split('.')[-1] for s in sql if s.startswith('SHOW CREATE PROCEDURE ')}
            check({'p_min','p_ch','p_blk','p_par','p_cs','p_sm'}<=names,'definition coverage '+str(len(names))+'/6')
for issue in issues:print(*issue)
print('Screening flags',len(issues),'manual review required')
