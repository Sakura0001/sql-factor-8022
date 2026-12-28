"""Create a local gap inventory, without executing SQL or touching the source catalog."""
from pathlib import Path
from collections import Counter,defaultdict
import json,sys,subprocess
here=Path(__file__).resolve().parent
root=here.parents[2]
def rows(path):
    return list(map(json.loads,(root/path).read_text().splitlines()))
def query(*args):
    return json.loads(subprocess.check_output([sys.executable,'-B','breadth-8022/lookup.py',*args],cwd=root))['items']
def save(file,data):
    (here/file).write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in data))
catalog=rows('breadth-8022/data/catalog.jsonl')
docs={x['id']:x for x in rows('docs/sql-8022/index.jsonl')}
queue={k:x['batch'] for x in rows('reviews/breadth-8022/core-loop/queue.jsonl') for k in x['topic_ids']}
function_review={x['id']:x['review'] for x in rows('reviews/breadth-8022/W02F/function-review-queue.jsonl')}
alias=defaultdict(list)
for x in rows('breadth-work/w01r2/data/corrections.jsonl'):
    if x['type']=='alias_add':
        for k in x['add']['aliases']:
            alias[k].append(x['target_entry'])
missed=defaultdict(list)
checks=[]
for k,targets in alias.items():
    got=[e['id'] for e in query('--',k)]
    checks.append(dict(test='exact_alias',query=k,expected_ids=targets,actual_ids=got))
    for t in set(targets)-set(got):missed[t].append(k)
for name in ['DDL','DML','DQL']:
    checks.append(dict(test='module',query=name,reading_module_count=sum(d['module']==name for d in docs.values()),w00_category_count=len(query('--list','--kind','statement','--category',name))))
for sid,old,new in [('15.1-CREATE-TABLE','分区上限 1024','非 NDB 单表分区上限 8192'),
                    ('15.2-UPDATE','[[AS] a] [PARTITION (p)]','[PARTITION (p)] [[AS] a]'),
                    ('15.2-UPDATE-MULTI-TABLE','[[AS] a] [PARTITION (p)]','[PARTITION (p)] [[AS] a]'),
                    ('15.2-SELECT-WINDOW','默认 RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW','窗口内无 ORDER BY 则覆盖整个分区'),
                    ('15.2-IN-SUBQUERY','NOT IN 恒为空集','行构造另判')]:
    doc=docs[sid]
    result=query('--kind','statement',doc['name'])
    checks.append(dict(test='content',id=sid,w00_text=old,has_old=old in str(result),reading_text=new,has_new=new in (root/'docs/sql-8022'/doc['path']).read_text()))
save('queries.jsonl',checks)
notes={'function':'补签名与特殊语法、参数条件、返回类型、NULL、边界、错误和版本适用性。仅预编译。','type':'有初稿。按 omissions 补场景，核对同义名、存储与组合约束。','operator':'按语境补优先级、类型转换、NULL 和 SQL 模式。','charset':'库存已列。补连接与列级转换、表示范围及异常。','collation':'库存已列。补等值、排序、尾空格与唯一键对照。','syntax_alias':'核归属及语法位置，不重复计为函数。','loadable':'核安装与加载条件，和内置函数分开。','unresolved':'该构建未识别，需区分小版本、组件和环境条件。','excluded':'保留版本排除，不计为遗漏。','statement':'查阅读版范围与缺口。历史判据按分支回查。'}
data=[]
for c in catalog:
    k=c['kind'];i=c['id'];d=docs.get(i,{})
    gaps=d.get('gaps',c.get('omissions',[]))
    data.append(dict(id=i,name=c['name'],kind=k,target=c['target'],module=d.get('module',c['category']),core_batch=queue.get(i),verification=c['verification'],reading_path='docs/sql-8022/'+d['path'] if d else None,reading_status=d.get('status'),checked_scope=d.get('checked_scope'),branch_counts=dict(Counter(b['citation'] for b in c.get('branches',[]))),catalog_gaps=gaps,missing_exact_aliases=missed.get(i,[]),function_review=function_review.get(i,[]),review_hint=notes[k]))
assert len({d['id'] for d in data})==len(data)==1043
assert set(docs)=={d['id'] for d in data if d['kind']=='statement'}
save('inventory.jsonl',data)
print('records',len(data),'links',sum(map(len,missed.values())),'distinct terms',len(alias),'input conflicts',[x['id'] for x in checks if x.get('has_old') and x.get('has_new')])
