"""Register R5 evidence runs separately from baseline and R1-R4 registries."""
import hashlib,json
from pathlib import Path
B=Path(__file__).resolve().parents[1]
QUALIFIED_BUILD='e4d95450e84d2639c7b75309baa3518157816917cc789032cdc03b3814487a8c'
def main():
    known={line.split('\t')[1] for line in (B/'output/evidence-baseline.tsv').read_text().splitlines() if line.strip()}
    for name in ('evidence-r1.tsv','evidence-r2.tsv','evidence-r3.tsv','evidence-r4.tsv'):
        f=B/'output'/name
        if f.is_file(): known.update(line.split('\t')[1] for line in f.read_text().splitlines()[1:] if line.strip())
    rows=[]
    for f in sorted((B/'work/evidence').rglob('*.json')):
        rel=str(f.relative_to(B))
        if rel in known: continue
        d=json.loads(f.read_text()); srv=d.get('server') or {}
        if srv.get('version')!='8.0.22': raise SystemExit('version '+rel)
        if srv.get('mysqld_sha256')!=QUALIFIED_BUILD: raise SystemExit('build '+rel)
        parts=rel.split('/'); group=parts[3] if len(parts)>4 and parts[2]=='R5' else 'other'
        rows.append([hashlib.sha256(f.read_bytes()).hexdigest(),rel,d.get('run_id',''),group,str(d.get('label','')).replace('\t',' ')[:200]])
    out=B/'output/evidence-r5.tsv'
    with out.open('w',encoding='utf-8') as fh:
        fh.write('sha256\tpath\trun_id\tgroup\tlabel\n')
        for row in rows: fh.write('\t'.join(row)+'\n')
    print(json.dumps({'new_runs_r5':len(rows),'registry':str(out.relative_to(B))},ensure_ascii=False))
if __name__=='__main__': main()
