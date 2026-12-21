"""W01R1 builder: independent W00/Info/HELP/R6 manual-check census + semantics. Read-only W00; writes only w01r1 data/logs."""
import json, gzip, re, csv, collections, hashlib, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent; W=HERE.parent; ROOT=HERE.parents[2]; B=ROOT/'breadth-8022'; D=W/'data'; L=W/'logs'
sys.path.insert(0,str(HERE)); import semantics as S
def readj(p): return json.loads(Path(p).read_text())
def rows(p): return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def tsv(p): return list(csv.DictReader(open(p),delimiter='\t'))
def jl(p,rs):
    p.parent.mkdir(parents=True,exist_ok=True); p.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rs))
TARGET=S.TARGET; MANUAL_SCOPE=S.MANUAL_SCOPE
# independent Info parse
raw=gzip.open(B/'official/mysql-8.0.info.gz','rt',encoding='utf-8').read(); info={}
for block in raw.split('\x1f'):
    if not block.lstrip().startswith('File:'): continue
    head,_,body=block.strip().partition('\n\n'); m=re.search(r'Node:\s*([^,\n]+)',head)
    if not m: continue
    node=m[1].strip(); up=re.search(r'  Up: ([^,\n]+)',head); h=(body.strip() or node).splitlines()[0].strip(); sec=re.match(r'^(\d+(?:\.\d+)*)\s',h)
    info[node]={'node':node,'heading':h,'section':sec[1] if sec else '','parent':up[1].strip() if up else ''}
assert len(info)==2426
cat={e['id']:e for e in rows(B/'data/catalog.jsonl')}; toc={r['node']:r for r in rows(B/'data/sections.jsonl')}
assert set(toc)==set(info)
for n,v in info.items():
    t=toc[n]; assert t['section']==v['section'] and t['heading']==v['heading'] and t['parent']==v['parent']
r6={r['section']:r for r in tsv(ROOT/'sprint8022/output/manual-check.tsv')}; assert len(r6)==293
# sections
links=collections.defaultdict(list); excl=collections.defaultdict(list)
for e in cat.values():
    for n in e['manual_nodes']: links[n].append(e['id'])
    for n in e['excluded_nodes']: excl[n].append(e['id'])
def unlinked_reason(v):
    s=v['section']; r=r6.get(s)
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
    if v['section'].split('.')[0] not in ('13','14','15'): continue
    wl=sorted(set(links[n])); we=sorted(set(excl[n])); r=r6.get(v['section']); rc=[x for x in (r['candidates'].split(',') if r else []) if x]
    direct_ids=rc if r and r['state']=='直接引用' else []
    related_ids=[x for x in wl if x not in direct_ids]
    ex_ids,rel_ex_ids=S.excluded_for(cat,n)
    layers=dict(collections.Counter((cat[i].get('verification') or 'unknown') for i in wl))
    if not wl and not we: dep='none_unlinked'
    elif ex_ids and not wl: dep='version_excluded_only'
    elif len(layers)>1: dep='mixed_r6_prepare_inventory_manual'
    elif 'branch_specific' in layers: dep='r6_branch_specific'
    elif 'prepare_only' in layers: dep='prepare_only'
    elif 'inventory_only' in layers: dep='inventory_only'
    elif 'manual_only' in layers: dep='manual_only'
    else: dep='other'
    sections.append({'id':'sec.'+(v['section'] or ('node.'+n)),'node':n,'section':v['section'],'heading':v['heading'],'chapter':v['section'].split('.')[0] if v['section'] else '','parent':v['parent'],'in_scope_13_15':True,
        'w00_linked':wl,'w00_excluded':we,'r6_state':r['state'] if r else None,'r6_candidates':rc,'direct':'直接引用'==(r['state'] if r else None),
        'direct_entry_ids':direct_ids,'related_entry_ids':related_ids,'excluded_entry_ids':ex_ids,'related_excluded_ids':rel_ex_ids,
        'related':related_ids,'entry_layers':layers,'instance_dependency':dep,
        'legacy_help_ids':S.LEGACY_HELP_IDS.get(n,[]),
        'help_topic_ids':[h['help_id'] for h in rows(W/'data/help-map.jsonl') if h['manual_node']==n] if (W/'data/help-map.jsonl').is_file() else [],
        'unmapped':not wl and not we,'unmapped_reason':unlinked_reason(v) if not wl and not we else None,
        'source_layer':'manual_8_0_series','version_basis':MANUAL_SCOPE,'target':TARGET,'evidence_level':'manual_index'})
