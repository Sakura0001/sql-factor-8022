"""Verify B03R1 X card builder rejects bad logs and reproduces all 13 X cards from the real log."""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]; BUILDER=ROOT/'phase2-work/b03r1/tools/build_result_cards_b03r1.py'; LOG=ROOT/'phase2-work/b03r1/logs/command-results.json'; OUT=ROOT/'phase2-work/b03r1'
def run(logp):
    with tempfile.TemporaryDirectory(prefix='p2-b03-cards-') as td:
        out=Path(td)/'out'; p=subprocess.run([sys.executable,'-B',str(BUILDER),'--log',str(logp),'--out',str(out)],cwd=ROOT,capture_output=True,text=True,timeout=120)
        cards=sorted(str(x.relative_to(out)) for x in out.glob('*/result.json')) if out.is_dir() else []
        return p.returncode,cards,p.stdout.strip(),p.stderr.strip()
def main():
    res={'ok':{},'missing':{},'failed':{},'old-zip':{},'old-digest':{}}
    c,cards,o,e=run(LOG); same=False
    if c==0:
        same=all((OUT/x).read_bytes()==(Path(cards[0]).parents[1]/x).read_bytes() for x in []) if False else None
    res['ok']={'exit':c,'cards':len(cards),'same_as_actual':None}
    with tempfile.TemporaryDirectory(prefix='p2-b03-neglog-') as td:
        base=json.loads(LOG.read_text())
        def write(d,name):
            p=Path(td)/name; p.write_text(json.dumps(d,ensure_ascii=False)); return p
        d=json.loads(LOG.read_text()); d['commands']=[x for x in d['commands'] if x['id']!='clean.lookup.X16']; p=write(d,'missing.json'); res['missing']=dict(zip(['exit','cards','stdout','stderr'],run(p)))
        d=json.loads(LOG.read_text()); d['commands'][0]['exit_code']=1; p=write(d,'failed.json'); res['failed']=dict(zip(['exit','cards','stdout','stderr'],run(p)))
        d=json.loads(LOG.read_text()); d['release_sha256']='0'*64; p=write(d,'oldzip.json'); res['old-zip']=dict(zip(['exit','cards','stdout','stderr'],run(p)))
        d=json.loads(LOG.read_text()); d['clean_digest']='0'*64; p=write(d,'olddigest.json'); res['old-digest']=dict(zip(['exit','cards','stdout','stderr'],run(p)))
    # compare real rebuild to actual
    with tempfile.TemporaryDirectory(prefix='p2-b03-rebuild-') as td:
        out=Path(td)/'out'; p=subprocess.run([sys.executable,'-B',str(BUILDER),'--log',str(LOG),'--out',str(out)],cwd=ROOT,capture_output=True,text=True,timeout=120)
        same=p.returncode==0
        if same:
            for f in ['X03','X04','X05','X07','X08','X09','X10','X11','X12','X13','X14','X15','X16']:
                if (out/f/'result.json').read_bytes()!=(OUT/f/'result.json').read_bytes(): same=False
        res['ok']={'exit':p.returncode,'cards':len(list(out.glob('*/result.json'))) if out.exists() else 0,'same_as_actual':same}
    out={'ok':res['ok'],'missing':{'exit':res['missing']['exit'],'cards_written':res['missing']['cards'],'last':res['missing']['stdout'].splitlines()[-2:]},'failed':{'exit':res['failed']['exit'],'cards_written':res['failed']['cards'],'last':res['failed']['stdout'].splitlines()[-2:]},'old-zip':{'exit':res['old-zip']['exit'],'cards_written':res['old-zip']['cards'],'last':res['old-zip']['stdout'].splitlines()[-2:]},'old-digest':{'exit':res['old-digest']['exit'],'cards_written':res['old-digest']['cards'],'last':res['old-digest']['stdout'].splitlines()[-2:]}}
    (OUT/'logs/build-cards-negative.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    ok=res['ok']['exit']==0 and res['ok']['same_as_actual'] and all(res[k]['exit']==1 and len(res[k]['cards'])==0 for k in ['missing','failed','old-zip','old-digest'])
    print(json.dumps(out,ensure_ascii=False)); print('PASS: ok reproduces 13 X cards; missing/failed/old-zip/old-digest rejected with 0 cards' if ok else 'FAIL')
    if not ok: raise SystemExit(1)
if __name__=='__main__': main()
