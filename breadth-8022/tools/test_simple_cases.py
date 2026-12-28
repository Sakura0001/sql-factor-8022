"""Offline design, evidence and rendering checks. Does not execute SQL or start MySQL."""
import argparse
import csv
import datetime
import io
import json
import operator
from pathlib import Path
import re
import subprocess
import sys

if __package__:
    from . import simple_cases
else:
    import simple_cases

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / 'breadth-8022'
DOC = ROOT / 'docs/sql-8022'
REVIEW = ROOT / 'reviews/breadth-8022'
BASE = REVIEW / 'checklist-8022-20261228/checklist.tsv'
SNAPSHOT = REVIEW / 'checklist-sql-8022/checklist.tsv'
EXTENSIONS = {'add-varchar-not-null','quantified-comparisons','limit-subquery'}


def indexed(path, key='id'):
    rows = list(map(json.loads, path.read_text(encoding='utf8').splitlines()))
    data = {r[key]: r for r in rows}
    assert len(rows) == len(data), path
    return data


def lookup(title, module=None):
    args = [sys.executable,'-B',str(WEB/'lookup.py')]
    if module:
        args += ['--module',module]
    out = subprocess.check_output([*args,title],cwd=ROOT,timeout=15)
    return json.loads(out)['items']


def check_module_filters(cases):
    for cid,module,expected in [
        ('hash-join','DQL',['15.2-JOIN']),
        ('not-like','DQL',['15.2-SELECT-WHERE']),
        ('view-join','DQL',['15.2-JOIN']),
        ('drop-fulltext','DDL',['15.1-DROP-INDEX','15.1-ALTER-TABLE']),
    ]:
        c = cases[cid]
        items = lookup(c['title'],module)
        assert [item['id'] for item in items] == expected, (cid,module)
        assert all(item['module'] == module and c in item['simple_cases'] for item in items)


def check_pages():
    cases = indexed(DOC / 'simple-cases/index.jsonl', 'case_id')
    source = simple_cases.cases()
    assert len(cases) == len(source) and cases == {c['case_id']:c for c in source}
    assert {cid for cid in cases if not cid.startswith('reg-')} == {c['case_id'] for c in simple_cases.designs()}
    docs = {**indexed(DOC / 'index.jsonl'), **indexed(DOC / 'function-names.jsonl')}
    raw = indexed(WEB / 'data/catalog.jsonl')
    web_json = (WEB / 'local/catalog.js').read_text(encoding='utf8').split('=',1)[1].strip()[:-1]
    web = {e['id']: e for e in json.loads(web_json)}
    assert raw.keys() == web.keys()
    for key, original in raw.items():
        expected = [c for c in cases.values() if key in c['topic_ids']]
        assert web[key].get('simple_cases', []) == expected, key
        # Q01 adds historical aliases to the read-only projection.
        assert set(original['aliases']) <= set(web[key]['aliases'])
        for field in ['verification','branches','prepare','target']:
            assert web[key].get(field) == original.get(field), (key, field)
        if key in docs:
            refs = docs[key].get('simple_cases', [])
            assert refs == [{k:c[k] for k in ('case_id','title','path','status','executed')} for c in expected], key
            if expected and 'path' in docs[key]:
                page = (DOC / docs[key]['path']).read_text(encoding='utf8')
                assert all(c['path'] in page for c in expected)
    for cid, c in cases.items():
        assert c['target'] == '8.0.22'
        assert c['topic_ids'][0] in raw and all(t in raw for t in c['topic_ids'])
        page = (ROOT / c['path']).read_text(encoding='utf8')
        assert c['focus'] in page
        if c['executed']:
            assert c['status'] == 'verified_on_build' and '两轮实测通过' in page, cid
            assert len(set(c['verification']['runs'])) == 2
            assert all((ROOT/path).is_file() for path in c['verification']['evidence'])
        else:
            assert c['status'] == 'document_candidate' and '未实测' in page, cid
        assert '\n'.join(sql + ';' for sql in [s['sql'] for s in c['steps']] + c['cleanup']) == '\n'.join(
            re.findall(r'```sql\n(.*?)\n```',page,re.S)), cid
        assert [s['expect_rows'] for s in c['steps'] if 'expect_rows' in s] == [
            json.loads(rows) for rows in re.findall(r'```json\n(.*?)\n```',page,re.S)]
        objects = []
        for s in c['steps']:
            sql = s['sql']
            m = re.match(r'CREATE (?:ALGORITHM=MERGE )?(TABLE|VIEW) (sc_\w+)', sql)
            if m:
                objects.append('DROP ' + ' '.join(m.groups()))
            if s['expect_errno']:
                assert 'expect_rows' not in s and f"预期错误 {s['expect_errno']}" in page
            if sql.startswith('SELECT ') and not s['expect_errno'] and not cid.startswith('reg-'):
                assert 'expect_rows' in s, (cid,sql)
            if sql.startswith('EXPLAIN ') and not cid.startswith('reg-'):
                assert s['observe'] and 'expect_rows' not in s
        if not cid.startswith('reg-'):
            assert c['cleanup'] == objects[::-1], cid
        result, = lookup(c['title'])
        assert result['id'] == c['topic_ids'][0] and c in result['simple_cases'], cid
    for p in (DOC/'simple-cases').glob('*.md'):
        for url in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf8')):
            assert url.startswith('https://dev.mysql.com/') or (p.parent/url).is_file(), (p,url)
    return cases


