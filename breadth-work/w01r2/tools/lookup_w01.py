"""W01R2 incremental query: read-only W00 + W01R2 index, semantic HELP guard, isolated exclusion pages with version/source, no manual/HELP body."""
import json, argparse, sys, re, collections
from pathlib import Path
HERE=Path(__file__).resolve().parent; W=HERE.parent; ROOT=HERE.parents[2]; sys.path.insert(0,str(HERE)); import semantics as S
def readj(p): return json.loads(Path(p).read_text())
def rows(p): return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def norm(x): return ' '.join(str(x).upper().strip().rstrip(';').split())
HELP_COMPARE=['help_id','name','category','url','url_node','manual_node','manual_section','node_resolution','w00_primary','w00_exact','w00_exact_or_alias','w01_added_alias_hits','primary_links','secondary_links','same_name_candidates','proposed_links','status','mapping_kind','evidence_level','version_basis','source_layer']
class W01:
    def __init__(self,breadth=None,w01=None):
        self.B=Path(breadth) if breadth else ROOT/'breadth-8022'; self.W=Path(w01) if w01 else W
        self.cat={e['id']:e for e in rows(self.B/'data/catalog.jsonl')}; self.toc={r['node']:r for r in rows(self.B/'data/sections.jsonl')}
        self.sections=rows(self.W/'data/sections.jsonl'); self.sec_by_node={r['node']:r for r in self.sections}; self.sec_by_no={r['section']:r for r in self.sections if r['section']}
        self.help=rows(self.W/'data/help-map.jsonl'); self.help_by_id={r['help_id']:r for r in self.help}
        self.corr=rows(self.W/'data/corrections.jsonl'); self.gaps=rows(self.W/'data/gaps.jsonl'); self.release=rows(self.W/'data/release-diff.jsonl')
        self.alias_add=collections.defaultdict(list); self.help_secondary=collections.defaultdict(list)
        for c in self.corr:
            if c['type']=='alias_add': self.alias_add[c['target_entry']].extend(c['add'].get('aliases') or [])
        self.expected_help={h['help_id']:h for h in S.resolve_help(self.B)}; self.added_names={norm(a) for v in S.ALIAS_ADD.values() for a in v}
        for h in self.expected_help.values():
            for tid in h['secondary_links']: self.help_secondary[tid].append(h['help_id'])
        self.eff={}
        for e in self.cat.values():
            x=dict(e); x['aliases']=list(dict.fromkeys(list(e.get('aliases') or [])+self.alias_add.get(e['id'],[])))
            x['w01']={'aliases_added':[a for a in self.alias_add.get(e['id'],[]) if a not in (e.get('aliases') or [])],'help_secondary':sorted(set(self.help_secondary.get(e['id'],[])))}
            self.eff[e['id']]=x
    def layer_error(self,es):
        bad=[e['id'] for e in es if e.get('kind')=='function' and (e.get('verification')!='prepare_only' or (e.get('prepare') or {}).get('executed') is True)]
        return bad
    def locate(self,q='',kind=None,category=None,search=False):
        n=norm(q); out=[]
        for e in self.eff.values():
            if kind and e['kind']!=kind: continue
            if category and norm(category)!=norm(e['category']): continue
            keys=[e['name'],e['id'],*e['aliases']]
            if not n: out.append(e); continue
            if search:
                hay=' '.join([str(x) for x in keys+[e.get('category',''),e.get('syntax',''),e.get('limits','')]])
                if n in norm(hay): out.append(e)
            elif n in {norm(k) for k in keys}: out.append(e)
        return sorted(out,key=lambda e:e['id'])
    def summarize(self,e,full=False):
        keys=['id','name','kind','category','aliases','target','verification','help_id','help_topic','manual_nodes','excluded_nodes','related','w01']
        s={k:e.get(k) for k in keys}
        if e.get('kind')=='excluded' or e.get('detail'):
            d=e.get('detail') or {}; s['introduced']=d.get('introduced',e.get('introduced')); s['source']=d.get('source',e.get('source')); s['section']=d.get('section',e.get('section'))
        if full:
            for k in ['syntax','form','options','axes','variants','limits','check','manual','urls','factors','combinable','exclusive','version_limits','exclusions','omissions','official','branches']:
                if k in e: s[k]=e[k]
        return s
    def section(self,key,full=False):
        r=self.sec_by_no.get(key) or self.sec_by_node.get(key)
        if not r:
            q=norm(key); ent=next((e for e in self.cat.values() if norm(e['id'])==q or norm(e['name'])==q or any(norm(a)==q for a in (e.get('aliases') or []))),None)
            if ent:
                ns=(ent.get('excluded_nodes') or []) if ent.get('kind')=='excluded' else (ent.get('manual_nodes') or [])
                r=next((self.sec_by_node[n] for n in ns if n in self.sec_by_node),None)
        if not r: r=next((x for x in self.sections if x['section'].startswith(key+'.')),None)
        if not r: return None
        node=r['node']; ex_ids,rel_ex_ids=S.excluded_for(self.cat,node)
        base={k:v for k,v in r.items() if k not in ('w00_linked','w00_excluded','direct_entry_ids','related_entry_ids','excluded_entry_ids','related_excluded_ids','related','entries')}
        if ex_ids:
            ex_entries=[self.summarize(self.eff[i],False) for i in ex_ids if i in self.eff]
            mism=[]
            for i in ex_ids:
                exp=S.EXCLUDED_EXPECTED.get(i); d=(self.cat.get(i) or {}).get('detail') or {}
                if exp and (d.get('introduced')!=exp['introduced'] or d.get('source')!=exp['source']): mism.append(i)
            if mism:
                return {'error':'excluded version/source validation failed','ids':mism,'control':'fn.ABS','note':'Refusing to expose mismatched introduced/source on an exclusion page.'}
            ve=[{'entry':i,'name':(self.eff[i].get('name') if i in self.eff else None),'introduced':((self.eff[i].get('detail') or {}).get('introduced') if i in self.eff else None),'source':((self.eff[i].get('detail') or {}).get('source') if i in self.eff else None)} for i in ex_ids]
            vb='; '.join(str(x['entry'])+' introduced '+str(x['introduced'])+' ('+str(x['source'])+')' for x in ve)
            out={**base,'status':'version_excluded','version_excluded':True,'behavior_excluded':True,'version_basis':'target 8.0.22; excluded by version: '+vb,'excluded_entry_ids':ex_ids,'excluded_entries':ex_entries,'version_evidence':ve,'related_ids':rel_ex_ids,'related_entries':[],'entries':[],'direct_entries':[],'related_entry_ids':[],'direct_entry_ids':[],
                 'note':'Version-excluded node: only exclusion conclusion and version/source basis shown; related items are IDs only, no behavior entries or proof steps.'}
            return out
        direct=[i for i in (r.get('direct_entry_ids') or []) if i in self.eff]; related=[i for i in (r.get('related_entry_ids') or []) if i in self.eff]
        out={**base,'status':'direct' if direct else ('related' if related else 'unmapped'),'version_excluded':False,'behavior_excluded':False,'direct_entry_ids':direct,'related_entry_ids':related,'entries':[self.summarize(self.eff[i],full) for i in direct],'direct_entries':[self.summarize(self.eff[i],full) for i in direct],'related_entries':[self.summarize(self.eff[i],False) for i in related],'related_ids':related,
             'evidence_layer':{'manual':'8.0 series through 8.0.46','status':'direct entries only in entries; related entries separate; no behavior upgrade'}}
        return out
    def help_topic(self,q):
        q=str(q); hid=int(q) if q.isdigit() else None
        actual=next((x for x in self.help if x['help_id']==hid),None) if hid is not None else next((x for x in self.help if norm(x['name'])==norm(q)),None)
        if not actual: return {'error':'unknown help topic','help_topic':q}
        exp=self.expected_help.get(actual['help_id']); mism=[]
        if not exp: return {'error':'help-map validation failed','help_id':actual['help_id'],'mismatches':['no expected record']}
        for k in HELP_COMPARE:
            if actual.get(k)!=exp.get(k): mism.append({'field':k,'actual':actual.get(k),'expected':exp.get(k)})
        if mism:
            return {'error':'help-map validation failed','help_id':actual['help_id'],'help_name':actual.get('name'),'mismatches':[m['field'] for m in mism],'control':'fn.ABS','note':'Refusing to expose forged HELP mapping/evidence as queried fact.'}
        eps=exp['primary_links']+exp['secondary_links']; ceps=exp['same_name_candidates']
        out=dict(exp); out['entries']=[self.summarize(self.eff[i]) for i in eps if i in self.eff]; out['candidate_entries']=[self.summarize(self.eff[i]) for i in ceps if i in self.eff]
        out['evidence_layer']={'help':'8.0.22 HELP topic name/category/url only','no_body_copied':True,'primary_vs_candidates':'entries use primary_links+secondary_links; same_name_candidates are separate and not entries'}
        return out
    def gap(self,q=''):
        n=norm(q)
        return [g for g in self.gaps if not n or re.search(r'(?<![A-Z0-9])'+re.escape(n)+r'(?![A-Z0-9])',norm(' '.join(str(g.get(k,'')) for k in ('id','type','help_name','node','section','heading'))))]
    def stats(self):
        return {'target':'8.0.22','w00_entries':len(self.cat),'w01_alias_added':sum(len(v) for v in self.alias_add.values()),'corrections':len(self.corr),'gaps':len(self.gaps),'release_diff':len(self.release),'sections':len(self.sections),'help_topics':len(self.help),'help_status':dict(collections.Counter(x['status'] for x in self.help)),'rule':'W01R2 increments are alias/semantic HELP/section index only; verification/evidence layer unchanged; use R6 proof only for citation=behavior with matching proof_scope.'}
