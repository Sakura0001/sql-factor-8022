"""One read-only projection for the CLI and the generated offline catalog."""
from functools import lru_cache
import json
from pathlib import Path
if __package__:
    from . import simple_cases, expectations, review_index
else:
    import simple_cases, expectations, review_index

FIELDS = ('form','syntax','options','limits','version_limits','factors','omissions')

@lru_cache(None)
def rules():
    path = Path(__file__).resolve().parents[1] / 'data/q01.json'
    return json.loads(path.read_text(encoding='utf8'))

def replace_text(value, old, new):
    if isinstance(value, str):
        return value.replace(old, new)
    if isinstance(value, list):
        return [replace_text(x, old, new) for x in value]
    if isinstance(value, dict):
        return {k: replace_text(v, old, new) for k, v in value.items()}
    return value

def project(entries):
    data = rules()
    by_id = {row['id']:dict(row) for row in entries}
    for key, module in data['modules'].items():
        by_id[key]['module'] = module
    for alias in data['alias_mappings']:
        entry = by_id[alias['id']]
        if alias['term'] not in entry['aliases']:
            entry['aliases'] = [*entry['aliases'], alias['term']]
    for change in data['content_fixes']:
        entry = by_id[change['id']]
        for pair in change['replacements']:
            for name in FIELDS:
                if name in entry:
                    entry[name] = replace_text(entry[name], pair['old'], pair['new'])
    for entry in by_id.values():
        expectations.revise(entry)
    reviews_file = Path(__file__).resolve().parent / 'fixtures/combo-review.json'
    for key, review in json.loads(reviews_file.read_text(encoding='utf8')).items():
        by_id[key]['combination_review'] = review
    for key, reviews in review_index.by_topic().items():
        by_id[key]['readback_review'] = reviews
    for key, cases in simple_cases.by_topic().items():
        entry = by_id[key]
        entry['simple_cases'] = cases
        entry['case_terms'] = [term for c in cases if c['topic_ids'][0] == key
                               for term in (c['case_id'], c['title'], *c['search_terms'])]
        entry['linked_case_terms'] = [term for c in cases if c['topic_ids'][0] != key
                                      for term in (c['case_id'], c['title'], *c['search_terms'])]
        simple_cases.revise_gaps(entry)
    return list(by_id.values())
