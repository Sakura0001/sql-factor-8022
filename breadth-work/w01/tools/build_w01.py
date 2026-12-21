"""W01 independent census: Info 13/14/15, HELP 688, R6 manual-check, W00 catalog and function snapshot.
Reads W00/official read-only; writes only breadth-work/w01/data/ and logs/build.json. Does not copy manual/HELP body text."""
import json, gzip, re, csv, collections, hashlib, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]; B=ROOT/'breadth-8022'; W=ROOT/'breadth-work/w01'; D=W/'data'; L=W/'logs'
TARGET='8.0.22'; MANUAL_SCOPE='8.0 series through 8.0.46'; HELP_DATE='2020-09-04'; RELEASE_DATE='2020-10-19'
def readj(p): return json.loads(Path(p).read_text())
def rows(p): return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def tsv(p): return list(csv.DictReader(open(p),delimiter='\t'))
def jl(p,rows):
    p.parent.mkdir(parents=True,exist_ok=True); p.write_text(''.join(json.dumps(x,ensure_ascii=False,sort_keys=False)+'\n' for x in rows))
def norm(x): return ' '.join(str(x).upper().strip().rstrip(';').split())
# ---- independent Info parse ----
raw=gzip.open(B/'official/mysql-8.0.info.gz','rt',encoding='utf-8').read()
info={}
for block in raw.split('\x1f'):
    if not block.lstrip().startswith('File:'): continue
    head,_,body=block.strip().partition('\n\n')
    m=re.search(r'Node:\s*([^,\n]+)',head)
    if not m: continue
    node=m[1].strip(); up=re.search(r'  Up: ([^,\n]+)',head); h=(body.strip() or node).splitlines()[0].strip()
    sec=re.match(r'^(\d+(?:\.\d+)*)\s',h)
    info[node]={'node':node,'heading':h,'section':sec[1] if sec else '','parent':up[1].strip() if up else ''}
assert len(info)==2426, len(info)
def in_1315(n): return n['section'].split('.')[0] in ('13','14','15')
chap=[n for n in info.values() if in_1315(n)]
assert len(chap)==402
assert {c:sum(1 for n in info.values() if n['section'].startswith(c+'.')) for c in ('13','14','15')}=={'13':55,'14':93,'15':251}
# ---- W00 data ----
cat=rows(B/'data/catalog.jsonl'); toc={r['node']:r for r in rows(B/'data/sections.jsonl')}
assert set(toc)==set(info)
for n,v in info.items():
    t=toc[n]; assert t['section']==v['section'] and t['heading']==v['heading'] and t['parent']==v['parent'], (n,v,t)
catalog={e['id']:e for e in cat}
# ---- R6 manual-check ----
r6={r['section']:r for r in tsv(ROOT/'sprint8022/output/manual-check.tsv')}
# ---- HELP ----
helpdata=readj(B/'official/help-8.0.22.json'); hrows=helpdata['rows']; assert helpdata['version']=='8.0.22' and len(hrows)==688
help_date_row=next(x for x in hrows if x['name']=='HELP_DATE'); assert HELP_DATE in help_date_row['description']
# ---- function snapshot ----
fns=readj(ROOT/'exports/mysql-8.0.22-functions/summary.json'); builtins=rows(ROOT/'exports/mysql-8.0.22-functions/builtins.jsonl')
fn_names={x['name'] for x in builtins}; cat_fn={e['name'] for e in cat if e['kind']=='function'}
assert fn_names==cat_fn and len(fn_names)==386, (len(fn_names),len(cat_fn))
# ---- alias additions / corrections ----
ALIAS_ADD={
 'fn.COUNT':['COUNT DISTINCT','COUNT(DISTINCT)'],
 '13-BLOB':['BLOB DATA TYPE'],
 '15.3-XA-START':['XA'],'15.3-XA-END':['XA'],'15.3-XA-PREPARE':['XA'],'15.3-XA-RECOVER':['XA'],'15.3-XA-COMMIT':['XA'],'15.3-XA-ROLLBACK':['XA'],
 'op.operator_between.BETWEEN ... AND ...':['BETWEEN AND'],
 'op.operator_not-between.NOT BETWEEN ... AND ...':['NOT BETWEEN'],
 'op.operator_minus.-':['- BINARY'],
 'op.operator_unary-minus.-':['- UNARY'],
 'op.operator_assign-value.:=':['ASSIGN-VALUE'],
 'op.operator_assign-equal.=':['ASSIGN-EQUAL'],
 'op.operator_binary.BINARY':['BINARY OPERATOR'],
 'op.operator_case.CASE':['CASE OPERATOR'],
}
for tid,adds in ALIAS_ADD.items():
    assert tid in catalog, tid
    for a in adds: assert a.strip(), (tid,a)
