"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/e08r1'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/(name+'.md')).read_text()
src=records(root/'breadth-work/e08r1/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==12 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==3
assert sum(x.get('core_review',{}).get('batch')=='E08R1' for x in items.values())==3
paths=[docs/'README.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='E08R1' and root/meta['topic_path']==base/item['path']
    assert meta['gaps']==item['gaps']
    page=docs/items[key]['path']
    paths.append(page)
    for k,v in meta.items():
        if k.endswith('_path'):
            assert (root/v).is_file() and v in page.read_text()
links=0
for p in paths:
    for ref in re.findall(r'\]\(([^)\n]+)\)',p.read_text()):
        if ref.startswith(('https:', 'http:','#')):continue
        target=(p.parent/ref.split('#')[0]).resolve()
        assert root in target.parents and target.exists(),(p,ref)
        links+=1
text='\n'.join(p.read_text() for p in base.rglob('*') if p.is_file())
for k,r in dest.items():
    assert r['citation']==src[k]['citation']
from functools import lru_cache
@lru_cache(None)
def raw(run):
    path=(root/'sprint8022'/run).resolve()
    assert (root/'sprint8022/work/evidence') in path.parents
    return {s['seq']:s for s in json.loads(path.read_text())['steps']}
catalog=records(root/'breadth-8022/data/catalog.jsonl','id')
steps=bound=obs=0
for sid in topics:
    md=(base/topics[sid]['path']).read_text()
    assert '../../../../../breadth-work/e08r1/' not in md
    for old in catalog[sid]['branches']:
        key=old['branch_id']
        b=dest[key]
        section=md.split('### '+key.split('#')[1]+' · ')[1].split('\n### ')[0]
        assert b['citation']==old['citation']
        obs+=b['citation']=='observed'
        expected={(e['run'],n) for e in old['evidence'] for n in e['seq']}
        criteria={(e['run'],e['seq']) for e in (old.get('claim_review') or {}).get('criteria_steps',[])}
        assert len(b['history'])==len(expected)
        assert b['scope'] in section
        assert b['next_check'] in section and b['initial_state'] in md
        assert not criteria and b['criteria_steps']==[]
        for e in b['history']:
            expected.remove((e['run'],e['seq']))
            x=raw(e['run'])[e['seq']]
            assert x['conn']==e['conn']=='c1' and not e['bound'] and 'sql' not in e and 'criterion' not in e
            ref=e['run']+'#'+str(e['seq'])+'`'
            excerpt=b['scope'].split(ref)[1].split('work/evidence/')[0]
            assert 'errno='+str(x['errno']) in excerpt and e['conn'] in excerpt
            steps+=1
        assert not expected
assert (steps,obs,raw.cache_info().currsize)==(47,5,2)
assert len({(e['run'],e['seq']) for b in dest.values() for e in b['history']})==47
reviewed=[k for k,v in items.items() if v.get('core_review')]
assert len(reviewed)>=105 and sum(len(catalog[k]['branches']) for k in reviewed)>=810
assert not any(x in text for x in ('失败后原定义未变','无对象新增','创建 InnoDB 哨兵表 tx_s','超级权限或','root@','localhost','/Users/','/tmp/','SET GLOBAL'))
assert all(not re.search(r'@localhost|(?:\d+\.){3}\d+|/tmp/|/Users/|具备 (CREATE|ALTER|DROP) 权限',p.read_text()) for p in paths[1:])
c='15.1-CREATE-SERVER#B'
assert 'LIKE 筛选' in dest[c+'2']['scope'] and '第二个 HOST' in dest[c+'5']['scope']
assert '未显式指定引擎' in dest[c+'5']['scope'] and '未核定义残留' in dest[c+'5']['scope']
assert dest[c+'3']['scope'].count('未单独复查原值')==2 and dest[c+'3']['scope'].count('未单独核对残留')==5
assert ' LIKE ' in raw('work/evidence/B/create-server.json')[19]['sql']
assert 'ENGINE' not in raw('work/evidence/B2/admin-objects.json')[11]['sql'].upper()
n=nt=txn=0
for key,b in dest.items():
    sql=b['next_check'].split('```sql\n')[1].split('```')[0]
    assert not re.search(r'(?i)SELECT\s+(?:\*|[^;]*\bPassword\b)|PASSWORD\s+\x27[^\x27]+',sql)
    assert all(not v or v.endswith('_placeholder') or v=='test_'+'x'*60 for v in re.findall(r"(?:USER|HOST|OWNER|SOCKET) '([^']*)'",sql))
    main=sql.split('-- 条件清理')[0]
    lines=sql.splitlines()
    assert 'LOWER(Server_name)' in lines[0]
    for i,l in enumerate(lines):
        m=re.match(r"^(CREATE|DROP|ALTER) SERVER (?:IF EXISTS )?'?(\w+)",l)
        if not m:continue
        assert m[2].lower() in lines[0] and lines[i+1]=='SHOW WARNINGS;',key
        n+=1
        if i<len(main.splitlines()):nt+=1
        j=i+2
        if lines[j]=='ROLLBACK;':
            txn+=1
            assert main.count('VALUES (1);')==2 and main.count('ROLLBACK;')==2 and 'ENGINE=InnoDB;' in main
            assert lines[j+1].startswith('SELECT COUNT(*) FROM e08_')
            j+=2
        assert 'FROM mysql.servers WHERE Server_name=' in lines[j] and m[2].lower()[:64] in lines[j].lower(),key
assert (nt,txn)==(46,3)
print('PASS E08R1 3 topics, 12 branches, 47 observed steps, 0 bindings, 46 targets,',n-nt,'conditional SERVER cleanup checks, 3 transactions,',links,'links')
