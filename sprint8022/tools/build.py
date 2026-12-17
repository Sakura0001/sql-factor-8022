"""Build the stand-alone first week handbook. No DB writes, no network."""
from pathlib import Path
import csv,json,hashlib,re,collections
B=Path(__file__).resolve().parents[1]
S=B/'source'
O=B/'output'
O.mkdir(exist_ok=True)
def require(x,n):
    if not x:raise ValueError(n)
def read(name):
    with (S/(name+'.tsv')).open() as f:return list(csv.DictReader(f,delimiter='\t'))
def dump(o):return json.dumps(o,ensure_ascii=False,separators=(',',':'))
def write(name,rows):(O/name).write_text(''.join(dump(i)+'\n' for i in rows))
def table(name,header,rows):
    with (O/name).open('w') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow(header.split());w.writerows(rows)
url='https://dev.mysql.com/doc/refman/8.0/en/'
src={r['section']:r for r in read('manual')+read('subpages')}
groups={'13':'数据类型','15.1':'DDL','15.2':'DML','15.3':'事务与锁','15.4':'复制','15.5':'预处理','15.6':'复合语句','15.7':'管理','15.8':'工具'}
skip={'15.2.4':('EXCEPT','8.0.31'),'15.2.8':('INTERSECT','8.0.31'),'15.4.2.3':('CHANGE REPLICATION SOURCE TO','8.0.23'),'15.1.20.10':('INVISIBLE COLUMNS','8.0.23'),'15.1.20.11':('GENERATED INVISIBLE PRIMARY KEYS','8.0.30')}
files=sorted((B/'samples').glob('*/steps.json'))
h=hashlib.sha256((B/'tools/smoke.py').read_bytes()).hexdigest()
runs=[json.loads(p.read_text()) for p in files]
runs=[r for r in runs if r['script_sha256']==h]
require(len(runs)>=2,'two matching independent runs required')
x,y=runs[-2:]
require(x['run_id']!=y['run_id'] and x['steps']==y['steps'],'sample divergence')
for r in [x,y]:
    require(r['version']=='8.0.22' and r['network_off']==1 and r['build']=='e4d95450e84d2639c7b75309baa3518157816917cc789032cdc03b3814487a8c','wrong build')
    for j,s in enumerate(r['steps'],1):
        require(s['seq']==j and s['errno']==s['expected_errno'] and (s['expected_rows'] is None or s['rows']==s['expected_rows']),s)
byname=collections.defaultdict(list)
for s in y['steps']:
    n=s['topic']
    if n.startswith('alias:'):n=n.replace('(2)','')
    byname[n].append(s['seq'])
