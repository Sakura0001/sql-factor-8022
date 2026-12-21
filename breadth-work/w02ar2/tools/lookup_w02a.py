"""W02AR2 DDL query: exact names, section/node scope, full-layer filter intersection, recursive filtered expansion; docs only."""
import json, argparse, sys, re, collections
from pathlib import Path
HERE=Path(__file__).resolve().parent; W=HERE.parent; ROOT=HERE.parents[2]
def rows(p): return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def norm(x): return ' '.join(str(x).upper().strip().rstrip(';').split())
def sec_match(sec,key): return sec==key or str(sec).startswith(str(key)+'.')
def opt_match(b,q):
    n=norm(q); hay=norm(' '.join([b.get('choice',''),b.get('name',''),b.get('key',''),b.get('kind',''),*[str(x) for x in (b.get('options') or [])],*[str(x) for x in (b.get('values') or [])]]))
    return n in hay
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
    def matches(self,b,status=None,environment=None,version=None,option=None):
        if status and b['status']!=status: return False
        if environment and environment not in b['environment']: return False
        if version and b.get('introduced')!=version: return False
        if option and not opt_match(b,option): return False
        return True
    def branch_out(self,b,full=False):
        o=dict(b)
        if not full:
            for k in ('source_heading','version_basis','target','entry_name','source_node'): o.pop(k,None)
        return o
    def topic_out(self,t,full=False,bs=None):
        bs=[self.branch_by[i] for i in t['branch_ids']] if bs is None else bs
        o=dict(t); o['branches']=[self.branch_out(b,full) for b in bs]; o['branch_count']=len(bs); o['children']=list(t.get('children') or [])
        if not full: o.pop('branch_ids',None)
        return o
    def expand(self,tid,stack=(),full=False,status=None,environment=None,version=None,option=None):
        out=[]; stack=stack+(tid,)
        for cid in self.topic_by.get(tid,{}).get('children',[]):
            if cid in stack or cid not in self.topic_by: continue
            bs=[b for b in self.branches_by[cid] if self.matches(b,status,environment,version,option)]
            if not bs: continue
            t=self.topic_by[cid]; out.append({'id':cid,'name':t['name'],'path':[tid,cid],'status':'syntax_child','branch_count':len(bs),'branches':[self.branch_out(b,full) for b in bs]})
            out+=self.expand(cid,stack,full,status,environment,version,option)
        seen=set(); ded=[]
        for x in out:
            if x['id'] in seen: continue
            seen.add(x['id']); ded.append(x)
        return ded
    def query(self,q='',full=False,status=None,environment=None,version=None,search=False,expand=False,option=None):
        qn=norm(q); tids=[]; direct=[]
        if qn:
            if search:
                for t in self.topics:
                    if qn in norm(' '.join([t['id'],t['name'],*t['aliases']])): tids.append(t['id'])
                for b in self.branches:
                    if qn in norm(' '.join([b['id'],b['name'],b['choice'],*b.get('options',[])])): direct.append(b)
            else:
                if qn in self.by_name: tids=self.by_name[qn]
                for b in self.branches:
                    if qn in {norm(b['id']),norm(b['key'])}: direct.append(b)
        ts=[]
        for tid in sorted(set(tids)):
            bs=[b for b in self.branches_by[tid] if self.matches(b,status,environment,version,option)]
            if not bs: continue
            o=self.topic_out(self.topic_by[tid],full,bs)
            if expand: o['expanded']=self.expand(tid,full=full,status=status,environment=environment,version=version,option=option)
            ts.append(o)
        if direct:
            d=[b for b in direct if self.matches(b,status,environment,version,option)]
            if not ts and d: return {'query':q,'count':len(d),'branches':[self.branch_out(b,full) for b in d],'unknown':False,'empty':False,'filtered':bool(status or environment or version or option)}
            if not d and not ts: return {'query':q,'count':0,'topics':[],'branches':[],'unknown':False,'empty':True,'filtered':True,'note':'分支存在但不满足过滤条件（空交集）'}
        out={'query':q,'count':len(ts),'topics':ts,'unknown':not bool(ts),'empty':not bool(ts),'filtered':bool(status or environment or version or option)}
        if direct and ts: out['matching_branches']=[self.branch_out(b,full) for b in direct if self.matches(b,status,environment,version,option)]
        if qn: out['node_hits']=[n for n in self.nodes if sec_match(n['section'],qn) or qn in norm(n['node']+' '+n['heading'])]
        if not ts:
            out['gap_hits']=[g for g in self.uncovered if qn and qn in norm(json.dumps(g,ensure_ascii=False))]; out['correction_hits']=[g for g in self.corrections if qn and qn in norm(json.dumps(g,ensure_ascii=False))]
            out['note']=('空交集：对象存在但过滤条件不匹配；' if out['filtered'] else '')+'精确名称/别名/ID 未命中；子串请用 --search。'
        return out
    def by_section(self,key,full=False,status=None,environment=None,version=None,option=None):
        k=str(key); bs=[b for b in self.branches if sec_match(b['source_section'],k) and self.matches(b,status,environment,version,option)]
        nodes=[n for n in self.nodes if sec_match(n['section'],k)]; tids=sorted({b['entry_id'] for b in bs}); tops=[]
        for t in tids:
            b2=[b for b in bs if b['entry_id']==t]; tops.append(self.topic_out(self.topic_by[t],full,b2))
        return {'section':k,'count':len(tops),'topics':tops,'branches':[self.branch_out(b,full) for b in bs],'nodes':nodes,'empty':not bool(bs),'filtered':bool(status or environment or version or option),'note':'只返回章节相等或编号+点后代；所有返回分支均满足过滤谓词。'}
    def by_node(self,key,full=False,status=None,environment=None,version=None,option=None):
        n=self.node_by.get(key)
        if not n: return {'error':'unknown node','node':key}
        bs=[b for b in self.branches if b['source_node']==key and self.matches(b,status,environment,version,option)]
        tids=sorted({b['entry_id'] for b in bs}) if bs else ([t for t in n.get('topics',[]) if t in self.topic_by] if not (status or environment or version or option) else [])
        tops=[]
        for t in tids:
            b2=[b for b in bs if b['entry_id']==t]; tops.append(self.topic_out(self.topic_by[t],full,b2))
        return {'node':n,'topics':tops,'branches':[self.branch_out(b,full) for b in bs],'navigation_only':n['role'] in ('navigation','index','example','note','side_effect'),'empty':not bool(bs),'filtered':bool(status or environment or version or option),'note':'branches 只列 source_node 恰为该节点且满足过滤的分支；导航/参考节点不作为可执行语法来源。'}
    def clause(self,key,full=False,status=None,environment=None,version=None):
        bs=[b for b in self.branches if opt_match(b,key) and self.matches(b,status,environment,version)]
        return {'clause':key,'count':len(bs),'branches':[self.branch_out(b,full) for b in bs],'topics':sorted({b['entry_id'] for b in bs}),'unknown':not bool(bs),'empty':not bool(bs),'note':'只匹配 choice/name/key/kind/options/values，不匹配 note 说明文字。'}
    def list_topics(self,full=False,status=None,environment=None,version=None,option=None):
        out=[]
        for t in self.topics:
            bs=[b for b in self.branches_by[t['id']] if self.matches(b,status,environment,version,option)]
            if bs: out.append(self.topic_out(t,full,bs))
        return {'count':len(out),'topics':out,'empty':not bool(out),'filtered':bool(status or environment or version or option)}
    def stats(self):
        return {'target':'8.0.22','topics':len(self.topics),'branches':len(self.branches),'nodes':len(self.nodes),'ddl_nodes':sum(1 for n in self.nodes if n['scope']=='ddl_15_1'),'cross_refs':sum(1 for n in self.nodes if n['scope']=='cross_ref'),'source_choices':len(self.choices),'uncovered':len(self.uncovered),'corrections':len(self.corrections),'status_counts':dict(collections.Counter(b['status'] for b in self.branches)),'environment_branches':sum(1 for b in self.branches if b['environment']),'kinds':dict(collections.Counter(t['kind'] for t in self.topics)),'rule':'documented_manual only; no DB execution/behavior upgrade; no manual/HELP body.'}