def check_quantifiers(steps):
    ops = {'=':operator.eq,'>':operator.gt,'<':operator.lt,'>=':operator.ge,'<=':operator.le,
           '<>':operator.ne,'!=':operator.ne}

    def any_result(left, op, right):
        bits = [None if left is None or value is None else op(left, value) for value in right]
        return 1 if True in bits else (None if None in bits else 0)

    assert len(steps) == 14
    for start,q in [(4,'ANY'),(9,'SOME')]:
        for offset,right in enumerate([[2,2],[2,2,4],[2,2,4,None],[]]):
            s = steps[start+offset]
            assert re.findall(rf's1 (\S+) {q} \(SELECT s1 FROM sc_cmp_r', s['sql']) == list(ops)
            assert s['expect_rows'] == [
                [left, *(any_result(left,op,right) for op in ops.values())] for left in [1,2,3,4,5,None]]
        assert f'WHERE s1 <> {q} (SELECT s1 FROM sc_cmp_r)' in steps[start+4]['sql']
        assert steps[start+4]['expect_rows'] == [[i] for i in range(1,6)]


def check_limits(steps):
    predicates = {'IN':lambda i,r:i in r, 'NOT IN':lambda i,r:i not in r,
                  '< ANY':lambda i,r:any(i<x for x in r), '> ALL':lambda i,r:all(i>x for x in r)}
    assert len(steps) == 16
    for n,(op,accept) in enumerate(predicates.items()):
        baseline, negative, derived = steps[4+3*n:7+3*n]
        assert all(f'WHERE id {op} (' in s['sql'] for s in (baseline,negative,derived))
        assert 'LIMIT' not in baseline['sql']
        assert 'sc_lim_r ORDER BY id LIMIT 1) ORDER BY id' in negative['sql'] and negative['expect_errno'] == 1235
        assert 'FROM (SELECT id FROM sc_lim_r ORDER BY id LIMIT 1) AS picked' in derived['sql']
        for step,right in [(baseline,[2,4]),(derived,[2])]:
            assert step['expect_rows'] == [[i] for i in range(1,5) if accept(i,right)]


