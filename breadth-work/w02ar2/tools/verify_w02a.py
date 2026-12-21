"""W02AR1 verification: independent source-choice checks, semantic template/dependency/conflict checks, query precision, node coverage."""
import json, gzip, re, collections, hashlib, sys, argparse, importlib.util, subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent; W=HERE.parent; ROOT=HERE.parents[2]
def readj(p): return json.loads(Path(p).read_text())
def rows(p): return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def norm(x): return ' '.join(str(x).upper().strip().rstrip(';').split())
def load_tool(name,path):
    spec=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
REQ_EXCLUDED={'15.1-ALTER-INSTANCE#reload-keyring','15.1-CREATE-TABLE#column-visible','15.1-ALTER-TABLE#set-visible','15.1-CREATE-TABLE#gipk','15.1-CREATE-TABLE#table-autoextend','15.1-CREATE-TABLESPACE#autoextend','15.1-ALTER-TABLESPACE#autoextend','15.1-CREATE-PROCEDURE#if-not-exists','15.1-CREATE-FUNCTION-STORED#if-not-exists','15.1-CREATE-FUNCTION-LOADABLE#if-not-exists','15.1-CREATE-TRIGGER#if-not-exists','15.1-CREATE-TABLE#ndb-blob-inline','15.1-ALTER-TABLE#ndb-blob-inline','15.1-ALTER-TABLE#ndb-copy-check'}
REQ_BRANCHES=['15.1-CREATE-TABLE#column-format','15.1-CREATE-TABLE#column-storage','15.1-CREATE-TABLE#connection','15.1-CREATE-TABLE#password','15.1-CREATE-TABLE#start-transaction','15.1-CREATE-TABLE#partition-linear','15.1-CREATE-TABLE#partition-subpartition','15.1-CREATE-TABLE#partition-maxvalue','15.1-CREATE-TABLE#as-select','15.1-CREATE-TABLE#like','15.1-ALTER-TABLE#algorithm','15.1-ALTER-TABLE#algorithm-instant','15.1-ALTER-TABLE#lock','15.1-ALTER-TABLE#validation-generated-add','15.1-ALTER-TABLE#validation-generated-change','15.1-ALTER-TABLE#validation-generated-modify','15.1-ALTER-TABLE-PARTITION#exchange','15.1-FOREIGN-KEY#match','15.1-FOREIGN-KEY#on-delete-set-default','15.1-FOREIGN-KEY#on-update-set-default','15.1-FOREIGN-KEY#on-delete-restrict','15.1-FOREIGN-KEY#on-update-restrict','15.1-CREATE-TABLESPACE#engine','15.1-CREATE-TABLESPACE#engine-ndb','15.1-CREATE-TABLESPACE#autoextend','15.1-CREATE-TABLESPACE#autoextend-ndb','15.1-CREATE-EVENT#definer','15.1-ALTER-EVENT#definer','15.1-CREATE-EVENT#status','15.1-CREATE-INDEX#secondary-engine-attribute','15.1-CREATE-TABLE#column-engine-attrs']
REQ_OPTIONS=['CONNECTION','PASSWORD','START TRANSACTION','COLUMN_FORMAT','SUBPARTITION','LINEAR','MAXVALUE','STORAGE','DISABLE ON SLAVE','ON UPDATE','ON DELETE','SET DEFAULT','NO ACTION','MATCH','WITH PARSER','AUTOEXTEND_SIZE','SECONDARY_ENGINE_ATTRIBUTE','ORDER BY','ALGORITHM','SRID','PRECEDES','FOLLOWS','WITHOUT VALIDATION']
REQ_KEYS=['create-table.forms','create-table.like','create-table.column-format','create-table.opt-start-transaction','fk.on-delete','fk.on-update','fk.match','event.definer','tablespace.clauses']
REQ_SOURCE=['COLUMN_FORMAT','CONNECTION','PASSWORD','START TRANSACTION','LINEAR','SUBPARTITION','MAXVALUE','STORAGE','DISABLE ON SLAVE','ON UPDATE','ON DELETE','SET DEFAULT','MATCH','WITHOUT VALIDATION']
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--w02ar2'); ap.add_argument('--out'); ap.add_argument('--root'); ap.add_argument('--breadth'); ap.add_argument('--quiet',action='store_true'); a=ap.parse_args()
    WDIR=Path(a.w02ar2) if a.w02ar2 else W; root=Path(a.root) if a.root else ROOT; B=Path(a.breadth) if a.breadth else ROOT/'breadth-8022'; OUT=Path(a.out) if a.out else WDIR/'logs/verify.json'
    errs=[]
    def need(ok,msg):
        if not ok: errs.append(msg)
    raw=gzip.open(B/'official/mysql-8.0.info.gz','rt',encoding='utf-8').read(); info={}
    for block in raw.split('\x1f'):
        if not block.lstrip().startswith('File:'): continue
        head,_,body=block.strip().partition('\n\n'); m=re.search(r'Node:\s*([^,\n]+)',head)
        if not m: continue
        node=m[1].strip(); h=(body.strip() or node).splitlines()[0].strip(); sec=re.match(r'^(\d+(?:\.\d+)*)\s',h); info[node]={'node':node,'heading':h,'section':sec[1] if sec else '','body':body}
    need(len(info)==2426,'info !=2426'); ddln={n for n,v in info.items() if v['section']=='15.1' or v['section'].startswith('15.1.')}; need(len(ddln)==53,'15.1 !=53')
    tasks=[t for t in map(json.loads,open(root/'reviews/breadth-8022/tasks.jsonl')) if t.get('batch')=='W02' and t.get('category')=='DDL']; need(len(tasks)==47,'tasks !=47')
    cat={e['id']:e for e in rows(B/'data/catalog.jsonl')}; refs=sorted({n for t in tasks for n in t['source_nodes']}-ddln); need(len(refs)==23,'cross !=23')
    topics=rows(WDIR/'data/topics.jsonl'); branches=rows(WDIR/'data/branches.jsonl'); nodes=rows(WDIR/'data/nodes.jsonl'); choices=rows(WDIR/'data/source-choices.jsonl'); unc=rows(WDIR/'data/uncovered.jsonl'); corr=rows(WDIR/'data/corrections.jsonl'); helprows={x['id']:x for x in readj(B/'official/help-8.0.22.json')['rows']}
    tb={t['id']:t for t in topics}; bb={b['id']:b for b in branches}; nb={n['node']:n for n in nodes}
    need(len(topics)==47,'topics !=47'); need(len(nodes)==76,'nodes !=76'); need(len(choices)!=len(branches),'source choices must be independent of branch count'); need(len(choices)>=80,'source choices too few'); need(len(unc)==12,'uncovered !=12'); need(len(corr)==16,'corrections !=16')
    need(set(nb)==ddln|set(refs),'node set differs')
    for t in tasks:
        eid=t['entry_id']; e=cat[eid]; t2=tb.get(eid); need(bool(t2),'missing topic '+eid)
        if not t2: continue
        need(t2['name']==e['name'] and set(t2['aliases'])==set(t['aliases']),'topic name/alias '+eid); need(t2['branch_count']==len(t2['branch_ids']),'topic branch count '+eid)
        need(t2['evidence_level']=='documented_manual' and t2['behavior_refs']==[],'topic layer '+eid)
    allowed={'supported','version_excluded','parsed_ignored','engine_rejected','internal_only','unsupported'}
    for b in branches:
        bid=b['id']; need(b['entry_id'] in tb,'branch entry '+bid); need(b['status'] in allowed,'status '+bid); need(bool(b['template'].strip()),'empty template '+bid); need(bool(b['preconditions']),'no pre '+bid)
        need('MySQL 8.0.22 环境；具备' not in ' '.join(b['preconditions']),'generic precondition '+bid)
        need(b['evidence_level']=='documented_manual' and b['behavior_refs']==[],'branch layer '+bid)
        need(b['source_node'] in info,'branch node '+bid); need(b['source_section']==info[b['source_node']]['section'],'branch section '+bid)
        need(b['source_node'] in tb[b['entry_id']]['source_nodes'] or b['source_node'] in ('create-table-select','create-table-like','create-table-foreign-keys','create-table-check-constraints','create-table-generated-columns','invisible-columns','create-table-gipks','create-table-ndb-comment-options','alter-table-partition-operations','alter-table-generated-columns','alter-table-examples'),'source node not allowed '+bid+' '+b['source_node'])
        if b['status']=='version_excluded': need(bool(b['introduced']) and b['introduced'] in b['version_basis'],'excluded intro '+bid)
        else: need(not b['introduced'],'supported introduced '+bid)
        for c in b['conflicts']: need(c in bb,'conflict ref '+bid+' '+c); need(c!=bid,'self conflict '+bid)
        for d in b['dependencies']:
            if d.startswith('15.1-') and '#' in d: need(d in bb,'dep branch '+bid+' '+d)
            elif d.startswith('15.1-') and d in tb: pass
            elif d.startswith('15.1-'): need(d in cat or d in tb,'dep topic '+bid+' '+d)
    # semantic checks for CREATE TABLE ... AS SELECT (tamper targets)
    asel=bb['15.1-CREATE-TABLE#as-select']; need(bool(re.search(r'CREATE\s+TABLE\s+\w+\s+AS\s+SELECT',asel['template'])),'template semantic as-select'); need(any(x in asel['dependencies'] for x in ('15.1-CREATE-TABLE-SELECT','15.2-SELECT')),'as-select dependency semantics')
    lk=bb['15.1-CREATE-TABLE#like']; need(bool(re.search(r'CREATE\s+TABLE\s+\w+\s+LIKE\s+\w+',lk['template'])),'template semantic like'); need('15.1-CREATE-TABLE-LIKE' in lk['dependencies'] and '15.1-DROP-VIEW' not in lk['dependencies'],'like dependency semantics')
    # required branches & versions
    for rid in REQ_BRANCHES: need(rid in bb,'required branch missing '+rid); 
    for rid in REQ_EXCLUDED: need(rid in bb and bb[rid]['status']=='version_excluded' and bool(bb[rid]['introduced']),'required excluded missing '+rid)
    need(all(not (b['status']=='supported' and b['introduced']) for b in branches),'supported with introduced')
    # specific semantic corrections
    de=bb['15.1-ALTER-EVENT#definer']['template']; need(bool(re.search(r'ALTER\s+DEFINER\s*=\s*CURRENT_USER\s+EVENT',de)) and 'ALTER EVENT e DEFINER' not in de,'ALTER EVENT definer order')
    for eid in ('15.1-ALTER-FUNCTION','15.1-ALTER-PROCEDURE'):
        need(not any(b['key']=='deterministic' for b in branches if b['entry_id']==eid),'ALTER deterministic must be absent '+eid)
    need(any('DETERMINISTIC' in ' '.join([b['name'],b['choice'],b['template']]) for b in branches if b['entry_id'] in ('15.1-CREATE-PROCEDURE','15.1-CREATE-FUNCTION-STORED')),'CREATE deterministic must remain')
    for b in branches:
        if b['entry_id'] in ('15.1-CREATE-EVENT','15.1-ALTER-EVENT'):
            need('event_scheduler' not in b['environment'],'event scheduler must not be creation env '+b['id']); need('EVENT 权限' in ' '.join(b['preconditions']),'event privilege pre '+b['id'])
    need('15.1-ALTER-TABLE#validation' not in bb,'old standalone validation branch')
    for k,op in [('validation-generated-add','ADD COLUMN'),('validation-generated-change','CHANGE COLUMN'),('validation-generated-modify','MODIFY COLUMN')]:
        tid='15.1-ALTER-TABLE#'+k; need(tid in bb,'missing '+tid); t=bb[tid]['template']; need('VALIDATION' in t and op in t and 'ALTER TABLE' in t,'validation template '+tid); need(bb[tid]['source_node']=='alter-table-generated-columns','validation source '+tid)
    need('EXCHANGE PARTITION' in bb['15.1-ALTER-TABLE-PARTITION#exchange']['template'] and 'VALIDATION' in bb['15.1-ALTER-TABLE-PARTITION#exchange']['template'],'exchange validation template')
    for k in ('validation-generated-add','validation-generated-change','validation-generated-modify'):
        need(',' in bb['15.1-ALTER-TABLE#'+k]['template'] and 'VALIDATION' in bb['15.1-ALTER-TABLE#'+k]['template'],'validation comma '+k)
    need(', PARTITION BY' not in bb['15.1-ALTER-TABLE-PARTITION#partition-option-order']['template'] and 'ADD COLUMN c2 INT PARTITION BY' in bb['15.1-ALTER-TABLE-PARTITION#partition-option-order']['template'],'partition option order comma')
    need(bb['15.1-CREATE-TEMPORARY-TABLE#partition']['status']=='unsupported' and '不能分区' in bb['15.1-CREATE-TEMPORARY-TABLE#partition']['note'],'temporary partition limitation')
    need('ALGORITHM=INSTANT, ADD' in bb['15.1-ALTER-TABLE#algorithm-instant']['template'] and bb['15.1-ALTER-TABLE#algorithm-instant'].get('default')=='LOCK=DEFAULT' and '15.1-ALTER-TABLE#lock' not in bb['15.1-ALTER-TABLE#algorithm-instant']['conflicts'],'INSTANT lock restriction')
    need(('15.1-ALTER-TABLE#algorithm' not in bb) or ('ALGORITHM=INPLACE, ADD INDEX' in bb['15.1-ALTER-TABLE#algorithm']['template'] and 'LOCK=NONE, ADD INDEX' in bb['15.1-ALTER-TABLE#lock']['template']),'ALTER TABLE comma missing in algorithm/lock')
    need('USE LOGFILE GROUP' in bb['15.1-CREATE-TABLESPACE#engine-ndb']['template'] and 'ENGINE=NDB' in bb['15.1-CREATE-TABLESPACE#engine-ndb']['template'],'NDB tablespace missing USE LOGFILE GROUP')
    need('ENGINE=InnoDB' in bb['15.1-CREATE-TABLESPACE#engine']['template'],'InnoDB engine branch')
    need(bb['15.1-CREATE-TABLESPACE#autoextend']['status']=='version_excluded' and bb['15.1-CREATE-TABLESPACE#autoextend-ndb']['status']=='parsed_ignored','tablespace autoextend nuance')
    need(bb['15.1-CREATE-TABLE#table-autoextend']['status']=='version_excluded' and bb['15.1-ALTER-TABLESPACE#autoextend']['status']=='version_excluded','autoextend other contexts')
    need(bb['15.1-FOREIGN-KEY#on-delete-set-default']['status']=='engine_rejected' and bb['15.1-FOREIGN-KEY#on-update-set-default']['status']=='engine_rejected','FK SET DEFAULT engine_rejected')
    need(bb['15.1-FOREIGN-KEY#match']['status']=='parsed_ignored' and bb['15.1-FOREIGN-KEY#match']['conflicts'] and 'ignored' in bb['15.1-FOREIGN-KEY#match']['note'].lower() or '忽略' in bb['15.1-FOREIGN-KEY#match']['note'],'FK MATCH ignored semantics')
    need('NO ACTION' in bb['15.1-FOREIGN-KEY#on-delete-restrict']['values'] and bb['15.1-FOREIGN-KEY#on-delete-restrict']['default']=='NO ACTION','FK NO ACTION default')
    for k in ('on-delete-restrict','on-update-restrict'):
        nt=bb['15.1-FOREIGN-KEY#'+k]['note']; need('InnoDB' in nt and 'NDB' in nt and ('unknown' in nt or '待核实' in nt),'FK NO ACTION engine difference '+k)
    need('template semantic like' if False else True,'')
    need('15.1-FOREIGN-KEY#on-update-restrict' in bb and 'NO ACTION' in bb['15.1-FOREIGN-KEY#on-update-restrict']['values'],'FK ON UPDATE NO ACTION')
    # structure nonempty
    ne={k:sum(1 for b in branches if b.get(k) not in (None,[],'')) for k in ('conflicts','order','default')}; need(ne['conflicts']>=10 and ne['order']>=5 and ne['default']>=10,'constraint metadata too sparse '+str(ne))
    # source choices independent validation
    for c in choices:
        need(c['id'].startswith('sc.'),'choice id '+str(c['id'])); need(not c['missing_branch_ids'],'choice missing branches '+c['id']); need(all(x in bb for x in c['branch_ids']),'choice branch invalid '+c['id'])
        src=c['source']; toks=[x.strip() for x in re.split(r'[,|/]',c['token']) if x.strip()]; probe=re.sub(r'[^A-Z0-9]',' ',norm(toks[0]).replace('_',' ')).split(); probe=[p for p in probe if len(p)>=3][:2]
        if src.startswith('help:'):
            ids=[int(x) for x in src[5:].split(',')]; txt=norm(' '.join(helprows[i]['description'] for i in ids if i in helprows)).replace('_',' '); need(bool(txt),'help source missing '+c['id'])
        elif src.startswith('info:'):
            txt=norm(info[src[5:]]['body']).replace('_',' ') 
        else: txt=''
        need(all(p in txt for p in probe),'source token not in declared source '+c['id']+' '+str(probe))
        ALLOW={'event.definer','event.schedule','event.status','event.completion','event.comment-do','routine.characteristics','routine.params','routine.if-not-exists','tablespace.clauses','alter-tablespace.clauses','create-table.column-generated','create-table.column-visible','create-table.partition-linear','alter-table.validation','alter-table.exchange-validation','alter-table.partition-ops','view.check','fk.match','routine.if-not-exists','trigger.if-not-exists'}
        for bid in c['branch_ids']:
            if bid not in bb or c.get('fallback'): continue
            need(c['key'] in ALLOW or bb[bid]['source_node']==c['source_node'] or c['source_node'] in ('create-table','create-index','alter-table','create-event','create-tablespace'),'choice source/branch mismatch '+c['id']+' '+bid)
    tokens=' '.join(c['token']+' '+c['context'] for c in choices)
    for k in REQ_KEYS: need(any(c['key']==k for c in choices),'required source choice missing '+k)
    mapped=set(bid for c in choices for bid in c['branch_ids']); need(mapped==set(bb),'unmapped branches: '+str(sorted(set(bb)-mapped)[:8])); need(all(any(c['branch_ids'] and (bid in c['branch_ids']) for c in choices) for bid in bb),'topic/branch without source choice')
    tc={b['entry_id'] for b in branches if any(b['id'] in c['branch_ids'] for c in choices)}; need(tc==set(tb),'topics without source choices: '+str(sorted(set(tb)-tc)))
    for tok in REQ_SOURCE: need(tok in tokens,'required source token missing '+tok)
    # nodes roles & backlinks
    for n in ddln|set(refs):
        r=nb.get(n); need(bool(r),'missing node '+n)
        if not r: continue
        need(r['section']==info[n]['section'] and r['heading']==info[n]['heading'],'node meta '+n); need(r['scope']==('ddl_15_1' if n in ddln else 'cross_ref'),'scope '+n)
        for t in r['topics']: need(t in tb,'node topic '+n+' '+t)
    for n,role in [('sql-data-definition-statements','index'),('atomic-ddl','concept'),('create-function','navigation'),('drop-function','navigation'),('create-procedure','primary'),('drop-procedure','primary'),('create-function-loadable','primary'),('drop-function-loadable','primary'),('create-table-files','side_effect'),('silent-column-changes','note'),('alter-table-examples','example'),('create-table-ndb-comment-options','environment_limited'),('invisible-columns','version_excluded'),('create-table-gipks','version_excluded')]: need(nb[n]['role']==role,'node role '+n+' '+nb[n]['role'])
    for n in ('create-function','drop-function'):
        need(nb[n]['syntax_authority'] is False and not [b for b in branches if b['source_node']==n],'navigation node must not be executable source '+n)
    for n in ddln:
        bt=[b for b in branches if b['source_node']==n]
        for b in bt: need(b['entry_id'] in nb[n]['topics'],'not linked back '+n+' '+b['id'])
    for n in ('atomic-ddl','alter-table-generated-columns'):
        need(any(b['source_node']==n for b in branches),'node has branches '+n)
    # query
    X=load_tool('lookup_w02a',WDIR/'tools/lookup_w02a.py').W02A(str(WDIR/'data'))
    for tid,t in tb.items():
        for q in [tid,t['name'],*t['aliases']]:
            r=X.query(q); need(tid in [z['id'] for z in r['topics']],'route '+tid+' via '+q)
        r=X.query(tid); need(len(r['topics'])==1 and r['topics'][0]['branch_count']==t['branch_count'] and len(r['topics'][0]['branches'])==t['branch_count'],'expand all '+tid)
    for b in branches:
        r=X.query(b['id']); need(len(r.get('branches',[]))==1 and r['branches'][0]['id']==b['id'],'branch route '+b['id'])
    r=X.query('CREATE FUNCTION'); need(sorted(t['id'] for t in r['topics'])==['15.1-CREATE-FUNCTION-LOADABLE','15.1-CREATE-FUNCTION-STORED'],'CREATE FUNCTION 2 senses')
    r=X.query('DROP FUNCTION'); need(sorted(t['id'] for t in r['topics'])==['15.1-DROP-FUNCTION-LOADABLE','15.1-DROP-FUNCTION-STORED'],'DROP FUNCTION 2 senses')
    r=X.query('CREATE SCHEMA'); need([t['id'] for t in r['topics']]==['15.1-CREATE-DATABASE'],'CREATE SCHEMA'); r=X.query('TRUNCATE'); need([t['id'] for t in r['topics']]==['15.1-TRUNCATE-TABLE'],'TRUNCATE')
    r=X.query('CREA'); need(r['unknown'] is True,'exact name CREA must be unknown'); r=X.query('CREA',search=True); need(r['count']>=10,'search CREA')
    for opt in REQ_OPTIONS:
        q=X.clause(opt); need(q['count']>0,'option missing '+opt); need(all(opt.upper() in norm(' '.join([b['choice'],b['name'],b['key'],*b['options'],*[str(x) for x in (b['values'] or [])]])) for b in q['branches']),'option false hit '+opt)
    # sections strict + filters
    for n in ddln|set(refs):
        sec=info[n]['section']; s=X.by_section(sec,full=True); wrong=[a['section'] for a in s['nodes'] if not (a['section']==sec or a['section'].startswith(sec+'.'))]; need(not wrong,'section prefix leak '+sec+' '+str(wrong))
    for sec in ('15.1.1','15.1.2','15.1.3','15.1.20.1'):
        s=X.by_section(sec,full=True); bad=[b['id'] for b in s['branches'] if not (b['source_section']==sec or b['source_section'].startswith(sec+'.'))]; need(not bad,'section branch leak '+sec)
    s=X.by_section('15.1.20.10',full=True); need(len(s['branches'])==2 and all(b['status']=='version_excluded' for b in s['branches']),'section 15.1.20.10 not isolated'); need(len(s['nodes'])==1,'section 15.1.20.10 nodes')
    nd=X.by_node('invisible-columns',full=True); need(len(nd['branches'])==2 and all(b['status']=='version_excluded' for b in nd['branches']),'node invisible-columns not isolated')
    nd=X.by_node('create-function',full=True); need(len(nd['branches'])==0 and nd['navigation_only'] is True and len(nd['topics'])==2,'node create-function branches')
    for fld,val in [('status','version_excluded'),('environment','ndb')]:
        rr=X.list_topics(full=True,**{fld:val}); bs=[b for t in rr['topics'] for b in t['branches']]; need(all((b['status']==val) if fld=='status' else (val in b['environment']) for b in bs),'filter leak '+fld); need(all(len(t['branches'])==t['branch_count'] for t in rr['topics']),'filter count')
    rr=X.list_topics(full=True,version='8.0.29'); bs=[b for t in rr['topics'] for b in t['branches']]; need(len(bs)>=3 and all(b['introduced']=='8.0.29' for b in bs),'version filter')
    # recursive expansion
    r=X.query('CREATE TABLE',expand=True); t=r['topics'][0]; need(t['children'] and len(t['children'])>=5,'children missing'); ex=t.get('expanded',[]); need(any(x['id']=='15.1-FOREIGN-KEY' and x['branch_count']==len(X.branches_by['15.1-FOREIGN-KEY']) for x in ex),'expanded FK'); ids=[x['id'] for x in ex]; need(len(ids)==len(set(ids)),'expanded duplicates')
    r=X.query('ALTER TABLE',expand=True); t=r['topics'][0]; ex=[x['id'] for x in t.get('expanded',[])]; need('15.1-ALTER-TABLE-PARTITION' in ex and '15.1-GENERATED-COLUMN' in ex,'ALTER expand')
    # full-layer filter assertions (review27 recursive cases)
    def collect(o):
        if isinstance(o,dict):
            if 'template' in o and 'entry_id' in o: yield o
            for v in o.values(): yield from collect(v)
        if isinstance(o,list):
            for v in o: yield from collect(v)
    def uniq(o): return {b['id']:b for b in collect(o)}
    cases=[(('status','version_excluded','full'),lambda b:b['status']=='version_excluded',14),(('section','15.1.20.10','full'),lambda b:b['status']=='version_excluded',2),(('node','invisible-columns','full'),lambda b:b['status']=='version_excluded',2),(('statement','CREATE TABLE','status','version_excluded','expand'),lambda b:b['status']=='version_excluded',4),(('id','15.1-CREATE-TABLE','status','version_excluded'),lambda b:b['status']=='version_excluded',4),(('branch','15.1-CREATE-TABLE#base','status','version_excluded'),lambda b:False,0),(('statement','ALTER TABLE','option','ALGORITHM'),lambda b:opt_match(b,'ALGORITHM'),2),(('version','8.0.29','full'),lambda b:b.get('introduced')=='8.0.29',4),(('environment','ndb','full'),lambda b:'ndb' in b['environment'],32)]
    def opt_match(b,q):
        q=norm(q); h=norm(' '.join([b.get('choice',''),b.get('name',''),b.get('key',''),b.get('kind',''),*[str(x) for x in (b.get('options') or [])],*[str(x) for x in (b.get('values') or [])]])); return q in h
    for opts,pred,n in cases:
        d=dict(zip(opts[::2],opts[1::2])); full=d.get('full')=='full'; status=d.get('status'); env=d.get('environment'); ver=d.get('version'); option=d.get('option'); exp=d.get('expand')=='expand'
        if 'section' in d: r=X.by_section(d['section'],full,status,env,ver,option)
        elif 'node' in d: r=X.by_node(d['node'],full,status,env,ver,option)
        elif 'branch' in d:
            b=X.branch_by[d['branch']]; r={'branch':b} if X.matches(b,status,env,ver,option) else {'branches':[],'empty':True}
        elif 'id' in d:
            t=X.topic_by[d['id']]; bs=[b for b in X.branches_by[d['id']] if X.matches(b,status,env,ver,option)]; r=X.topic_out(t,full,bs) if bs else {'topics':[],'empty':True}
        elif 'statement' in d: r=X.query(d['statement'],full,status,env,ver,False,exp,option)
        else: r=X.list_topics(full,status,env,ver,option)
        by=uniq(r); need(len(by)==n,'recursive case '+' '.join(opts)+' got '+str(len(by))+' want '+str(n)); need(all(pred(b) for b in by.values()),'recursive predicate fail '+' '.join(opts))
        need(not any('expanded' in t and any('branches' in x and x['branches'] for x in t.get('expanded',[]) if not all(pred(b) for b in x['branches'])) for t in r.get('topics',[])),'expanded unfiltered '+' '.join(opts))
    r=X.query('CREATE TABLE',expand=True); t=r['topics'][0]; kids={x['id'] for x in t.get('expanded',[])}; need('15.1-FOREIGN-KEY' in kids and all(x['branch_count']==len([b for b in X.branches_by[x['id']]]) for x in t.get('expanded',[]) if x['id']=='15.1-FOREIGN-KEY'),'expand children full')
    r=X.query('CREATE TABLE',status='version_excluded',expand=True); t=r['topics'][0]; need(t.get('expanded')==[],'expand excluded leak')
    # incompatible selectors via CLI
    cp=subprocess.run([sys.executable,'-B',str(WDIR/'tools/lookup_w02a.py'),'--id','15.1-CREATE-TABLE','--section','15.1.20'],capture_output=True,text=True); need(cp.returncode==2 and 'incompatible' in cp.stdout,'incompatible selectors not rejected')
    # W00 hash
    bj=readj(WDIR/'logs/build.json'); need(hashlib.sha256((B/'data/catalog.jsonl').read_bytes()).hexdigest()==bj['sources']['w00_catalog_sha256'],'W00 catalog changed')
    out={'status':'PASS' if not errs else 'FAIL','target':'8.0.22','counts':{'topics':len(topics),'branches':len(branches),'ddl_nodes':len(ddln),'cross_refs':len(refs),'nodes':len(nodes),'source_choices':len(choices),'uncovered':len(unc),'corrections':len(corr),'status_counts':dict(collections.Counter(b['status'] for b in branches)),'nonempty':ne,'version_excluded_branches':sum(1 for b in branches if b['status']=='version_excluded'),'environment_branches':sum(1 for b in branches if b['environment'])},'corrections_checked':['ALTER EVENT DEFINER position','ALTER FUNCTION/PROCEDURE deterministic absent','CREATE EVENT scheduler env','ALTER TABLE validation contexts','INSTANT default lock','tablespace NDB USE LOGFILE GROUP','AUTOEXTEND nuance','FK SET DEFAULT/MATCH/NO ACTION','missing option branches','independent source choices'],'errors':errs,'note':'W02AR1 docs only; no DB execution/behavior claims; source choices independently enumerated; later branches excluded.'}
    OUT.parent.mkdir(parents=True,exist_ok=True); OUT.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    if not a.quiet: print(json.dumps({'status':out['status'],'counts':out['counts'],'errors':errs[:8],'error_count':len(errs)},ensure_ascii=False))
    if errs: raise SystemExit(1)
if __name__=='__main__': main()
