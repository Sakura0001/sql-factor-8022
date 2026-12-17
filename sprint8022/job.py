"""Get a single work package by exact task ID, exact topic ID or SQL name."""
import sys,json
from lookup import query,rows
if __name__=='__main__':
    if len(sys.argv)<2:raise SystemExit('python3 job.py "CREATE TABLE"')
    key=' '.join(sys.argv[1:]).upper()
    if key.startswith('W1-'):key=key[3:]
    hits=query(key,proof=True)
    if hits['count']!=1:raise SystemExit('请指定一个明确的条目 ID '+str([r['id'] for r in hits['items']]))
    task=next(t for t in rows('jobs') if t['lookup']==hits['items'][0]['id'])
    print(json.dumps(dict(task=task,context=hits),ensure_ascii=False,indent=2))
