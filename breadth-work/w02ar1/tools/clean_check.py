"""W02AR1R1 clean rebuild/reverify on isolated root with read-only inputs + extracted package. Writes only temp root, plus --out."""
import json, shutil, subprocess, sys, tempfile, hashlib, argparse
from pathlib import Path
HERE=Path(__file__).resolve().parent; W=HERE.parent
def run(cwd,*args,timeout=600):
    p=subprocess.run([sys.executable,'-B',*args],cwd=cwd,capture_output=True,text=True,timeout=timeout); return p.returncode,p.stdout,p.stderr
def tree(d): return {str(p.relative_to(d)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path(d).rglob('*')) if p.is_file()}
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--root',required=True); ap.add_argument('--out',required=True); a=ap.parse_args()
    root=Path(a.root).resolve(); w=root/'breadth-work/w02ar1'; out=Path(a.out)
    orig=Path(tempfile.mkdtemp(prefix='w02ar1-orig-'))/'data'; shutil.copytree(w/'data',orig)
    for f in (w/'data').glob('*'): f.unlink()
    b_exit,b_out,b_err=run(root,str(w/'tools/build_w02a.py'))
    a1=tree(orig); a2=tree(w/'data') if (w/'data').is_dir() else {}; diff=[k for k in sorted(set(a1)|set(a2)) if a1.get(k)!=a2.get(k)]
    v_out=Path(tempfile.mkdtemp(prefix='w02ar1-verify-'))/'verify.json'
    v_exit,v_stdout,v_stderr=run(root,str(w/'tools/verify_w02a.py'),'--w02ar1',str(w),'--out',str(v_out),'--breadth',str(root/'breadth-8022'),'--root',str(root),'--quiet')
    try: ver=json.loads(v_out.read_text())
    except Exception: ver={'status':'NO_OUTPUT','errors':[v_stderr[-300:]]}
    n_exit,n_stdout,n_stderr=run(root,str(w/'tools/negative_w02a.py'))
    try: neg=json.loads((w/'logs/negative.json').read_text())
    except Exception: neg={'all_rejected':False,'cases':{}}
    res={'build_exit':b_exit,'build_stdout_tail':b_out.strip()[-500:],'data_diff_count':len(diff),'data_diff':diff[:20],'verify_exit':v_exit,'verify_status':ver.get('status'),'verify_errors':ver.get('errors',[])[:10],'negative_exit':n_exit,'negative_cases':len(neg.get('cases',{})),'negative_all_rejected':neg.get('all_rejected'),'negative_controls':{k:(v.get('control') or {}).get('exit') for k,v in neg.get('cases',{}).items()},'negative_stdout_tail':n_stdout.strip()[-300:]}
    out.write_text(json.dumps(res,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'build_exit':b_exit,'data_diff':len(diff),'verify_exit':v_exit,'verify':ver.get('status'),'negative_exit':n_exit,'neg':neg.get('all_rejected'),'neg_cases':len(neg.get('cases',{}))},ensure_ascii=False))
    if b_exit or diff or v_exit or n_exit or not neg.get('all_rejected'): raise SystemExit(1)
if __name__=='__main__': main()
