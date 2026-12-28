"""Check reading corrections against the source runs without executing SQL."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / 'breadth-8022'
DOC = ROOT / 'docs/sql-8022'


def steps(run):
    data = json.loads((ROOT / 'sprint8022/work/evidence' / (run + '.json')).read_text(encoding='utf8'))
    assert data['server']['version'] == '8.0.22'
    return {s['seq']: s for s in data['steps']}


def check_history():
    history = steps('R1/E-dml/r1-with-recursive')
    assert 'WHERE' not in history[8]['sql'] and 'LIMIT 2)' in history[8]['sql']
    assert history[8]['rows_ok'] and history[8]['expect_rows'] == [[1], [2]]
    assert 'LIMIT 10000)' in history[11]['sql'] and history[11]['errno_ok'] and history[11]['errno'] == 3636
    lock = steps('E2/version-misc-extra')
    assert 'INSERT INTO lockt' in lock[36]['sql'] and 'FROM lockt' in lock[36]['sql']
    assert lock[37]['conn'] == lock[39]['conn'] != lock[36]['conn'] == lock[38]['conn']
    assert lock[37]['sql'] == lock[39]['sql'] and lock[38]['sql'] == 'COMMIT'
    assert (lock[37]['errno'], lock[39]['errno']) == (1205, 0)
    for name, seq in [('UPDATE', 8), ('DELETE', 64)]:
        ddl = steps('R2/dml/r2-' + name.lower() + '-extras')[seq]['sql']
        assert 'PARTITION p0 VALUES LESS THAN (3), PARTITION p1 VALUES LESS THAN (6)' in ddl
        page = (DOC / 'core/d02br1/topics' / ('15.2-' + name + '.md')).read_text(encoding='utf8')
        assert 'p0<3/p1<6' in page and 'p1<MAXVALUE' not in page


def check_guidance(installed):
    rules = {
        '15.1-CREATE-INDEX': (['use_invisible_indexes', '默认 off', '纳入候选', '唯一性检查'],
                              ['不可见索引不被优化器使用']),
        '15.2-INSERT-SELECT': (['READ COMMITTED', 'REPEATABLE READ', '一致性读', '第 36–40 步为同表读写'],
                               ['持有源行共享锁', '持有共享锁直至事务提交', '在事务中会对源行加共享锁']),
        '15.2-WITH-RECURSIVE': (['外层 LIMIT', '1000 只是默认值', '第 8 步无 WHERE', '第 11 步 LIMIT 10000'],
                                ['无终止递归会在 1000 层', 'LIMIT 不能替代 WHERE', '无终止且无深度保护']),
    }
    if installed:
        local = (WEB / 'local/catalog.js').read_text(encoding='utf8')
        web = {r['id']: r for r in json.loads(local.split('=', 1)[1].strip()[:-1])}
        raw = {r['id']: r for r in map(json.loads, (WEB / 'data/catalog.jsonl').read_text().splitlines())}
        index = {r['id']: r for r in map(json.loads, (DOC / 'index.jsonl').read_text().splitlines())}
    for sid, (required, obsolete) in rules.items():
        path = DOC / ('ddl' if sid.startswith('15.1-') else 'dml') / (sid + '.md')
        result = subprocess.check_output([sys.executable, '-B', str(WEB / 'lookup.py'), '--kind', 'statement', sid],
                                         cwd=ROOT, timeout=15)
        entry, = json.loads(result)['items']
        assert entry['id'] == sid
        for text in (path.read_text(encoding='utf8'), result.decode('utf8')):
            for word in required:
                assert word in text, (sid, word)
            for word in obsolete:
                assert word not in text, (sid, word)
        if installed:
            assert web[sid]['branches'] == raw[sid]['branches'], sid
            for key in ('limits', 'axes', 'options', 'exclusive', 'version_limits', 'variants', 'factors', 'check', 'branch_notes'):
                assert web[sid].get(key) == entry.get(key), (sid, key)
            if sid == '15.2-WITH-RECURSIVE':
                assert index[sid]['branch_notes'][sid+'#B2'] == entry['branch_notes'][sid+'#B2']


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--installed', action='store_true', help='also verify regenerated web data and reading index')
    options = parser.parse_args()
    check_history()
    check_guidance(options.installed)
    print('PASS 4 conditional SQL corrections, 5 pages, CLI and historical runs' +
          (', web and index' if options.installed else ''))
