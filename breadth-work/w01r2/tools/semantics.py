"""W01R1 shared source-derived semantics: W00+HELP+manual-index, hardcoded alias/override/legacy rules.
No raw manual/HELP text; no database; used by build, verify, lookup guard."""
import json, re, collections
from pathlib import Path
TARGET='8.0.22'; MANUAL_SCOPE='8.0 series through 8.0.46'; HELP_DATE='2020-09-04'; RELEASE_DATE='2020-10-19'
VERSION_BASIS='HELP 8.0.22 generated 2020-09-04; manual 8.0 series through 8.0.46; target 8.0.22'
# Five version-excluded W00 entries: hard expected version/source (checked independently; W00 detail must match).
EXCLUDED_EXPECTED={
 'excluded.15.1.20.10':{'introduced':'8.0.23','source':'https://dev.mysql.com/doc/refman/8.0/en/invisible-columns.html'},
 'excluded.15.1.20.11':{'introduced':'8.0.30','source':'https://dev.mysql.com/doc/refman/8.0/en/create-table-gipks.html'},
 'excluded.15.4.2.3':{'introduced':'8.0.23','source':'https://dev.mysql.com/doc/refman/8.0/en/change-replication-source-to.html'},
 'excluded.15.2.4':{'introduced':'8.0.31','source':'https://dev.mysql.com/doc/refman/8.0/en/except.html'},
 'excluded.15.2.8':{'introduced':'8.0.31','source':'https://dev.mysql.com/doc/refman/8.0/en/intersect.html'},
}
EVIDENCE='documented_help'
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
# No-primary HELP topics whose name matches multiple entries; semantic target + same-name candidate.
SEMANTIC_OVERRIDE={
 54:['op.operator_equal.='],        # Comparison '='; 79 is assignment
 65:['op.operator_in.IN()'],        # operator IN; 15.2-IN-SUBQUERY is a statement clause
 66:['op.operator_not-in.NOT IN()'],# operator NOT IN; 15.2-IN-SUBQUERY is a statement clause
 684:['15.8-DESCRIBE','15.8-EXPLAIN'], # DESC aliases both statements
}
MANUAL_ONLY={49:'gis-geometry-class-hierarchy',50:'gis-class-geometry',51:'gis-data-formats',52:'creating-spatial-columns',53:'creating-spatial-indexes'}
LITERAL={'TRUE','FALSE'}; META={'HELP_DATE','HELP_VERSION'}; CLIENT={'HELP COMMAND'}; STORAGE={'MERGE'}
# Six HELP 8.0.22 URLs not present as local Info nodes; map to local semantic node/section.
LEGACY_NODE={'control-flow-functions':'flow-control-functions','create-function-udf':'create-function','drop-function-udf':'drop-function'}
# Reverse: local node -> legacy HELP ids.
LEGACY_HELP_IDS={'flow-control-functions':[80,81,82,83],'create-function':[617],'drop-function':[618]}
# 8.0.22 release notes WL #14171 (lines 568-624): five old SLAVE statements deprecated, REPLICA aliases preferred; HELP 8.0.22 has only old names.
REPLICA_PAIRS=[
 {'old':'RESET SLAVE','new':'RESET REPLICA','help_id':570,'w00_entry':'15.4-RESET-REPLICA','help_name':'RESET SLAVE'},
 {'old':'START SLAVE','new':'START REPLICA','help_id':571,'w00_entry':'15.4-START-REPLICA','help_name':'START SLAVE'},
 {'old':'STOP SLAVE','new':'STOP REPLICA','help_id':572,'w00_entry':'15.4-STOP-REPLICA','help_name':'STOP SLAVE'},
 {'old':'SHOW SLAVE HOSTS','new':'SHOW REPLICAS','help_id':665,'w00_entry':'15.7-SHOW-REPLICAS','help_name':'SHOW SLAVE HOSTS'},
 {'old':'SHOW SLAVE STATUS','new':'SHOW REPLICA STATUS','help_id':666,'w00_entry':'15.7-SHOW-REPLICA-STATUS','help_name':'SHOW SLAVE STATUS'},
]
def readj(p): return json.loads(Path(p).read_text())
def rows(p): return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def norm(x): return ' '.join(str(x).upper().strip().rstrip(';').split())
def sources(B):
    B=Path(B); cat={e['id']:e for e in rows(B/'data/catalog.jsonl')}; toc={r['node']:r for r in rows(B/'data/sections.jsonl')}
    hd=readj(B/'official/help-8.0.22.json'); return cat,toc,hd['rows']
def node_from_url(r):
    u=(r.get('url') or '').strip(); return u.rstrip('/').split('/')[-1].replace('.html','') if u else ''
def resolve_node(r):
    u=node_from_url(r); return LEGACY_NODE.get(u,u) if u else ''
def w00_hits(cat,name):
    q=norm(name); return sorted(e['id'] for e in cat.values() if q in {norm(k) for k in [e['name'],e['id'],*(e.get('aliases') or [])]})
def eff_hits(cat,name):
    add=collections.defaultdict(list)
    for tid,als in ALIAS_ADD.items(): add[tid].extend(als)
    q=norm(name); out=[]
    for e in cat.values():
        keys=[e['name'],e['id'],*(e.get('aliases') or []),*add.get(e['id'],[])]
        if q in {norm(k) for k in keys}: out.append(e['id'])
    return sorted(out)
