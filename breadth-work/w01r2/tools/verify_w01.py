"""W01R2 verification: independent source re-enumeration + semantic HELP compare + 25 ambiguities + 6 old nodes + exclusion isolation/version-source + release WL #14171 + corrections/reverse + layers."""
import json, gzip, re, csv, collections, hashlib, sys, argparse, importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent; W=HERE.parent; ROOT=HERE.parents[2]; sys.path.insert(0,str(HERE)); import semantics as S
def readj(p): return json.loads(Path(p).read_text())
def rows(p): return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def norm(x): return ' '.join(str(x).upper().strip().rstrip(';').split())
def load_tool(name,path):
    spec=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
HELP_FIELDS=['help_id','name','category','url','url_node','manual_node','manual_section','node_resolution','w00_primary','w00_exact','w00_exact_or_alias','w01_added_alias_hits','primary_links','secondary_links','same_name_candidates','proposed_links','status','mapping_kind','instance_dependency','evidence_level','version_basis','source_layer','target']
EXPECTED_AMBIG=[28,30,31,33,36,109,120,179,181,304,305,306,307,308,309,310,311,494,512,525,539,544,624,682,683]
EXPECTED_LEGACY={80:('flow-control-functions','14.5'),81:('flow-control-functions','14.5'),82:('flow-control-functions','14.5'),83:('flow-control-functions','14.5'),617:('create-function','15.1.14'),618:('drop-function','15.1.26')}
EXPECTED_EXCLUDED={'15.2.4':(['excluded.15.2.4'],[]),'15.2.8':(['excluded.15.2.8'],[]),'15.4.2.3':(['excluded.15.4.2.3'],['15.4-CHANGE-MASTER-TO']),'15.1.20.10':(['excluded.15.1.20.10'],['15.1-AUTO-INCREMENT','15.1-CREATE-TABLE','15.2-SELECT','15.2-TABLE','15.7-SHOW-COLUMNS','15.7-SHOW-CREATE-TABLE']),'15.1.20.11':(['excluded.15.1.20.11'],['15.1-AUTO-INCREMENT','15.1-CREATE-TABLE'])}
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--breadth'); ap.add_argument('--w01'); ap.add_argument('--out'); ap.add_argument('--root'); ap.add_argument('--quiet',action='store_true'); a=ap.parse_args()
    B=Path(a.breadth) if a.breadth else ROOT/'breadth-8022'; WDIR=Path(a.w01) if a.w01 else W; root=Path(a.root) if a.root else ROOT; OUT=Path(a.out) if a.out else WDIR/'logs/verify.json'
    errs=[]
    def need(ok,msg):
        if not ok: errs.append(msg)
    # source hashes
    sources=readj(B/'sources.json')
    for src in sources['sources']:
        need(hashlib.sha256((B/'official'/src['file']).read_bytes()).hexdigest()==src['sha256'],'source hash mismatch '+src['file'])
    # independent Info parse
    raw=gzip.open(B/'official/mysql-8.0.info.gz','rt',encoding='utf-8').read(); nodes={}
    for block in raw.split('\x1f'):
        if not block.lstrip().startswith('File:'): continue
        head,_,body=block.strip().partition('\n\n'); m=re.search(r'Node:\s*([^,\n]+)',head)
        if not m: continue
        node=m[1].strip(); up=re.search(r'  Up: ([^,\n]+)',head); h=(body.strip() or node).splitlines()[0].strip(); sec=re.match(r'^(\d+(?:\.\d+)*)\s',h)
        nodes[node]={'node':node,'heading':h,'section':sec[1] if sec else '','parent':up[1].strip() if up else ''}
    need(len(nodes)==2426,'info nodes !=2426'); need(sum(1 for n in nodes.values() if n['section'].startswith('13.'))==55,'13 subsections'); need(sum(1 for n in nodes.values() if n['section'].startswith('14.'))==93,'14 subsections'); need(sum(1 for n in nodes.values() if n['section'].startswith('15.'))==251,'15 subsections')
    chap=[n for n in nodes.values() if n['section'].split('.')[0] in ('13','14','15')]; need(len(chap)==402,'13-15 nodes !=402')
    cat={e['id']:e for e in rows(B/'data/catalog.jsonl')}; need(len(cat)==1043,'catalog !=1043'); toc={r['node']:r for r in rows(B/'data/sections.jsonl')}; need(set(toc)==set(nodes),'W00 sections differ')
    # expected help
    eh=S.resolve_help(B); em={h['help_id']:h for h in eh}; need(len(eh)==688,'expected help !=688')
    hm=rows(WDIR/'data/help-map.jsonl'); am={h['help_id']:h for h in hm}; need(len(hm)==688 and set(am)==set(em),'help-map IDs differ')
    for hid,h in am.items():
        e=em[hid]
        for k in HELP_FIELDS: need(h.get(k)==e.get(k),f'help {hid} {k} mismatch: got={h.get(k)} expected={e.get(k)}')
        need('description' not in h and 'body' not in h,f'help {hid} contains body')
        need(h.get('evidence_level')=='documented_help',f'help {hid} evidence_level not documented_help')
    amb=[hid for hid,h in am.items() if h['primary_links'] and h['same_name_candidates']]; need(sorted(amb)==EXPECTED_AMBIG,'25 ambiguous primary set differs: '+str(sorted(amb)))
    for hid in EXPECTED_AMBIG:
        h=am[hid]; need(h['primary_links']==h['w00_primary'] and not h['secondary_links'],f'help {hid} primary not W00 primary'); need(sorted(h['same_name_candidates'])==sorted(set(h['w00_exact']+h['w01_added_alias_hits'])-set(h['primary_links'])),f'help {hid} candidates')
    # no-primary stats / corrected claim
    no_primary=[h for h in hm if not h['w00_primary']]; w0ex=[h for h in no_primary if h['w00_exact']]; addonly=[h for h in no_primary if h['w01_added_alias_hits'] and not h['w00_exact']]
    need(len(no_primary)==113 and len(w0ex)==53 and len(addonly)==11,'no-primary counts 113/53/11 got '+str((len(no_primary),len(w0ex),len(addonly))))
    need(sum(1 for h in hm if h['status']=='alias_secondary')==64,'alias_secondary !=64'); need(sum(1 for h in hm if h['status']=='primary')==575,'primary !=575')
    # specific semantic cases
    for hid,prim,cand in [(54,['op.operator_equal.='],['op.operator_assign-equal.=']),(65,['op.operator_in.IN()'],['15.2-IN-SUBQUERY']),(66,['op.operator_not-in.NOT IN()'],['15.2-IN-SUBQUERY']),(684,['15.8-DESCRIBE','15.8-EXPLAIN'],[]),(81,['fn.IF'],[]),(120,['fn.TRUNCATE'],['15.1-TRUNCATE-TABLE']),(181,['fn.ASCII'],['charset.ascii']),(539,['15.2-INSERT'],['fn.INSERT']),(494,['fn.VALUES'],['15.2-VALUES']),(512,['15.1-CREATE-FUNCTION-STORED'],['15.1-CREATE-FUNCTION-LOADABLE']),(525,['15.1-DROP-FUNCTION-STORED'],['15.1-DROP-FUNCTION-LOADABLE']),(624,['15.7-SET'],['13-SET'])]:
        h=am[hid]; gotp=h['primary_links'] if h['primary_links'] else h['secondary_links']
        need(gotp==prim and h['same_name_candidates']==cand,f'help {hid} semantic got={gotp}/{h["same_name_candidates"]} want={prim}/{cand}')
    # six old HELP nodes; local semantic + reverse
    sections=rows(WDIR/'data/sections.jsonl'); sm={r['node']:r for r in sections}; need(len(sections)==402 and set(sm)==set(n['node'] for n in chap),'sections !=402')
    for hid,(node,sec) in EXPECTED_LEGACY.items():
        h=am[hid]; need(h['manual_node']==node and h['manual_section']==sec and h['node_resolution']=='legacy_url_remap' and h['url_node'] in S.LEGACY_NODE,f'legacy help {hid} node mismatch {h["manual_node"]}/{h["manual_section"]}')
        need(hid in sm[node]['legacy_help_ids'] and hid in sm[node]['help_topic_ids'],f'legacy reverse missing {hid} on {node}')
        need(node in toc and toc[node]['section']==sec,'legacy target section missing '+node)
    need(S.LEGACY_NODE=={'control-flow-functions':'flow-control-functions','create-function-udf':'create-function','drop-function-udf':'drop-function'},'legacy map changed')
    # literals
    for hid in [13,14]:
        need(am[hid]['manual_node']=='boolean-literals' and am[hid]['manual_section']=='11.1.6',f'literal help {hid} node/section wrong')
    # sections direct/related/excluded expected from W00/R6
    r6={r['section']:r for r in csv.DictReader(open(root/'sprint8022/output/manual-check.tsv'),delimiter='\t')}; need(len(r6)==293,'R6 manual-check !=293')
    links=collections.defaultdict(list); excl=collections.defaultdict(list)
    for e in cat.values():
        for n in e['manual_nodes']: links[n].append(e['id'])
        for n in e['excluded_nodes']: excl[n].append(e['id'])
    expected_help_ids=collections.defaultdict(list)
    for h in eh:
        if h['manual_node']: expected_help_ids[h['manual_node']].append(h['help_id'])
    un=0
    for n in chap:
        node=n['node']; r=sm[node]; rl=r6.get(n['section']); wl=sorted(set(links[node])); we=sorted(set(excl[node])); rc=[x for x in (rl['candidates'].split(',') if rl else []) if x]
        d=rc if rl and rl['state']=='直接引用' else []; rel=[x for x in wl if x not in d]; ex,rex=S.excluded_for(cat,node)
        need(r['w00_linked']==wl and r['w00_excluded']==we,f'section {node} W00 links differ')
        need(r['direct_entry_ids']==d and r['related_entry_ids']==rel,f'section {node} direct/related differ')
        need(r['excluded_entry_ids']==ex and r['related_excluded_ids']==rex,f'section {node} excluded info differ')
        need(r['legacy_help_ids']==S.LEGACY_HELP_IDS.get(node,[]),f'section {node} legacy ids differ')
        need(r['help_topic_ids']==sorted(expected_help_ids.get(node,[])),f'section {node} help ids differ')
        need(r['unmapped']==(not wl and not we),f'section {node} unmapped flag')
        if r['unmapped']:
            un+=1; need(bool(r['unmapped_reason']),f'section {node} missing reason')
        if ex:
            need(not wl and not d and not rel,f'excluded section {node} has normal links')
    need(un==64,'unlinked sections !=64: '+str(un))
    # release diff
    gaps=rows(WDIR/'data/gaps.jsonl'); corr=rows(WDIR/'data/corrections.jsonl')
    rel=rows(WDIR/'data/release-diff.jsonl'); rm={r['id']:r for r in rel}; release_count=len(rel); need(release_count==3,'release-diff !=3')
    news=(B/'official/news-8-0-22.html').read_text(errors='ignore'); ntxt=norm(re.sub(r'<[^>]+>',' ',news))
    plain=' '.join(re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',news)).split())
    need('8.0.22' in ntxt and '2020-10-19' in news,'release date missing')
    # Validate the five replication pairs belong to the same release-note item WL #14171 (lines 568-624), not WL #14175.
    start=plain.find('From MySQL 8.0.22, the statements START SLAVE'); end=plain.find('(WL #14171)',start)
    seg=plain[start:end+len('(WL #14171)')] if start>=0 and end>start else ''
    need(bool(seg) and 'WL #14171' in seg,f'release note item WL #14171 not found at same item; start={start} end={end}')
    need('WL #14175' not in seg and 'group_replication' not in seg,'replication segment includes WL #14175/group_replication item')
    need(rm['rel.8.0.22.replication'].get('wl')=='14171' and '14171' in rm['rel.8.0.22.replication'].get('source','') and '14175' not in rm['rel.8.0.22.replication'].get('source',''),'release-diff source WL wrong')
    need('568-624' in rm['rel.8.0.22.replication'].get('source',''),'release-diff line range wrong')
    rp=rm['rel.8.0.22.replication']['pairs']; need(len(rp)==5,'replica pairs !=5')
    for pair in rp:
        hid=pair['help_id']; h=am[hid]; e=cat[pair['w00_entry']]
        need(f'Instead of {pair["old"]} use {pair["new"]}' in seg,f'release alias sentence not in WL #14171 item: {pair}')
        need('WL #14175' not in ' '.join(str(c.get('reason','')) for c in corr if c.get('type')=='release_alias'),'release alias correction misattributes WL #14175')
        need(h['name']==pair['old'] and pair['w00_entry'] in h['primary_links'],f'replica help {hid} mapping')
        need(e['help_id']==hid and pair['old'] in e['aliases'],f'replica W00 entry {pair["w00_entry"]} mapping')
        need(pair['new'] not in {x['name'] for x in eh},f'new replica name unexpectedly a HELP topic {pair["new"]}')
        oldn=S.node_from_url({'url':h['url']}); need(oldn in toc and S.LEGACY_NODE.get(oldn,oldn)==h['manual_node'],f'replica old local node {hid}')
    need('WL #14175' not in ' '.join(str(g.get('reason','')) for g in gaps if g.get('id')=='gap.help.date') or 'WL #14175 is a separate' in ' '.join(str(g.get('reason','')) for g in gaps if g.get('id')=='gap.help.date'),'gap date misattributes WL')
    need(rm['rel.8.0.22.change-master']['old']=='CHANGE MASTER TO' and rm['rel.8.0.22.change-master']['new_excluded']=='CHANGE REPLICATION SOURCE TO','change master release row')
    need(rm['rel.8.0.22.change-master']['excluded_entry']=='excluded.15.4.2.3','change master excluded entry')
    need(rm['rel.8.0.22.help-date']['days_before']==45,'HELP date diff')
    # gaps/corrections
    gaps=rows(WDIR/'data/gaps.jsonl'); corr=rows(WDIR/'data/corrections.jsonl'); need(len(gaps)==117,'gaps !=117: '+str(len(gaps))); need(len(corr)==85,'corrections !=85: '+str(len(corr)))
    need(len({g['id'] for g in gaps})==len(gaps) and len({c['id'] for c in corr})==len(corr),'duplicate gap/correction ids')
    need(sum(1 for g in gaps if g['type']=='section_unmapped')==64,'section gaps'); need(sum(1 for g in gaps if g['type']=='help_unresolved')==49,'help gaps')
    for hid in [13,14]:
        g=next((x for x in gaps if x['help_id']==hid),None); need(g and g['manual_node']=='boolean-literals' and g['manual_section']=='11.1.6',f'literal gap {hid}')
    need(sum(1 for c in corr if c['type']=='alias_add')==16 and sum(len(c['add'].get('aliases') or []) for c in corr if c['type']=='alias_add')==17,'alias corrections')
    need(sum(1 for c in corr if c['type']=='help_secondary')==64,'help secondary corrections'); need(sum(1 for c in corr if c['type']=='release_alias')==5,'release alias corrections')
    alias_actual={c['target_entry']:list(c['add'].get('aliases') or []) for c in corr if c['type']=='alias_add'}
    alias_expected={k:list(v) for k,v in S.ALIAS_ADD.items()}
    need(alias_actual==alias_expected,'correction alias_add mapping differs from trusted alias set')
    hs_actual={c['help_id']:list(c['add'].get('links') or []) for c in corr if c['type']=='help_secondary'}
    hs_expected={h['help_id']:list(h['secondary_links']) for h in eh if h['secondary_links']}
    need(hs_actual==hs_expected,'correction help_secondary links mismatch: extra/missing/wrong')
    for hid in sorted(set(hs_actual)|set(hs_expected)):
        if hs_actual.get(hid)!=hs_expected.get(hid): need(False,f'correction corr.help.{hid} links got={hs_actual.get(hid)} expected={hs_expected.get(hid)}')
    ra_actual={c['help_id']:(c.get('old'),c.get('new'),c.get('target_entry')) for c in corr if c['type']=='release_alias'}
    ra_expected={p['help_id']:(p['old'],p['new'],p['w00_entry']) for p in S.REPLICA_PAIRS}
    need(ra_actual==ra_expected,'release_alias corrections differ')
    # layers / functions / excluded behavior
    for e in cat.values():
        if e['kind']=='function':
            need(e.get('verification')=='prepare_only' and (e.get('prepare') or {}).get('executed') is False,'function layer '+e['id'])
        if e['kind']=='excluded':
            need(not e.get('branches') and e.get('citation')!='behavior','excluded has behavior '+e['id'])
    for h in hm:
        need(h['evidence_level']=='documented_help','help evidence layer '+str(h['help_id']))
    # lookup behavior
    X=load_tool('lookup_w01',WDIR/'tools/lookup_w01.py').W01(str(B),str(WDIR))
    expected_rev=collections.defaultdict(list)
    for h in eh:
        for tid in h['secondary_links']: expected_rev[tid].append(h['help_id'])
    for eid in X.eff:
        need(X.eff[eid]['w01']['help_secondary']==sorted(expected_rev.get(eid,[])),f'reverse help_secondary mismatch {eid}: got={X.eff[eid]["w01"]["help_secondary"]} expected={sorted(expected_rev.get(eid,[]))}')
    need(X.eff['fn.SUM']['w01']['help_secondary']==[],'fn.SUM reverse polluted by help_secondary')
    need(417 in X.eff['fn.COUNT']['w01']['help_secondary'],'fn.COUNT reverse missing 417')
    h417=X.help_topic(417); need('error' not in h417 and [e['id'] for e in h417['entries']]==['fn.COUNT'],'help 417 entries wrong')
    routes=0
    for e in cat.values():
        for name in [e['name'],e['id'],*(e.get('aliases') or [])]:
            ids=[z['id'] for z in X.locate(name,e['kind'])]; need(e['id'] in ids,'route missing '+e['id']+' via '+name); routes+=1
    for tid,adds in X.alias_add.items():
        for al in adds:
            ids=[z['id'] for z in X.locate(al,cat[tid]['kind'])]; need(tid in ids,'added alias missing '+tid+' via '+al); routes+=1
    need(routes==2669,'routes !=2669: '+str(routes))
    exp={'COUNT DISTINCT':['fn.COUNT'],'COUNT(DISTINCT)':['fn.COUNT'],'BLOB DATA TYPE':['13-BLOB'],'XA':sorted(['15.3-XA-START','15.3-XA-END','15.3-XA-PREPARE','15.3-XA-RECOVER','15.3-XA-COMMIT','15.3-XA-ROLLBACK']),'MERGE':[],'CHAR BYTE':['13-BINARY'],'CREATE SCHEMA':['15.1-CREATE-DATABASE'],'SHOW FIELDS':['15.7-SHOW-COLUMNS'],'GEOMCOLLECTION':['13-GEOMETRYCOLLECTION','fn.GEOMCOLLECTION'],'CREATE FUNCTION':['15.1-CREATE-FUNCTION-LOADABLE','15.1-CREATE-FUNCTION-STORED'],'DROP FUNCTION':['15.1-DROP-FUNCTION-LOADABLE','15.1-DROP-FUNCTION-STORED'],'INSERT':['15.2-INSERT','fn.INSERT'],'REPLACE':['15.2-REPLACE','fn.REPLACE'],'IF':['15.6-IF','fn.IF'],'VALUES':['15.2-VALUES','fn.VALUES'],'DATE':['13-DATE','fn.DATE'],'CHAR':['13-CHAR','fn.CHAR'],'YEAR':['13-YEAR','fn.YEAR'],'SET':['13-SET','15.7-SET'],'BINARY':sorted(['13-BINARY','charset.binary','collation.binary','op.operator_binary.BINARY']),'SHOW SLAVE STATUS':['15.7-SHOW-REPLICA-STATUS'],'SHOW REPLICA STATUS':['15.7-SHOW-REPLICA-STATUS'],'RESET SLAVE':['15.4-RESET-REPLICA'],'START SLAVE':['15.4-START-REPLICA'],'STOP SLAVE':['15.4-STOP-REPLICA'],'SHOW REPLICAS':['15.7-SHOW-REPLICAS'],'CHANGE MASTER TO':['15.4-CHANGE-MASTER-TO'],'CHANGE REPLICATION SOURCE TO':['excluded.15.4.2.3'],'INVISIBLE COLUMNS':['excluded.15.1.20.10'],'EXCEPT':['excluded.15.2.4'],'INTERSECT':['excluded.15.2.8'],'NOT_A_REAL_TOPIC_8022':[]}
    for q,want in exp.items():
        got=sorted(e['id'] for e in X.locate(q)); need(got==want,'probe '+q+' got '+str(got)+' want '+str(want))
    for hid in [28,54,81,120,181,304,512,539,624,684]:
        h=X.help_topic(hid); need('error' not in h,f'lookup help {hid} error {h.get("error")}')
        if 'error' not in h:
            need([e['id'] for e in h['entries']]==h['primary_links']+h['secondary_links'],f'lookup help {hid} entries not semantic'); need(all(e['id'] in h['same_name_candidates'] for e in h['candidate_entries']),f'lookup help {hid} candidates')
    # excluded pages isolated
    for sec,(ex,rel_ids) in EXPECTED_EXCLUDED.items():
        entry=ex[0]; exp=S.EXCLUDED_EXPECTED[entry]; d=(cat[entry].get('detail') or {})
        need(d.get('introduced')==exp['introduced'],f'excluded {entry} introduced mismatch: got={d.get("introduced")} expected={exp["introduced"]}')
        need(d.get('source')==exp['source'],f'excluded {entry} source mismatch: got={d.get("source")} expected={exp["source"]}')
        node=cat[entry].get('excluded_nodes',[None])[0]
        keys=[sec,entry,cat[entry]['name'],node,*cat[entry].get('aliases',[])]
        for key in keys:
            if not key: continue
            for full in (False,True):
                o=X.section(key,full=full); js=json.dumps(o,ensure_ascii=False) if o else ''
                need(bool(o) and o.get('version_excluded') is True and o.get('behavior_excluded') is True,f'excluded section {sec} key={key} full={full} not flagged')
                need(o.get('entries')==[] and o.get('direct_entries')==[] and o.get('related_entries')==[],f'excluded section {sec} key={key} full={full} exposes entries')
                need(sorted(o.get('excluded_entry_ids') or [])==ex and sorted(o.get('related_ids') or [])==rel_ids,f'excluded section {sec} key={key} IDs differ')
                need(exp['introduced'] in js and exp['source'] in js,f'excluded section {sec} key={key} full={full} missing introduced/source')
                need('"branches"' not in js,f'excluded section {sec} key={key} full={full} has branches key')
        for q in [entry,cat[entry]['name'],*cat[entry].get('aliases',[])]:
            es=X.locate(q); need(entry in [e['id'] for e in es],f'excluded locate missing {entry} via {q}')
            for full in (False,True):
                item=next((X.summarize(e,full) for e in es if e['id']==entry),{}); js=json.dumps(item,ensure_ascii=False)
                need(exp['introduced'] in js and exp['source'] in js,f'excluded summarize {entry} full={full} missing introduced/source')
    o=X.section('15.1.20.8',full=True); need([e['id'] for e in o['entries']]==['15.1-GENERATED-COLUMN'],'normal section entries not direct only'); need(o['related_entries'] and all(e['id'] not in ('15.1-GENERATED-COLUMN',) for e in o['related_entries']),'normal related entries')
    # W00 unchanged hashes
    bj=readj(WDIR/'logs/build.json'); need(hashlib.sha256((B/'data/catalog.jsonl').read_bytes()).hexdigest()==bj['sources']['w00_catalog_sha256'],'W00 catalog changed'); need(hashlib.sha256((B/'data/sections.jsonl').read_bytes()).hexdigest()==bj['sources']['w00_sections_sha256'],'W00 sections changed')
    out={'status':'PASS' if not errs else 'FAIL','target':'8.0.22','counts':{'info_nodes':len(nodes),'sections_13_15':len(sections),'help_topics':len(hm),'catalog_entries':len(cat),'functions':386,'routes_checked':routes,'help_status':dict(collections.Counter(h['status'] for h in hm)),'help_primary_with_candidates':len(amb),'no_primary':len(no_primary),'no_primary_w00_exact':len(w0ex),'no_primary_added_alias_only':len(addonly),'legacy_help_ids':sorted(EXPECTED_LEGACY),'sections_unlinked':un,'gaps':len(gaps),'corrections':len(corr),'release_diff':release_count,'excluded_isolated':list(EXPECTED_EXCLUDED)},'errors':errs,'layers':{'manual':'8.0 series 8.0.46; target 8.0.22','help':'8.0.22 HELP 2020-09-04 (45 days before 2020-10-19 release)','prepare_only':'386 functions; no execution','behavior':'R6 only; W01R2 unchanged'}}
    OUT.parent.mkdir(parents=True,exist_ok=True); OUT.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    if not a.quiet: print(json.dumps({'status':out['status'],'counts':out['counts'],'errors':errs[:8],'error_count':len(errs)},ensure_ascii=False))
    if errs: raise SystemExit(1)
if __name__=='__main__': main()
