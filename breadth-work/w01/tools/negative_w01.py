"""W01 negative tests on disposable copies: missing alias, wrong binding, doc->behavior upgrade, wrong help link.
W00 stays read-only; unrelated SUBSTRING/ABS queries must still work."""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent; W=HERE.parent; ROOT=HERE.parents[2]; B=ROOT/'breadth-8022'
def rows(p): return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def write_rows(p,rs): p.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rs))
def run(cwd,*args,timeout=180):
    p=subprocess.run([sys.executable,'-B',*args],cwd=cwd,capture_output=True,text=True,timeout=timeout); return p.returncode,p.stdout,p.stderr
def main():
    out={}
    with tempfile.TemporaryDirectory(prefix='w01-neg-') as td:
        base=Path(td)
        wb=base/'breadth-8022'; wb.mkdir(); shutil.copytree(B/'data',wb/'data'); shutil.copy2(B/'sources.json',wb/'sources.json'); (wb/'official').symlink_to(B/'official',target_is_directory=True)
        ww=base/'w01'; ww.mkdir(); shutil.copytree(W/'data',ww/'data'); shutil.copytree(W/'tools',ww/'tools'); (ww/'logs').mkdir(); shutil.copy2(W/'logs/build.json',ww/'logs/build.json')
        def reset():
            # restore mutable files
            shutil.copy2(W/'data/corrections.jsonl',ww/'data/corrections.jsonl'); shutil.copy2(W/'data/help-map.jsonl',ww/'data/help-map.jsonl'); shutil.copy2(B/'data/catalog.jsonl',wb/'data/catalog.jsonl')
        def unrelated():
            res={}
            for q in ['SUBSTRING','ABS']:
                c,o,e=run(base,'tools/lookup_w01.py' if False else str(ww/'tools/lookup_w01.py'),'--breadth',str(wb),'--w01',str(ww),q) if False else run(base,str(ww/'tools/lookup_w01.py'),'--breadth',str(wb),'--w01',str(ww),q)
                try: d=json.loads(o)
                except Exception: d={}
                res[q]={'exit':c,'count':d.get('count'),'ids':[i['id'] for i in d.get('items',[])][:4]}
            return res
        def case(mode):
            reset()
            if mode=='missing_alias':
                rs=rows(ww/'data/corrections.jsonl'); changed=False
                for r in rs:
                    if r['type']=='alias_add' and r['target_entry']=='fn.COUNT':
                        r['add']['aliases']=[a for a in r['add']['aliases'] if a!='COUNT DISTINCT']; changed=True
                write_rows(ww/'data/corrections.jsonl',rs); assert changed
                expect='probe COUNT DISTINCT'
            elif mode=='wrong_binding':
                rs=rows(ww/'data/corrections.jsonl'); changed=False
                for r in rs:
                    if r['type']=='alias_add' and r['target_entry']=='fn.COUNT':
                        r['target_entry']='fn.SUM'; changed=True
                write_rows(ww/'data/corrections.jsonl',rs); assert changed
                # add alias to fn.SUM too by changing target; verify probe COUNT DISTINCT expects fn.COUNT
                expect='probe COUNT DISTINCT'
            elif mode=='doc_to_behavior':
                rs=rows(wb/'data/catalog.jsonl')
                e=next(x for x in rs if x['id']=='fn.SUBSTRING'); e['verification']='behavior'; write_rows(wb/'data/catalog.jsonl',rs)
                expect='function not prepare_only: fn.SUBSTRING'
            elif mode=='wrong_help_link':
                rs=rows(ww/'data/help-map.jsonl'); h=next(x for x in rs if x['help_id']==417); h['proposed_links']=['fn.SUM']; write_rows(ww/'data/help-map.jsonl',rs)
                expect='help-topic 417 mapping'
            vc,vo,ve=run(base,str(ww/'tools/verify_w01.py'),'--breadth',str(wb),'--w01',str(ww),'--out',str(base/'verify.json'),'--root',str(ROOT),'--quiet')
            errs=[]
            try: errs=json.loads((base/'verify.json').read_text()).get('errors',[])
            except Exception: errs=[ve[-200:]]
            u=unrelated()
            ok=(vc!=0 and any(expect in e for e in errs) and all(v['exit']==0 and v['count']==1 for v in u.values()))
            out[mode]={'verify_exit':vc,'errors':errs[:6],'expected_error_fragment':expect,'unrelated':u,'rejected':ok}
            print(mode,{'verify_exit':vc,'errors':len(errs),'unrelated':{k:v['count'] for k,v in u.items()},'rejected':ok},flush=True)
        for m in ['missing_alias','wrong_binding','doc_to_behavior','wrong_help_link']: case(m)
    (W/'logs/negative.json').write_text(json.dumps({'cases':out,'all_rejected':all(v['rejected'] for v in out.values()),'method':'disposable copies of W00 data + W01 data; W00 official symlinked read-only; no database'},ensure_ascii=False,indent=2)+'\n')
    if not all(v['rejected'] for v in out.values()): raise SystemExit(1)
    print('PASS: 4/4 W01 semantic negatives rejected; unrelated SUBSTRING/ABS queries normal')
if __name__=='__main__': main()