def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('names',nargs='*'); p.add_argument('--id'); p.add_argument('--name'); p.add_argument('--alias'); p.add_argument('--statement'); p.add_argument('--branch'); p.add_argument('--section'); p.add_argument('--node'); p.add_argument('--clause'); p.add_argument('--option'); p.add_argument('--search',action='store_true'); p.add_argument('--expand',action='store_true'); p.add_argument('--status'); p.add_argument('--environment'); p.add_argument('--version'); p.add_argument('--full',action='store_true'); p.add_argument('--list',action='store_true'); p.add_argument('--gaps',action='store_true'); p.add_argument('--syntax-choices',action='store_true'); p.add_argument('--stats',action='store_true'); p.add_argument('--data'); a=p.parse_args(); x=W02A(a.data); out=None
    # incompatible top-level selectors
    sel=[a.id,a.name,a.alias,a.statement,a.branch,a.section,a.node,a.clause,a.option]
    if a.section and a.node:
        out={'error':'incompatible selectors: --section with --node','empty':True}
    elif (a.id and any([a.name,a.alias,a.statement,a.branch,a.section,a.node,a.clause,a.option])) or (a.statement and (a.name or a.alias or a.branch or a.section or a.node)) or (a.name and a.alias):
        out={'error':'incompatible selectors','empty':True,'note':'一次只用一类定位器；过滤参数可与 statement/name/id/section/node/branch 组合。'}
    elif a.stats: out=x.stats()
    elif a.section: out=x.by_section(a.section,a.full,a.status,a.environment,a.version,a.option or a.clause)
    elif a.node: out=x.by_node(a.node,a.full,a.status,a.environment,a.version,a.option or a.clause)
    elif a.branch:
        b=x.branch_by.get(a.branch) or next((z for z in x.branches if norm(z['id'])==norm(a.branch)),None)
        if not b: out={'error':'unknown branch','branch':a.branch,'unknown':True}
        elif x.matches(b,a.status,a.environment,a.version,a.option or a.clause): out={'branch':x.branch_out(b,a.full)}
        else: out={'branch':None,'branches':[],'count':0,'empty':True,'filtered':True,'note':'分支存在但不满足过滤条件（空交集）'}
    elif a.gaps: out={'uncovered':x.uncovered,'corrections':x.corrections,'count':len(x.uncovered)+len(x.corrections)}
    elif a.syntax_choices: out={'count':len(x.choices),'items':x.choices}
    elif a.id:
        t=x.topic_by.get(a.id)
        if not t: out={'error':'unknown id','id':a.id,'unknown':True}
        else:
            bs=[b for b in x.branches_by[a.id] if x.matches(b,a.status,a.environment,a.version,a.option or a.clause)]
            if not bs: out={'id':a.id,'count':0,'topics':[],'branches':[],'empty':True,'filtered':True,'note':'主题存在但过滤后无分支（空交集）'}
            else:
                out=x.topic_out(t,a.full,bs)
                if a.expand: out['expanded']=x.expand(a.id,full=a.full,status=a.status,environment=a.environment,version=a.version,option=a.option or a.clause)
    elif a.statement or a.name or a.alias:
        out=x.query(a.statement or a.name or a.alias,a.full,a.status,a.environment,a.version,a.search,a.expand,a.option or a.clause)
    elif a.clause or a.option:
        out=x.clause(a.clause or a.option,a.full,a.status,a.environment,a.version)
    elif a.version or a.status or a.environment or a.list:
        out=x.list_topics(a.full,a.status,a.environment,a.version,a.option or a.clause)
    elif a.search:
        q=' '.join(a.names); out=x.query(q,a.full,a.status,a.environment,a.version,search=True,expand=a.expand,option=a.option or a.clause) if q else x.list_topics(a.full,a.status,a.environment,a.version)
    else:
        q=' '.join(a.names)
        if not q: p.error('需要名称、--id、--statement、--section、--node、--branch、--clause/--option、--list 或 --stats')
        out=x.query(q,a.full,a.status,a.environment,a.version,False,a.expand,a.option or a.clause)
    out.setdefault('target','MySQL 8.0.22'); out.setdefault('rule','W02AR2 documentation-level DDL; 8.0 series manual 8.0.46; HELP 8.0.22; no DB/behavior; filters apply to all returned layers; --name exact, --search substring; --expand only with --statement/--name/--id.')
    print(json.dumps(out,ensure_ascii=False,indent=2)); sys.exit(2 if out.get('error') else 0)
if __name__=='__main__': main()