# effective entries: W00 + aliases only (no overwrite)
eff={}
for e in cat:
    x=dict(e); x['aliases']=list(e.get('aliases') or []); eff[e['id']]=x
for tid,adds in ALIAS_ADD.items():
    for a in adds:
        if a not in eff[tid]['aliases']: eff[tid]['aliases'].append(a)
def locate(name,kind=None):
    q=norm(name); out=[]
    for e in eff.values():
        if kind and e['kind']!=kind: continue
        keys=[e['name'],e['id'],*e['aliases']]
        if q in {norm(k) for k in keys}: out.append(e['id'])
    return sorted(out)
def node_from_help(r):
    u=r.get('url','').strip(); return u.rstrip('/').split('/')[-1].replace('.html','') if u else ''
# help topics that are manual-only / out-of-scope / metadata / literal / client
MANUAL_ONLY={49:'gis-geometry-class-hierarchy',50:'gis-class-geometry',51:'gis-data-formats',52:'creating-spatial-columns',53:'creating-spatial-indexes'}
LITERAL={'TRUE','FALSE'}; META={'HELP_DATE','HELP_VERSION'}; CLIENT={'HELP COMMAND'}; STORAGE={'MERGE'}
# special group XA after alias: detected by hits
# ---- sections ----
links=collections.defaultdict(list); excl=collections.defaultdict(list)
for e in cat:
    for n in e['manual_nodes']: links[n].append(e['id'])
    for n in e['excluded_nodes']: excl[n].append(e['id'])
def unlinked_reason(v):
    s=v['section']; h=v['heading']; r=r6.get(s)
    if s in ('13','14','15') or re.match(r'^(13\.[1-4]|14\.\d+|15\.\d+)$',s) and not re.match(r'^15\.\d+\.',s): return 'chapter_or_category_index'
    if s in ('13.4.2.1','13.4.2.4','13.4.2.6','13.4.2.10','13.4.2.12'): return 'abstract_spatial_class_no_concrete_type_entry'
    if s=='15.3.8': return 'parent_of_xa_statements_linked_at_child_15.3.8.1'
    if s=='15.1.9.3': return 'examples_only_node'
    if s=='15.1.20.12': return 'ndb_comment_options_manual_only_no_entry'
    if r and r['state']=='仅关联上级或下级': return 'r6_parent_child_context_only'
    if s.startswith('14.9.'): return 'fulltext_section_manual_only_no_public_function_entry'
    if s.startswith('14.16.'): return 'spatial_analysis_section_parent_no_direct_entry'
    if s.startswith('14.18.'): return 'replication_functions_section_no_entry'
    if s.startswith('14.19.'): return 'aggregate_group_by_section_manual_only'
    if s.startswith('14.20.') or s=='14.20': return 'window_section_parent_manual_only'
    if s.startswith('14.22'): return 'internal_functions_section_not_public'
    if s.startswith('14.24'): return 'precision_math_section_manual_only'
    return 'manual_section_without_direct_entry'
sections=[]
for n,v in info.items():
    if not in_1315(v): continue
    wl=sorted(set(links[n])); we=sorted(set(excl[n]))
    r=r6.get(v['section']); rc=[x for x in (r['candidates'].split(',') if r else []) if x]
    direct=rc if r and r['state']=='直接引用' else []
    rel=[x for x in wl if x not in direct]
    help_ids=[x['id'] for x in hrows if node_from_help(x)==n]
    layers=dict(collections.Counter((catalog[i].get('verification') or 'unknown') for i in wl))
    if not wl and not we: dep='none_unlinked'
    elif we and not wl: dep='version_excluded_only'
    elif len(layers)>1: dep='mixed_r6_prepare_inventory_manual'
    elif 'branch_specific' in layers: dep='r6_branch_specific'
    elif 'prepare_only' in layers: dep='prepare_only'
    elif 'inventory_only' in layers: dep='inventory_only'
    elif 'manual_only' in layers: dep='manual_only'
    else: dep='other'
    row={'id':'sec.'+(v['section'] or ('node.'+n)),'node':n,'section':v['section'],'heading':v['heading'],'chapter':v['section'].split('.')[0] if v['section'] else '', 'parent':v['parent'],'in_scope_13_15':True,
         'w00_linked':wl,'w00_excluded':we,'r6_state':r['state'] if r else None,'r6_candidates':rc,'direct':'直接引用'==(r['state'] if r else None),'related':rel,
         'entry_layers':layers,'instance_dependency':dep,'help_topic_ids':help_ids,'unmapped':not wl and not we,'unmapped_reason':unlinked_reason(v) if not wl and not we else None,
         'source_layer':'manual_8_0_2_series' if False else 'manual_8_0_series','version_basis':MANUAL_SCOPE,'target':TARGET,'evidence_level':'manual_index'}
    sections.append(row)
