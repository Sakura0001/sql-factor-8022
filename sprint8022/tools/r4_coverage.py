"""Generate R4 coverage tables from output/branches.jsonl."""
import csv,json,collections
from pathlib import Path
B=Path(__file__).resolve().parents[1]
def main():
    rows=[]
    for line in (B/'output/branches.jsonl').read_text().splitlines():
        d=json.loads(line); br=d['branches']; c=collections.Counter(b.get('citation') for b in br)
        rows.append((d['category'],d['id'],d['name'],(d.get('manual') or [{}])[0].get('section',''),
                     len(br),c['behavior'],c['pending'],c['observed'],c['restricted'],c['candidate'],
                     (d.get('verification') or {}).get('status',''),
                     ' | '.join(str(x) for x in d.get('omissions',[]))[:400],
                     ' | '.join(str(u) for b in br for u in (b.get('unknown') or []))[:400]))
    hdr='category id name section branches behavior pending observed restricted candidate verification_status omissions unknown_examples'
    with (B/'output/r4/coverage-by-entry.tsv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(hdr.split());w.writerows(rows)
    gaps=[r for r in rows if r[5]==0]
    with (B/'output/r4/coverage-gaps.tsv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(hdr.split());w.writerows(gaps)
    cats=collections.defaultdict(lambda: collections.Counter())
    for r in rows:
        c=cats[r[0]]; c['entries']+=1; c['entries_with_behavior']+=int(r[5]>0); c['behavior_branches']+=r[5]
    with (B/'output/r4/coverage-by-category.tsv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow('category entries entries_with_behavior behavior_branches'.split())
        for k,v in cats.items(): w.writerow([k,v['entries'],v['entries_with_behavior'],v['behavior_branches']])
    print(json.dumps({'entries':len(rows),'gaps':len(gaps),'gap_categories':dict(collections.Counter(r[0] for r in gaps))},ensure_ascii=False))
if __name__=='__main__': main()
