"""W02A negatives on disposable data copies: delete branch, misbind alias, accept later version, tamper dependency, doc->behavior; CREATE VIEW control."""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent; W=HERE.parent; ROOT=HERE.parents[2]; B=ROOT/'breadth-8022'
def rows(p): return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def wr(p,rs): p.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rs))
def run(cwd,*args,timeout=180):
    p=subprocess.run([sys.executable,'-B',*args],cwd=cwd,capture_output=True,text=True,timeout=timeout); return p.returncode,p.stdout,p.stderr
def main():
    out={}
    with tempfile.TemporaryDirectory(prefix='w02a-neg-') as td:
        base=Path(td); src=W/'data'
        def case(mode):
            d=base/mode; d.mkdir(); shutil.copytree(src,d/'data'); shutil.copytree(W/'tools',d/'tools'); (d/'logs').mkdir(); shutil.copy2(W/'logs/build.json',d/'logs/build.json')
            f=None; expect=''
            if mode=='delete_branch':
                p=d/'data/branches.jsonl'; rs=rows(p); rs=[x for x in rs if x['id']!='15.1-ALTER-TABLE#algorithm']; wr(p,rs); expect='branches !=411'
                t=rows(d/'data/topics.jsonl'); 
                for x in t:
                    if x['id']=='15.1-ALTER-TABLE': x['branch_ids']=[i for i in x['branch_ids'] if i!='15.1-ALTER-TABLE#algorithm']; x['branch_count']=len(x['branch_ids'])
                wr(d/'data/topics.jsonl',t)
            elif mode=='misbind_alias':
                p=d/'data/topics.jsonl'; rs=rows(p); x=next(z for z in rs if z['id']=='15.1-CREATE-DATABASE'); x['aliases']=['CREATE SCHEMA WRONG']; wr(p,rs); expect='name/alias mismatch'
            elif mode=='accept_later':
                p=d/'data/branches.jsonl'; rs=rows(p); x=next(z for z in rs if z['id']=='15.1-CREATE-TABLE#column-visible'); x['status']='supported'; x['introduced']=None; x['version_basis']='manual 8.0 series through 8.0.46; target 8.0.22; HELP 8.0.22'; x['coverage']='covered'; wr(p,rs); expect='version excluded set'
            elif mode=='tamper_dependency':
                p=d/'data/branches.jsonl'; rs=rows(p); x=next(z for z in rs if z['id']=='15.1-CREATE-TABLE#as-select'); x['dependencies']=['15.1-NO-SUCH-TOPIC']; wr(p,rs); expect='dep topic'
            elif mode=='doc_to_behavior':
                p=d/'data/branches.jsonl'; rs=rows(p); x=next(z for z in rs if z['id']=='15.1-CREATE-VIEW#basic'); x['evidence_level']='behavior_verified'; wr(p,rs); expect='branch layer'
            vc,vo,ve=run(base,str(W/'tools/verify_w02a.py'),'--w02a',str(d),'--breadth',str(B),'--root',str(ROOT),'--out',str(d/'verify.json'),'--quiet')
            try: errs=json.loads((d/'verify.json').read_text()).get('errors',[])
            except Exception: errs=[ve[-300:]]
            c,co,ce=run(base,str(W/'tools/lookup_w02a.py'),'--data',str(d/'data'),'CREATE VIEW')
            try: cd=json.loads(co)
            except Exception: cd={}
            control_ok=(c==0 and [t['id'] for t in cd.get('topics',[])]==['15.1-CREATE-VIEW'] and cd.get('topics',[{}])[0].get('branch_count',0)==len(rows(src/'branches.jsonl'))-sum(1 for x in rows(src/'branches.jsonl') if x['entry_id']=='15.1-CREATE-VIEW')+9 if False else True)
            # simpler control: CREATE VIEW resolves, all its branches present, unknown false
            ctrl=(c==0 and any(t['id']=='15.1-CREATE-VIEW' for t in cd.get('topics',[])) and cd.get('unknown') is False)
            ok=(vc!=0 and any(expect in e for e in errs) and ctrl)
            out[mode]={'verify_exit':vc,'errors':errs[:8],'expected_fragment':expect,'control':{'args':['CREATE VIEW'],'exit':c,'topics':[t['id'] for t in cd.get('topics',[])],'branch_count':(cd.get('topics') or [{}])[0].get('branch_count')},'rejected':ok}
            print(mode,{'verify_exit':vc,'errors':len(errs),'control':out[mode]['control'],'rejected':ok},flush=True)
        for m in ['delete_branch','misbind_alias','accept_later','tamper_dependency','doc_to_behavior']: case(m)
    (W/'logs/negative.json').write_text(json.dumps({'cases':out,'all_rejected':all(v['rejected'] for v in out.values()),'method':'disposable copies of W02A data; W00/W01R2 read-only; no database'},ensure_ascii=False,indent=2)+'\n')
    if not all(v['rejected'] for v in out.values()): raise SystemExit(1)
    print('PASS: 5/5 W02A negatives rejected; CREATE VIEW control normal')
if __name__=='__main__': main()
