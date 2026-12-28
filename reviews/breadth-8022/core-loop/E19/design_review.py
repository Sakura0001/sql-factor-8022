"""Review only plain text. Checks are leads, not a SQL parser."""
from pathlib import Path
import re,json,sys
name=sys.argv[1]
assert re.fullmatch('e19(r[0-9]+)?',name)
p=Path(__file__).resolve().parents[4]/'breadth-work'/name/'branches.jsonl'
assert p.resolve()==p
flags=[]
for b in map(json.loads,p.read_text().splitlines()):
    k=b['branch_id']
    def test(v,why):
        if not v:flags.append((k,why))
    design=b['next_check'] or ''
    blocks=re.findall(r'\x60{3}sql\s*\n(.*?)\x60{3}',design,re.I|re.S)
    if k.endswith(('TRIGGER#B4','TRIGGERS#B7','TRIGGERS#B8')):
        test(not blocks,'restricted branch')
        continue
    test(len(blocks)==1,'check block boundaries')
    sql='\n'.join(blocks)
    lines=[x.strip().upper() for x in sql.splitlines() if x.strip() and not x.strip().startswith('--')]
    test(len(lines)%2==0 and all(l.endswith(';') and (l=='SHOW WARNINGS;')==(j%2==1) for j,l in enumerate(lines)),'one immediate diagnostic per statement')
    test(not re.search(r'^--.*\nSHOW WARNINGS;',sql,re.M),'orphan diagnostic for comment')
    test(any('SELECT ' in x and 'ENGINE' in x and 'INFORMATION_SCHEMA.TABLES' in x for x in lines),'actual engine read')
    test(any('INFORMATION_SCHEMA.SCHEMATA' in x and 'E19DB2' in x for x in lines),'verify both schemas')
    test(not re.search(r'(?im)^SET (?:GLOBAL|PERSIST)|^CREATE USER|^GRANT ',sql),'scope')
    if k.endswith('TRIGGER#B2'):
        for clause in ['FOLLOWS','PRECEDES']:
            test('FOR EACH ROW '+clause in sql.upper(),clause+' before trigger body')
        test('301' not in design,'commutative order test')
    if k.endswith(('TRIGGER#B3','TRIGGER#B5','TRIGGERS#B4')):
        test(not (re.search(r'id INT PRIMARY KEY,',sql,re.I) and re.search(r'INSERT INTO \w+\.\w+\(a\)',sql,re.I)),'missing primary key on insert')
    if k.endswith('TRIGGERS#B1'):
        test(any(l.startswith('UPDATE ') for l in lines),'must fire AFTER UPDATE')
    if k.endswith('TRIGGERS#B3'):
        test(not re.search(r"Timing\x60?\s*=\s*'AFTER'\s*1",design),'check both AFTER triggers')
    if k.endswith('TRIGGERS#B5'):
        test(lines.count('SELECT DATABASE();')>=3,'default schema on each connection')
for k,msg in flags:print('Inspect',k,msg)
print('Screening flags',len(flags),'manual review required')
