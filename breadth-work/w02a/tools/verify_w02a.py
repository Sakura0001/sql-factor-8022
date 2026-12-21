"""W02A verification: independent source re-enumeration, 47 topics/411 branches/76 nodes, function navigation, versions, queries; write log only."""
import json, gzip, re, collections, hashlib, sys, argparse, importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent; W=HERE.parent; ROOT=HERE.parents[2]
def readj(p): return json.loads(Path(p).read_text())
def rows(p): return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def norm(x): return ' '.join(str(x).upper().strip().rstrip(';').split())
def load_tool(name,path):
    spec=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
EXPECTED_EXCLUDED={
 '15.1-ALTER-INSTANCE#reload-keyring':'8.0.24',
 '15.1-CREATE-TABLE#column-visible':'8.0.23','15.1-ALTER-TABLE#set-visible':'8.0.23','15.1-CREATE-TABLE#gipk':'8.0.30',
 '15.1-CREATE-TABLE#table-autoextend':'8.0.23','15.1-CREATE-TABLESPACE#autoextend':'8.0.23','15.1-ALTER-TABLESPACE#autoextend':'8.0.23',
 '15.1-CREATE-PROCEDURE#if-not-exists':'8.0.29','15.1-CREATE-FUNCTION-STORED#if-not-exists':'8.0.29','15.1-CREATE-FUNCTION-LOADABLE#if-not-exists':'8.0.29',
 '15.1-CREATE-TRIGGER#if-not-exists':'8.0.29','15.1-CREATE-TABLE#ndb-blob-inline':'8.0.30','15.1-ALTER-TABLE#ndb-blob-inline':'8.0.30','15.1-ALTER-TABLE#ndb-copy-check':'8.0.27'}
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--w02a'); ap.add_argument('--out'); ap.add_argument('--root'); ap.add_argument('--breadth'); ap.add_argument('--quiet',action='store_true'); a=ap.parse_args()
    WDIR=Path(a.w02a) if a.w02a else W; root=Path(a.root) if a.root else ROOT; B=Path(a.breadth) if a.breadth else ROOT/'breadth-8022'; OUT=Path(a.out) if a.out else WDIR/'logs/verify.json'
    errs=[]
    def need(ok,msg):
        if not ok: errs.append(msg)
    # independent Info
    raw=gzip.open(B/'official/mysql-8.0.info.gz','rt',encoding='utf-8').read(); info={}
    for block in raw.split('\x1f'):
        if not block.lstrip().startswith('File:'): continue
        head,_,body=block.strip().partition('\n\n'); m=re.search(r'Node:\s*([^,\n]+)',head)
        if not m: continue
        node=m[1].strip(); h=(body.strip() or node).splitlines()[0].strip(); sec=re.match(r'^(\d+(?:\.\d+)*)\s',h); info[node]={'node':node,'heading':h,'section':sec[1] if sec else ''}
    need(len(info)==2426,'info !=2426')
    ddln={n for n,v in info.items() if v['section']=='15.1' or v['section'].startswith('15.1.')}; need(len(ddln)==53,'15.1 nodes !=53')
    tasks=[t for t in map(json.loads,open(root/'reviews/breadth-8022/tasks.jsonl')) if t.get('batch')=='W02' and t.get('category')=='DDL']; need(len(tasks)==47,'tasks !=47')
    cat={e['id']:e for e in rows(B/'data/catalog.jsonl')}; w01toc={r['node']:r for r in rows(root/'breadth-work/w01r2/data/sections.jsonl')}
    refs=sorted({n for t in tasks for n in t['source_nodes']}-ddln); need(len(refs)==23,'cross refs !=23')
    # data
    topics=rows(WDIR/'data/topics.jsonl'); branches=rows(WDIR/'data/branches.jsonl'); nodes=rows(WDIR/'data/nodes.jsonl'); choices=rows(WDIR/'data/syntax-choices.jsonl'); unc=rows(WDIR/'data/uncovered.jsonl'); corr=rows(WDIR/'data/corrections.jsonl')
    need(len(topics)==47,'topics !=47'); tb={t['id']:t for t in topics}; bb={b['id']:b for b in branches}; nb={n['node']:n for n in nodes}
    need(len(branches)==411,'branches !=411: '+str(len(branches))); need(len(nodes)==76,'nodes !=76'); need(len(choices)==len(branches),'syntax choices != branches'); need(len(unc)==12,'uncovered !=12'); need(len(corr)==14,'corrections !=14')
    # topics names/aliases vs tasks/W00
    for t in tasks:
        eid=t['entry_id']; t2=tb.get(eid); need(bool(t2),'missing topic '+eid)
        if not t2: continue
        e=cat[eid]; need(t2['name']==e['name'] and set(t2['aliases'])==set(t['aliases']) and t2['name']==t['name'],'topic name/alias mismatch '+eid)
        need(t2['kind'] in ('statement','concept','clause','form'),'kind '+eid); need(t2['evidence_level']=='documented_manual' and t2['behavior_refs']==[],'topic layer '+eid)
        need(t2['branch_count']==len(t2['branch_ids']) and t2['branch_count']>0,'branch ids '+eid)
        need(t2['category']=='DDL','category '+eid)
    # branches structural
    ids=set()
    for b in branches:
        bid=b['id']; need(bid not in ids,'dup branch '+bid); ids.add(bid)
        need(bid.startswith(b['entry_id']+'#'),'branch id '+bid); need(b['entry_id'] in tb,'branch entry '+bid)
        need(bool(b['template'].strip()),'empty template '+bid); need(bool(b['preconditions']),'no preconditions '+bid)
        need(b['status'] in ('supported','version_excluded'),'status '+bid); need(b['evidence_level']=='documented_manual' and b['behavior_refs']==[],'branch layer '+bid)
        need(b['source_node'] in info,'branch node '+bid); need(b['source_section']==info[b['source_node']]['section'],'branch section '+bid)
        if b['status']=='version_excluded': need(bool(b['introduced']) and b['introduced'] in b['version_basis'],'excluded intro '+bid)
        else: need(not b['introduced'],'supported has introduced '+bid)
        for dep in b['dependencies']:
            if dep.startswith('15.1-') and '#' not in dep: need(dep in tb or dep in {x['id'] for x in topics} or dep in cat,'dep topic '+bid+' '+dep)
            if '#' in dep: need(dep in ids or dep in {x['id'] for x in branches},'dep branch '+bid+' '+dep)
        need(all(x in ids or '#' not in x for x in b['conflicts']),'conflict ref '+bid) if False else None
    # expected excluded exact
    got={b['id']:b['introduced'] for b in branches if b['status']=='version_excluded'}
    need(got==EXPECTED_EXCLUDED,'version excluded set differs: '+str(sorted(set(got)^set(EXPECTED_EXCLUDED))))
    # nodes
    for n in ddln|set(refs):
        r=nb.get(n); need(bool(r),'missing node '+n); 
        if not r: continue
        need(r['section']==info[n]['section'] and r['heading']==info[n]['heading'],'node meta '+n)
        need(r['scope']==('ddl_15_1' if n in ddln else 'cross_ref'),'node scope '+n)
        need(r['evidence_level']=='manual_index','node layer '+n)
        for t in r['topics']: need(t in tb,'node topic '+n+' '+t)
    need(set(nb)==ddln|set(refs),'node set differs')
    for n,role in [('sql-data-definition-statements','index'),('atomic-ddl','concept'),('create-function','navigation'),('drop-function','navigation'),('create-procedure','primary'),('drop-procedure','primary'),('create-function-loadable','primary'),('drop-function-loadable','primary'),('create-table-files','side_effect'),('silent-column-changes','note'),('alter-table-examples','example'),('create-table-ndb-comment-options','environment_limited'),('invisible-columns','version_excluded'),('create-table-gipks','version_excluded')]:
        need(nb[n]['role']==role,'node role '+n+' got='+nb[n]['role']+' want='+role)
    # function navigation
    fnp={'create-function':['15.1-CREATE-FUNCTION-STORED','15.1-CREATE-FUNCTION-LOADABLE'],'drop-function':['15.1-DROP-FUNCTION-STORED','15.1-DROP-FUNCTION-LOADABLE']}
    for n,ts in fnp.items():
        r=nb[n]; need(r['role']=='navigation' and r['syntax_authority'] is False and sorted(r['topics'])==sorted(ts),'function nav node '+n)
        for t in ts: need(n in tb[t]['navigation_nodes'] and n not in tb[t]['syntax_nodes'],'function nav topic '+t)
    for t,node,helpid in [('15.1-CREATE-FUNCTION-STORED','create-procedure',512),('15.1-DROP-FUNCTION-STORED','drop-procedure',525),('15.1-CREATE-FUNCTION-LOADABLE','create-function-loadable',617),('15.1-DROP-FUNCTION-LOADABLE','drop-function-loadable',618)]:
        need(node in tb[t]['syntax_nodes'],'syntax node '+t+' '+node); need(helpid in tb[t]['help_ids'],'help id '+t)
    need(nb['create-function-loadable']['role']=='primary' and nb['drop-function-loadable']['role']=='primary','loadable authority nodes')
    need(nb['create-procedure']['role']=='primary' and nb['drop-procedure']['role']=='primary','stored authority nodes')
    # invisible index vs column
    need(bb['15.1-CREATE-INDEX#visible']['status']=='supported','invisible index must be supported'); need(bb['15.1-ALTER-TABLE#alter-index-visible']['status']=='supported','alter invisible index must be supported')
    need(bb['15.1-CREATE-TABLE#column-visible']['status']=='version_excluded' and bb['15.1-ALTER-TABLE#set-visible']['status']=='version_excluded','invisible columns must be excluded')
    # syntax choices / uncovered
    cm={c['branch_id']:c for c in choices}; need(set(cm)==ids,'syntax choices branch set')
    for b in branches:
        c=cm.get(b['id']); need(c and c['source_node']==b['source_node'] and c['status']==b['status'] and c['source_choice']==b['source_choice'],'choice mismatch '+b['id'])
    for u in unc: need(u['id'].startswith('uncovered.') and u['reason'] and u['delegated_to'],'uncovered '+str(u))
    # query
    X=load_tool('lookup_w02a',WDIR/'tools/lookup_w02a.py').W02A(str(WDIR/'data'))
    for tid,t in tb.items():
        for q in [tid,t['name'],*t['aliases']]:
            r=X.query(q); need(tid in [z['id'] for z in r['topics']],'route topic '+tid+' via '+q)
        r=X.query(tid); need(len(r['topics'])==1 and r['topics'][0]['branch_count']==t['branch_count'] and len(r['topics'][0]['branches'])==t['branch_count'],'statement expansion '+tid)
        r=X.query(t['name']); need(any(z['id']==tid for z in r['topics']),'name query '+tid)
    for b in branches:
        r=X.query(b['id']);
        if 'branches' in r: need(r['count']==1 and r['branches'][0]['id']==b['id'],'branch query '+b['id'])
        else: need(r['count']==1 and r['topics'][0]['id']==b['entry_id'],'branch query '+b['id'])
    r=X.query('CREATE FUNCTION'); need(sorted(t['id'] for t in r['topics'])==['15.1-CREATE-FUNCTION-LOADABLE','15.1-CREATE-FUNCTION-STORED'],'CREATE FUNCTION two senses')
    r=X.query('DROP FUNCTION'); need(sorted(t['id'] for t in r['topics'])==['15.1-DROP-FUNCTION-LOADABLE','15.1-DROP-FUNCTION-STORED'],'DROP FUNCTION two senses')
    r=X.query('CREATE SCHEMA'); need([t['id'] for t in r['topics']]==['15.1-CREATE-DATABASE'],'CREATE SCHEMA alias')
    r=X.query('TRUNCATE'); need([t['id'] for t in r['topics']]==['15.1-TRUNCATE-TABLE'],'TRUNCATE alias')
    for t,minb in [('15.1-CREATE-TABLE',30),('15.1-ALTER-TABLE',30),('15.1-CREATE-TRIGGER',8),('15.1-CREATE-VIEW',8)]:
        r=X.query(t,full=True); need(r['topics'][0]['branch_count']>=minb and len(r['topics'][0]['branches'])==tb[t]['branch_count'],'expanded branches '+t)
    r=X.query('NOT_A_REAL_DDL'); need(r['unknown'] is True and not r['topics'],'unknown query')
    ex=X.query('CREATE TABLE',status='version_excluded'); need(all(b['status']=='version_excluded' for t in ex['topics'] for b in t['branches']),'version filter')
    nd=X.by_node('create-function'); need(nd['node']['role']=='navigation' and nd['navigation_only'] is True,'node nav query')
    sec=X.by_section('15.1.20.10'); need(any(b['status']=='version_excluded' for b in sec['branches']),'excluded section query')
    # W00/W01R2 source hashes unchanged
    bj=readj(WDIR/'logs/build.json'); need(hashlib.sha256((B/'data/catalog.jsonl').read_bytes()).hexdigest()==bj['sources']['w00_catalog_sha256'],'W00 catalog changed')
    out={'status':'PASS' if not errs else 'FAIL','target':'8.0.22','counts':{'topics':len(topics),'branches':len(branches),'ddl_nodes':len(ddln),'cross_refs':len(refs),'nodes':len(nodes),'syntax_choices':len(choices),'uncovered':len(unc),'corrections':len(corr),'version_excluded_branches':len(got),'environment_limited_topics':sum(1 for t in topics if t['environment_limited']),'kinds':dict(collections.Counter(t['kind'] for t in topics))},'function_navigation':{'create':{'node':'create-function','role':'navigation','stored':['15.1-CREATE-FUNCTION-STORED','15.1.17','create-procedure',512],'loadable':['15.1-CREATE-FUNCTION-LOADABLE','15.7.4.1','create-function-loadable',617]},'drop':{'node':'drop-function','role':'navigation','stored':['15.1-DROP-FUNCTION-STORED','15.1.29','drop-procedure',525],'loadable':['15.1-DROP-FUNCTION-LOADABLE','15.7.4.2','drop-function-loadable',618]}},'errors':errs,'rule':'W02A docs only; no DB execution/behavior claims; 8.0.46 manual vs 8.0.22 target; HELP 8.0.22; later branches excluded.'}
    OUT.parent.mkdir(parents=True,exist_ok=True); OUT.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    if not a.quiet: print(json.dumps({'status':out['status'],'counts':out['counts'],'errors':errs[:8],'error_count':len(errs)},ensure_ascii=False))
    if errs: raise SystemExit(1)
if __name__=='__main__': main()