assert len(sections)==402
# help expected from semantics
help_rows=S.resolve_help(B); assert len(help_rows)==688
for s in sections: s['help_topic_ids']=sorted(h['help_id'] for h in help_rows if h['manual_node']==s['node'])
# corrections
ALIAS_HELP={'fn.COUNT':[417],'13-BLOB':[48],'15.3-XA-START':[563],'15.3-XA-END':[563],'15.3-XA-PREPARE':[563],'15.3-XA-RECOVER':[563],'15.3-XA-COMMIT':[563],'15.3-XA-ROLLBACK':[563],'op.operator_between.BETWEEN ... AND ...':[61],'op.operator_not-between.NOT BETWEEN ... AND ...':[62],'op.operator_minus.-':[85],'op.operator_unary-minus.-':[86],'op.operator_assign-value.:=':[78],'op.operator_assign-equal.=':[79],'op.operator_binary.BINARY':[241],'op.operator_case.CASE':[80]}
corr=[]
for tid,adds in S.ALIAS_ADD.items():
    corr.append({'id':f'corr.alias.{tid}','type':'alias_add','target_entry':tid,'entry_name':cat[tid]['name'],'add':{'aliases':adds},'reason':'HELP topic/alias missing from W00 exact/alias lookup; semantics resolve from 8.0.22 HELP topic name and manual location','help_ids':ALIAS_HELP.get(tid,[]),'evidence_level':'documented_help+manual','version_basis':S.VERSION_BASIS,'target':TARGET})
for h in help_rows:
    if not h['primary_links'] and h['secondary_links']:
        corr.append({'id':f'corr.help.{h["help_id"]}','type':'help_secondary','help_id':h['help_id'],'help_name':h['name'],'add':{'help_id':h['help_id'],'links':h['secondary_links']},'manual_node':h['manual_node'],'manual_section':h['manual_section'],'reason':'No W00 help_id; semantic alias/name mapping; candidates remain separate in help-map.same_name_candidates','evidence_level':'documented_help+manual','version_basis':S.VERSION_BASIS,'target':TARGET})
for r in S.REPLICA_PAIRS:
    corr.append({'id':f'corr.release.{r["help_id"]}','type':'release_alias','help_id':r['help_id'],'old':r['old'],'new':r['new'],'target_entry':r['w00_entry'],'add':{'alias_relation':f'{r["old"]} (deprecated 8.0.22) -> {r["new"]}'},'reason':'8.0.22 release notes WL #14171 (lines 568-624); HELP 8.0.22 has old topic only; W00 entry uses new name with old help_id','evidence_level':'release_notes+help+manual','version_basis':'8.0.22 release notes 2020-10-19; HELP 2020-09-04; target 8.0.22','target':TARGET})
corr.sort(key=lambda x:({'alias_add':0,'release_alias':1,'help_secondary':2}.get(x['type'],9),x['id']))
# gaps
gaps=[]; help_unresolved=[h for h in help_rows if h['status'] not in ('primary','alias_secondary')]
for h in help_unresolved:
    gaps.append({'id':f'gap.help.{h["help_id"]}','type':'help_unresolved','help_id':h['help_id'],'help_name':h['name'],'help_category':h['category'],'manual_node':h['manual_node'],'manual_section':h['manual_section'],'status':h['status'],'reason':h['note'],'evidence_level':'documented_help','version_basis':S.VERSION_BASIS,'target':TARGET})
for s in sections:
    if s['unmapped']:
        gaps.append({'id':'gap.section.'+s['node'],'type':'section_unmapped','node':s['node'],'section':s['section'],'heading':s['heading'],'reason':s['unmapped_reason'],'r6_state':s['r6_state'],'evidence_level':'manual_index','version_basis':MANUAL_SCOPE,'target':TARGET})
