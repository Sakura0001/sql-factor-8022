import sys,json,csv,collections
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(Path.cwd()))
import lookup
inv=json.loads((D/'inventory.json').read_text())
for q,k,idx in [('SHOW CHARACTER SET','character_sets',[0,2,3]),('SHOW COLLATION','collations',[0,1,2,6])]:
 x=next(s for s in lookup.query(q,proof=True,step_limit=500)['evidence']['steps'] if s['step']['sql']==q)
 old={tuple(r[i] for i in idx) for r in x['step']['rows']}
 new=set(map(tuple,inv[k]))
 print(q,x['run'],x['seq'],len(old),len(new),'symmetric_difference',len(old^new))
with (D/'charset.tsv').open('w') as f:
 w=csv.writer(f,delimiter='\t',lineterminator='\n')
 w.writerow(['charset','default_collation','maxlen','collations','catalog_search_hits'])
 result=collections.Counter()
 for name,c,l in inv['character_sets']:
    hits=lookup.query(name,search=True)['count']
    result[bool(hits)]+=1
    w.writerow([name,c,l,sum(x[1]==name for x in inv['collations']),hits])
 print('name search hits >0',result[True],'zero',result[False])
