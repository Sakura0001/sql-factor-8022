#!/usr/bin/env python3
"""Q01 offline self-test: CLI + web DOM fixture + raw invariants + temp rebuild.

No network, no SQL, no database. Reads original local data read-only; rebuild
test copies breadth-8022 into a temporary directory (symlinks official/R6/exports)
so no original file is modified.
"""
import argparse, importlib.util, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ORIG_BASE = ROOT / 'breadth-8022'
Q01_BASE = HERE / 'breadth-8022'
QUERIES = ROOT / 'reviews/breadth-8022/gaps-20261225/queries.jsonl'
NODE = shutil.which('node') or 'node'

def run(cmd, cwd=ROOT, env=None):
    e = dict(os.environ); e.update(env or {})
    p = subprocess.run(cmd, cwd=str(cwd), text=True, capture_output=True, env=e)
    if p.returncode != 0:
        raise AssertionError('command failed: %s\nstdout=%s\nstderr=%s' % (' '.join(map(str, cmd)), p.stdout[-1500:], p.stderr[-1500:]))
    return p.stdout

def load_queries():
    return [json.loads(x) for x in QUERIES.read_text(encoding='utf-8').splitlines() if x.strip()]

def check_cli(lookup, queries):
    passed = 0
    for q in queries:
        if q['test'] == 'exact_alias':
            out = json.loads(run([sys.executable, '-B', str(lookup), q['query']]))
            ids = [x['id'] for x in out['items']]
            assert len(ids) == len(q['expected_ids']) and set(ids) == set(q['expected_ids']), (q['query'], ids)
            if q['query'] == 'XA':
                assert len(ids) == 6, ids
            passed += 1
        elif q['test'] == 'module':
            out = json.loads(run([sys.executable, '-B', str(lookup), '--list', '--module', q['query']]))
            assert out['count'] == q['reading_module_count'], ('module', q['query'], out['count'])
            old = json.loads(run([sys.executable, '-B', str(lookup), '--list', '--category', q['query']]))
            assert old['count'] == q['w00_category_count'], ('category', q['query'], old['count'])
            passed += 1
        elif q['test'] == 'content':
            out = json.loads(run([sys.executable, '-B', str(lookup), q['id']]))
            text = json.dumps(out, ensure_ascii=False)
            assert q['w00_text'] not in text, ('old text present', q['id'])
            assert q['reading_text'] in text, ('new text missing', q['id'])
            passed += 1
        else:
            raise AssertionError('unknown sample ' + q['test'])
    assert passed == 20, passed
    # same-name disambiguation and compatibility
    def ids(query, *extra):
        out = json.loads(run([sys.executable, '-B', str(lookup), query, *extra]))
        return out
    assert {x['kind'] for x in ids('INSERT')['items']} == {'function', 'statement'}
    assert {x['kind'] for x in ids('DATE')['items']} == {'function', 'type'}
    assert {x['kind'] for x in ids('SET')['items']} == {'statement', 'type'}
    assert {x['kind'] for x in ids('JSON_TABLE')['items']} == {'function'}
    assert ids('ZZ_NO_SUCH_8022')['count'] == 0
    assert {x['id'] for x in ids('XA')['items']} == {'15.3-XA-START', '15.3-XA-END', '15.3-XA-PREPARE', '15.3-XA-RECOVER', '15.3-XA-COMMIT', '15.3-XA-ROLLBACK'}
    assert json.loads(run([sys.executable, '-B', str(lookup), '--list', '--category', 'DML']))['count'] == 42
    assert json.loads(run([sys.executable, '-B', str(lookup), '--list', '--module', 'DML']))['count'] == 17
    assert json.loads(run([sys.executable, '-B', str(lookup), '--list', '--module', 'DQL']))['count'] == 25
    assert json.loads(run([sys.executable, '-B', str(lookup), '--list', '--module', 'DDL']))['count'] == 47
    return passed