def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('name',nargs='*'); p.add_argument('--id'); p.add_argument('--kind'); p.add_argument('--category'); p.add_argument('--section'); p.add_argument('--help-topic'); p.add_argument('--search',action='store_true'); p.add_argument('--full',action='store_true'); p.add_argument('--list',action='store_true'); p.add_argument('--gaps',nargs='?',const='__ALL__'); p.add_argument('--stats',action='store_true'); p.add_argument('--breadth'); p.add_argument('--w01'); a=p.parse_args(); x=W01(a.breadth,a.w01)
    if a.stats: out=x.stats()
    elif a.section:
        out=x.section(a.section,a.full)
        if out is None: out={'error':'unknown section','section':a.section}
        elif not out.get('version_excluded') and out.get('behavior_excluded') is True: out={'error':'section validation failed','section':a.section}
    elif a.help_topic: out=x.help_topic(a.help_topic)
    elif a.gaps is not None:
        q='' if a.gaps=='__ALL__' else a.gaps; out={'count':len(x.gap(q)),'items':x.gap(q)}
    else:
        q=' '.join(a.name)
        if a.id:
            e=x.eff.get(a.id); es=[e] if e else []; out={'count':len(es),'items':[x.summarize(e,a.full)] if e else [],'unknown':not bool(e)}
            bad=x.layer_error(es)
            if bad: out={'error':'entry verification layer validation failed','ids':bad,'control':'fn.ABS','note':'Refusing to expose a document-only function as executed/behavior.'}
        elif not q and not a.list: p.error('需要名称、--id、--section、--help-topic、--gaps 或 --list')
        else:
            es=x.locate(q,a.kind,a.category,a.search); bad=x.layer_error(es)
            alias_expected=sorted(S.eff_hits(x.cat,q)) if norm(q) in x.added_names and not a.kind and not a.category and not a.search else None
            alias_got=sorted(e['id'] for e in es) if alias_expected is not None else None
            if bad:
                out={'error':'entry verification layer validation failed','ids':bad,'control':'fn.ABS','note':'Refusing to expose document-only function layer as executed/behavior.'}
            elif alias_expected is not None and alias_got!=alias_expected:
                out={'error':'alias mapping validation failed','query':q,'expected':alias_expected,'control':'fn.ABS','note':'Refusing to expose missing/misbound added alias.'}
            else:
                items=[x.summarize(e,a.full) for e in es]; out={'query':q,'count':len(items),'items':items,'unknown':not bool(items) and not a.list}
                if q:
                    out['gap_hits']=x.gap(q); out['help_hits']=[{k:h[k] for k in ('help_id','name','category','status','primary_links','secondary_links','same_name_candidates','manual_node')} for h in x.expected_help.values() if norm(q)==norm(h['name'])]
                if len(items)==0 and not out.get('gap_hits') and not out.get('help_hits'): out['note']='无结果不代表不支持；W01R2 只补已确证映射，未知见 gaps。'
    out.setdefault('target','MySQL 8.0.22'); out.setdefault('rule','8.0 series manual is 8.0.46; HELP is 8.0.22 documentation; prepare_only and R6 behavior are separate; W01R2 never upgrades citations.')
    print(json.dumps(out,ensure_ascii=False,indent=2)); sys.exit(2 if 'error' in out else 0)
if __name__=='__main__': main()