assert len(sections)==402
# full 2426 sections too? W01 focus 13-15; deliver 402 with chapter scope; compare full source separately.
# ---- help-map ----
help_rows=[]; corr=[]; gaps=[]
help_primary=collections.defaultdict(list)
for e in cat:
    if e.get('help_id') is not None: help_primary[e['help_id']].append(e['id'])
for r in hrows:
    hid=r['id']; name=r['name']; catg=r['category']; node=node_from_help(r); prim=sorted(help_primary.get(hid,[])); hits=locate(name)
    proposed=[]; status='unmapped'; note=''; resolution=None
    if prim:
        status='primary'; proposed=sorted(set(prim+hits)); note='W00 help_id primary link'
    elif hits:
        status='alias_secondary'; proposed=hits; note='W00 name/alias exact match; no primary help_id'
        corr.append({'id':f'corr.help.{hid}','type':'help_secondary','help_id':hid,'help_name':name,'add':{'help_id':hid,'links':hits},'manual_node':node,'manual_section':toc.get(node,{}).get('section'),'reason':'8.0.22 HELP topic maps to existing W00 entry by name/alias; W00 help_id was null','evidence_level':'documented_help+manual','version_basis':'HELP 8.0.22; manual 8.0 series','target':TARGET})
    elif hid in MANUAL_ONLY:
        status='manual_only'; node=MANUAL_ONLY[hid]; note='HELP topic is manual concept; no W00 entry; map to section only'
    elif name in LITERAL:
        status='literal_gap'; note='boolean literal topic; no W00 entry; manual section 11.1.1 is outside 13-15'
    elif name in META:
        status='metadata'; note='HELP metadata topic, not SQL object'
    elif name in CLIENT:
        status='client_only'; note='mysql client help command, not SQL HELP statement'
    elif name in STORAGE:
        status='out_of_scope_storage_engine'; note='MERGE storage engine (18.7), outside chapters 13-15' 
    elif catg=='Internal Functions':
        status='out_of_scope_internal'; note='internal function topic, not public 386-name snapshot'
    elif catg=='Enterprise Encryption Functions':
        status='out_of_scope_enterprise'; note='enterprise encryption topic, not public 386-name snapshot'
    else:
        status='unmapped'; note='no exact W00/added-alias match'
    if status in ('manual_only','literal_gap','metadata','client_only','out_of_scope_storage_engine','out_of_scope_internal','out_of_scope_enterprise','unmapped'):
        gid=f'gap.help.{hid}'
        gaps.append({'id':gid,'type':'help_unresolved','help_id':hid,'help_name':name,'help_category':catg,'manual_node':node,'manual_section':toc.get(node,{}).get('section'),'status':status,'reason':note,'evidence_level':'documented_help','version_basis':'HELP 8.0.22; manual 8.0 series','target':TARGET})
    help_rows.append({'id':f'help.{hid}','help_id':hid,'name':name,'category':catg,'url':r.get('url',''),'manual_node':node,'manual_section':toc.get(node,{}).get('section'),'w00_primary':prim,'w00_exact_or_alias':hits,'proposed_links':proposed,'status':status,'note':note,'source_layer':'help_8_0_22','evidence_level':'documented_help','version_basis':'HELP 8.0.22 generated 2020-09-04; manual 8.0 series','target':TARGET})
assert len(help_rows)==688
# add alias corrections
ALIAS_HELP={'fn.COUNT':[417],'13-BLOB':[48],'15.3-XA-START':[563],'15.3-XA-END':[563],'15.3-XA-PREPARE':[563],'15.3-XA-RECOVER':[563],'15.3-XA-COMMIT':[563],'15.3-XA-ROLLBACK':[563],'op.operator_between.BETWEEN ... AND ...':[61],'op.operator_not-between.NOT BETWEEN ... AND ...':[62],'op.operator_minus.-':[85],'op.operator_unary-minus.-':[86],'op.operator_assign-value.:=':[78],'op.operator_assign-equal.=':[79],'op.operator_binary.BINARY':[241],'op.operator_case.CASE':[80]}
for tid,adds in ALIAS_ADD.items():
    corr.append({'id':f'corr.alias.{tid}','type':'alias_add','target_entry':tid,'entry_name':catalog[tid]['name'],'add':{'aliases':adds},'reason':'HELP topic/alias names missing from W00 exact/alias lookup; confirmed by 8.0.22 HELP name and manual location','help_ids':ALIAS_HELP.get(tid,[]),'evidence_level':'documented_help+manual','version_basis':'HELP 8.0.22; manual 8.0 series','target':TARGET})
