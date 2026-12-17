"""R2 acceptance checks for lookup filters (items, detail.branches, pages, evidence)."""
import json,subprocess,sys
from pathlib import Path
B=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B))
import lookup

def need(x,why):
    if not x: raise SystemExit('FAIL: '+why)
def cli(*args):
    p=subprocess.run([sys.executable,'-B','lookup.py',*args],cwd=B,capture_output=True,text=True,timeout=60)
    need(p.returncode==0,'cli exit: '+' '.join(args)+' '+p.stderr[-300:])
    return json.loads(p.stdout)
BY={d['id']:d for d in lookup.rows('branches')}
def branches(eid,citation=None,status=None):
    return [b for b in BY[eid]['branches']
            if (citation is None or b.get('citation')==citation)
            and (status is None or b.get('status')==status)]
def check_partition(eid, cit):
    exp=branches(eid,citation=cit)
    q=cli(eid,'--branches','--proof','--citation',cit,'--step-limit','500')
    if not exp:
        need(q['count']==0 and q['items']==[] and q['evidence']['total_steps']==0 and q.get('note'),f'{eid} {cit} empty')
    else:
        need(q['count']==1 and len(q['items'][0]['detail']['branches'])==len(exp),f'{eid} {cit} branch count')
        need(all(b.get('citation')==cit for b in q['items'][0]['detail']['branches']),f'{eid} {cit} branch level')
        need(all(s['citation']==cit for s in q['evidence']['steps']),f'{eid} {cit} evidence level')
    return q

def main():
    # representative filter probes
    for eid in ('13-BINARY','15.1-ALTER-TABLE-PARTITION','15.7-SHUTDOWN'):
        for cit in ('behavior','observed','pending','candidate'):
            check_partition(eid,cit)
    # BINARY behavior vs observed detail and evidence
    q=cli('13-BINARY','--branches','--proof','--citation','behavior','--step-limit','500')
    need(q['count']==1 and len(q['items'][0]['detail']['branches'])==len(branches('13-BINARY',citation='behavior')),'BINARY behavior detail')
    need(q['items'][0]['detail']['total_branches']==len(BY['13-BINARY']['branches']),'BINARY total_branches')
    need(all(s['citation']=='behavior' for s in q['evidence']['steps']),'BINARY evidence behavior')
    # no filter keeps full context
    qall=cli('13-BINARY','--branches','--proof','--step-limit','500')
    need(len(qall['items'][0]['detail']['branches'])==len(BY['13-BINARY']['branches']),'BINARY unfiltered branches')
    need(qall['evidence']['total_steps']>=q['evidence']['total_steps'],'BINARY unfiltered evidence')
    # status + citation combination
    for eid in ('13-BINARY','15.1-ALTER-TABLE-PARTITION','15.7-SHUTDOWN'):
        for status in ('verified','observed','candidate'):
            for cit in ('behavior','pending','observed'):
                exp=[b for b in branches(eid,status=status,citation=cit)]
                q=cli(eid,'--branches','--proof','--status',status,'--citation',cit,'--step-limit','500')
                if exp:
                    need(q['count']==1 and len(q['items'][0]['detail']['branches'])==len(exp),f'{eid} {status} {cit} count')
                    need(all(s['status']==status and s['citation']==cit for s in q['evidence']['steps']),f'{eid} {status} {cit} evidence')
                else:
                    need(q['count']==0 and q['items']==[] and q['evidence']['total_steps']==0 and q.get('note'),f'{eid} {status} {cit} empty')
    # branch positive and negative
    q=cli('--branch','13-BINARY#B1','--proof','--step-limit','500')
    need(q['count']==1 and q['branch']['branch_id']=='13-BINARY#B1','branch query')
    need(all(s['branch_id']=='13-BINARY#B1' for s in q['evidence']['steps']),'branch evidence filter')
    q=cli('--branch','13-BINARY#B1','--citation','observed','--proof')
    need(q['count']==0 and q['items']==[] and q['evidence']['total_steps']==0 and q.get('branch_error'),'branch filter mismatch')
    q=cli('--branch','13-BINARY#B2','--citation','behavior','--proof')
    need(q['count']==0 and q['items']==[],'branch citation mismatch')
    # pagination and item pagination
    p1=cli('13-BINARY','--branches','--proof','--citation','behavior','--step-limit','2','--step-offset','0')
    p2=cli('13-BINARY','--branches','--proof','--citation','behavior','--step-limit','2','--step-offset','2')
    need(p1['evidence']['next']==2 and p2['evidence']['offset']==2,'step paging')
    need(p1['evidence']['steps']!=p2['evidence']['steps'],'step pages differ')
    # run filters
    run='work/evidence/A/binary.json'
    full=cli('--run',run)
    need(full['total_steps']>=1,'run full')
    q=cli('--run',run,'--status','verified','--citation','behavior')
    allowed=set()
    for d in BY.values():
        for b in d['branches']:
            if b.get('status')=='verified' and b.get('citation')=='behavior':
                for e in b.get('evidence') or []:
                    if e.get('run')==run: allowed.update(e.get('seq') or [])
    need(all(s['seq'] in allowed for s in q['steps']),'run status/citation steps filtered')
    need(all(x['status']=='verified' and x['citation']=='behavior' for x in q['referenced_by']),'run referenced_by filtered')
    q=cli('--run',run,'--branch','13-BINARY#B1')
    b1=next(x for x in BY['13-BINARY']['branches'] if x['branch_id']=='13-BINARY#B1')
    allowed={seq for e in b1.get('evidence') or [] if e.get('run')==run for seq in e.get('seq') or []}
    need(all(s['seq'] in allowed for s in q['steps']),'run branch steps filtered')
    need(q['referenced_by'] and all(x['branch_id']=='13-BINARY#B1' for x in q['referenced_by']),'run branch refs')
    # explicit empty for impossible combo
    q=cli('--run',run,'--citation','candidate')
    if not q['referenced_by']:
        need(q['total_steps']==0 and q['steps']==[],'run empty filter')
    # all-item pagination after filter
    allq=lookup.query('',citation='behavior',limit=5,offset=0,proof=False)
    need(allq['count']>0 and len(allq['items'])==5 and allq['next']==5,'item pagination after filter')
    # unknown negative
    need(lookup.query('NO SUCH ENTRY')['count']==0,'unknown entry')
    print(json.dumps({'status':'PASS','filters':['citation','status','branch','run','pagination']},ensure_ascii=False))

if __name__=='__main__': main()
