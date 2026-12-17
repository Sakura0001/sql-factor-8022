"""Generate R2 claim review tables from output/branches.jsonl."""
import csv,json,collections
from pathlib import Path
B=Path(__file__).resolve().parents[1]
O=B/'output'; R=O/'r2'
def tab(p):
    with open(p,encoding='utf-8') as f:return list(csv.DictReader(f,delimiter='\t'))
def refs(xs):
    return ','.join(f"{x.get('run')}#{x.get('seq')}" for x in (xs or []))
old={r['branch_id']:r['r1_citation'] for r in tab(R/'inputs/r1-citation-snapshot.tsv')}
screen={r['branch_id']:r['flags'] for r in tab(R/'inputs/screen.tsv')}
rows=[]; oldc=collections.Counter(); newc=collections.Counter(); oldflags=collections.Counter()
reviewed_by=collections.Counter(); pending_rows=[]; highfreq=[]; oldconf=[]
old35=set()
for r in tab(O/'r1/inputs/mismatch-refs.tsv'):
    if r['status']=='verified': old35.add((r['id'],int(r['branch'])))
bidmap={}
for line in (O/'branches.jsonl').read_text().splitlines():
    d=json.loads(line)
    for b in d['branches']: bidmap[(d['id'],int(b['branch_id'].split('#B')[1]))]=b['branch_id']
old35ids={bidmap[x] for x in old35 if x in bidmap}
for line in (O/'branches.jsonl').read_text().splitlines():
    d=json.loads(line)
    for b in d['branches']:
        bid=b['branch_id']; oc=old.get(bid,''); nc=b.get('citation','')
        oldc[oc]+=1; newc[nc]+=1
        flags=screen.get(bid,'')
        if oc=='behavior' and flags: oldflags[flags]+=1
        cr=b.get('claim_review') or {}
        rv=cr.get('reviewed','')
        if rv: reviewed_by[rv]+=1
        row=[bid,d['id'],d['name'],d['category'],oc,nc,flags,rv,cr.get('source',''),
             cr.get('verdict',''),' | '.join(str(x) for x in cr.get('target_facts',[]))[:300],
             refs(cr.get('target_steps')),refs(cr.get('criteria_steps')),str(cr.get('basis',''))[:700],
             ';'.join(str(u) for u in (b.get('unknown') or []))[:300]]
        rows.append(row)
        if nc=='pending': pending_rows.append(row)
        if rv.startswith('r2-highfreq-'): highfreq.append(row)
        if bid in old35ids: oldconf.append(row)
hdr='branch_id id name category r1_citation r2_citation screen_flags reviewed_by source verdict target_facts target_steps criteria_steps basis unknown'.split()
def write(name,rows):
    with (R/name).open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(hdr);w.writerows(rows)
write('claim-review.tsv',rows)
write('pending-review.tsv',pending_rows)
write('highfreq-review.tsv',highfreq)
write('old-conflict-review.tsv',oldconf)
ct=collections.Counter((r[4],r[5]) for r in rows)
summary={
 'old_citation':dict(oldc),'new_citation':dict(newc),'old_behavior_screen_flags':dict(oldflags),
 'transitions':{f'{a}->{b}':v for (a,b),v in sorted(ct.items())},
 'reviewed_by':dict(reviewed_by),'pending_count':len(pending_rows),'highfreq_reviewed':len(highfreq),
 'rest_type_reviewed':sum(v for k,v in reviewed_by.items() if k.startswith('r2-rest-types')),
 'rest_dml_reviewed':sum(v for k,v in reviewed_by.items() if k.startswith('r2-rest-dml')),
 'old_conflict_reviewed':len(oldconf),'readback_reviewed':reviewed_by.get('r2-readback-review',0),
 'auto_r2_behavior':sum(1 for r in rows if r[7]=='auto-r2' and r[5]=='behavior'),
 'unreviewed_pending':sum(1 for r in pending_rows if r[7]=='auto-r2'),
 'manual_reviewed_total':sum(1 for r in rows if r[7] not in ('','auto-r2')),
 'old_behavior_auto_r2':sum(1 for r in rows if r[4]=='behavior' and r[7]=='auto-r2'),
}
(R/'claim-review-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(summary,ensure_ascii=False))
