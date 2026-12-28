"""Static screening for E17 examples. No SQL execution or imports from candidate."""
from pathlib import Path
import re,sys,json
root=Path(__file__).resolve().parents[4]
batch=sys.argv[1]
assert re.fullmatch(r'e17(?:r[0-9]+)?',batch)
p=root/'breadth-work'/batch/'branches.jsonl'
assert p.resolve()==p
flags=[]
for b in map(json.loads,p.read_text().splitlines()):
    key=b['branch_id']
    s=b['next_check'] or ''
    def check(ok,msg):
        if not ok:flags.append((key,msg))
    blocks=re.findall(r'\x60{3}sql\s*\n(.*?)\x60{3}',s,re.I|re.S)
    if key.endswith('#B5'):
        check(not blocks,'sensitive branch must remain a gap')
        continue
    check(len(blocks)==1,'verify design independence')
    text='\n'.join(blocks)
    def has(q):return re.search(q,text,re.I) is not None
    lines=[l.strip() for l in text.splitlines() if l.strip() and not l.strip().startswith('--')]
    check(all(l.endswith(';') and (l.upper()=='SHOW WARNINGS;')==(i%2==1) for i,l in enumerate(lines)) and len(lines)%2==0,'one immediate diagnostic per statement')
    for q in (r'\bUSE\s+',r'DATABASE\(\)',r'information_schema\.SCHEMATA',r'information_schema\.TABLES',r'SHOW TABLE STATUS',r'CREATE TABLE',r'DROP TABLE',r'SELECT.*ENGINE'):
        check(has(q),'missing '+q)
    check(not has(r'\b(SET\s+(?:GLOBAL|PERSIST)|GRANT|REVOKE|CREATE\s+USER|DROP\s+DATABASE)\b'),'scope')
    if key.endswith('#B1'):
        for q in ('CREATE TEMPORARY TABLE','DROP TEMPORARY TABLE','CREATE VIEW','DROP VIEW',r'information_schema\.PARTITIONS','SHOW TABLE STATUS IN '):
            check(has(q),'inspect '+q)
    if key.endswith('#B2'):
        check(has(r'WHERE\s+Rows\s*>') and has(r'WHERE\s+\x60Rows\x60\s*>'),'Rows quote contrast')
        check(has('LIKE') and has('ORDER BY') and has('LIMIT'),'pattern or negative examples')
    if key.endswith(('#B3','#B4')):
        check(has(r'COUNT\s*\(') and has(r'MAX\s*\('),'independent row checks')
        if has(r'SET\s+SESSION\s+information_schema_stats_expiry'):
            check(len(re.findall('information_schema_stats_expiry',text,re.I))>=4,'inspect restoration')
for k,why in flags:print('Inspect',k,why)
print('Screening only, manual review required',len(flags),'flags')
