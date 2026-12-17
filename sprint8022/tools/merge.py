"""Merge sub-agent work/<id>.json card proposals into source/*.tsv.

Only the six card columns (form, aliases, axes, variants, check, limits) of the matching
row are rewritten. Sections, untouched rows and every other file stay byte-identical.
A proposal that would break tools/build.py is rejected and reported, never written.
"""
from pathlib import Path
import csv, io, json, re, sys, collections

B = Path(__file__).resolve().parents[1]
S = B / 'source'
FILES = ['types', 'ddl', 'dml', 'other', 'focus']
COLS = ['name', 'section', 'aliases', 'form', 'axes', 'variants', 'check', 'limits']


def read_rows(name):
    text = (S / (name + '.tsv')).read_text(encoding='utf-8')
    rows = list(csv.DictReader(io.StringIO(text), delimiter='\t'))
    return text.splitlines(), rows


def row_id(section, name):
    domain = '13' if section.startswith('13.') else '.'.join(section.split('.')[:2])
    return domain + '-' + re.sub('[^A-Z0-9]+', '-', name.upper()).strip('-')


def valid_card(card, is_type):
    for k in ['form', 'aliases', 'axes', 'variants', 'check', 'limits']:
        v = card.get(k)
        if not isinstance(v, str) or not v.strip():
            return f'card.{k} missing or empty'
        if '\t' in v or '\n' in v or '\r' in v:
            return f'card.{k} contains tab or newline'
    if card['aliases'].strip() != '-' and any(not a.strip() for a in card['aliases'].split('|')):
        return 'card.aliases has an empty alias'
    dims = card['axes'].split('；')
    if len(dims) < 2:
        return 'card.axes needs at least two dimensions'
    for d in dims:
        if '=' not in d:
            return f'card.axes dimension without "=": {d}'
        k, v = d.split('=', 1)
        vals = v.split('|')
        if not k.strip() or len(vals) < 2 or any(not x.strip() for x in vals):
            return f'card.axes dimension needs two or more non-empty values: {d}'
    if len([x for x in card['variants'].split('；') if x.strip()]) < 2:
        return 'card.variants needs at least two directions'
    return None


def main():
    index = {}
    for name in FILES:
        lines, rows = read_rows(name)
        for i, r in enumerate(rows):
            index[row_id(r['section'], r['name'])] = (name, i + 2, r)
    merged, rejected = [], []
    proposals = collections.defaultdict(dict)
    for f in sorted((B / 'work').glob('*.json')):
        try:
            w = json.loads(f.read_text(encoding='utf-8'))
        except Exception as e:
            rejected.append({'file': f.name, 'reason': 'invalid json: ' + str(e)})
            continue
        wid = w.get('id')
        if wid != f.stem:
            rejected.append({'file': f.name, 'reason': f'id {wid} does not match file name'})
            continue
        if wid not in index:
            rejected.append({'file': f.name, 'reason': 'unknown entry id'})
            continue
        card = w.get('card')
        if not isinstance(card, dict):
            rejected.append({'file': f.name, 'reason': 'no card object'})
            continue
        name, line, row = index[wid]
        err = valid_card(card, name == 'types')
        if err:
            rejected.append({'file': f.name, 'reason': err})
            continue
        new = dict(row)
        new.update({k: card[k].strip() for k in ['form', 'axes', 'variants', 'check', 'limits']})
        if name == 'types' and card['aliases'].strip() != row['aliases']:
            new['aliases'] = row['aliases']          # alias tests are sealed evidence
            note = 'type aliases kept (alias steps are sealed)'
        else:
            new['aliases'] = card['aliases'].strip()
            note = ''
        if new == row:
            rejected.append({'file': f.name, 'reason': 'card identical to current row, nothing merged'})
            continue
        proposals[name][line] = new
        merged.append({'file': f.name, 'id': wid, 'source': name, 'note': note})
    for name, changes in proposals.items():
        lines, rows_now = read_rows(name)
        assert len(lines) == len(rows_now) + 1, name
        buf = io.StringIO()
        w = csv.writer(buf, delimiter='\t', lineterminator='\n')
        for line, row in changes.items():
            w.writerow([row[c] for c in COLS])
            lines[line - 1] = buf.getvalue().rstrip('\n')
            buf.seek(0)
            buf.truncate()
        assert len(lines) == len(rows_now) + 1, name
        (S / (name + '.tsv')).write_text('\n'.join(lines) + '\n', encoding='utf-8')
    report = {'merged': len(merged), 'rejected': len(rejected), 'detail': merged, 'problems': rejected}
    (B / 'output').mkdir(exist_ok=True)
    (B / 'output' / 'merge-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1) + '\n',
                                                   encoding='utf-8')
    print(json.dumps({'merged': len(merged), 'rejected': len(rejected)}, ensure_ascii=False))
    for r in rejected[:20]:
        print('REJECT', r['file'], r['reason'])
    return 0


if __name__ == '__main__':
    sys.exit(main())
