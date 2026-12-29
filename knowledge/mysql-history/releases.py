"""Extract a review queue from local copies of official MySQL release notes."""
import argparse
import csv
import json
import re
from html.parser import HTMLParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
VERSIONS = [f'8.0.{i}' for i in range(11, 47)] + [f'8.4.{i}' for i in range(10)]
TAGS = {
    'MVI': r'multi[- ]?valued|member of\s*\(|json_(?:overlaps|contains)',
    'UNIQUE': r'unique (?:key|index|constraint)|duplicate (?:key|entry)|primary key',
    'DDL': r'online (?:ddl|alter)|\bddl\b|alter table|create (?:table|index)|drop (?:table|index)|instant (?:add|drop)|in[- ]?place alter',
    'INDEX': r'\bindexes?\b|\bindex\b|key part|key length',
    'GENERATED': r'(generated|virtual|invisible) columns?|functional (?:index|key)',
    'FK': r'foreign key|cascade|check constraint',
    'PARTITION': r'\b(?:sub)?partition(?:ing|ed|s)?\b',
    'FULLTEXT': r'full[- ]?text|\bfts\b|match\s*\(',
    'SPATIAL': r'\bspatial\b|geometry|st_\w+\(',
    'DML': r'\binsert\b|\breplace\b|\bdelete\b|\bupdate\b|load data|auto.increment',
    'JSON': r'\bjson\b|\bjson_\w+',
    'DQL': r'\bselect\b|order by|group by|having|distinct|limit clause|in clauses|intersect|except operator|union\b|cte\b|derived table|subquer|window function|rollup',
    'JOIN': r'\b\w*join(?:s|ing)?\b|semi-join|anti-join|lateral',
    'PLAN': r'optimizer|range scan|pushdown|materializ|loosescan|index merge',
    'PS': r'prepared statement|reprepar',
    'OBJECT': r'\bview[s]?\b|\btriggers?\b|stored (?:routine|function|procedure|program)',
    'TX': r'\btransaction(?:al|s)?\b|rollback|savepoint|deadlock|locking read|isolation level|\bundo\b',
    'TYPE': r'collation|character set|timestamp|datetime|decimal|unsigned|binary string|time zone|\bbit\(|floating.point|\bcast\(',
    'NULL': r'\bnull(?:s|able)?\b',
    'TEMP': r'temporary table|temptable',
}
SKIP = re.compile(r'cve-|authentication|password|privilege|vulnerab|security|assert(?:ion)?\b|crash|segfault|segmentation fault|stack space|server (?:exi|terminat)|signal 11|unplanned|unexpected.*?(?:shut|stop)|\bmysqld (?:would )?exi|unexpected(?:ly)? (?:halt|exit|terminat)|memory corruption|buffer overflow|use.after.free', re.I)


def url(ver):
    return f"https://dev.mysql.com/doc/relnotes/mysql/{ver[:3]}/en/news-{ver.replace('.', '-')}.html"


class Notes(HTMLParser):
    def __init__(self):
        super().__init__()
        self.items = []
        self.stack = []

    def handle_starttag(self, tag, attrs):
        if tag == 'li':
            self.stack.append([])
        elif tag in ('p', 'br') and self.stack:
            self.stack[-1].append(' ')

    def handle_data(self, data):
        if self.stack:
            self.stack[-1].append(data)

    def handle_endtag(self, tag):
        if tag == 'li' and self.stack:
            chunk = self.stack.pop()
            if self.stack:
                self.stack[-1].extend(chunk)
            else:
                self.items.append(' '.join(''.join(chunk).split()).split('References:')[0])


def extract(folder, raw=None):
    queue = []
    for v in VERSIONS:
        html = (folder / (v + '.html')).read_text(encoding='utf8')
        if f'Changes in MySQL {v} ' not in html or 'Bugs Fixed</h' not in html:
            raise ValueError(f'Unexpected release page {v}')
        parser = Notes()
        parser.feed(html.split('Bugs Fixed</h', 1)[1].split('<div id="docs-in-page-nav-container"', 1)[0])
        count = 0
        for line in parser.items:
            ids = list(dict.fromkeys(re.findall(r'Bug\s+#(\d+)', ' '.join(re.findall(r'\(Bug #[^()]*\)', line)))))
            tags = [k for k, pattern in TAGS.items() if re.search(pattern, line, re.I)]
            if not ids or not tags or SKIP.search(line):
                continue
            count += 1
            if raw:
                print(json.dumps([v, ids, tags, line], ensure_ascii=False), file=raw)
            queue.append([v, ','.join(ids), ','.join(tags), url(v)])
        if not count:
            raise ValueError(f'No candidates for {v}')
    return queue


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder', type=Path, nargs='?', help='HTML directory with files like 8.0.22.html')
    p.add_argument('--urls', action='store_true', help='Print official input URLs only')
    args = p.parse_args()
    if args.urls:
        for v in VERSIONS:
            print(v + '.html', url(v))
    elif args.folder:
        rows = extract(args.folder)
        with (HERE / 'queue.tsv').open('w', encoding='utf8', newline='') as out:
            writer = csv.writer(out, delimiter='\t', lineterminator='\n')
            writer.writerows([['version', 'bug_ids', 'signals', 'source'], *rows])
    else:
        p.error('Provide input folder or --urls')


def inventory(folder):
    """One locator per top-level fix, plus earlier change bullets carrying Bug IDs."""
    for ver in VERSIONS[11:31]:
        html = (folder / (ver + '.html')).read_text(encoding='utf8')
        head, rest = html.split('Bugs Fixed</h', 1)
        for series, portion in [('F', rest.split('<div id="docs-in-page-nav-container"',1)[0]), ('E', head)]:
            parser = Notes()
            parser.feed(portion)
            items = [s for s in parser.items if series == 'F' or '(Bug #' in s]
            if len(items) != portion.count('(Bug #') + int(series=='F' and ver in ['8.0.30','8.0.41']):
                raise ValueError(f'Check HTML scope and Bug blocks in {ver} {series}')
            for n, item in enumerate(items, 1):
                blocks = re.findall(r'\(Bug #[^()]*\)', item)
                ids = list(dict.fromkeys(re.findall(r'Bug #(\d+)', ' '.join(blocks))))
                if not ids and (ver,series,n) not in [('8.0.30','F',26),('8.0.41','F',28)]:
                    raise ValueError((ver,series,n))
                yield [f'{ver}-{series}{n:03}', ','.join(ids), url(ver)]


if __name__ == '__main__' and args.folder and not args.urls:
    rows = list(inventory(args.folder))
    with (HERE / 'sources.tsv').open('w', encoding='utf8', newline='') as out:
        csv.writer(out, delimiter='\t', lineterminator='\n').writerows([['item','ids','source'],*rows])
