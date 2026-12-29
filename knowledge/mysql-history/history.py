"""Read the frozen history supplement without starting a server."""
import argparse
import csv
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent


def rows(file):
    with (HERE/file).open(encoding='utf8') as source:
        return list(csv.DictReader(source,delimiter='\t'))


def search(argv):
    parser = argparse.ArgumentParser(description='MySQL 历史条目、因子与实测 SQL 检索')
    parser.add_argument('text',nargs='*',help='多个词同时匹配，同条目 AND 关系')
    parser.add_argument('--version',help='如 8.0.41')
    parser.add_argument('--kind',choices=['issue','card','case','report','queue'])
    parser.add_argument('--category',help='SQL、事务、存储、复制等')
    parser.add_argument('--case',help='精确用例 ID，返回全部步骤及预期')
    parser.add_argument('--diff',action='store_true',help='只看两轮差异用例')
    parser.add_argument('--limit',type=int,default=30,help='0 返回全部')
    parser.add_argument('--json',action='store_true')
    args = parser.parse_args(argv)
    if args.limit<0:
        parser.error('limit must be nonnegative')
    if args.case:
        for line in (HERE/'cases.jsonl').read_text(encoding='utf8').splitlines():
            row = json.loads(line)
            if row['case_id']==args.case:
                print(json.dumps(row,ensure_ascii=False,indent=2))
                return 0
        parser.error('unknown case_id')
    selected = []
    scopes = [args.kind] if args.kind else (['case'] if args.diff else ['issue'] if args.category or args.version else
                                          ['card','report','issue','case'])
    queries = [w.casefold().lstrip('#') for w in args.text]
    sql = {}
    if 'case' in scopes and queries:
        for d in map(json.loads,(HERE/'cases.jsonl').read_text(encoding='utf8').splitlines()):
            sql[d['case_id']]=' '.join(s['sql'] for s in d['steps']).casefold()

    def matches(word,record,haystack):
        if re.fullmatch('[mdqwctvr][0-9]{2}',word):
            ids = record.get('cards',record.get('id','')).replace(',',' ').split()
            return word.upper() in ids
        if re.fullmatch('[0-9]{5,}',word):
            return any(word in record.get(k,'').split(',') for k in ('ids','sources','bug_id','bug_ids'))
        return word in haystack

    for part in scopes:
        for r in rows(dict(issue='issues.tsv',card='cards.tsv',case='results.tsv',
                           report='reports.tsv',queue='queue.tsv')[part]):
            if args.diff and r.get('state')!='双轮差异':
                continue
            if args.version and args.version!=r.get('version',r.get('item','').split('-')[0]):
                continue
            if args.category and args.category!=r.get('category'):
                continue
            hay = ' '.join(r.values()).casefold()
            if all(matches(word,r,hay+' '+sql.get(r.get('case_id'),'')) for word in queries):
                selected.append({'kind':part,**r})
    page = selected[:args.limit or None]
    if args.json:
        print(json.dumps(dict(total=len(selected),items=page),ensure_ascii=False))
    else:
        print(f'匹配 {len(selected)} 条，列出 {len(page)} 条')
        for r in page:
            print('\t'.join(s for s in r.values() if s))
    return 0


if __name__=='__main__':
    raise SystemExit(search(None))
