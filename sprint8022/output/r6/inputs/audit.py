import pathlib,json,collections,csv,hashlib,sys
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(Path.cwd()))
import lookup
def tab(p):return list(csv.DictReader(open(p),delimiter='\t'))
def readj(p):return json.loads(p.read_text())
ev={str(p):readj(p) for p in Path('work/evidence').rglob('*.json')}
refs={k:{i['seq']:i for i in v['steps']} for k,v in ev.items()}
baseline=[line.split('\t') for line in Path('../reviews/sprint8022-20261216/evidence-sha256.tsv').read_text().splitlines()]
bads=[k for h,k in baseline if hashlib.sha256(Path(k).read_bytes()).hexdigest()!=h]
C=collections.Counter
flags=C();levels=C();report=[]
ids=set()
for r in lookup.rows('branches'):
 for b in r['branches']:
    bid=b['branch_id']
    assert bid not in ids
    ids.add(bid)
    levels[b['citation']]+=1
    if b['citation']!='behavior':continue
    ss=[refs[e['run']][seq] for e in b['evidence'] for seq in e['seq']]
    exp=[s for s in ss if s.get('expect_errno')!=None or s.get('expect_rows')!=None]
    isbad=lambda s:s.get('errno_ok')==False or s.get('rows_ok')==False
    tags={'no_explicit':not exp,'old_failure':any(isbad(s) for s in ss),'no_rows':not any(s.get('expect_rows')!=None for s in ss),'zero_errno_only':bool(exp) and all(s.get('expect_errno')==0 and s.get('expect_rows')==None for s in exp),'no_exact_action_criterion':not any(str(s['sql']).strip().rstrip(';')==b['action'].strip().rstrip(';') for s in exp)}
    labs=[k for k,v in tags.items() if v]
    flags.update(labs)
    if labs:report.append([bid,','.join(labs),b['action'][:170],len(exp),len(ss)])
with (D/'screen.tsv').open('w') as f:
 w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(['branch_id','flags','action_prefix','asserted','cited']);w.writerows(report)
res=dict(entries=len(lookup.rows('catalog')),branches=len(ids),levels=levels,behavior_screen=flags,runs=len(ev),steps=sum(len(v) for v in refs.values()),versions=C(r['server']['version'] for r in ev.values()),sha=C(r['server']['mysqld_sha256'] for r in ev.values()),baseline_changed=bads,triage=len(tab('output/r1/disagreement-triage.tsv')))
res['probes']=[]
for name in ('SHUTDOWN','ALTER TABLE PARTITION','BINARY'):
 for level in ('behavior',None):
    q=lookup.query(name,proof=True,branches=True,citation=level)
    res['probes'].append(dict(name=name,requested=level,count=q['count'],branch_levels=C(b['citation'] for i in q['items'] for b in i.get('detail',{}).get('branches',[])),total_steps=q['evidence']['total_steps']))
(D/'summary.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
print(json.dumps(res,ensure_ascii=False))
