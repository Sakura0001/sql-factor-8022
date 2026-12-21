"""W02AR1 negatives on disposable copies: 5 original + 4 independent tamper + same-count replacement; CREATE VIEW control."""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent; W=HERE.parent; ROOT=HERE.parents[2]; B=ROOT/'breadth-8022'
def rows(p): return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def wr(p,rs): p.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rs))
def run(cwd,*args,timeout=180):
    p=subprocess.run([sys.executable,'-B',*args],cwd=cwd,capture_output=True,text=True,timeout=timeout); return p.returncode,p.stdout,p.stderr
def main():
    out={}
    with tempfile.TemporaryDirectory(prefix='w02ar2-neg-') as td:
        base=Path(td); src=W/'data'
        def case(mode):
            d=base/mode; d.mkdir(); shutil.copytree(src,d/'data'); shutil.copytree(W/'tools',d/'tools'); (d/'logs').mkdir(); shutil.copy2(W/'logs/build.json',d/'logs/build.json')
            f=d/'data/branches.jsonl'; rs=rows(f); bs=rows(d/'data/branches.jsonl'); expect=''
            if mode=='delete_branch':
                bs=[x for x in bs if x['id']!='15.1-ALTER-TABLE#algorithm']; wr(f,bs)
                tp=rows(d/'data/topics.jsonl')
                for x in tp:
                    if x['id']=='15.1-ALTER-TABLE': x['branch_ids']=[i for i in x['branch_ids'] if i!='15.1-ALTER-TABLE#algorithm']; x['branch_count']=len(x['branch_ids'])
                wr(d/'data/topics.jsonl',tp); expect='required branch missing 15.1-ALTER-TABLE#algorithm'
            elif mode=='misbind_alias':
                tp=rows(d/'data/topics.jsonl'); x=next(z for z in tp if z['id']=='15.1-CREATE-DATABASE'); x['aliases']=['CREATE SCHEMA WRONG']; wr(d/'data/topics.jsonl',tp); expect='topic name/alias'
            elif mode=='accept_later':
                x=next(z for z in bs if z['id']=='15.1-CREATE-TABLE#column-visible'); x['status']='supported'; x['introduced']=None; x['version_basis']='manual 8.0 series through 8.0.46; target 8.0.22; HELP 8.0.22'; x['coverage']='covered'; wr(f,bs); expect='required excluded missing'
            elif mode=='tamper_dependency':
                x=next(z for z in bs if z['id']=='15.1-CREATE-TABLE#as-select'); x['dependencies']=['15.1-NO-SUCH-TOPIC']; wr(f,bs); expect='dep topic'
            elif mode=='doc_to_behavior':
                x=next(z for z in bs if z['id']=='15.1-CREATE-VIEW#basic'); x['evidence_level']='behavior_verified'; wr(f,bs); expect='branch layer'
            elif mode=='template':
                x=next(z for z in bs if z['id']=='15.1-CREATE-TABLE#as-select'); x['template']='SELECT 1'; wr(f,bs); expect='template semantic as-select'
            elif mode=='conflicts':
                x=next(z for z in bs if z['id']=='15.1-CREATE-TABLE#as-select'); x['conflicts']=['15.1-INVALID#bogus']; wr(f,bs); expect='conflict ref'
            elif mode=='dependency_unrelated':
                x=next(z for z in bs if z['id']=='15.1-CREATE-TABLE#as-select'); x['dependencies']=['15.1-DROP-VIEW']; wr(f,bs); expect='as-select dependency semantics'
            elif mode=='source':
                x=next(z for z in bs if z['id']=='15.1-CREATE-TABLE#as-select'); x['source_node']='create-view'; x['source_section']='15.1.23'; wr(f,bs); expect='source node not allowed'
            elif mode=='delete_choice':
                for fn in ('source-choices.jsonl','syntax-choices.jsonl'):
                    pp=d/'data'/fn; cs=rows(pp); cs=[c for c in cs if c['key']!='create-table.forms']; wr(pp,cs)
                expect='required source choice missing create-table.forms'
            elif mode=='mislink':
                for fn in ('source-choices.jsonl','syntax-choices.jsonl'):
                    pp=d/'data'/fn; cs=rows(pp); c=next(c for c in cs if c['key']=='create-table.forms'); c['branch_ids']=['15.1-DROP-VIEW#drop-one']; wr(pp,cs)
                expect='unmapped branches'
            elif mode=='template_other':
                x=next(z for z in bs if z['id']=='15.1-CREATE-TABLE#like'); x['template']='SELECT 1'; wr(f,bs); expect='template semantic like'
            elif mode=='wrong_dep_other':
                x=next(z for z in bs if z['id']=='15.1-CREATE-TABLE#like'); x['dependencies']=['15.1-DROP-VIEW']; wr(f,bs); expect='like dependency semantics'
            elif mode=='replacement':
                old=next(z for z in bs if z['id']=='15.1-CREATE-TABLE#column-format'); bs=[z for z in bs if z['id']!='15.1-CREATE-TABLE#column-format']; fake=dict(old); fake['id']='15.1-CREATE-TABLE#fake-replacement'; fake['key']='fake-replacement'; fake['name']='FAKE replacement'; bs.append(fake); wr(f,bs)
                tp=rows(d/'data/topics.jsonl')
                for x in tp:
                    if x['id']=='15.1-CREATE-TABLE': x['branch_ids']=[('15.1-CREATE-TABLE#fake-replacement' if i=='15.1-CREATE-TABLE#column-format' else i) for i in x['branch_ids']]; x['branch_count']=len(x['branch_ids'])
                wr(d/'data/topics.jsonl',tp); expect='required branch missing 15.1-CREATE-TABLE#column-format'
            vc,vo,ve=run(base,str(W/'tools/verify_w02a.py'),'--w02ar2',str(d),'--breadth',str(B),'--root',str(ROOT),'--out',str(d/'verify.json'),'--quiet')
            try: errs=json.loads((d/'verify.json').read_text()).get('errors',[])
            except Exception: errs=[ve[-300:]]
            c,co,ce=run(base,str(W/'tools/lookup_w02a.py'),'--data',str(d/'data'),'CREATE VIEW')
            try: cd=json.loads(co)
            except Exception: cd={}
            ctrl=(c==0 and any(t['id']=='15.1-CREATE-VIEW' for t in cd.get('topics',[])) and cd.get('unknown') is False)
            ok=(vc!=0 and any(expect in e for e in errs) and ctrl)
            out[mode]={'verify_exit':vc,'errors':errs[:8],'expected_fragment':expect,'control':{'args':['CREATE VIEW'],'exit':c,'topics':[t['id'] for t in cd.get('topics',[])],'branch_count':(cd.get('topics') or [{}])[0].get('branch_count')},'rejected':ok}
            print(mode,{'verify_exit':vc,'errors':len(errs),'control':out[mode]['control']['branch_count'],'rejected':ok},flush=True)
        for m in ['delete_branch','misbind_alias','accept_later','tamper_dependency','doc_to_behavior','template','conflicts','dependency_unrelated','source','replacement','delete_choice','mislink','template_other','wrong_dep_other']: case(m)
    (W/'logs/negative.json').write_text(json.dumps({'cases':out,'all_rejected':all(v['rejected'] for v in out.values()),'method':'disposable copies of W02AR1 data/tools; W00/W01R2 read-only; no database'},ensure_ascii=False,indent=2)+'\n')
    if not all(v['rejected'] for v in out.values()): raise SystemExit(1)
    print('PASS: 14/14 W02AR2 negatives rejected; CREATE VIEW control normal')
if __name__=='__main__': main()
