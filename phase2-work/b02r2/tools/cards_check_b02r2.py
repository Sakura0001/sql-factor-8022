"""Check B02R2 cards: 14 task dependencies/sources/log consistency, preserved old batches and baseline."""
import hashlib, importlib.util, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]; W=ROOT/'phase2-work'; A=W/'b02r2'
log=json.loads((A/'logs/command-results.json').read_text()); cmds={c['id']:c for c in log['commands']}
out={'digest':log['clean_digest'],'commands':len(log['commands']),'cards':{},'missing_sources':{},'log_mismatch':{}}
scope=json.loads((ROOT/'reviews/phase2-8022/A03/b-scope.json').read_text())['batches']['B02']; tasks={}
for line in (ROOT/'docs/phase2-8022/tasks.jsonl').read_text().splitlines():
    t=json.loads(line)
    if t['id'] in scope: tasks[t['id']]=t
for tid in tasks:
    p=A/tid/'result.json'; d=json.loads(p.read_text())
    assert d['task_id']==tid and d['target']=='8.0.22' and d['status']=='done' and d['verification'], tid
    assert sorted(d['dependencies'])==sorted(tasks[tid]['depends_on']), (tid,d['dependencies'],tasks[tid]['depends_on'])
    miss=[s for s in d['sources'] if not (ROOT/s).exists()]
    if miss: out['missing_sources'][tid]=miss
    mism=[]
    for v in d['verification']:
        c=cmds.get(v['id'])
        if not c or any(c.get(k)!=v.get(k) for k in ('command','exit_code','cwd_kind')): mism.append(v['id'])
    if mism: out['log_mismatch'][tid]=mism
    out['cards'][tid]={'verification':len(d['verification']),'dependencies':d['dependencies'],'sources':len(d['sources']),'facts':d['acceptance']['facts_checked']}
assert len(out['cards'])==14 and not out['missing_sources'] and not out['log_mismatch'], (out['missing_sources'],out['log_mismatch'])
man=json.loads((A/'logs/preserved.json').read_text())
for rel,h in (man.get('files') or {}).items(): assert hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()==h, rel
for rel,h in (man.get('digests') or {}).items():
    spec=importlib.util.spec_from_file_location('m_'+rel.split('/')[-2],ROOT/rel/'tools/p2_common.py'); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); assert m.package_digest()==h, rel
for c in ['S01','S02','S03','S04','T-VARCHAR','T-BINARY','T-VARBINARY','F-SUBSTRING','F-LENGTH','F-CHAR_LENGTH','X01','X02','G1']:
    assert (W/c/'result.json').read_bytes()==(W/'a01-snapshot/cards'/c/'result.json').read_bytes(), c
base=json.loads((ROOT/'docs/phase2-8022/baseline.json').read_text())
for rel,h in base['sha256'].items(): assert hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()==h, rel
out['old_batches_preserved']=True; out['baseline_ok']=True
(A/'logs/cards-check.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'status':'PASS','cards':len(out['cards']),'missing_sources':out['missing_sources'],'log_mismatch':out['log_mismatch'],'old_batches_preserved':True,'baseline_ok':True}))