def aliases(a):return [] if a.strip()=='-' else a.strip().split('|')
allrows=[];keys=set()
for fil in ['types','ddl','dml','other','focus']:
 for r in read(fil):
    require(None not in r and all(v.strip() for v in r.values()),r)
    n=r['name'];no=r['section']
    require(no in src and no not in skip,no)
    domain='13' if no.startswith('13.') else '.'.join(no.split('.')[:2])
    category=groups[domain]
    id=domain+'-'+re.sub('[^A-Z0-9]+','-',n.upper()).strip('-')
    require(id not in keys,id);keys.add(id)
    axes=[]
    for t in r['axes'].split('；'):
        k,v=t.split('=',1)
        values=v.split('|')
        require(len(values)>1 and k and all(values),t)
        axes.append({'axis':k,'values':values})
    forms=r['variants'].split('；')
    require(len(forms)>1 and len(axes)>1,n)
    a=aliases(r['aliases'])
    refs=[no]
    if fil=='types':refs+=['13.9','13.6','13.7']
    if n in ('CHAR','VARCHAR','BINARY','VARBINARY'):refs+=['13.3.1']
    supplement={'INSERT SELECT':'15.2.7.1','INSERT ON DUPLICATE KEY UPDATE':'15.2.7.2','JOIN':'15.2.13.2','SELECT INTO':'15.2.13.1','SCALAR SUBQUERY':'15.2.15.1','ROW SUBQUERY':'15.2.15.5','IN SUBQUERY':'15.2.15.3','EXISTS SUBQUERY':'15.2.15.6','CORRELATED SUBQUERY':'15.2.15.7','DERIVED TABLE':'15.2.15.8','LATERAL DERIVED TABLE':'15.2.15.9','CREATE FUNCTION (LOADABLE)':'15.7.4.1','DROP FUNCTION (LOADABLE)':'15.7.4.2','START REPLICA':'15.4.2.7','STOP REPLICA':'15.4.2.9','RESET REPLICA':'15.4.2.5','SHOW REPLICAS':'15.7.7.34','SHOW REPLICA STATUS':'15.7.7.36'}
    if n in supplement:refs.append(supplement[n])
    if no.startswith('13.1.'):refs+=['13.1.1','13.1.6','13.1.7']
    if no.startswith('13.2.'):refs+=['13.2.1','13.2.8']
    if n in ['TIME','DATETIME','TIMESTAMP']:refs+=['13.2.6']
    if n in ['DATETIME','TIMESTAMP']:refs+=['13.2.5']
    if n in ['DATE','DATETIME','YEAR']:refs+=['13.2.7','13.2.9']
    if no.startswith('13.4.'):refs+=['13.4.2','13.4.3','13.4.4','13.4.5','13.4.6','13.4.7','13.4.8']
    if n=='GEOMETRY':refs+=['13.4.9','13.4.10','13.4.11']
    if n=='CREATE TABLE':refs+=['13.8','15.1.20.7']
    if n=='COMMIT':refs+=['15.3.3']
    if n=='ROLLBACK':refs+=['15.3.2']
    if n.startswith('XA '):refs+=['15.3.8.2','15.3.8.3']
    if n.startswith('DECLARE '):refs+=['15.6.3']
    if n=='DECLARE VARIABLE':refs+=['15.6.4.2']
    if n=='DECLARE CURSOR':refs+=['15.6.6.5']
    if n=='DECLARE HANDLER':refs+=['15.6.8','15.6.7.6','15.6.7.8']
    if n=='GET DIAGNOSTICS':refs+=['15.6.7.7']
    links=[url+src[ref]['path'] for ref in refs]
    if n in ['CHAR','VARCHAR']:links.append(url+'charset-national.html')
    samples=byname.get(('type:' if fil=='types' else '')+n,[])
    alias_steps={key:byname['alias:'+key] for key in a if 'alias:'+key in byname} if fil=='types' else {key:byname[key] for key in a if key in ('SHOW SLAVE STATUS','SHOW SLAVE HOSTS')}
    if fil=='types':
        require(len(samples)==5 and len(alias_steps)==len(a),[n,a,alias_steps])
        for k,ss in alias_steps.items():
            require(y['steps'][ss[1]-1]['rows'][0][0].upper() in {n,'GEOMCOLLECTION' if n=='GEOMETRYCOLLECTION' else n},k)
    allrows.append(dict(id=id,version='8.0.22',category=category,name=n,aliases=a,section=no,form=r['form'],axes=axes,variants=forms,check=r['check'],limits=r['limits'],sources=links,variant_status='candidate',run_ids=[x['run_id'],y['run_id']] if samples else [],sample_seq=samples,alias_seq=alias_steps))
allrows.sort(key=lambda r:[int(i) for i in r['section'].split('.')])
# --- first week deepening: attach sub-agent work/<id>.json detail -------------
def load_work(rowid):
    f=B/'work'/(rowid+'.json')
    if not f.is_file():return None
    try:d=json.loads(f.read_text(encoding='utf-8'))
    except Exception:return None
    return d if isinstance(d,dict) and d.get('id')==rowid else None
