"""Read-only offline acceptance checks on the generated files."""
from pathlib import Path
import sys,json,csv,collections,hashlib,re
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from lookup import base,query,rows
def need(x,why):
    if not x:raise ValueError(why)
info=json.loads((base/'output/stats.json').read_text())
cards=rows('catalog')
jobs=rows('jobs')
need(len(cards)==len(jobs)==info['items']==len(set(t['output'] for t in jobs)),'jobs')
need(all((base/j['output']).is_file() for j in jobs),'missing work files for jobs')
need(all(j.get('state') in ('含可引用行为','待核','仅执行观察','仅文档候选') for j in jobs),'job state')
need(len(set(info['run_ids']))==2,'independent runs')
samples=[json.loads((base/'samples'/i/'steps.json').read_text()) for i in info['run_ids']]
need(samples[0]['steps']==samples[1]['steps'],'steps')
need(sum(1 for s in samples[0]['steps'] if s['expected_rows'] is not None)==info['row_assertions'],'assertions')
need(not info['help_unmatched'],'help')
for r,j in zip(cards,jobs):
    need(j['lookup']==r['id'] and query(r['id'])['items']==[r],r['id'])
    need(r['version']=='8.0.22' and r['variant_status']=='candidate' and len(r['axes'])>=2 and len(r['variants'])>=2,r['id'])
    need(all(u.startswith('https://dev.mysql.com/doc/refman/8.0/en/') for u in r['sources']),r['id'])
    for i in r['sample_seq']:
        s=samples[-1]['steps'][i-1]
        need(s['topic']==('type:' if r['category']=='数据类型' else '')+r['name'],r['name'])
    for k,ids in r['alias_seq'].items():
        for i in ids:
            need(samples[-1]['steps'][i-1]['topic'].replace('alias:','').replace('(2)','')==k,k)
need(query('SET')['count']==2 and query('SET','数据类型')['count']==1,'collision')
need(query('CREATE FUNCTION')['count']==query('DROP FUNCTION')['count']==2,'function')
need(query('EXCEPT',proof=True)['sample_steps'][0]['errno']==1064,'version')
need(query('INTEGER')['items'][0]['name']=='INT','alias')
need(query('DOES NOT EXIST')['count']==0,'negative')
need(query('WITH')['items'][0]['name']=='WITH','with')
need(sum(info['counts'].values())==info['items'],'totals')
need(sum(1 for r in cards if r['category']=='数据类型' and r['sample_seq'])==37,'types')
need({r['section'] for r in cards if r['category']=='DDL'}>={'15.1.'+str(i) for i in range(2,38)},'ddl')
need({r['section'] for r in cards if r['category']=='DML'}>={'15.2.'+str(i) for i in range(1,21) if i not in (4,8)},'dml')
payload=json.loads((base/'index.html').read_text().split('const db=',1)[1].split(';\nconst $=',1)[0])
need(payload['steps']==samples[-1]['steps'] and payload['items']==cards and payload['info']==info,'html')
details=rows('branches')
byid={r['id']:r for r in cards}
need(len(details)==len(set(d['id'] for d in details)),'branch ids')
runs={}
QUALIFIED_BUILD='e4d95450e84d2639c7b75309baa3518157816917cc789032cdc03b3814487a8c'
def run_steps(path):
    if path not in runs:
        f=base/path
        need(f.is_file(),'missing evidence run '+path)
        runs[path]=json.loads(f.read_text())
        srv=runs[path].get('server') or {}
        need(srv.get('version')=='8.0.22','evidence version '+path)
        need(srv.get('mysqld_sha256')==QUALIFIED_BUILD,'evidence build '+path)
    return runs[path]
# Reviewed baseline: 419 sealed files must stay byte-identical. New R1 runs have
# their own registry and are checked against it.
baseline={}
for line in (base/'output/evidence-baseline.tsv').read_text().splitlines():
    sha,path=line.split('\t')
    baseline[path]=sha
need(len(baseline)==419,'baseline file count')
for path,sha in baseline.items():
    f=base/path
    need(f.is_file(),'missing baseline evidence '+path)
    need(hashlib.sha256(f.read_bytes()).hexdigest()==sha,'baseline evidence changed '+path)
newruns={}
for label,registry_name in [('R1','evidence-r1.tsv'),('R2','evidence-r2.tsv'),('R3','evidence-r3.tsv'),('R4','evidence-r4.tsv'),('R5','evidence-r5.tsv')]:
    registry=base/'output'/registry_name
    need(registry.is_file(),'missing '+label+' evidence registry')
    for line in registry.read_text().splitlines()[1:]:
        cols=line.split('\t')
        sha,path,run_id=cols[0],cols[1],cols[2]
        f=base/path
        need(f.is_file(),'missing registered '+label+' evidence '+path)
        need(hashlib.sha256(f.read_bytes()).hexdigest()==sha,label+' evidence changed '+path)
        data=json.loads(f.read_text())
        need(data.get('run_id')==run_id,label+' evidence run_id mismatch '+path)
        need(path not in newruns,'duplicate registry evidence '+path)
        newruns[path]=sha
