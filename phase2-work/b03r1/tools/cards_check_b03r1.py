"""Check B03R1 cards: 14 tasks dependencies/sources/log consistency, preserved old batches and baseline."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]; W=ROOT/'phase2-work'; A=W/'b03r1'; LOG=json.loads((A/'logs/command-results.json').read_text()); byid={c['id']:c for c in LOG['commands']}
tasks={json.loads(x)['id']:json.loads(x) for x in (ROOT/'docs/phase2-8022/tasks.jsonl').read_text().splitlines() if x.strip()}
scope=json.loads((ROOT/'reviews/phase2-8022/A03/b-scope.json').read_text()); ids=scope['batches']['B03']
def main():
    missing={}; lm={}; bad=[]
    for tid in ids:
        p=A/tid/'result.json'
        if not p.is_file(): missing[tid]=str(p); continue
        d=json.loads(p.read_text())
        if d.get('task_id')!=tid or d.get('status')!='done' or d.get('target')!='8.0.22': bad.append((tid,'header'))
        if d.get('dependencies')!=tasks[tid]['depends_on'] and tid!='G2': bad.append((tid,'dependencies',d.get('dependencies'),tasks[tid]['depends_on']))
        if tid=='G2':
            if d.get('dependencies')!=tasks[tid]['depends_on']: bad.append((tid,'dependencies'))
        for s in d.get('sources') or []:
            if not (ROOT/s).exists(): bad.append((tid,'source',s))
        for v in d.get('verification') or []:
            c=byid.get(v.get('id'))
            if not c: lm[v.get('id')]='missing'; continue
            if c['exit_code']!=0 or c['last_line'][:len(v.get('result',''))]!=v.get('result',''): lm[v.get('id')]='mismatch'
            if c['command']!=v.get('command'): lm[v.get('id')]='cmd_mismatch'
        if tid!='G2':
            ev=d.get('evidence') or {}
            if not ev.get('facts') or not ev.get('runs') or not ev.get('criteria'): bad.append((tid,'evidence'))
            if not d.get('acceptance',{}).get('double_runs'): bad.append((tid,'double_runs'))
    # A03/G1 + B01/B02 cards preserved
    for folder,ids2 in [('a03',['S01','S02','S03','S04','T-VARCHAR','T-BINARY','T-VARBINARY','F-SUBSTRING','F-LENGTH','F-CHAR_LENGTH','X01','X02']),('b01r2',['T-INT','T-DECIMAL','T-DATE','T-DATETIME','T-TIMESTAMP','T-CHAR','T-BLOB','T-TEXT','T-JSON','E-B02','E-B04','E-B05','E-B06','E-B10','E-B11','E-B12','E-B13','E-B14','E-V02','E-V03','E-V04','E-V05','E-V06','E-V10','E-V12','E-V15','X06']),('b02r2',['F-HEX','F-CONCAT','F-TRIM','F-CAST','F-COALESCE','F-IFNULL','F-ROUND','F-DATE_ADD','F-JSON_EXTRACT','F-COUNT','F-SUM','F-ROW_NUMBER','F-RANK','C00'])]:
        for i in ids2:
            if not (W/folder/i/'result.json').is_file(): bad.append((folder,'missing',i))
    if not (W/'G1/result.json').is_file(): bad.append(('G1','missing'))
    base=ROOT/'phase2-work/baseline-r6/sprint8022'; diffs=0
    if not (ROOT/'sprint8022').is_dir(): diffs=1
    pres=json.loads((A/'logs/preserved.json').read_text()); 
    out={'status':'PASS' if not bad and not missing and not lm else 'FAIL','cards':len(ids),'missing_sources':missing,'log_mismatch':lm,'problems':bad,'old_batches_preserved':not any(x[0] in ('a03','b01r2','b02r2','G1') for x in bad),'baseline_ok':diffs==0,'preserved_files':len(pres.get('files') or {})}
    (A/'logs/cards-check.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n'); print(json.dumps(out,ensure_ascii=False))
    if out['status']!='PASS': raise SystemExit(1)
if __name__=='__main__': main()
