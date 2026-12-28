"""Read-only checks of SERVER history and candidate examples. No raw literals in output."""
from pathlib import Path
import re,json,sys
from collections import Counter
root=Path(__file__).resolve().parents[4]
name=sys.argv[1]
assert re.fullmatch('e08(?:r[1-9][0-9]*)?',name)
base=root/'breadth-work'/name
sources=Path(__file__).parent
table={b['branch_id']:b for b in map(json.loads,(base/'branches.jsonl').read_text().splitlines())}
data={k:{t['seq']:t for t in json.loads((root/'sprint8022/work/evidence'/k).read_text())['steps']} for k in ('B/create-server.json','B2/admin-objects.json')}
for record in map(json.loads,(sources/'step-map.jsonl').read_text().splitlines()):
    b=table[record['branch_id']]
    for s in record['steps']:
        n=s['seq']
        orig=data[s['run'].split('work/evidence/')[1]][n]
        ref=s['run']+'#'+str(n)
        pos=re.search(re.escape(ref)+r'(?!\d)',b['scope'])
        if not pos or not re.search(r'errno\s*=\s*'+str(orig['errno'])+r'(?!\d)',b['scope'][pos.end():].split('work/evidence/')[0]):
            print('inspect scope',record['branch_id'],n)
a,d=data.values()
assert a[8]['rows'][0][1]==3306 and len(a[31]['rows'])==11
assert a[19]['rows'][0][-1]==a[21]['rows'][0][-1]==64
assert a[34]['rows']==[[0]] and a[36]['rows']==[[10]] and d[16]['rows']==[[1]]
assert d[8]['rows'][0][1]==re.findall(r"HOST\s*'([^']*)'",d[7]['sql'])[1]
for tag,run,seqs in [('B',a,[6,8,10,12,14,30]),('B2',d,[4,6,8,10])]:
    for n in seqs:
        t=run[n]
        keys=re.split(' FROM ',t['sql'],flags=re.I)[0][7:].replace(' ','').split(',')
        print(tag,n,[{k:('omitted' if k.lower()=='password' else int(v) if k.lower()=='port' else 'nonempty' if v else 'empty') for k,v in zip(keys,r) if k.lower()!='server_name'} for r in t['rows']])
for f in sorted((base/'topics').glob('*.md')):
    lines=f.read_text().splitlines()
    on=False
    ddl=[];late=[]
    for i,l in enumerate(lines):
        if l.startswith('```'):
            on=l.strip()=='```sql'
        if not on:continue
        if re.match(r'^(CREATE|ALTER|DROP)\s+SERVER\b',l,re.I):
            ddl.append(i+1)
            if not re.match(r'^\s*SHOW\s+WARNINGS\s*;',lines[i+1],re.I):late.append(i+1)
    print(f.stem,'SERVER operations',len(ddl),'without immediate SHOW WARNINGS (check cleanup and shared templates separately)',len(late),late)
print('Machine entries missing explicit SHOW WARNINGS',sorted(k for k,b in table.items() if 'SHOW WARNINGS' not in b['next_check'].upper()))