details=[]
for r in allrows:
    w=load_work(r['id'])
    if not w:continue
    branches=[b for b in (w.get('branches') or []) if isinstance(b,dict)]
    cnt=collections.Counter(b.get('status','candidate') for b in branches)
    cit=collections.Counter(b.get('citation','observed') for b in branches)
    for m in (w.get('manual') or []):
        u=m.get('url') if isinstance(m,dict) else None
        if isinstance(u,str) and u.startswith(url) and u not in r['sources']:r['sources'].append(u)
    ver=w.get('verification') or {}
    r['work']=dict(file='work/'+r['id']+'.json',syntax=w.get('syntax'),branches=len(branches),
        verified=cnt['verified'],observed=cnt['observed'],candidate=cnt['candidate'],
        citations=dict(cit),has_evidence=bool(cnt['verified'] or cnt['observed']),
        exclusions=[e.get('feature') for e in (w.get('exclusions') or []) if isinstance(e,dict)],
        status=ver.get('status'),runs=ver.get('runs',[]),omissions=w.get('omissions',[]))
    d={'id':r['id'],'name':r['name'],'category':r['category'],'target':w.get('target','8.0.22'),
       'work_file':'work/'+r['id']+'.json'}
    for k in ['manual','syntax','optional_items','branches','factors','combinable','exclusive','version_limits','exclusions','verification','omissions','next','notes_for_integrator']:
        d[k]=w.get(k)
    details.append(d)
for f,ns in [('ddl',set(range(2,38))),('dml',set(range(1,21))-{4,8})]:
    require({int(r['section'].split('.')[-1]) for r in read(f)}==ns,f)
require(len(read('types'))==37,'types')
covered=set(i for r in allrows for i in r['sample_seq']+sum(r['alias_seq'].values(),[]))
require(set(range(1,len(y['steps'])+1))-covered=={s['seq'] for s in y['steps'] if s['topic'].startswith('excluded:')},'dangling steps')
excluded=[dict(name=n,section=i,introduced=v,source=url+src[i]['path'],sample_seq=byname.get('excluded:'+n,[])) for i,(n,v) in skip.items()]
write('catalog.jsonl',allrows)
write('branches.jsonl',details)
write('excluded.jsonl',excluded)
# Keep the HELP index independent of syntax support. Topic names are only cross-references.
names=json.loads((B/'samples'/y['run_id']/'help_names.json').read_text())
more={'CREATE FUNCTION UDF':'CREATE FUNCTION (LOADABLE)','DROP FUNCTION UDF':'DROP FUNCTION (LOADABLE)','HELP COMMAND':'HELP','HELP STATEMENT':'HELP','BLOB DATA TYPE':'BLOB','SET DATA TYPE':'SET','YEAR DATA TYPE':'YEAR','EXECUTE STATEMENT':'EXECUTE','VALUES STATEMENT':'VALUES','XA':'XA START','CREATE FUNCTION':'CREATE FUNCTION (STORED)','DROP FUNCTION':'DROP FUNCTION (STORED)'}
helpmap=[]
for group,n in names:
    if group not in ['Account Management','Administration','Compound Statements','Data Types','Data Definition','Data Manipulation','Transactions','Table Maintenance','Utility','Plugins','Components','User-Defined Functions']:continue
    ids=[r['id'] for r in allrows if (n in [r['name']]+r['aliases'] or more.get(n)==r['name']) and (r['category']=='数据类型')==(group=='Data Types' and n!='AUTO_INCREMENT')]
    helpmap.append([group,n,','.join(ids) or '未匹配'])
table('help-check.tsv','category help_name candidate_ids',helpmap)
index=[]
for no,row in src.items():
    direct=[r['id'] for r in allrows if url+row['path'] in r['sources']]
    parent=[r['id'] for r in allrows if no.startswith(r['section']+'.') or r['section'].startswith(no+'.')]
    state='版本排除' if no in skip else '直接引用' if direct else '仅关联上级或下级' if parent else '待核对背景章节'
    index.append([no,row['heading'],state,','.join(direct or parent),url+row['path']])
