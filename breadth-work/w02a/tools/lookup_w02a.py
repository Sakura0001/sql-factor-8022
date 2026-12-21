"""W02A DDL query: 47 topics, all branches by statement, name/alias/ID/section/node/clause/option; docs only, no DB, no manual body."""
import json, argparse, sys, re, collections
from pathlib import Path
HERE=Path(__file__).resolve().parent; W=HERE.parent; ROOT=HERE.parents[2]
def readj(p): return json.loads(Path(p).read_text())
def rows(p): return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def norm(x): return ' '.join(str(x).upper().strip().rstrip(';').split())
class W02A:
    def __init__(self,data=None):
        self.D=Path(data) if data else W/'data'
        self.topics=rows(self.D/'topics.jsonl'); self.branches=rows(self.D/'branches.jsonl'); self.nodes=rows(self.D/'nodes.jsonl'); self.choices=rows(self.D/'syntax-choices.jsonl'); self.uncovered=rows(self.D/'uncovered.jsonl'); self.corrections=rows(self.D/'corrections.jsonl')
        self.topic_by={t['id']:t for t in self.topics}; self.branch_by={b['id']:b for b in self.branches}; self.node_by={n['node']:n for n in self.nodes}
        self.branches_by=collections.defaultdict(list)
        for b in self.branches: self.branches_by[b['entry_id']].append(b)
        self.by_name=collections.defaultdict(list)
        for t in self.topics:
            for k in [t['id'],t['name'],*t['aliases']]: self.by_name[norm(k)].append(t['id'])
    def topic_out(self,t,full=False):
        bs=[self.branch_by[i] for i in t['branch_ids']]
        o=dict(t); o['branches']=bs; o['branch_count']=len(bs); o['children']=[]
        if not full:
            o.pop('branch_ids',None)
        return o
    def branch_out(self,b,full=False):
        o=dict(b)
        if not full:
            for k in ('source_heading','version_basis','target','entry_name','source_node'): o.pop(k,None)
        return o
    def query(self,q='',full=False,status=None,environment=None,version=None):
        qn=norm(q); tids=[]; direct=[]
        if qn:
            if qn in self.by_name: tids=self.by_name[qn]
            else:
                for t in self.topics:
                    if qn and qn in norm(' '.join([t['id'],t['name'],*t['aliases']])): tids.append(t['id'])
            # branch exact name/key/choice/id
            for b in self.branches:
                if qn in {norm(b['id']),norm(b['key']),norm(b['name']),norm(b['choice'])}: direct.append(b)
        ts=[]
        for tid in sorted(set(tids)):
            t=self.topic_by[tid]; bs=[b for b in self.branches_by[tid] if (not status or b['status']==status) and (not environment or environment in b['environment']) and (not version or b['introduced']==version)]
            if status or environment or version:
                if not bs: continue
                o=dict(t); o['branches']=bs; o['branch_count']=len(bs); o.pop('branch_ids',None); ts.append(o)
            else: ts.append(self.topic_out(t,full))
        if direct and qn and not ts:
            return {'query':q,'count':len(direct),'branches':[self.branch_out(b,full) for b in direct],'unknown':False}
        out={'query':q,'count':len(ts),'topics':ts,'unknown':not bool(ts) and not bool(direct)}
        if direct and ts:
            out['matching_branches']=[self.branch_out(b,full) for b in direct]
        if qn: out['node_hits']=[n for n in self.nodes if qn in norm(n['node']+' '+n['heading']+' '+n['section'])]
        if not ts and not direct:
            out['gap_hits']=[g for g in self.uncovered if qn and qn in norm(json.dumps(g,ensure_ascii=False))]
            out['note']='未命中主题或分支；见 gap_hits/uncovered。名称大小写/空格归一化后仍不匹配即未知。'
        return out
    def by_section(self,key,full=False):
        k=str(key); bs=[b for b in self.branches if str(b['source_section']).startswith(k)]
        nodes=[n for n in self.nodes if str(n['section']).startswith(k)]
        tids=sorted({b['entry_id'] for b in bs})
        return {'section':k,'count':len(tids),'topics':[self.topic_out(self.topic_by[t],full) for t in tids] if full else [{'id':t,'name':self.topic_by[t]['name'],'branch_count':len([b for b in bs if b['entry_id']==t])} for t in tids],'branches':[self.branch_out(b,full) for b in bs],'nodes':nodes,'note':'只显示源节点或分支位于该章节前缀的项；排除版本分支保留 status=version_excluded。'}
    def by_node(self,key,full=False):
        n=self.node_by.get(key)
        if not n: return {'error':'unknown node','node':key}
        tids=n['topics']; bs=[b for b in self.branches if b['source_node']==key]
        return {'node':n,'topics':[self.topic_out(self.topic_by[t],full) for t in tids if t in self.topic_by],'branches':[self.branch_out(b,full) for b in bs],'navigation_only':n['role'] in ('navigation','index','example','note','side_effect')}
    def clause(self,key,full=False):
        q=norm(key); bs=[b for b in self.branches if q in norm(' '.join([b['choice'],b['name'],b['key'],b['kind']]))]
        return {'clause':key,'count':len(bs),'branches':[self.branch_out(b,full) for b in bs],'topics':sorted({b['entry_id'] for b in bs}),'unknown':not bool(bs)}
    def stats(self):
        return {'target':'8.0.22','topics':len(self.topics),'branches':len(self.branches),'nodes':len(self.nodes),'ddl_nodes':sum(1 for n in self.nodes if n['scope']=='ddl_15_1'),'cross_refs':sum(1 for n in self.nodes if n['scope']=='cross_ref'),'syntax_choices':len(self.choices),'uncovered':len(self.uncovered),'corrections':len(self.corrections),'version_excluded_branches':sum(1 for b in self.branches if b['status']=='version_excluded'),'environment_branches':sum(1 for b in self.branches if b['environment']),'kinds':dict(collections.Counter(t['kind'] for t in self.topics)),'rule':'documented_manual only; no DB execution; no behavior upgrade; no manual/HELP body.'}