def check_values(cases):
    def results(cid):
        return [s['expect_rows'] for s in cases[cid]['steps'] if 'expect_rows' in s]
    for cid, parent, child in [('part-rk','RANGE','KEY'),('part-lh','LIST','HASH'),('part-lk','LIST','KEY')]:
        steps = cases[cid]['steps']
        assert f'PARTITION BY {parent}(k) SUBPARTITION BY {child}(b)' in steps[0]['sql']
        meta, before, hits, selection, target, retained, moved, final, *buckets = results(cid)
        assert meta == [[f'p{i}', f's{i}{j}', parent, child] for i in range(2) for j in range(2)]
        assert before == retained == [[1,1,2],[2,9,3],[3,10,4],[4,19,5]]
        assert hits == [[str(int(k >= 10)),i] for i,k,b in before]
        assert selection == ([[1],[3]] if child == 'HASH' else [[1],[2]]) and target == [[3]]
        assert moved == [['0',1],['1',2],['1',3],['1',4]]
        assert final == [[1,1,2],[2,10,3],[4,19,5]] and steps[8]['expect_errno']==1526
        if child == 'KEY':
            pairs = final + [[6,9,2],[7,19,3],[8,10,5]]
            assert buckets == [[[p,b,1,','.join(str(i) for i,k,key in pairs if int(k>=10)==p and b==key)]
                                for p,b in sorted({(int(k>=10),b) for _,k,b in pairs})]]
            assert 'COUNT(DISTINCT bucket)' in steps[-1]['sql']
            assert all(f'PARTITION(s{i}{j})' in steps[-1]['sql'] for i in range(2) for j in range(2))
    dates = [datetime.date.fromisoformat(d) for d in re.findall(r"'([0-9-]+)'", cases['dayofyear']['steps'][0]['sql'])]
    assert results('dayofyear') == [[[*[d.timetuple().tm_yday for d in dates], None]]]
    assert results('week') == [[[0, datetime.date(2021,1,1).isocalendar()[1],1,None]], [[1,0]]]
    assert results('floor') == [[[-2,-1,-1,0,1,None]]]
    assert results('replace-str') == [[['xAx','bb','丙乙丙']],[['aa','abc',None]]]
    assert results('rand') == [[[1]*5],[[1]]]
    assert results('not-like') == [[[1,0],[2,1],[3,1],[4,1],[5,None],[6,0]],[[2],[3],[4]],[[3],[4]]]
    assert results('hash-join') == [[[i,j] for i in (1,2) for j in (11,12)]]*2
    assert [s['expect_hash_join'] for s in cases['hash-join']['steps'] if s['sql'].startswith('EXPLAIN')] == [True,False]
    assert simple_cases.has_hash_join([['-> Sort: id\n    -> Inner hash join (a.k=b.k)  (cost=42)']]) is True
    assert simple_cases.has_hash_join([['-> Nested loop inner join  (cost=2)']]) is False
    assert simple_cases.has_hash_join([['-> Hash\n    -> Table scan on hash_join']]) is None
    assert simple_cases.has_hash_join([]) is None
    mapping, counts, members, control = results('group-correlated')
    assert mapping == [[1,9],[2,9],[3,9],[4,6],[5,None],[6,None]]
    groups = {}
    for i,k in mapping:
        groups.setdefault(k,[]).append(str(i))
    assert control == sorted([[k,len(v),','.join(v)] for k,v in groups.items()],key=lambda r:r[1])
    assert members == [r[1:] for r in control] and counts == [r[:1] for r in members]
    add = cases['add-varchar-not-null']['steps']
    assert 'ADD COLUMN v VARCHAR(20) NOT NULL' in add[3]['sql']
    assert [s['expect_errno'] for s in add if s['expect_errno']] == [1364,1048,1406]
    meta, old, final = results('add-varchar-not-null')
    assert meta == [[2,'varchar(20)','NO',None,20]] and old == [[1,'',0,0],[2,'',0,0]]
    value = '字'*20
    assert final == old + [[3,value,len(value),len(value.encode('utf8'))]]
    check_quantifiers(cases['quantified-comparisons']['steps'])
    check_limits(cases['limit-subquery']['steps'])
    assert results('view-join')[-1] == [[11,'A',5],[12,'A',4]]
    assert results('default-width')[-1] == [[1,'ab',2,2],[2,'一二三',3,9],[3,'一二三',3,9]]
    ft = results('drop-fulltext')
    assert ft[:4] == ft[4:] == [[[1]],[[1]],[[0]],[[1,'orchard'],[2,'meadow']]]


def checklist(cases, write):
    # This is the original 135-row snapshot. Extensions and later runs are counted independently.
    original = [c for cid,c in cases.items() if cid not in EXTENSIONS and not cid.startswith('reg-')]
    assert len(original)==14 and EXTENSIONS <= cases.keys()
    by_key = {(c['title'], c['topic_ids'][0]):c for c in original}
    with BASE.open(encoding='utf8',newline='') as f:
        header,*rows = csv.reader(f,delimiter='\t')
    data = io.StringIO()
    writer = csv.writer(data,delimiter='\t',lineterminator='\n')
    writer.writerow([*header[:2],'原状态','当前样例','原入口','原路径','补充用例 ID','补充用例路径','验证范围'])
    included = 0
    for group, title, old, topic, path, _, note in rows:
        if group in ('用户与授权','连接方式'):
            continue
        included += 1
        if old == '有样例':
            writer.writerow([group,title,old,old,topic,path,'','',note])
        else:
            c = by_key.pop((title,topic))
            writer.writerow([group,title,old,'有样例',topic,path,c['case_id'],c['path'],'新增文档候选，未实测'])
    assert not by_key and included == 135
    if write:
        SNAPSHOT.parent.mkdir(exist_ok=True)
        SNAPSHOT.write_bytes(data.getvalue().encode('utf8'))
    assert SNAPSHOT.read_bytes() == data.getvalue().encode('utf8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write-report',action='store_true',help='refresh only the SQL checklist snapshot')
    args = parser.parse_args()
    cases = check_pages()
    check_module_filters(cases)
    check_values(cases)
    checklist(cases,args.write_report)
    print('PASS 135-row historical checklist, 14 additions, 3 extensions,',
          sum(cid.startswith('reg-') for cid in cases),'regressions,',
          sum(len(c['steps']) for c in cases.values()),'steps,',
          sum(c['executed'] for c in cases.values()),'cases with two-run evidence.',
          'CLI / web / document parity. No SQL executed by this check.')
