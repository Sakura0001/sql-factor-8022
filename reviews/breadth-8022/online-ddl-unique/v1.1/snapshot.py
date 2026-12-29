"""Refresh the local source snapshot. Distribution itself does not require the repo."""
from pathlib import Path
import csv, hashlib, json, shutil
from collections import Counter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
DEST = HERE/'ddl-unique/source'
HIST = ROOT/'knowledge/mysql-history'
TARGET = DEST/'history'
manifest = {}

def read(path):
    raw = path.read_bytes()
    manifest[str(path.relative_to(ROOT))] = hashlib.sha256(raw).hexdigest()
    return raw.decode('utf8')

def lines(rel):
    return [json.loads(x) for x in read(ROOT/rel).splitlines()]

def rows(p):
    with p.open(encoding='utf8') as f:
        return list(csv.DictReader(f,delimiter='\t'))

def index(items, field, n):
    result={r[field]:r for r in items}
    assert len(result)==len(items)==n,field
    return result

def main():
    TARGET.mkdir(exist_ok=True)
    # Keep plans and reference observations separate. No raw server logs or credentials.
    for f in ('bug-scenarios.tsv','issues.tsv','cards.tsv','audit.tsv','reports.tsv',
              'cases.jsonl','results.tsv','manual.md','factors.tsv'):
        read(HIST/f)
        shutil.copyfile(HIST/f,TARGET/f)
    topics=index(lines('docs/sql-8022/index.jsonl'),'id',221)
    cat=index(lines('breadth-8022/data/catalog.jsonl'),'id',1043)
    simple=index(lines('docs/sql-8022/simple-cases/index.jsonl'),'case_id',247)
    branches=index(lines('reviews/breadth-8022/combination-8022/branch-plans.jsonl'),'branch_id',709)
    deep=json.loads(read(ROOT/'knowledge/8022/knowledge.json'))['themes']
    assert len(deep)==51 and topics.keys() <= cat.keys()
    old=index(rows(DEST/'factors.tsv'),'原ID',1250)
    main={k for k,v in topics.items() if v['module'] in ['DDL','DML','DQL']}
    assert main=={r['主题'] for r in rows(DEST/'topics.tsv')}
    ids=set()
    for k in main:
        for i,v in enumerate(cat[k]['branches'],1):
            bid=v.get('branch_id',k+'#B'+str(i))
            assert bid in branches and branches[bid]['module']==topics[k]['module']
            ids.add(bid)
        for i,v in enumerate(cat[k]['options'],1):
            oid=k+'#O'+str(i)
            assert old[oid]['证据级别或选项名']==v['item'],oid
            ids.add(oid)
    assert ids==old.keys()
    summary=dict(date='2026-12-29',factor_base='2b2dfb9',transfer_base='fb3ae4d',
                 modules=Counter(t['module'] for t in topics.values()),catalog=Counter(t['kind'] for t in cat.values()),
                 themes=len(deep),simple=len(simple),branches=len(branches),options=len(ids)-len(branches),
                 sha256=manifest)
    (TARGET/'snapshot.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

if __name__=='__main__':
    main()