table('manual-check.tsv','section heading state candidates url',index)
tasks=[]
for r in allrows:
    day={'数据类型':2,'DDL':3,'DML':4}.get(r['category'],5)
    w=r.get('work') or {}
    c=w.get('citations') or {}
    if c.get('behavior',0)>0:state='含可引用行为'
    elif c.get('pending',0)>0:state='待核'
    elif c.get('observed',0)+c.get('restricted',0)>0:state='仅执行观察'
    else:state='仅文档候选'
    tasks.append(dict(task_id='W1-'+r['id'],day=day,topic=r['name'],category=r['category'],lookup=r['id'],source=r['sources'][0],output='work/'+r['id']+'.json',state=state,citations=dict(c),branch_status={'verified':w.get('verified',0),'observed':w.get('observed',0),'candidate':w.get('candidate',0)},has_sample=bool(r['sample_seq']),instructions='WORKER.md',review=['核对目标版本与完整语法分支','逐个候选给出依据和适用条件','给出最小示例和变化示例','引用具体样例步骤或注明未测及原因']))
write('jobs.jsonl',tasks)
table('dispatch.tsv','task day category topic output',[[t[k] for k in ('task_id','day','category','topic','output')] for t in tasks])
info=dict(version=y['version'],counts=collections.Counter(r['category'] for r in allrows),items=len(allrows),axes=sum(len(r['axes']) for r in allrows),values=sum(len(a['values']) for r in allrows for a in r['axes']),variants=sum(len(r['variants']) for r in allrows),sample_topics=sum(bool(r['sample_seq']) for r in allrows),type_alias_tests=sum(len(r['alias_seq']) for r in allrows if r['category']=='数据类型'),run_ids=[x['run_id'],y['run_id']],steps_per_run=len(y['steps']),row_assertions=sum(s['expected_rows'] is not None for s in y['steps']),manual_index=collections.Counter(i[2] for i in index),help_topics=len(helpmap),help_unmatched=[r[1] for r in helpmap if r[2]=='未匹配'])
info.update(work_entries=len(details),work_branches=sum(len(d['branches'] or []) for d in details),work_verified=sum((d['verification'] or {}).get('status')=='verified' for d in details),work_partial=sum((d['verification'] or {}).get('status')=='partial' for d in details),work_exclusions=sum(len(d['exclusions'] or []) for d in details))
wc=collections.Counter()
wc['behavior_entries']=sum(1 for r in allrows if (r.get('work') or {}).get('citations',{}).get('behavior',0)>0)
wc['observed_only_entries']=sum(1 for r in allrows if (r.get('work') or {}).get('citations',{}).get('behavior',0)==0 and (r.get('work') or {}).get('citations',{}).get('observed',0)+(r.get('work') or {}).get('citations',{}).get('restricted',0)>0)
wc['candidate_only_entries']=sum(1 for r in allrows if not (r.get('work') or {}).get('citations',{}).get('behavior',0) and not (r.get('work') or {}).get('citations',{}).get('observed',0) and not (r.get('work') or {}).get('citations',{}).get('restricted',0) and not (r.get('work') or {}).get('citations',{}).get('pending',0))
wc['pending_entries']=sum(1 for r in allrows if (r.get('work') or {}).get('citations',{}).get('pending',0)>0)
info['work_citation']=collections.Counter(b.get('citation','observed') for r in allrows for b in ((load_work(r['id']) or {}).get('branches') or []))
info['work_status']=collections.Counter(b.get('status','candidate') for r in allrows for b in ((load_work(r['id']) or {}).get('branches') or []))
info['work_evidence_entries']=sum(1 for r in allrows if (r.get('work') or {}).get('has_evidence'))
info['work_citable_entries']=wc['behavior_entries']
info['work_observed_only_entries']=wc['observed_only_entries']
info['work_candidate_only_entries']=wc['candidate_only_entries']
info['work_pending_entries']=wc['pending_entries']
info['work_sample_gap']=sum(1 for r in allrows if not r['sample_seq'] and (r.get('work') or {}).get('has_evidence'))
info['evidence_files']=len(list((B/'work/evidence').rglob('*.json')))
info['job_state']=collections.Counter(t['state'] for t in tasks)
(O/'stats.json').write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n')
print(dump(info))
if (B/'tools/page.html').is_file():
    data=dump(dict(info=info,items=allrows,steps=y['steps'],exclusions=excluded)).replace('<','\\u003c')
    (B/'index.html').write_text((B/'tools/page.html').read_text().replace('/*PAYLOAD*/',data))
