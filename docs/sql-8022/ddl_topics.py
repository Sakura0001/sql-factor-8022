"""Map curated DDL sections to the original statement IDs without duplicating statements."""
import json
import re

def collect(root, here, entries):
    path = root / 'breadth-work/w02e/index.jsonl'
    if not path.exists():
        return {}
    page = 'ddl-scenarios.md'
    body = (here / page).read_text(encoding='utf-8')
    parts = re.findall(r'<a id="([^"]+)"></a>\n## ([^\n]+)\n\n\*\*观察点\*\*\s*([^\n]+)', body)
    topics = {'W02E-'+key.upper():(key, title, note) for key,title,note in parts}
    sections = {x['node']:x['section'] for x in map(json.loads,(root/'breadth-8022/data/sections.jsonl').read_text().splitlines())}
    supplements = {
        'W02E-VIEWS':['view-check-option','view-updatability'],
        'W02E-PARTITIONING':['partitioning-range','partitioning-limitations-partitioning-keys-unique-keys']
    }
    result = {}
    for row in map(json.loads, path.read_text().splitlines()):
        if row['kind']!='crosscut':
            continue
        rid = row['id']
        anchor,title,note = topics.pop(rid)
        nodes = list(dict.fromkeys(row['nodes'] + supplements.get(rid,[])))
        assert row['version']=='8.0.22' and isinstance(row['aliases'],list)
        item = dict(id=rid, name=title, aliases=row['aliases'], path=page+'#'+anchor,
                    observation=note, nodes=nodes, sections={k:sections[k] for k in nodes},
                    status='document_only')
        for key in row['derived_from']:
            assert entries[key]['category']=='DDL'
            result.setdefault(key,[]).append(item)
    assert not topics
    return result