def resolve_help(B):
    """Independent semantic mapping for all 688 HELP topics. Returns list sorted by help_id."""
    B=Path(B); cat,toc,hrows=sources(B); prim=collections.defaultdict(list)
    for e in cat.values():
        if e.get('help_id') is not None: prim[e['help_id']].append(e['id'])
    out=[]
    for r in hrows:
        hid=r['id']; name=r['name']; catg=r['category']; url=r.get('url',''); url_node=node_from_url(r); node=resolve_node(r)
        w0=w00_hits(cat,name); eff=eff_hits(cat,name); added=sorted(set(eff)-set(w0)); hits=sorted(set(w0)|set(eff)); p0=sorted(prim.get(hid,[]))
        if hid in SEMANTIC_OVERRIDE:
            semantic=sorted(SEMANTIC_OVERRIDE[hid])
        elif p0:
            semantic=sorted(p0)
        elif hits:
            semantic=sorted(hits)
        else:
            semantic=[]
        primary_links=p0 if p0 else []
        secondary_links=[] if p0 else semantic
        candidates=sorted(set(hits)-set(semantic))
        if p0: status='primary'; mapping_kind='w00_primary'
        elif semantic: status='alias_secondary'; mapping_kind='help_alias_or_name'
        elif hid in MANUAL_ONLY: status='manual_only'; mapping_kind='manual_only'
        elif name in LITERAL: status='literal_gap'; mapping_kind='literal_gap'
        elif name in META: status='metadata'; mapping_kind='metadata'
        elif name in CLIENT: status='client_only'; mapping_kind='client_only'
        elif name in STORAGE: status='out_of_scope_storage_engine'; mapping_kind='out_of_scope'
        elif catg=='Internal Functions': status='out_of_scope_internal'; mapping_kind='out_of_scope'
        elif catg=='Enterprise Encryption Functions': status='out_of_scope_enterprise'; mapping_kind='out_of_scope'
        else: status='unmapped'; mapping_kind='unmapped'
        note={'primary':'W00 help_id primary link; same-name candidates are listed separately',
              'alias_secondary':'No W00 primary; semantic alias/name mapping; candidates listed separately',
              'manual_only':'HELP topic is a manual concept; no W00 entry; section-only mapping',
              'literal_gap':'Boolean literal topic; no W00 entry; local manual node boolean-literals 11.1.6',
              'metadata':'HELP metadata topic, not SQL object',
              'client_only':'mysql client help command, not SQL HELP statement',
              'out_of_scope_storage_engine':'MERGE storage engine (18.7), outside chapters 13-15',
              'out_of_scope_internal':'internal function topic, not public 386-name snapshot',
              'out_of_scope_enterprise':'enterprise encryption topic, not public 386-name snapshot',
              'unmapped':'no semantic mapping'}.get(status,'')
        out.append({'id':f'help.{hid}','help_id':hid,'name':name,'category':catg,'url':url,'url_node':url_node,'manual_node':node,'manual_section':toc.get(node,{}).get('section'),'node_resolution':'legacy_url_remap' if url_node and node!=url_node else ('direct' if node else 'none'),
                    'w00_primary':p0,'w00_exact':w0,'w00_exact_or_alias':w0,'w01_added_alias_hits':added,'primary_links':primary_links,'secondary_links':secondary_links,'same_name_candidates':candidates,'proposed_links':sorted(set(primary_links+secondary_links)),'status':status,'mapping_kind':mapping_kind,'instance_dependency':{'out_of_scope_enterprise':'enterprise_plugin','out_of_scope_internal':'internal_build','out_of_scope_storage_engine':'storage_engine','client_only':'mysql_client','literal_gap':'language_literal','metadata':'help_metadata','manual_only':'manual_only'}.get(status,'help_doc_only'),
                    'note':note,'source_layer':'help_8_0_22','evidence_level':EVIDENCE,'version_basis':VERSION_BASIS,'target':TARGET})
    return out
def excluded_for(cat,node):
    ex=[e['id'] for e in cat.values() if e['kind']=='excluded' and node in (e.get('excluded_nodes') or [])]
    rel=[e['id'] for e in cat.values() if e['kind']!='excluded' and node in (e.get('excluded_nodes') or [])]
    return sorted(ex),sorted(rel)
def release_rows():
    return [dict(id='rel.8.0.22.replication',release='8.0.22',release_date=RELEASE_DATE,help_date=HELP_DATE,source='news-8-0-22.html lines 568-624 (Deprecation and Removal Notes, WL #14171)',wl='14171',pairs=REPLICA_PAIRS,note='From 8.0.22 the SLAVE spellings are deprecated; REPLICA spellings are aliases. The five pairs are the WL #14171 item (news lines 568-624); WL #14175 belongs to the preceding group_replication_ip_allowlist item. HELP 8.0.22 (generated 2020-09-04) only has the old HELP topics 570-572,665-666; W00 entries use REPLICA names with primary help_id pointing at those old topics. New REPLICA names are not HELP topics in 8.0.22. No behavior test in W01R2.'),
            dict(id='rel.8.0.22.help-date',release='8.0.22',release_date=RELEASE_DATE,help_date=HELP_DATE,days_before=45,note='HELP snapshot is 45 days before GA release; late 8.0.22 changes may be absent; HELP is documentation only.'),
            dict(id='rel.8.0.22.change-master',release='8.0.22',source='news-8-0-22.html',old='CHANGE MASTER TO',new_excluded='CHANGE REPLICATION SOURCE TO',w00_entry='15.4-CHANGE-MASTER-TO',excluded_entry='excluded.15.4.2.3',introduced='8.0.23',note='8.0.22 release notes still use CHANGE MASTER TO; CHANGE REPLICATION SOURCE TO is a later 8.0.23 statement retained as excluded.')]