def check_invariants(lookup):
    spec = importlib.util.spec_from_file_location('q01_candidate_lookup', str(lookup))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    raw = mod.raw_index()
    corr = mod.index()[0]
    assert len(raw) == len(corr) == 1043, (len(raw), len(corr))
    assert set(raw) == set(corr), 'ID set changed'
    assert sum(1 for x in corr.values() if x['kind'] == 'statement') == 221
    assert sum(1 for x in corr.values() if x['kind'] == 'function') == 386
    modules = {}
    for i, r in raw.items():
        c = corr[i]
        assert c['name'] == r['name'] and c['kind'] == r['kind'] and c['category'] == r['category']
        assert c['verification'] == r['verification'], ('verification changed', i)
        assert [b['branch_id'] for b in c.get('branches', [])] == [b['branch_id'] for b in r.get('branches', [])]
        assert [b['citation'] for b in c.get('branches', [])] == [b['citation'] for b in r.get('branches', [])], ('citation changed', i)
        if c.get('module'):
            modules[c['module']] = modules.get(c['module'], 0) + 1
    assert modules.get('DDL') == 47 and modules.get('DML') == 17 and modules.get('DQL') == 25, modules
    # correction data itself
    data = json.loads((HERE / 'corrections.json').read_text(encoding='utf-8'))
    assert len(data['alias_mappings']) == 17 and len({m['term'] for m in data['alias_mappings']}) == 12
    assert sum(1 for m in data['alias_mappings'] if m['term'] == 'XA') == 6
    assert sum(1 for m in data['alias_mappings'] if m['id'] == 'fn.COUNT') == 2
    assert len(data['modules']) == 221
    assert data == json.loads((Q01_BASE / 'data/q01-corrections.json').read_text(encoding='utf-8'))
    wrapper = (Q01_BASE / 'local/q01-corrections.js').read_text(encoding='utf-8').strip()
    assert wrapper.startswith('window.Q01_CORRECTIONS=') and wrapper.endswith(';')
    assert json.loads(wrapper[len('window.Q01_CORRECTIONS='):-1]) == data
    # raw evidence text remains old; corrected layer has new text for all five
    for f in data['content_fixes']:
        old = json.dumps(raw[f['id']], ensure_ascii=False)
        new = json.dumps(corr[f['id']], ensure_ascii=False)
        for rp in f['replacements']:
            assert rp['old'] not in new, ('old remains', f['id'], rp['old'])
            assert rp['new'] in new, ('new missing', f['id'], rp['new'])
        assert f['id'] in raw and f['id'] in corr
    return {'ids': len(corr), 'modules': modules, 'verification_unchanged': True, 'citations_unchanged': True}

def check_web(base, ui, corrections, queries):
    out = run([NODE, str(HERE / 'selftest_web.js'), '--base', str(base), '--ui', str(ui), '--corrections', str(corrections), '--queries', str(QUERIES)], cwd=ROOT)
    try:
        d = json.loads(out.strip().splitlines()[-1])
    except Exception as e:
        raise AssertionError('web selftest output: ' + out + ' ' + repr(e))
    assert d.get('web') == 'PASS' and d.get('samples') == 20 and d.get('catalog') == 1043, d
    return d

def check_rebuild(queries):
    tmp = Path(tempfile.mkdtemp(prefix='q01-rebuild-'))
    try:
        base = tmp / 'breadth-8022'
        shutil.copytree(ORIG_BASE, base, ignore=shutil.ignore_patterns('official', 'local', '.DS_Store', '__pycache__'))
        (base / 'local').mkdir(exist_ok=True)
        (base / 'official').symlink_to(ORIG_BASE / 'official', target_is_directory=True)
        (tmp / 'sprint8022').symlink_to(ROOT / 'sprint8022', target_is_directory=True)
        (tmp / 'exports').symlink_to(ROOT / 'exports', target_is_directory=True)
        # overlay candidate files (same merge as README)
        for name in ('lookup.py', 'ui.js', 'index.html', 'verify.py'):
            shutil.copy2(Q01_BASE / name, base / name)
        shutil.copy2(Q01_BASE / 'data/q01-corrections.json', base / 'data/q01-corrections.json')
        shutil.copy2(Q01_BASE / 'local/q01-corrections.js', base / 'local/q01-corrections.js')
        before = (base / 'data/q01-corrections.json').read_bytes(), (base / 'local/q01-corrections.js').read_bytes()
        build = run([sys.executable, '-B', 'tools/build.py'], cwd=base)
        after = (base / 'data/q01-corrections.json').read_bytes(), (base / 'local/q01-corrections.js').read_bytes()
        assert before == after, 'correction artifacts changed during rebuild'
        # rebuild leaves raw old text; correction layer still applies
        raw_text = (base / 'data/catalog.jsonl').read_text(encoding='utf-8')
        assert '分区上限 1024' in raw_text, 'expected raw W00 text in rebuilt catalog'
        passed = check_cli(base / 'lookup.py', queries)
        verify = run([sys.executable, '-B', 'verify.py'], cwd=base)
        v = json.loads(verify.strip().splitlines()[-1])
        assert v.get('status') == 'PASS' and v.get('entries') == 1043, v
        web = check_web(base, base / 'ui.js', base / 'local/q01-corrections.js', queries)
        return {'build_stdout': build.strip()[-400:], 'cli_samples': passed, 'verify': v, 'web': web,
                'correction_artifacts_unchanged': True, 'raw_old_text_retained': True}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--no-rebuild', action='store_true', help='skip the temporary rebuild check')
    ap.add_argument('--lookup', default=str(Q01_BASE / 'lookup.py'))
    a = ap.parse_args()
    queries = load_queries()
    assert len(queries) == 20
    cli = check_cli(Path(a.lookup), queries)
    inv = check_invariants(Path(a.lookup))
    web = check_web(ORIG_BASE, Q01_BASE / 'ui.js', Q01_BASE / 'local/q01-corrections.js', queries)
    rebuild = None if a.no_rebuild else check_rebuild(queries)
    print(json.dumps({'status': 'PASS', 'cli_20': cli, 'web_20': web, 'invariants': inv, 'rebuild': rebuild}, ensure_ascii=False))

if __name__ == '__main__':
    main()
