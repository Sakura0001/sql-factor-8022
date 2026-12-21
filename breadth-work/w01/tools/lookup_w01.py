"""W01 incremental query: read-only W00 + W01 self-written index. No manual/HELP body text in output; no database."""
import json, argparse, sys, re, collections
from pathlib import Path
HERE=Path(__file__).resolve().parent; W=HERE.parent; ROOT=HERE.parents[2]
def readj(p): return json.loads(Path(p).read_text())
def rows(p): return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def norm(x): return ' '.join(str(x).upper().strip().rstrip(';').split())
class W01:
    def __init__(self,breadth=None,w01=None):
        self.B=Path(breadth) if breadth else ROOT/'breadth-8022'; self.W=Path(w01) if w01 else W
        self.cat={e['id']:e for e in rows(self.B/'data/catalog.jsonl')}
        self.toc={r['node']:r for r in rows(self.B/'data/sections.jsonl')}
        self.sections=rows(self.W/'data/sections.jsonl'); self.sec_by_node={r['node']:r for r in self.sections}; self.sec_by_no={r['section']:r for r in self.sections if r['section']}
        self.help=rows(self.W/'data/help-map.jsonl'); self.help_by_id={r['help_id']:r for r in self.help}; self.help_by_name=collections.defaultdict(list)
        for r in self.help: self.help_by_name[norm(r['name'])].append(r)
        self.corr=rows(self.W/'data/corrections.jsonl'); self.gaps=rows(self.W/'data/gaps.jsonl')
        self.alias_add=collections.defaultdict(list); self.help_secondary=collections.defaultdict(list)
        for c in self.corr:
            if c['type']=='alias_add': self.alias_add[c['target_entry']].extend(c['add'].get('aliases') or [])
            if c['type']=='help_secondary':
                for tid in (c['add'].get('links') or []): self.help_secondary[tid].append(c['help_id'])
        self.eff={}
        for e in self.cat.values():
            x=dict(e); x['aliases']=list(dict.fromkeys(list(e.get('aliases') or [])+self.alias_add.get(e['id'],[])))
            x['w01']={'aliases_added':[a for a in self.alias_add.get(e['id'],[]) if a not in (e.get('aliases') or [])],'help_secondary':sorted(set(self.help_secondary.get(e['id'],[])))}
            self.eff[e['id']]=x
        self.probes=['COUNT DISTINCT','COUNT(DISTINCT)','BLOB DATA TYPE','XA','MERGE','CHAR BYTE','CREATE SCHEMA','SHOW FIELDS','GEOMCOLLECTION','CREATE FUNCTION','DROP FUNCTION','INSERT','REPLACE','IF','VALUES','DATE','CHAR','YEAR','SET','BINARY','SHOW SLAVE STATUS','SHOW REPLICA STATUS','INVISIBLE COLUMNS','EXCEPT','INTERSECT']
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
        if full:
            for k in ['syntax','form','options','axes','variants','limits','check','manual','urls','factors','combinable','exclusive','version_limits','exclusions','omissions','official','branches']:
                if k in e: s[k]=e[k]
        return s
    def section(self,key,full=False):
        r=self.sec_by_no.get(key) or self.sec_by_node.get(key)
        if not r:
            # allow prefix/section path from W00 toc
            n=self.sec_by_no.get(key)
            if not n:
                hit=next((x for x in self.sections if x['section'].startswith(key+'.')),None)
                r=hit
        if not r: return None
        out={k:v for k,v in r.items() if k not in ('w00_linked','w00_excluded','direct','related')}
        ids=list(dict.fromkeys(r['w00_linked']+r['w00_excluded']))
        out['entries']=[self.summarize(self.eff[i],full) for i in ids if i in self.eff]
        out['evidence_layer']={'manual':'8.0 series through 8.0.46','status':'section index only; entries retain own verification; no behavior upgrade'}
        return out
    def help_topic(self,q):
        q=str(q); r=self.help_by_id.get(int(q)) if q.isdigit() else None
        if not r: r=next((x for x in self.help if norm(x['name'])==norm(q)),None)
        if not r: return None
        out=dict(r); out['entries']=[self.summarize(self.eff[i]) for i in r.get('proposed_links') or [] if i in self.eff]
        out['evidence_layer']={'help':'8.0.22 HELP topic name/category/url only','no_body_copied':True}
        return out
    def gap(self,q=''):
        n=norm(q)
        return [g for g in self.gaps if not n or re.search(r'(?<![A-Z0-9])'+re.escape(n)+r'(?![A-Z0-9])', norm(' '.join(str(g.get(k,'')) for k in ('id','type','help_name','node','section','heading'))))]
    def stats(self):
        return {'target':'8.0.22','w00_entries':len(self.cat),'w01_alias_added':sum(len(v) for v in self.alias_add.values()),'corrections':len(self.corr),'gaps':len(self.gaps),'sections':len(self.sections),'help_topics':len(self.help),'help_status':dict(collections.Counter(x['status'] for x in self.help)),'rule':'W01 increments are alias/secondary-help/section index only; verification/evidence layer unchanged; use R6 proof only for citation=behavior with matching proof_scope.'}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('name',nargs='*'); p.add_argument('--id'); p.add_argument('--kind'); p.add_argument('--category'); p.add_argument('--section'); p.add_argument('--help-topic')
    p.add_argument('--search',action='store_true'); p.add_argument('--full',action='store_true'); p.add_argument('--list',action='store_true'); p.add_argument('--gaps',nargs='?',const='__ALL__'); p.add_argument('--stats',action='store_true')
    p.add_argument('--breadth'); p.add_argument('--w01'); a=p.parse_args(); x=W01(a.breadth,a.w01)
    if a.stats: out=x.stats()
    elif a.section: out=x.section(a.section,a.full) or {'error':'unknown section','section':a.section}
    elif a.help_topic: out=x.help_topic(a.help_topic) or {'error':'unknown help topic','help_topic':a.help_topic}
    elif a.gaps is not None:
        q='' if a.gaps=='__ALL__' else a.gaps; out={'count':len(x.gap(q)),'items':x.gap(q)}
    else:
        q=' '.join(a.name)
        if a.id:
            e=x.eff.get(a.id); out={'count':1 if e else 0,'items':[x.summarize(e,a.full)] if e else [],'unknown':not bool(e)}
        elif not q and not a.list:
            p.error('需要名称、--id、--section、--help-topic、--gaps 或 --list')
        else:
            es=x.locate(q,a.kind,a.category,a.search); items=[x.summarize(e,a.full) for e in es]
            out={'query':q,'count':len(items),'items':items,'unknown':not bool(items) and not a.list}
            if q:
                out['gap_hits']=x.gap(q)
                gh=[h for h in x.help if norm(q)==norm(h['name'])]
                out['help_hits']=[{k:h[k] for k in ('help_id','name','category','status','proposed_links','manual_node')} for h in gh[:20]]
            if len(items)==0 and not out.get('gap_hits') and not out.get('help_hits'): out['note']='无结果不代表不支持；W01 只补已确证映射，未知见 gaps。'
    out.setdefault('target','MySQL 8.0.22'); out.setdefault('rule','8.0 series manual is 8.0.46; HELP is 8.0.22 documentation; prepare_only and R6 behavior are separate; W01 never upgrades citations.')
    print(json.dumps(out,ensure_ascii=False,indent=2)); sys.exit(2 if 'error' in out else 0)
if __name__=='__main__': main()
