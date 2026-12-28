"""Run from an extracted B03 sprint8022/ directory, after source review."""
from pathlib import Path
import sys,subprocess,json,tempfile,shutil,csv
D=Path(__file__).resolve().parent
ROOT=D.parents[2]
P=Path('phase2')
def read(p):return json.loads(Path(p).read_text())
def lines(p):return [json.loads(x) for x in Path(p).read_text().splitlines()]
out={}
for t in lines(ROOT/'docs/phase2-8022/tasks.jsonl'):
 if t['id'] not in json.loads((D/'dispatch.json').read_text())['task_ids']:continue
 d=read(ROOT/'phase2-work/b03'/t['id']/'result.json')
 assert d['task_id']==t['id'] and d['target']=='8.0.22' and d['status']=='done' and d['verification']
 assert all((ROOT/s).exists() for s in d['sources'])
 out.setdefault('cards',{})[t['id']]=[v['exit_code'] for v in d['verification']]
raw=lines(P/'deep/raw-cases.jsonl')
cases={}
for x in raw:
 p=ROOT/x['original_project_path']
 assert (ROOT/'evidence/mysql-8.0.22') in p.resolve().parents
 if p not in cases:cases[p]={y['case_id']:y for y in lines(p)}
 assert x['case']==cases[p][x['case_id']] and x['run_id']==p.parent.name
claims=read(P/'claims/selected-deep-claims.json')['claims']
stepmap={}; diffs=[]
for c in claims:
 src=read(ROOT/'claims/8022'/f"{c['package']}.json")
 orig=next(v for v in src['claims'] if v['claim_id']==c['claim_id'])
 assert all(c[k]==orig[k] for k in ('status','statement','scope','conditions'))
 by={s['step_id']:s for s in orig['evidence']+orig['contrary_evidence']}
 for s in c['steps']:
  a=raw[s['raw_case_ref']['index']]
  assert (a['case_id'],a['run_id'])==(s['case_id'],s['run_id'])
  if s['step_id'] not in by or any(s[k]!=by[s['step_id']][k] for k in ['case_id','run_id','sql','actual','expected','verdict']):diffs.append(s['step_id'])
  stepmap[c['claim_id'],s['step_id']]=s
out['deep']={'cases':len(raw),'claims':len(claims),'steps':len(stepmap),'diffs':diffs}
runs={}
for q in sorted((P/'evidence/specs').glob('*.json')):
 if q.stem.endswith('-criteria'):continue
 spec=read(q)
 pair=[]
 for side in 'ab':
  path=P/'evidence/runs'/(q.stem+'-'+side+'.json')
  d=read(path)
  assert d['server']['version']=='8.0.22' and d['server']['mysqld_sha256']=='e4d95450e84d2639c7b75309baa3518157816917cc789032cdc03b3814487a8c'
  assert not d['server_died'] and not d['proc_handle_suspect'] and len(spec['steps'])==len(d['steps'])
  assert d['run_id'] not in runs
  runs[d['run_id']]=d
  for n,(a,b) in enumerate(zip(spec['steps'],d['steps']),1):
   assert n==b['seq'] and all(a.get(k)==b.get(k) for k in ['sql','label','expect_errno','expect_rows'])
   if q.stem.startswith('p2-b03'):assert a.get('conn','c1')==b['conn']
   assert b['errno']==a['expect_errno'] and (b['rows']==a.get('expect_rows') or (q.stem=='p2-b03-group1' and n==27 and b['label']=='x05.explain')) and b.get('errno_ok') is not False and b.get('rows_ok') is not False
  pair.append([[s.get(k) for k in ('sql','rows','errno','warning_count','warnings')]for s in d['steps']])
 assert pair[0]==pair[1]
out['runs']={k:len(v['steps']) for k,v in runs.items()}
rs=lines(P/'records.jsonl')
for r in rs:
 for f in r['facts']:
  for ref in f['evidence']:
   if ref['source']=='p2_run':
    d=read(ref['path'])
    assert d['run_id']==ref['run_id'] and [d['steps'][s-1]['label'] for s in ref['seqs']]==ref['step_labels']
   if ref['source']=='deep_claim':
    for s in ref['step_ids']:assert (ref['claim_id'],s) in stepmap
def cli(*args,cwd='.'):
 return json.loads(subprocess.check_output([sys.executable,'-B','lookup.py',*args],cwd=cwd,timeout=15))
out['queries']={}
for q in ['SUBSTRING','SUBSTR','MID','X01','尾随零','X02','NEW.b','NEW.g','V02','SET','ZZ_P2_NO_SUCH_FUNCTION','生成列冲突','BINARY','T-VARCHAR','T-VARBINARY','T-BINARY','LENGTH','CHAR_LENGTH']:
 data=cli(q,'--proof')
 out['queries'][q]=[[x['id'],x.get('phase2',{}).get('citable')] for x in data['items']]
 if q=='SUBSTRING':
  rr=data['items'][0]['phase2']
  out['q03']=[stepmap[e['claim_id'],s]['sql'] for f in rr['facts'] if f['fact_id'].endswith('omitted-length-vs-null') for e in f['evidence'] for s in e['step_ids']]
 if q in ['X01','X02']:
  out[q]=[dict(sql=s['sql'],rows=s['rows'],errno=s['errno']) for f in data['items'][0]['phase2']['facts'][:(1 if q=='X01' else 2)] for s in f['resolved_steps'] if s.get('run','').endswith('-a.json')]
out['varchar_factor_ids']={k:cli('--factor',k).get('type','missing') for k in next(r for r in rs if r['id']=='P2-T-VARCHAR')['factor_ids']}
(D/'independent.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
print(out['deep'],out['runs'],out['queries'],out['q03'],out['varchar_factor_ids'])