actual_evidence={str(p.relative_to(base)) for p in (base/'work/evidence').rglob('*.json')}
need(actual_evidence==set(baseline)|set(newruns),'unregistered or missing evidence files')
need(info.get('evidence_files')==len(actual_evidence),'evidence file count')
warn=[]
citation_seen=set()
computed=collections.Counter()
computed_status=collections.Counter()
for d in details:
    need(d['id'] in byid and byid[d['id']]['work']['branches']==len(d['branches'] or []),d['id'])
    need((base/d['work_file']).is_file(),'missing work file '+d['work_file'])
    need(isinstance(d['branches'],list) and d['branches'],'branches empty '+d['id'])
    wf=json.loads((base/d['work_file']).read_text())
    need(wf.get('branches')==d['branches'],'work/branches mismatch '+d['id'])
    for i,b in enumerate(d['branches'],1):
        st=b.get('status')
        need(st in ('verified','observed','candidate'),'branch status '+d['id'])
        cit=b.get('citation')
        need(cit in ('behavior','observed','pending','restricted','candidate'),'branch citation '+d['id'])
        need(b.get('branch_id')==f"{d['id']}#B{i}",'branch id '+d['id'])
        need(b['branch_id'] not in citation_seen,'duplicate branch id '+b['branch_id'])
        citation_seen.add(b['branch_id'])
        computed[cit]+=1
        computed_status[st]+=1
        need(b.get('form') and b.get('action') and b.get('observe'),'branch fields '+d['id'])
        if st in ('verified','observed'):
            ev=b.get('evidence') or []
            need(ev,'executed branch without evidence '+d['id'])
            matched_explicit=False; failed=[]
            cited_by_key={}
            for e in ev:
                steps=run_steps(e['run'])['steps']
                seqs={s['seq'] for s in steps}
                need(all(i in seqs for i in e['seq']),'evidence seq '+d['id'])
                byseq={s['seq']:s for s in steps}
                for sq in e['seq']:
                    s=byseq[sq]
                    cited_by_key[(e['run'],sq)]=s
                    if s.get('expect_errno') is not None or s.get('expect_rows') is not None:
                        if s.get('errno_ok') is not False and s.get('rows_ok') is not False:
                            matched_explicit=True
                    if s.get('errno_ok') is False or s.get('rows_ok') is False:
                        failed.append((e['run'],sq))
                if st=='verified':need(e.get('proves'),'verified evidence needs a proves clause '+d['id'])
            review={}
            for m in ((b.get('review') or {}).get('mismatches') or []):
                review[(m.get('run'),m.get('seq'))]=m
            for key in failed:
                need(key in review,'untriaged failed step '+d['id']+str(key))
            if cit=='behavior':
                need(st=='verified','behavior must be verified '+d['id'])
                need(matched_explicit,'behavior needs an explicit matching assertion '+d['id'])
                cr=b.get('claim_review') or {}
                need(cr.get('verdict')=='behavior','behavior needs claim_review behavior '+d['id'])
                ts=cr.get('target_steps') or []
                cs=cr.get('criteria_steps') or []
                need(ts and cs,'behavior claim_review needs target_steps and criteria_steps '+d['id'])
                for x in ts:
                    need((x.get('run'),x.get('seq')) in cited_by_key,'target step not cited '+d['id'])
                for x in cs:
                    s=cited_by_key.get((x.get('run'),x.get('seq')))
                    need(s is not None,'criterion step not cited '+d['id'])
                    need(s.get('expect_errno') is not None or s.get('expect_rows') is not None,
                         'criterion step has no explicit expectation '+d['id'])
                    need(s.get('errno_ok') is not False and s.get('rows_ok') is not False,
                         'criterion step failed '+d['id'])
                need(all(review[k].get('disposition') not in (None,'','unresolved') for k in failed),
                     'behavior has unresolved mismatch '+d['id'])
        else:
            need(cit=='candidate','candidate branch citation '+d['id'])
    for e in d['exclusions'] or []:
        need(e.get('feature') and e.get('introduced'),'exclusion fields '+d['id'])
        m=re.match(r'^(\d+)\.(\d+)\.(\d+)$',str(e.get('introduced','')))
        if m and tuple(int(x) for x in m.groups())<=(8,0,22):warn.append(d['id']+':'+str(e.get('feature')))
need(dict(computed)==info['work_citation'],'citation statistics')
need(dict(computed_status)==info['work_status'],'status statistics')
manifest={}
for line in (base/'output/evidence-bindings.tsv').read_text().splitlines()[1:]:
    bid,refs=line.split('\t')
    manifest[bid]=refs
need(set(manifest)==citation_seen,'evidence binding manifest branches')
for d in details:
    for b in d['branches']:
        refs=[]
        for e in b.get('evidence') or []:
            for seq in e.get('seq') or []:
                refs.append(f"{e.get('run')}#{seq}")
        need(manifest[b['branch_id']]==','.join(refs),'evidence binding changed '+b['branch_id'])
for j in jobs:
    w=byid[j['lookup']]['work']['citations']
    want='含可引用行为' if w.get('behavior',0) else '待核' if w.get('pending',0) else '仅执行观察' if w.get('observed',0)+w.get('restricted',0) else '仅文档候选'
    need(j['state']==want,'job state mismatch '+j['lookup'])
print('OK',len(cards),'cards and tasks, 37 types, 36 DDL sections, 18 DML sections, 2 matching runs, HTML, CLI')
print('work detail:',len(details),'entries,',sum(len(d['branches'] or []) for d in details),'branches,',len(runs),'cited evidence runs')
print('evidence files:',len(actual_evidence),'baseline',len(baseline),'new R1+R2+R3+R4+R5',len(newruns))
print('citation levels:',dict(computed))
for w in warn:print('WARN exclusion introduced <= 8.0.22:',w)
