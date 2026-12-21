"""Independent W01 source census. Run from any directory. Never export manual text."""
import collections
import gzip
import hashlib
import json
import re
import sys
from pathlib import Path

base = Path(__file__).resolve().parents[3] / 'breadth-8022'
off = base / 'official'
sys.path.insert(0, str(base))
from lookup import locate, section

def unique(rows, field):
    out = {}
    for row in rows:
        key = row[field]
        if key in out:
            raise ValueError(f'duplicate {field} {key}')
        out[key] = row
    return out

def load(name, field):
    return unique([json.loads(s) for s in (base/'data'/name).read_text().splitlines()],field)

def check():
    sources = json.loads((base/'sources.json').read_text())
    for src in sources['sources']:
        assert hashlib.sha256((off/src['file']).read_bytes()).hexdigest() == src['sha256']
    toc = load('sections.jsonl','node')
    entries = load('catalog.jsonl','id')
    helpdata = json.loads((off/'help-8.0.22.json').read_text())
    assert helpdata['version'] == '8.0.22'
    topics = unique(helpdata['rows'],'id')
    raw = gzip.decompress((off/'mysql-8.0.info.gz').read_bytes()).decode()
    chapters = {}
    for part in raw.split('\x1f'):
        header, _, body = part.strip().partition('\n\n')
        if not header.startswith('File:'):
            continue
        number = re.match(r'^(1[345](?:\.\d+)*)\s',body.lstrip())
        if not number:
            continue
        key = re.search(r'Node:\s*([^,\n]+)',header)[1].strip()
        sec = number[1]
        assert sec not in chapters and toc[key]['section'] == sec and section(sec)['node'] == key, key
        chapters[sec] = key
    assert set(chapters.values()) == {k for k,v in toc.items() if v['section'].split('.')[0] in ('13','14','15')}
    linked, excluded, byhelp = (collections.defaultdict(list) for _ in range(3))
    for key, entry in entries.items():
        for name in entry['manual_nodes']:
            assert name in toc
            linked[name].append(key)
        for name in entry['excluded_nodes']:
            assert name in toc
            excluded[name].append(key)
        if entry['help_id'] is not None:
            assert entry['help_id'] in topics
            byhelp[entry['help_id']].append(key)
    def hits(q):
        return sorted(v['id'] for v in locate(q))
    probes = {q:hits(q) for q in ['COUNT DISTINCT','COUNT(DISTINCT)','BLOB DATA TYPE','XA','MERGE','CHAR BYTE','CREATE SCHEMA','SHOW FIELDS','GEOMCOLLECTION','CREATE FUNCTION','DROP FUNCTION','INSERT','REPLACE','IF','VALUES','DATE','CHAR','YEAR','SET','BINARY','SHOW SLAVE STATUS','SHOW REPLICA STATUS','INVISIBLE COLUMNS','EXCEPT','INTERSECT','NOT_A_REAL_TOPIC_8022']}
    result = dict(target=helpdata['version'], counts=dict(chapters_including_roots=len(chapters), help_topics=len(topics), entries=len(entries), nodes_without_entry_link=sum(k not in linked and k not in excluded for k in chapters.values()), help_without_primary_link=len(set(topics)-set(byhelp))),
        sections=[dict(section=n,node=k,entry_links=linked[k],exclusion_links=excluded[k]) for n,k in chapters.items()],
        help_topics=[dict(id=i,name=t['name'],category=t['category'],primary_links=byhelp[i],exact_matches=hits(t['name'])) for i,t in topics.items()],
        probes=probes)
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__ == '__main__':
    check()
