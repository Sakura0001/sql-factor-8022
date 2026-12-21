"""W01 verification: independent re-enumeration + route/probe/layer checks. Read-only; writes only --out (default log)."""
import json, gzip, re, csv, collections, hashlib, sys, argparse, importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent; W=HERE.parent; ROOT=HERE.parents[2]
def readj(p): return json.loads(Path(p).read_text())
def rows(p): return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def norm(x): return ' '.join(str(x).upper().strip().rstrip(';').split())
def load_tool(name,path):
    spec=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--breadth'); ap.add_argument('--w01'); ap.add_argument('--out'); ap.add_argument('--root'); ap.add_argument('--quiet',action='store_true'); a=ap.parse_args()
    root=Path(a.root) if a.root else ROOT
    B=Path(a.breadth) if a.breadth else ROOT/'breadth-8022'; WDIR=Path(a.w01) if a.w01 else W; OUT=Path(a.out) if a.out else WDIR/'logs/verify.json'
    errs=[]; info={}
    def need(ok,msg):
        if not ok: errs.append(msg)
    # sources
    sources=readj(B/'sources.json'); hashes={}
    for src in sources['sources']:
        p=B/'official'/src['file']; h=hashlib.sha256(p.read_bytes()).hexdigest(); hashes[src['file']]=h; need(h==src['sha256'],'source hash mismatch '+src['file'])
    # independent Info census
    raw=gzip.open(B/'official/mysql-8.0.info.gz','rt',encoding='utf-8').read(); nodes={}
    for block in raw.split('\x1f'):
        if not block.lstrip().startswith('File:'): continue
        head,_,body=block.strip().partition('\n\n'); m=re.search(r'Node:\s*([^,\n]+)',head)
        if not m: continue
        node=m[1].strip(); up=re.search(r'  Up: ([^,\n]+)',head); h=(body.strip() or node).splitlines()[0].strip(); sec=re.match(r'^(\d+(?:\.\d+)*)\s',h)
        nodes[node]={'node':node,'heading':h,'section':sec[1] if sec else '','parent':up[1].strip() if up else ''}
    need(len(nodes)==2426,'info nodes != 2426')
    need(sum(1 for n in nodes.values() if n['section'].startswith('13.'))==55,'13 subsections')
    need(sum(1 for n in nodes.values() if n['section'].startswith('14.'))==93,'14 subsections')
    need(sum(1 for n in nodes.values() if n['section'].startswith('15.'))==251,'15 subsections')
    chap=[n for n in nodes.values() if n['section'].split('.')[0] in ('13','14','15')]; need(len(chap)==402,'13-15 nodes != 402')
    # W00 sections and W01 sections
    w00s={r['node']:r for r in rows(B/'data/sections.jsonl')}; need(set(w00s)==set(nodes),'W00 sections node set differs')
    w01s=rows(WDIR/'data/sections.jsonl'); w01map={r['node']:r for r in w01s}; need(len(w01s)==402 and set(w01map)==set(n['node'] for n in chap),'W01 sections != 402/13-15 set')
    for n in chap:
        r=w01map[n['node']]; need(r['section']==n['section'] and r['heading']==n['heading'],'W01 section heading mismatch '+n['node'])
    # catalog & W01
    cat={e['id']:e for e in rows(B/'data/catalog.jsonl')}; need(len(cat)==1043,'catalog != 1043')
    kinds=collections.Counter(e['kind'] for e in cat.values()); need(dict(kinds)=={'function':386,'type':37,'statement':221,'excluded':5,'syntax_alias':9,'loadable':5,'unresolved':20,'operator':47,'charset':41,'collation':272},'catalog kind counts '+str(dict(kinds)))
    wm=load_tool('lookup_w01',WDIR/'tools/lookup_w01.py'); X=wm.W01(str(B),str(WDIR))
    # functions prepare_only layer, 386 names
    fn=[e for e in cat.values() if e['kind']=='function']; need(len(fn)==386,'functions != 386')
    for e in fn:
        need(e.get('verification')=='prepare_only','function not prepare_only: '+e['id']); need((e.get('prepare') or {}).get('executed') is False,'function executed flag: '+e['id']); need(e.get('help_id') is not None,'function missing help: '+e['id'])
        need(X.eff[e['id']].get('verification')=='prepare_only','W01 upgraded function: '+e['id'])
    fnames=readj(root/'exports/mysql-8.0.22-functions/summary.json'); builtins=rows(root/'exports/mysql-8.0.22-functions/builtins.jsonl'); need({x['name'] for x in builtins}=={e['name'] for e in fn},'function snapshot names differ')
    # route all W00 names + aliases and corrections
    routes=0
    for e in cat.values():
        for name in [e['name'],e['id']]+list(e.get('aliases') or []):
            ids=[x['id'] for x in X.locate(name,e['kind'])]
            need(e['id'] in ids,'W00 route missing '+e['id']+' via '+name); routes+=1
    for tid,adds in X.alias_add.items():
        for al in adds:
            ids=[x['id'] for x in X.locate(al,X.cat[tid]['kind'])]
            need(tid in ids,'W01 added alias missing '+tid+' via '+al); routes+=1
    # probes: expected W00/W01 incremental state
    exp={
      'COUNT DISTINCT':['fn.COUNT'],'COUNT(DISTINCT)':['fn.COUNT'],'BLOB DATA TYPE':['13-BLOB'],
      'XA':sorted(['15.3-XA-START','15.3-XA-END','15.3-XA-PREPARE','15.3-XA-RECOVER','15.3-XA-COMMIT','15.3-XA-ROLLBACK']),
      'MERGE':[],'TRUE':[],'FALSE':[],'HELP COMMAND':[],'CHAR BYTE':['13-BINARY'],'CREATE SCHEMA':['15.1-CREATE-DATABASE'],
      'SHOW FIELDS':['15.7-SHOW-COLUMNS'],'GEOMCOLLECTION':['13-GEOMETRYCOLLECTION','fn.GEOMCOLLECTION'],
      'CREATE FUNCTION':['15.1-CREATE-FUNCTION-LOADABLE','15.1-CREATE-FUNCTION-STORED'],
      'DROP FUNCTION':['15.1-DROP-FUNCTION-LOADABLE','15.1-DROP-FUNCTION-STORED'],
      'INSERT':['15.2-INSERT','fn.INSERT'],'REPLACE':['15.2-REPLACE','fn.REPLACE'],'IF':['15.6-IF','fn.IF'],'VALUES':['15.2-VALUES','fn.VALUES'],
      'DATE':['13-DATE','fn.DATE'],'CHAR':['13-CHAR','fn.CHAR'],'YEAR':['13-YEAR','fn.YEAR'],'SET':['13-SET','15.7-SET'],
      'BINARY':sorted(['13-BINARY','charset.binary','collation.binary','op.operator_binary.BINARY']),
      'SHOW SLAVE STATUS':['15.7-SHOW-REPLICA-STATUS'],'SHOW REPLICA STATUS':['15.7-SHOW-REPLICA-STATUS'],
      'RESET SLAVE':['15.4-RESET-REPLICA'],'START SLAVE':['15.4-START-REPLICA'],'STOP SLAVE':['15.4-STOP-REPLICA'],'SHOW REPLICAS':['15.7-SHOW-REPLICAS'],
      'RESET REPLICA':['15.4-RESET-REPLICA'],'START REPLICA':['15.4-START-REPLICA'],'STOP REPLICA':['15.4-STOP-REPLICA'],
      'CHANGE MASTER TO':['15.4-CHANGE-MASTER-TO'],'CHANGE REPLICATION SOURCE TO':['excluded.15.4.2.3'],
      'INVISIBLE COLUMNS':['excluded.15.1.20.10'],'EXCEPT':['excluded.15.2.4'],'INTERSECT':['excluded.15.2.8'],
      'NOT_A_REAL_TOPIC_8022':[],
    }
    probe_out={}
    for q,want in exp.items():
        got=sorted(x['id'] for x in X.locate(q)); probe_out[q]=got; need(got==want,'probe '+q+' got '+str(got)+' want '+str(want))
    for q in ['MERGE','TRUE','FALSE','HELP COMMAND']:
        need(bool(X.gap(q)),'missing gap for '+q)
    need('gap.help.687' in [g['id'] for g in X.gap('MERGE')],'MERGE gap not 687')
    # help map
    hrows=readj(B/'official/help-8.0.22.json')['rows']; need(len(hrows)==688,'HELP != 688')
    hd=next(x for x in hrows if x['name']=='HELP_DATE'); need('2020-09-04' in hd['description'],'HELP_DATE changed')
    need('2020-10-19' in (B/'official/news-8-0-22.html').read_text(errors='ignore'),'release date missing')
    r6all=list(csv.DictReader(open(root/'sprint8022/output/manual-check.tsv'),delimiter='\t')); need(len(r6all)==293,'R6 manual-check !=293')
    rst=collections.Counter(x['state'] for x in r6all); need(dict(rst)=={'直接引用':260,'仅关联上级或下级':28,'版本排除':5},'R6 manual-check states '+str(dict(rst)))
    hm=rows(WDIR/'data/help-map.jsonl'); need(len(hm)==688,'help-map != 688'); need({x['help_id'] for x in hm}=={x['id'] for x in hrows},'help-map IDs differ')
    hp=collections.defaultdict(list)
    for e in cat.values():
        if e.get('help_id') is not None: hp[e['help_id']].append(e['id'])
    statuses=collections.Counter()
    for h in hm:
        statuses[h['status']]+=1
        need(sorted(h.get('w00_primary') or [])==sorted(hp.get(h['help_id'],[])),'help primary mismatch '+str(h['help_id']))
        for tid in h.get('proposed_links') or []: need(tid in cat,'help proposed unknown '+str(tid))
        need('description' not in h and 'body' not in h,'help-map contains body '+str(h['help_id']))
    need(dict(statuses)=={'metadata':2,'primary':575,'client_only':1,'out_of_scope_enterprise':9,'literal_gap':2,'alias_secondary':64,'manual_only':5,'out_of_scope_internal':29,'out_of_scope_storage_engine':1},'help status counts '+str(dict(statuses)))
    # sections: 64 unlinked, 0 missing direct R6 candidates, 64 excluded no support
    r6={r['section']:r for r in csv.DictReader(open(root/'sprint8022/output/manual-check.tsv'),delimiter='\t')}
    un=0; directmiss=0
    for r in w01s:
        if r['unmapped']: un+=1
        if r['r6_state']=='直接引用':
            for c in r['r6_candidates']:
                if c not in r['w00_linked'] and c not in r['w00_excluded']: directmiss+=1
    need(un==64,'unlinked sections != 64: '+str(un)); need(directmiss==0,'direct candidates missing: '+str(directmiss))
    for e in cat.values():
        if e['kind']=='excluded':
            need((not e.get('branches')) and not (e.get('citation')=='behavior'),'excluded has behavior: '+e['id'])
    # gaps/corrections
    gaps=rows(WDIR/'data/gaps.jsonl'); corr=rows(WDIR/'data/corrections.jsonl'); need(len({g['id'] for g in gaps})==len(gaps),'duplicate gap ids'); need(len({c['id'] for c in corr})==len(corr),'duplicate correction ids')
    need(len(gaps)==117,'gaps != 117: '+str(len(gaps))); need(len(corr)==80,'corrections != 80: '+str(len(corr)))
    need(sum(1 for g in gaps if g['type']=='section_unmapped')==64,'section gaps !=64')
    need(sum(1 for g in gaps if g['type']=='help_unresolved')==49,'help gaps !=49')
    need(any(g['id']=='gap.help.date' for g in gaps),'help date gap missing')
    need(any(c['type']=='alias_add' for c in corr) and sum(len(c['add'].get('aliases') or []) for c in corr if c['type']=='alias_add')==17,'alias adds !=17')
    # W01 tool probes
    h=X.help_topic(417); need(h and h['status']=='alias_secondary' and 'fn.COUNT' in h['proposed_links'],'help-topic 417 mapping')
    sec=X.section('15.1.20.8'); need(sec and any(e['id']=='15.1-GENERATED-COLUMN' for e in sec['entries']),'section 15.1.20.8 entries')
    # W00 integrity hashes
    for p,key in [(B/'data/catalog.jsonl','w00_catalog_sha256'),(B/'data/sections.jsonl','w00_sections_sha256')]:
        need(hashlib.sha256(p.read_bytes()).hexdigest()==readj(WDIR/'logs/build.json')['sources'][key],'W00 data changed '+str(p))
    out={'status':'PASS' if not errs else 'FAIL','target':'8.0.22','counts':{'info_nodes':len(nodes),'sections_13_15':len(w01s),'help_topics':len(hrows),'catalog_entries':len(cat),'functions':len(fn),'routes_checked':routes,'help_status':dict(statuses),'gaps':len(gaps),'corrections':len(corr),'section_unlinked':un},'probes':probe_out,'errors':errs,'edges':{'function_layer':'386 prepare_only; no behavior upgrade','help_layer':'HELP 8.0.22 documentation only; generated '+readj(WDIR/'logs/build.json')['help_date']+' vs release '+readj(WDIR/'logs/build.json')['release_date'],'manual_layer':'Info 8.0 series through 8.0.46; target 8.0.22','behavior_layer':'R6 only where branch citation=behavior with proof_scope; W01 unchanged'}}
    OUT.parent.mkdir(parents=True,exist_ok=True); OUT.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    if not a.quiet: print(json.dumps({'status':out['status'],'counts':out['counts'],'errors':errs[:8],'error_count':len(errs)},ensure_ascii=False))
    if errs: raise SystemExit(1)
if __name__=='__main__': main()