gaps += [
 {'id':'gap.help.date','type':'version_evidence','reason':f'8.0.22 HELP generated {S.HELP_DATE}; release notes {S.RELEASE_DATE} (45 days later). HELP is pre-GA and only carries old SLAVE replication topics 570-572,665-666; 8.0.22 release notes WL #14171 (lines 568-624) deprecates those and names REPLICA aliases; WL #14175 is a separate preceding group replication item. HELP is documentation only; not behavior.','help_date':S.HELP_DATE,'release_date':S.RELEASE_DATE,'days_before':45,'replica_help_ids':[570,571,572,665,666],'evidence_level':'documented_help+release_notes','version_basis':S.VERSION_BASIS,'target':TARGET},
 {'id':'gap.functions.prepare_only','type':'evidence_layer','reason':'386 public function entries have prepare_only evidence; W01R1 adds no execution or behavior claims. Behavior requires R6 proof_scope/criteria and independent runs.','count':386,'evidence_level':'prepare_only','version_basis':'8.0.22 function snapshot; W00 catalog','target':TARGET},
 {'id':'gap.behavior.layering','type':'evidence_layer','reason':'W01R1 mappings are documented HELP/manual index only; no behavior upgrades. R6 behavior citation remains only where W00 branch citation=behavior with matching proof_scope.','evidence_level':'documented_help+manual_index','version_basis':'target 8.0.22 vs manual 8.0.46','target':TARGET},
 {'id':'gap.version.audit','type':'version_audit','reason':'W00 excluded 5 entries are retained; independent HELP/Info scans found no additional post-8.0.22 name mixed into public 386/37/221 lists; manual Info is 8.0.46 and cannot establish 8.0.22 behavior.','excluded_ids':['excluded.15.2.4','excluded.15.2.8','excluded.15.4.2.3','excluded.15.1.20.10','excluded.15.1.20.11'],'evidence_level':'manual_index+help','version_basis':'target 8.0.22 vs manual 8.0.46; HELP 8.0.22','target':TARGET},
]
# write
jl(D/'sections.jsonl',sections); jl(D/'help-map.jsonl',help_rows); jl(D/'corrections.jsonl',corr); jl(D/'gaps.jsonl',gaps); jl(D/'release-diff.jsonl',S.release_rows())
# summaries / audit expectations
amb=[h['help_id'] for h in help_rows if h['primary_links'] and h['same_name_candidates']]
no_primary=[h for h in help_rows if not h['w00_primary']]
w0_exact_no_primary=[h for h in no_primary if h['w00_exact']]
added_no_primary=[h for h in no_primary if h['w01_added_alias_hits']]
summary={'target':TARGET,'manual_scope':MANUAL_SCOPE,'help_date':S.HELP_DATE,'release_date':S.RELEASE_DATE,
 'counts':{'info_nodes_total':len(info),'sections_13_15':len(sections),'subsections':{'13':55,'14':93,'15':251},'help_topics':len(help_rows),'catalog_entries':len(cat),'functions':386,'types':37,'statements':221,'operators':47,'excluded':5,'aliases_added':sum(len(v) for v in S.ALIAS_ADD.values()),'alias_add_rows':sum(1 for c in corr if c['type']=='alias_add'),'help_secondary_rows':sum(1 for c in corr if c['type']=='help_secondary'),'release_alias_rows':sum(1 for c in corr if c['type']=='release_alias'),'corrections':len(corr),'gaps':len(gaps),'help_status':dict(collections.Counter(h['status'] for h in help_rows)),'primary_with_same_name_candidates':len(amb),'ambiguous_primary_ids':sorted(amb),'no_primary':len(no_primary),'no_primary_w00_exact':len(w0_exact_no_primary),'no_primary_added_alias_only':len(added_no_primary),'legacy_help_ids':sorted(sum(S.LEGACY_HELP_IDS.values(),[])),'section_unlinked':sum(1 for s in sections if s['unmapped'])},
 'layers':{'manual':'8.0 series through 8.0.46','help':'8.0.22 HELP generated 2020-09-04','prepare_only':386,'behavior':'R6 only, unchanged'},
 'sources':{'info_sha256':hashlib.sha256((B/'official/mysql-8.0.info.gz').read_bytes()).hexdigest(),'help_sha256':hashlib.sha256((B/'official/help-8.0.22.json').read_bytes()).hexdigest(),'w00_catalog_sha256':hashlib.sha256((B/'data/catalog.jsonl').read_bytes()).hexdigest(),'w00_sections_sha256':hashlib.sha256((B/'data/sections.jsonl').read_bytes()).hexdigest()},
 'note':'W01R2 self-written index; no manual/HELP body; 8.0 series, HELP, prepare_only and behavior layers separated; no DB/Git.'}
(L/'build.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(summary,ensure_ascii=False))
