import sys, json, csv, zipfile, hashlib, collections, shlex
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(Path.cwd()))
import lookup
stats={}
C=collections.Counter
by={}
cat={}
gaps=[]
metrics=C()
for r in lookup.rows('branches'):
 out=lookup._evidence_lines([dict(id=r['id'])],step_limit=100000)
 seen={(x['branch_id'],x['run'],x['seq']) for x in out['steps']}
 c=cat.setdefault(r['category'],C())
 c['entries']+=1
 c['with_behavior']+=int(any(b['citation']=='behavior' for b in r['branches']))
 for b in r['branches']:
    bid=b['branch_id']
    by[bid]=b
    c[b['citation']]+=1
    allrefs={(bid,e['run'],q) for e in b['evidence'] for q in e['seq']}
    missing=allrefs-seen
    cr=b.get('claim_review') or {}
    criteria={(bid,e['run'],e['seq']) for e in cr.get('criteria_steps',[])} if b['citation']=='behavior' else set()
    metrics['refs']+=len(allrefs)
    metrics['dropped']+=len(missing)
    metrics['affected']+=int(bool(missing))
    metrics['behavior_criteria']+=len(criteria)
    metrics['lost_criteria']+=len(criteria-seen)
    metrics['affected_behavior_criteria']+=int(bool(criteria-seen))
    metrics['all_criteria_lost']+=int(bool(criteria) and not (criteria & seen))
    for k in sorted(missing):
        gaps.append([*k,b['citation'],int(k in criteria)])
stats.update(metrics=metrics,categories=cat)
with (D/'missing.tsv').open('w') as f:
 w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(['branch','run','seq','citation','is_criterion']);w.writerows(gaps)
stats['probes']={}
for bid in ['13-BINARY#B1','13-TINYINT#B3','15.1-CREATE-TABLE#B2','13-DECIMAL#B1']:
 b=by[bid]
 q=lookup.query(branch=bid,proof=True,citation='behavior',step_limit=1000)
 expected={(e['run'],s) for e in b['evidence'] for s in e['seq']}
 actual={(e['run'],e['seq']) for e in q['evidence']['steps']}
 stats['probes'][bid]=dict(expected=len(expected),actual=len(actual),missing=sorted(expected-actual))
stats['scenarios']={}
for r in csv.DictReader(open('output/r3/retrieval-scenarios.tsv'),delimiter='\t'):
 ids=r['branch_ids'].split(';')
 crit={e['run']+'#'+str(e['seq']) for i in ids if i in by and by[i]['citation']=='behavior' for e in by[i]['claim_review']['criteria_steps']}
 refs=set(filter(None,r['evidence_refs'].split(',')))
 stats['scenarios'][r['id']]=dict(lookup=bool(r['lookup_command']),sql_prefix=r['candidate_sql'][:24],n_refs=len(refs),refs_outside_criteria=sorted(refs-crit) if crit else None)
stats['zip']={}
for v in ['r4','r5']:
 zpath=Path('../mysql-8022-sprint8022-'+v+'.zip')
 with zipfile.ZipFile(zpath) as z:
    names=[n for n in z.namelist() if '/work/evidence/' in n and n.endswith('.json')]
    diff=[n for n in names if z.read(n)!=Path(n[n.index('work/evidence/'):]).read_bytes()]
    stats['zip'][v]=dict(sha256=hashlib.sha256(zpath.read_bytes()).hexdigest(),evidence=len(names),changed=diff)
    if v=='r5':
        stats['zip'][v]['different_files']=[n for n in z.namelist() if not n.endswith('/') and (not Path('..',n).is_file() or z.read(n)!=Path('..',n).read_bytes())]
(D/'proof.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2))
print(json.dumps(stats,ensure_ascii=False)[:4300])