def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('names',nargs='*'); p.add_argument('--id'); p.add_argument('--name'); p.add_argument('--alias'); p.add_argument('--statement'); p.add_argument('--branch'); p.add_argument('--section'); p.add_argument('--node'); p.add_argument('--clause'); p.add_argument('--option'); p.add_argument('--search',action='store_true'); p.add_argument('--status'); p.add_argument('--environment'); p.add_argument('--version'); p.add_argument('--full',action='store_true'); p.add_argument('--list',action='store_true'); p.add_argument('--gaps',action='store_true'); p.add_argument('--syntax-choices',action='store_true'); p.add_argument('--stats',action='store_true'); p.add_argument('--data'); a=p.parse_args(); x=W02A(a.data); out=None
    if a.stats: out=x.stats()
    elif a.section: out=x.by_section(a.section,a.full)
    elif a.node: out=x.by_node(a.node,a.full)
    elif a.branch:
        b=x.branch_by.get(a.branch) or next((z for z in x.branches if norm(z['id'])==norm(a.branch)),None); out={'branch':x.branch_out(b,a.full)} if b else {'error':'unknown branch','branch':a.branch,'unknown':True}
    elif a.clause or a.option: out=x.clause(a.clause or a.option,a.full)
    elif a.gaps: out={'uncovered':x.uncovered,'corrections':x.corrections,'count':len(x.uncovered)+len(x.corrections)}
    elif a.syntax_choices: out={'count':len(x.choices),'items':x.choices}
    elif a.id:
        t=x.topic_by.get(a.id); out=x.topic_out(t,a.full) if t else {'error':'unknown id','id':a.id,'unknown':True}
    elif a.statement or a.name or a.alias:
        q=a.statement or a.name or a.alias; out=x.query(q,a.full,a.status,a.environment,a.version)
    elif a.list or a.status or a.environment:
        ts=[x.topic_out(t,a.full) for t in x.topics]
        if a.status: ts=[t for t in ts if any(b['status']==a.status for b in t['branches'])]
        if a.environment: ts=[t for t in ts if any(a.environment in b['environment'] for b in t['branches'])]
        out={'count':len(ts),'topics':ts}
    else:
        q=' '.join(a.names)
        if not q: p.error('需要名称、--id、--statement、--section、--node、--branch、--clause/--option、--list 或 --stats')
        out=x.query(q,a.full,a.status,a.environment,a.version)
    out.setdefault('target','MySQL 8.0.22'); out.setdefault('rule','W02A is a documentation-level DDL increment; 8.0 series manual is 8.0.46, HELP is 8.0.22; no DB/behavior execution; later-version branches are explicitly excluded.')
    print(json.dumps(out,ensure_ascii=False,indent=2)); sys.exit(2 if out.get('error') else 0)
if __name__=='__main__': main()
