#!/usr/bin/env python3
"""Regenerate the offline web wrapper and merged data copy from corrections.json.

No network/DB. Run from project root or any cwd:
    python3 -B breadth-work/q01/sync_corrections.py
"""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent
SRC = HERE / 'corrections.json'
DATA = HERE / 'breadth-8022/data/q01-corrections.json'
JS = HERE / 'breadth-8022/local/q01-corrections.js'

def main():
    data = json.loads(SRC.read_text(encoding='utf-8'))
    terms = {m['term'] for m in data['alias_mappings']}
    mods = data['modules']
    assert len(data['alias_mappings']) == 17 and len(terms) == 12, 'alias mapping count'
    assert sum(1 for v in mods.values() if v == 'DDL') == 47
    assert sum(1 for v in mods.values() if v == 'DML') == 17
    assert sum(1 for v in mods.values() if v == 'DQL') == 25
    DATA.parent.mkdir(parents=True, exist_ok=True)
    JS.parent.mkdir(parents=True, exist_ok=True)
    DATA.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    JS.write_text('window.Q01_CORRECTIONS=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n', encoding='utf-8')
    # verify round-trip from the generated artifacts
    assert json.loads(DATA.read_text(encoding='utf-8')) == data
    wrapper = JS.read_text(encoding='utf-8')
    assert wrapper.startswith('window.Q01_CORRECTIONS=') and wrapper.endswith(';\n')
    assert json.loads(wrapper[len('window.Q01_CORRECTIONS='):-2]) == data
    print(json.dumps({'alias_mappings': len(data['alias_mappings']), 'distinct_terms': len(terms),
                      'modules': {'DDL': 47, 'DML': 17, 'DQL': 25},
                      'content_fixes': len(data['content_fixes']), 'data': str(DATA), 'web': str(JS)},
                     ensure_ascii=False))

if __name__ == '__main__':
    main()