# sort corrections: alias then help
corr.sort(key=lambda x:(0 if x['type']=='alias_add' else 1, x['id']))
# ---- section gaps ----
for s in sections:
    if s['unmapped']:
        gaps.append({'id':'gap.section.'+s['node'],'type':'section_unmapped','node':s['node'],'section':s['section'],'heading':s['heading'],'reason':s['unmapped_reason'],'r6_state':s['r6_state'],'evidence_level':'manual_index','version_basis':MANUAL_SCOPE,'target':TARGET})
# evidence/version gaps
gaps += [
 {'id':'gap.help.date','type':'version_evidence','reason':f'8.0.22 HELP generated {HELP_DATE}; release notes date {RELEASE_DATE}; HELP is earlier than GA by 45 days, so HELP may omit late 8.0.22 changes. HELP is documentation only, not behavior.','help_date':HELP_DATE,'release_date':RELEASE_DATE,'evidence_level':'documented_help+release_notes','version_basis':'HELP generated 2020-09-04; 8.0.22 release 2020-10-19','target':TARGET},
 {'id':'gap.functions.prepare_only','type':'evidence_layer','reason':'386 public function entries have prepare_only evidence in W00/function snapshot; W01 adds no prepared execution or behavior claims. Behavior requires R6 proof_scope/criteria and independent runs.','count':386,'evidence_level':'prepare_only','version_basis':'8.0.22 function snapshot; W00 catalog','target':TARGET},
 {'id':'gap.behavior.layering','type':'evidence_layer','reason':'W01 mappings are documented Help/manual index only; no behavior upgrades. R6 behavior citation remains only where W00 branch citation=behavior with matching proof_scope.','evidence_level':'documented_help+manual_index','version_basis':'target 8.0.22 vs manual 8.0.46','target':TARGET},
 {'id':'gap.version.audit','type':'version_audit','reason':'W00 excluded 5 entries (EXCEPT 15.2.4, INTERSECT 15.2.8, CHANGE REPLICATION SOURCE TO 15.4.2.3, INVISIBLE COLUMNS 15.1.20.10, GENERATED INVISIBLE PRIMARY KEYS 15.1.20.11) are retained as excluded; independent HELP/Info scans found no additional post-8.0.22 name mixed into the public 386/37/221 lists; manual Info is 8.0.46 and cannot by itself establish 8.0.22 behavior.','excluded_ids':['excluded.15.2.4','excluded.15.2.8','excluded.15.4.2.3','excluded.15.1.20.10','excluded.15.1.20.11'],'evidence_level':'manual_index+help','version_basis':'target 8.0.22 vs manual 8.0.46; HELP 8.0.22','target':TARGET},
]
# ---- write ----
jl(D/'sections.jsonl',sections); jl(D/'help-map.jsonl',help_rows); jl(D/'corrections.jsonl',corr); jl(D/'gaps.jsonl',gaps)
summary={'target':TARGET,'manual_scope':MANUAL_SCOPE,'help_date':HELP_DATE,'release_date':RELEASE_DATE,'counts':{'info_nodes_total':len(info),'sections_13_15':len(sections),'chapters_13_15_including_roots':len(chap),'subsections':{'13':55,'14':93,'15':251},'help_topics':len(hrows),'catalog_entries':len(cat),'functions':len(fn_names),'types':sum(1 for e in cat if e['kind']=='type'),'statements':sum(1 for e in cat if e['kind']=='statement'),'operators':sum(1 for e in cat if e['kind']=='operator'),'excluded':sum(1 for e in cat if e['kind']=='excluded'),'aliases_added':sum(len(v) for v in ALIAS_ADD.values()),'corrections':len(corr),'gaps':len(gaps),'help_status':dict(collections.Counter(x['status'] for x in help_rows)),'section_unlinked':sum(1 for s in sections if s['unmapped'])},'sources':{'info_sha256':hashlib.sha256((B/'official/mysql-8.0.info.gz').read_bytes()).hexdigest(),'help_sha256':hashlib.sha256((B/'official/help-8.0.22.json').read_bytes()).hexdigest(),'w00_catalog_sha256':hashlib.sha256((B/'data/catalog.jsonl').read_bytes()).hexdigest(),'w00_sections_sha256':hashlib.sha256((B/'data/sections.jsonl').read_bytes()).hexdigest()},'note':'W01 self-written index; no manual body/HELP description copied; 8.0 series, HELP, prepare_only and behavior layers separated.'}
(L/'build.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(summary,ensure_ascii=False))
