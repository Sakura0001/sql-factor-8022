"""Offline query for models. Reads local files only.

Q01 candidate: shared correction layer (content fixes, W01R2 alias mappings,
module map) is applied at read time; raw catalog/evidence files stay untouched.
`--module` filters reading modules (DDL 47 / DML 17 / DQL 25); legacy
`--category` semantics are preserved (e.g. --category DML = 42).
"""
import json, sys, re, argparse, functools
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Candidate can be run from breadth-work/q01/breadth-8022/ before merge, or
# from breadth-8022/ after merge. In the former case read data from the
# original tree; corrections still come from the canonical q01 source.
if (HERE / 'data/catalog.jsonl').exists():
    BASE_DIR = HERE
else:
    BASE_DIR = HERE.parents[2] / 'breadth-8022'
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))
from tools.manual import BASE, OFF, nodes

def _corrections_path():
    for p in (HERE.parent / 'corrections.json',
              HERE / 'data/q01-corrections.json',
              BASE / 'data/q01-corrections.json'):
        if p.exists():
            return p
    raise FileNotFoundError('q01-corrections.json / corrections.json not found')

@functools.lru_cache(None)
def corrections():
    return json.loads(_corrections_path().read_text(encoding='utf-8'))

@functools.lru_cache(None)
def read(name):
    return [json.loads(s) for s in (BASE / 'data' / (name + '.jsonl')).read_text(encoding='utf-8').splitlines() if s.strip()]

def norm(x):
    return ' '.join(x.upper().strip().rstrip(';').split())

def _deep_replace(o, old, new):
    if isinstance(o, str):
        return o.replace(old, new)
    if isinstance(o, list):
        return [_deep_replace(x, old, new) for x in o]
    if isinstance(o, dict):
        return {k: _deep_replace(v, old, new) for k, v in o.items()}
    return o

def apply_corrections(e):
    """Return a corrected copy of one catalog entry; no ids/evidence levels change."""
    x = json.loads(json.dumps(e, ensure_ascii=False))
    for f in corrections()['content_fixes']:
        if f['id'] != x['id']:
            continue
        for rp in f['replacements']:
            x = _deep_replace(x, rp['old'], rp['new'])
    for m in corrections()['alias_mappings']:
        if m['id'] == x['id'] and m['term'] not in x['aliases']:
            x['aliases'].append(m['term'])
    module = corrections()['modules'].get(x['id'])
    if module:
        x['module'] = module
    return x

@functools.lru_cache(None)
def raw_index():
    return {r['id']: r for r in read('catalog')}

@functools.lru_cache(None)
def index():
    entries = [apply_corrections(r) for r in read('catalog')]
    toc = {r['node']: r for r in read('sections')}
    helps = {x['id']: x for x in json.loads((OFF / 'help-8.0.22.json').read_text(encoding='utf-8'))['rows']}
    return {r['id']: r for r in entries}, toc, helps

def summary(e):
    out = {k: e[k] for k in ['id', 'name', 'kind', 'category', 'verification']}
    if e.get('module'):
        out['module'] = e['module']
    return out

def _module_match(e, module):
    if not module:
        return True
    m = norm(module)
    value = norm(e.get('module') or '')
    label = norm(corrections().get('module_labels', {}).get(e.get('module') or '', ''))
    return m in (value, label)

def locate(q, kind=None, category=None, search=False, module=None):
    a = index()[0]
    name = norm(q)
    def match(e):
        if kind and kind != e['kind'] or category and norm(category) != norm(e['category']):
            return False
        if not _module_match(e, module):
            return False
        if not name:
            return True
        keys = [e['name'], e['id'], *e['aliases']]
        if search:
            return any(name in norm(k) for k in keys + [e['category'], e.get('syntax', ''), e.get('limits', '')])
        return name in {norm(k) for k in keys}
    return [e for e in a.values() if match(e)]

def section(k):
    _, toc, _ = index()
    if k not in toc:
        k = next((v['node'] for v in toc.values() if v['section'] == k and k), None)
    if not k:
        return None
    return {**toc[k], 'original': nodes()[k]}

def lookup(q='', kind=None, category=None, search=False, full=False, listing=False, module=None):
    a, toc, helps = index()
    es = locate(q, kind, category, search, module)
    if not q.strip() and not listing:
        raise ValueError('请指定查询名或 --list')
    items = []
    for e in es:
        if listing or (search and not full):
            items.append(summary(e))
            continue
        v = dict(e)
        v['server_help'] = helps.get(e['help_id'])
        v['see_also'] = [summary(a[i]) for i in e['related']]
        v['chapters'] = [toc[k] for k in e['manual_nodes']]
        v['excluded_chapters'] = [toc[k] for k in e['excluded_nodes']]
        if not full and 'branches' in e:
            v['branches'] = [{k: b[k] for k in ('branch_id', 'form', 'citation', 'unknown')} for b in e['branches']]
        items.append(v)
    out = dict(target='MySQL 8.0.22', count=len(items), items=items,
               rule='8.0 系列手册含后续版本。8.0.22 HELP 是文档。prepare_only 仅预编译。R6 仅按 behavior 分支的 proof_scope 和前提引用，其他用法待验。无结果不代表不支持。',
               corrections={'version': corrections()['meta']['version'], 'layer': 'applied at query/render time; raw catalog/evidence unchanged'})
    if full and not listing:
        related = {k: a[k] for e in es for k in e['related'] if a[k]['kind'] == 'statement' and a[k] not in es}
        out['related_entries'] = related
        keys = []
        for e in es + list(related.values()):
            for k in e['manual_nodes']:
                if k not in keys:
                    keys.append(k)
        out['official_8_0_series'] = {k: nodes()[k] for k in keys}
    return out

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('name', nargs='*')
    p.add_argument('--kind', choices=sorted(set(e['kind'] for e in index()[0].values())))
    p.add_argument('--category', help='旧 W00 分类筛选；DML 仍为 42（读+写）')
    p.add_argument('--module', help='阅读模块筛选：DDL 47 / DML 写 17 / DQL 读 25 / 事务与锁 / 管理 等；可与 --category 同时使用')
    p.add_argument('--full', action='store_true', help='含完整分支、关联语句及原文章节')
    p.add_argument('--list', action='store_true', help='列出全部名称，无默认分页')
    p.add_argument('--search', action='store_true', help='对名称、语法、限制做子串检索')
    p.add_argument('--section', help='按编号或节点原样读取手册，如 15.1.20.8')
    p.add_argument('--find', help='手册全文所在章节')
    p.add_argument('--help-topic', help='8.0.22 HELP 标题或编号')
    p.add_argument('--stats', action='store_true')
    args = p.parse_args()
    if args.stats:
        out = json.loads((BASE / 'data/summary.json').read_text(encoding='utf-8'))
    elif args.section:
        out = section(args.section) or dict(error='unknown section')
    elif args.find:
        q = norm(args.find)
        matched = [index()[1][k] for k, v in nodes().items() if q and q in norm(v)]
        out = dict(count=len(matched), items=matched, scope='8.0 series')
    elif args.help_topic:
        out = next((v for k, v in index()[2].items() if norm(args.help_topic) in (str(k), norm(v['name']))), dict(error='unknown help topic'))
    else:
        if not args.list and not norm(' '.join(args.name)):
            p.error('需要名称或 --list')
        out = lookup(' '.join(args.name), args.kind, args.category, args.search, args.full, args.list, args.module)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    if 'error' in out:
        sys.exit(2)

if __name__ == '__main__':
    main()
