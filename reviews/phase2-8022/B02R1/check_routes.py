"""From a clean sprint8022, verify exact fact IDs (no search). Stdout JSON, failure exit 1."""
from pathlib import Path
import json,sys,subprocess
def get(fid,filtered=False):
    cmd=[sys.executable,'-B','lookup.py','--phase2',fid,'--proof']
    if filtered:cmd+=['--citation','behavior']
    return json.loads(subprocess.check_output(cmd,timeout=45))
def check():
    records=list(map(json.loads,Path('phase2/records.jsonl').read_text().splitlines()))
    bound=json.loads(Path('phase2/fact-bindings.json').read_text())['facts']
    facts=[(r['id'],f['fact_id'],f['citation']) for r in records for f in r['facts']]
    assert len(facts)==len(bound) and set(f[1] for f in facts)==set(bound)
    errors=[]
    for rid,fid,citation in facts:
        for filtered in [False,True]:
            data=get(fid,filtered)
            rows=data['items']
            hits=[f for r in rows if r['id']==rid for f in r['phase2']['facts'] if f['fact_id']==fid]
            ok=(not rows and data['count']==0) if filtered and citation!='behavior' else (
                len(rows)==data['count']==len(hits)==1 and hits[0]['citable']==(citation=='behavior') and
                bool(hits[0]['resolved_steps']) and rows[0]['phase2']['validation']['valid'])
            if not ok:errors.append([rid,fid,'behavior' if filtered else 'default',data['count']])
    print(json.dumps(dict(facts=len(facts),queries=len(facts)*2,errors=errors),ensure_ascii=False))
    return int(bool(errors))
if __name__=='__main__':sys.exit(check())
